"""Check the actual release files, then exercise the extracted apps on a hosted Windows runner."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import tomllib
from zipfile import ZipFile

from windows_sources import ARCHIVES, CHECKSUMS, checksums, verify_sources


ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def check_package(folder, target, revision, extract_to=None):
    path = folder / f"pyCME-{VERSION}-windows-x64-{target}.zip"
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
        device = "CUDA" if target == "gpu" else "CPU"
        if (info["application_revision"] != revision or info["version"] != VERSION
                or info["architecture"] != f"Windows x64 {device}" or info["signed"] is not False
                or info["python"] != "3.12.13" or info["msvc"] != "14.44.35211"):
            raise ValueError(f"Build metadata mismatch: {path.name}")
        for name in ("pyCME.exe", "LICENSE", "NOTICE.txt", "COMPONENTS.txt", "README.txt",
                     "使用说明.txt", "binaries.json", "licenses/sources.json",
                     "licenses/Qt-6.12.1-notices.txt"):
            if archive.getinfo(f"pyCME/{name}").file_size == 0:
                raise ValueError(f"Empty release file: {name}")
        if archive.read("pyCME/licenses/" + CHECKSUMS).decode() != checksums():
            raise ValueError("Source checksums differ")
        images = [n for n in names if n.endswith(".cubin")]
        if target == "gpu":
            if (images != ["pyCME/_internal/pycme_sm89.cubin"]
                    or info["cuda"]["compute"] != "sm_89"
                    or hashlib.sha256(archive.read(images[0])).hexdigest() != info["cuda"]["kernel"]):
                raise ValueError("CUDA image mismatch")
        elif images or "cuda" in info or any("/cupy" in n.lower() for n in names):
            raise ValueError("GPU contents in CPU build")
        books = {}
        for lang in ("en", "zh"):
            content = archive.read(f"pyCME/_internal/examples/guide/{lang}/index.html")
            books[lang] = hashlib.sha256(content).hexdigest()
        print(path.name, digest, len(names), "files", books, flush=True)
        if extract_to is not None:
            extract_to.mkdir()
            archive.extractall(extract_to)
    return books


def verify_assets(folder, revision, extract_to=None):
    expected = set(ARCHIVES) | {CHECKSUMS}
    for target in ("cpu", "gpu"):
        name = f"pyCME-{VERSION}-windows-x64-{target}.zip"
        expected.update([name, name + ".sha256"])
    if {p.name for p in folder.iterdir()} != expected:
        raise ValueError("The release folder must contain exactly the reviewed assets")
    verify_sources(folder)
    if (folder / CHECKSUMS).read_text(encoding="ascii") != checksums():
        raise ValueError("Qt source manifest differs")
    cpu = check_package(folder, "cpu", revision, extract_to / "cpu" if extract_to else None)
    gpu = check_package(folder, "gpu", revision, extract_to / "gpu" if extract_to else None)
    if cpu != gpu:
        raise ValueError("The two editions contain different textbooks")


def run_check(work, target, option, timeout):
    executable = work / target / "pyCME/pyCME.exe"
    out = work / f"{target} {option} 结果"
    system = Path(os.environ["SystemRoot"])
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("PYTHON", "PYCME_", "CUDA", "CUPY", "QT_", "QML",
                                        "VIRTUAL_ENV", "CONDA_", "GITHUB_", "ACTIONS_"))}
    env.update(PATH=os.pathsep.join(map(str, [system / "System32", system])),
               QT_QPA_PLATFORM="offscreen")
    with subprocess.Popen([executable, option, out], cwd=work, env=env) as process:
        print(target, option, "PID", process.pid, flush=True)
        try:
            status = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            raise
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    if not report["frozen"] or not report["worker_stopped"]:
        raise RuntimeError(report)
    if target == "gpu":
        # Standard hosted Windows runners have no compatible NVIDIA driver.
        if (status != 1 or report["status"] != "failed" or list(out.glob("*.h5"))
                or not re.search(r"cudaError(InsufficientDriver|NoDevice|InitializationError)|"
                                 r"nvcuda|CUDA driver|CUDA_ERROR_NO_DEVICE", report["error"], re.I)):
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
        for name in [*ARCHIVES, CHECKSUMS]:
            shutil.copyfile(ROOT / "build/redistribution" / name, args.folder / name)
        verify_assets(args.folder, revision, work)
        run_check(work, "gpu", "--self-test", 180)
        run_check(work, "cpu", "--self-test", 300)
        run_check(work, "cpu", "--self-test-panel", 300)
        run_check(work, "cpu", "--self-test-examples", 3600)
    else:
        verify_assets(args.folder, revision)
