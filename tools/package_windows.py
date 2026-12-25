"""Write the Windows test ZIP and its SHA-256 file to the repository's dist/ directory."""

import argparse
from contextlib import contextmanager
import filecmp
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from build_cuda import IMAGE_NAME
from build_windows import (INPUTS, ROOT, component_versions, image_record, project_packages,
                           project_version, verify_guide, verify_sources, verify_target)
from windows_notices import QT_BASE, QT_INDEX, TEXTS, license_blocks, qt_sources


def verify_build(app):
    info = json.loads((app / "BUILD.json").read_text(encoding="utf-8"))
    gpu = info["architecture"] == "Windows x64 CUDA"
    if (not gpu and info["architecture"] != "Windows x64 CPU") or gpu != ("cuda" in info):
        raise ValueError("Inconsistent package target")
    verify_sources()
    components = component_versions(gpu)
    if (info["python"] != platform.python_version() or info["version"] != project_version()
            or info["environment"] != project_packages()):
        raise ValueError("Build environment changed. Review notices and rebuild.")
    revision = info["application_revision"]
    subprocess.run(["git", "diff", "--exit-code", "--quiet", revision, "--", *INPUTS],
                   cwd=ROOT, check=True)
    native = json.loads((app / "binaries.json").read_text(encoding="utf-8"))
    internal = app / "_internal"
    verify_guide(internal, app.parents[1] / "guide" / "index.html")
    image = app.parents[1] / "native" / IMAGE_NAME if gpu else None
    verify_target(internal, image)
    if gpu and info["cuda"] != image_record(image):
        raise ValueError("GPU image differs from the recorded build")
    found = {str(p.relative_to(internal)) for p in internal.rglob("*")
             if p.suffix.lower() in {".dll", ".pyd", ".exe"}}
    if not found or found != set(native):
        raise ValueError("Native inventory does not match application contents")
    bases = {"venv": Path(sys.prefix).resolve(), "python": Path(sys.base_prefix).resolve()}
    for name, (label, relative) in native.items():
        source = (bases[label] / relative).resolve(strict=True)
        if (not source.is_relative_to(bases[label])
                or not filecmp.cmp(source, internal / name, shallow=False)):
            raise ValueError(f"Unverified binary: {name}")
    return info, components


def license_files(texts, components):
    files = {"Python/LICENSE.txt": Path(sys.base_prefix) / "LICENSE.txt"}
    for name in components:
        dist = metadata.distribution(name)
        for item in dist.files:
            if (".." not in item.parts and not item.is_absolute()
                    and any(s in item.name.lower() for s in ("license", "copying", "notice"))):
                files[f"{name}/{item.as_posix()}"] = dist.locate_file(item)
    for name in TEXTS:
        if name.endswith(".html"):
            continue
        path = texts / name
        if not path.is_file() or path.stat().st_size < 600:
            raise ValueError(f"Supply {path} from {TEXTS[name]}")
        files[name] = path
    return files


def checksum_line(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return f"{digest}  {path.name}\n".encode("ascii")


@contextmanager
def staged_zip(filename):
    destination = ROOT / "dist"
    staging = ROOT / "build"
    destination.mkdir(exist_ok=True)
    staging.mkdir(exist_ok=True)
    if (destination.resolve() != destination or staging.resolve() != staging
            or Path(filename).name != filename):
        raise ValueError("Expected local build and dist directories and a ZIP filename")
    output = destination / filename
    checksum = output.with_suffix(".zip.sha256")
    with TemporaryDirectory(dir=staging, prefix="package-") as folder:
        staged = Path(folder) / filename
        yield staged
        with ZipFile(staged) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"Corrupt ZIP entry: {bad}")
        line = checksum_line(staged)
        staged_sum = staged.with_suffix(".zip.sha256")
        staged_sum.write_bytes(line)

        previous = None
        if output.is_symlink() or checksum.is_symlink():
            raise FileExistsError(f"Refusing to replace linked package files: {output}")
        if output.exists() or checksum.exists():
            previous = checksum_line(output) if output.is_file() else None
            if previous is None or not checksum.is_file() or checksum.read_bytes() != previous:
                raise FileExistsError(f"Refusing to replace an unmatched ZIP and checksum: {output}")
        # Windows may allow replacing the checksum while a reader holds the ZIP open.
        staged_sum.replace(checksum)
        try:
            staged.replace(output)
        except OSError:
            if previous is None:
                checksum.unlink()
            else:
                checksum.write_bytes(previous)
            raise
    print(output, output.stat().st_size, line.split()[0].decode("ascii"))


def package(build, texts):
    app = build / "dist" / "pyCME"
    info, components = verify_build(app)
    target = "gpu" if "cuda" in info else "cpu"
    entries = {p.relative_to(app).as_posix(): p for p in app.rglob("*") if p.is_file()}
    if set(p.parts[0] for p in map(Path, entries)) != {
            "BUILD.json", "binaries.json", "_internal", "pyCME.exe"}:
        raise ValueError("Unexpected application layout")
    entries["LICENSE"] = ROOT / "LICENSE"
    entries["使用说明.txt"] = ROOT / "tools/windows-readme.txt"
    for name, source in license_files(texts, components).items():
        entries[f"licenses/{name}"] = source
    notice = (ROOT / "tools/windows-notice.txt").read_text(encoding="utf-8")
    if target == "gpu":
        notice = notice.replace("Windows x64 CPU", "Windows x64 CUDA")
        notice += (
            "\nCuPy and CUDA Python\n"
            "See the licenses in licenses/cupy-cuda12x, cuda-bindings and cuda-pathfinder.\n"
            "The optional build environment also includes cuda-core and nvmath-python.\n"
            "Their notices are included for reference. This application uses its own\n"
            "precompiled sm_89 kernel. It does not ship the driver or the CUDA Toolkit.\n"
            "The CUDA terms and the wheel runtime notices require separate review\n"
            "before any distribution. https://docs.nvidia.com/cuda/archive/12.3.0/eula/\n"
        )
        brief = (ROOT / "tools/windows-gpu.txt").read_text(encoding="utf-8")
        common = entries.pop("使用说明.txt").read_text(encoding="utf-8").split("\n", 1)[1]
        readme = brief.rstrip() + "\n" + common
    notice += "\n\n" + "\n".join(f"{k} {v}" for k, v in components.items()) + "\n"
    qt = qt_sources(texts)
    sources = {**TEXTS, QT_INDEX: QT_BASE + QT_INDEX, **qt}
    notices = "\n\n".join(url + "\n\n" + license_blocks(texts, name)
                            for name, url in qt.items())
    mesa = license_blocks(texts, "Mesa-11.2.2.html")
    filename = f"pyCME-{info['version']}-windows-x64-{target}.zip"
    with staged_zip(filename) as staged, ZipFile(staged, "x", compression=ZIP_DEFLATED) as archive:
        for name, source in sorted(entries.items()):
            archive.write(source, "pyCME/" + name)
        if target == "gpu":
            archive.writestr("pyCME/使用说明.txt", readme.encode("utf-8"))
        archive.writestr("pyCME/NOTICE.txt", notice.encode("utf-8"))
        archive.writestr("pyCME/licenses/Qt-6.12.1-notices.txt", notices + "\n")
        archive.writestr("pyCME/licenses/Mesa-11.2.2.txt", mesa + "\n")
        archive.writestr("pyCME/licenses/sources.json", json.dumps(sources, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("texts", type=Path, help="Reviewed local copies of TEXTS")
    args = parser.parse_args()
    package(args.build.resolve(), args.texts.resolve())
