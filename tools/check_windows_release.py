"""Check all three release files, then exercise the extracted application on a hosted Windows runner."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import subprocess
import tomllib
from zipfile import ZipFile

from windows_sources import CHECKSUMS, checksums, verify_bundle


ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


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
        for name in ("pyCME.exe", "LICENSE", "NOTICE.txt", "COMPONENTS.txt", "README.txt",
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
    return books


def verify_assets(folder, revision, extract_to=None):
    app = f"pyCME-{VERSION}-windows-x64.zip"
    sources = f"pyCME-{VERSION}-qt-sources.zip"
    if {p.name for p in folder.iterdir()} != {app, app + ".sha256", sources}:
        raise ValueError("The release folder must contain exactly the three reviewed assets")
    verify_bundle(folder / sources)
    check_package(folder, revision, extract_to)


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
        if (status != 1 or report["status"] != "failed" or list(out.glob("*.h5"))
                or not re.search(r"nvcuda|CUDA_ERROR_NO_DEVICE|CUDA_ERROR_SYSTEM_DRIVER_MISMATCH|"
                                 r"CUDA_ERROR_INSUFFICIENT_DRIVER|libcuda|CUDA driver library", report["error"], re.I)):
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
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=ROOT).strip()
    if args.exercise:
        work = ROOT / "build/Windows 发行验收"
        work.mkdir()
        verify_assets(args.folder, revision, work / "portable")
        run_check(work, "--self-test", 300)
        run_check(work, "--self-test", 180, gpu=True)
        run_check(work, "--self-test-panel", 300)
        run_check(work, "--self-test-examples", 3600)
    else:
        verify_assets(args.folder, revision)
