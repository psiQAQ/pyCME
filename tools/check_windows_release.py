"""Check the three release files and optionally run hosted checks or verify local Windows GPU reports."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PureWindowsPath
import re
import subprocess
import tomllib
from zipfile import ZipFile

from windows_sources import CHECKSUMS, checksums, verify_bundle


ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]

# Hardware acceptance for 1.1.0 is separate from the four compiled targets in check_package.
WINDOWS_TEST_GPUS = {"sm_75": "NVIDIA GeForce RTX 2060", "sm_89": "NVIDIA GeForce RTX 4070 Ti SUPER"}


def check_package(folder, revision, extract_to=None):
    path = folder / f"pyCME-{VERSION}-windows-x64.zip"
    with path.open("rb") as data:
        digest = hashlib.file_digest(data, "sha256").hexdigest()
    if path.with_suffix(".zip.sha256").read_bytes() != f"{digest}  {path.name}\n".encode():
        raise ValueError(f"Checksum mismatch for {path.name}")
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(n.casefold() for n in names)) != len(names) or archive.testzip():
            raise ValueError("Duplicate or corrupt entries")
        for name in names:
            if (not name.startswith("pyCME/") or "\\" in name or ":" in name
                    or ".." in PureWindowsPath(name).parts or PureWindowsPath(name).is_reserved()):
                raise ValueError("Unexpected Windows archive path")
        info = json.loads(archive.read("pyCME/BUILD.json"))
        if (info["application_revision"] != revision or info["version"] != VERSION
                or info["architecture"] != "Windows x64" or info["default_backend"] != "cpu"
                or info["signed"] is not False
                or info["python"] != "3.12.13" or info["msvc"] != "14.44.35211"):
            raise ValueError(f"Build metadata mismatch: {path.name}")
        for name in ("pyCME.exe", "test-gpu.ps1", "LICENSE", "NOTICE.txt", "COMPONENTS.txt", "README.txt",
                     "使用说明.txt", "binaries.json", "licenses/sources.json",
                     "licenses/Qt-6.12.1-notices.txt"):
            if archive.getinfo(f"pyCME/{name}").file_size == 0:
                raise ValueError(f"Empty release file: {name}")
        if archive.read("pyCME/licenses/" + CHECKSUMS).decode() != checksums():
            raise ValueError("Source checksums differ")
        # Keep the release gate independent of the build environment. It also
        # runs on a host with only the Python standard library installed.
        targets = {"sm_75", "sm_86", "sm_89", "sm_120"}
        images = {name for name in names if name.lower().endswith(".cubin")}
        cuda = info["cuda"]
        if (cuda["toolkit"] != "12.8.1" or set(cuda["kernels"]) != targets
                or len(set(cuda["kernels"].values())) != len(targets)):
            raise ValueError("CUDA kernel inventory mismatch")
        for arch, digest_expected in cuda["kernels"].items():
            image = "pyCME/_internal/pycme_" + arch.replace("_", "") + ".cubin"
            if image not in images or not archive.getinfo(image).file_size or (
                    hashlib.sha256(archive.read(image)).hexdigest() != digest_expected):
                raise ValueError(f"CUDA image mismatch for {arch}")
            images.remove(image)
        if images or any("/cupy" in n.lower() or "/nvmath" in n.lower() for n in names):
            raise ValueError("Unreviewed GPU contents")
        bindings = {n.split("cuda/bindings/")[1].split(".")[0] for n in names
                    if n.startswith("pyCME/_internal/cuda/bindings/") and n.endswith(".pyd")}
        if bindings != {"driver", "cydriver", "_internal/driver", "_internal/utils"}:
            raise ValueError("Unexpected CUDA binding extensions")
        books = {}
        for lang in ("en", "zh"):
            content = archive.read(f"pyCME/_internal/examples/guide/{lang}/index.html")
            if not content:
                raise ValueError(f"Empty offline book: {lang}")
            books[lang] = hashlib.sha256(content).hexdigest()
        size = path.stat().st_size / 2**20
        print(f"Universal ZIP: {size:.2f} MiB (target 130 MiB)", flush=True)
        if size > 130:
            print("Size target exceeded. Review the measured trade-off before staging.", flush=True)
        print(path.name, digest, len(names), "files", books, flush=True)
        if extract_to is not None:
            extract_to.mkdir()
            archive.extractall(extract_to)
    return info, digest


def verify_assets(folder, revision, extract_to=None):
    app = f"pyCME-{VERSION}-windows-x64.zip"
    sources = f"pyCME-{VERSION}-qt-sources.zip"
    if {p.name for p in folder.iterdir()} != {app, app + ".sha256", sources}:
        raise ValueError("The release folder must contain exactly the three reviewed assets")
    verify_bundle(folder / sources)
    return check_package(folder, revision, extract_to)


def verify_hardware(paths, info, digest):
    """Check operator-supplied evidence locally. Never upload individual machine reports."""
    required = "Expected one Windows report each for " + " and ".join(WINDOWS_TEST_GPUS.values())
    modes = (7, 33, 65, 81, 97, 101, 129, 193, 257, 321, 385, 513, 769, 1025, 1281)
    expected = {(n, method) for n in modes for method in ("fft", "fft-split")}
    stages = ["primary", "mi", "breather", "single", "off"]
    seen = set()
    for path in paths:
        report = json.loads(path.read_text(encoding="utf-8"))
        if (report.get("status") != "passed" or report.get("frozen") is not True
                or report.get("worker_stopped") is not True or not report.get("os", "").startswith("Windows-")):
            raise ValueError(f"Expected a successful packaged Windows check: {path}")
        if report.get("candidate") != dict(zip_sha256=digest, revision=info["application_revision"]):
            raise ValueError(f"Different candidate ZIP or revision: {path}")
        runtime = report["runtime"]
        arch = runtime["compute"]
        if arch not in WINDOWS_TEST_GPUS or arch in seen or runtime["device"] != WINDOWS_TEST_GPUS[arch]:
            raise ValueError(f"{required}. Check the model and compute capability in {path}")
        if (runtime["pycme"] != VERSION or runtime["backend"] != "cuda" or runtime["dtype"] != "complex128"
                or runtime["device_index"] != report["requested_device"]
                or runtime["kernel"] != info["cuda"]["kernels"][arch]
                or runtime["cuda_bindings"] != "12.9.11" or not runtime["cuda_driver"].isdigit()):
            raise ValueError(f"Unexpected GPU kernel or runtime: {path}")
        panel = report["panel"]
        if (not 0 <= report["max_reference_error"] <= 1e-8
                or (report["steps"], report["samples"], report["scan_steps"], report["scan_samples"])
                != (80, 81, 32000, 641) or not 1 < report["cancelled_samples"] < 641
                or panel["runtime"] != runtime or (panel["steps"], panel["samples"], panel["hold_steps"])
                != (2407, 241, 10)):
            raise ValueError(f"Desktop check failed: {path}")
        rows = report["windows"]
        if (len(rows) != len(expected) or {(r["modes"], r["method"]) for r in rows} != expected
                or not all(0 <= r["trajectory"] <= 1e-8 and
                           all(0 <= r[op] <= 1e-11 for op in ("field", "kerr", "rhs")) for r in rows)):
            raise ValueError(f"Incomplete or inaccurate CUDA results: {path}")
        sweep = report["sweep"]
        if ((sweep["steps"], sweep["frames"]) != (95200, 4761) or sweep["stages"] != stages
                or set(sweep["holds"]) != set(stages)
                or not all(0 <= sweep["holds"][stage][key] <= 1e-6 for stage in stages
                           for key in ("half_step", "wider", "cpu"))):
            raise ValueError(f"Short-window validation failed: {path}")
        limits = (.02, .01, .01, .01)
        cpu, gpu = sweep.get("cpu_values", []), sweep.get("values", [])
        if (sweep.get("metrics") != ["period_T", "peak", "fwhm_turns", "energy_J"]
                or len(cpu) != 4 or len(gpu) != 4
                or not all(math.isfinite(v) and v > 0 for v in cpu + gpu)
                or not all(abs(g/c-1) <= cap for c, g, cap in zip(cpu, gpu, limits))):
            raise ValueError(f"CPU/GPU sweep observable check failed: {path}")
        for label in ("half_step", "129_modes", "double_samples", "double_angular_grid"):
            change = sweep["refinement"][label]
            if len(change) != 4 or not all(0 <= v <= cap for v, cap in zip(change, limits)):
                raise ValueError(f"Sweep refinement failed: {path}")
        # Require a coherent diagnostic record, with no upper bound on the discrepancy.
        long = report["long_trajectory"]
        maximum = long["max_relative_l2"]
        peak = long.get("peak_T")
        first = long["first_above_1e_6_T"]
        if (long.get("role") != "trajectory_sensitivity"
                or not math.isfinite(maximum) or maximum < 0
                or peak is None or not 0 <= peak <= 238.000001
                or long["within_1e_6"] is not (maximum <= 1e-6)
                or (first is None) != (maximum <= 1e-6)
                or (first is not None and not 0 <= first <= peak)):
            raise ValueError(f"Invalid trajectory sensitivity diagnostic: {path}")
        print(arch, runtime["device"], "trajectory sensitivity (diagnostic only)", long, flush=True)
        seen.add(arch)
    if seen != WINDOWS_TEST_GPUS.keys():
        raise ValueError(required)


def run_check(work, option, timeout, *, gpu=False):
    executable = work / "portable/pyCME/pyCME.exe"
    target = "gpu" if gpu else "cpu"
    out = work / f"{target} {option} 结果"
    system = Path(os.environ["SystemRoot"])
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("PYTHON", "PYCME_", "CUDA", "CUPY", "QT_", "QML",
                                        "VIRTUAL_ENV", "CONDA_", "GITHUB_", "ACTIONS_"))}
    env.update(PATH=os.pathsep.join(map(str, [system / "System32", system])),
               QT_QPA_PLATFORM="offscreen")
    command = [executable, option, out]
    if gpu:
        command.extend(["--device", "0"])
    with subprocess.Popen(command, cwd=work, env=env) as process:
        print(target, option, "PID", process.pid, flush=True)
        try:
            status = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            raise
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    if not report["frozen"] or not report["worker_stopped"]:
        raise RuntimeError(report)
    if gpu:
        # Standard hosted Windows runners have no compatible NVIDIA driver.
        missing_driver = re.search(
            r"nvcuda|CUDA_ERROR_NO_DEVICE|CUDA_ERROR_SYSTEM_DRIVER_MISMATCH|"
            r"CUDA_ERROR_INSUFFICIENT_DRIVER|libcuda|CUDA driver library|"
            r'cuInit: "cuda" is an NVIDIA driver library and can only be found via system search\.',
            report.get("error", ""), re.I,
        )
        if status != 1 or report["status"] != "failed" or list(out.glob("*.h5")) or not missing_driver:
            raise RuntimeError(report)
        print("Expected rejection without a driver:", report["error"])
        return
    if status or report["status"] != "passed":
        raise RuntimeError(report)
    if option == "--self-test-examples":
        if (len(report["presets"]) != 56 or len(report["soliton_sweep"]["stages"]) != 5
                or not all(p["reopened"] for p in report["presets"].values())):
            raise ValueError("Incomplete E01–E12 preset or soliton sweep coverage")
        print("Reopened 56 presets.", report["soliton_sweep"])
    elif report["runtime"]["backend"] != "cpu" or report["runtime"]["pycme"] != VERSION:
        raise ValueError("Unexpected backend or application version")
    else:
        print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--exercise", action="store_true", help="Run on a Windows runner without a GPU")
    parser.add_argument("--reports", type=Path, nargs=len(WINDOWS_TEST_GPUS), metavar="REPORT",
                        help="Verify local RTX 2060 and RTX 4070 Ti SUPER reports against the same ZIP in either order")
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=ROOT).strip()
    if args.exercise:
        work = ROOT / "build/Windows 发行验收"
        work.mkdir()
        info, digest = verify_assets(args.folder, revision, work / "portable")
        run_check(work, "--self-test", 300)
        run_check(work, "--self-test", 180, gpu=True)
        run_check(work, "--self-test-panel", 300)
        run_check(work, "--self-test-examples", 3600)
    else:
        info, digest = verify_assets(args.folder, revision)
    if args.reports:
        verify_hardware(args.reports, info, digest)
