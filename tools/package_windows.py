"""Write the Windows ZIP and its SHA-256 file to the repository's dist/ directory."""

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
from windows_notices import QT_BASE, QT_INDEX, TEXTS, license_blocks, qt_sources, verify_texts
from windows_runtime import REDIST, embedded_packages, verify_libraries
from windows_sources import ARCHIVES, CHECKSUMS, checksums, origin, verify_sources as verify_qt_sources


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
    verify_guide(internal, app.parents[1] / "guide")
    image = app.parents[1] / "native" / IMAGE_NAME if gpu else None
    verify_target(internal, image)
    verify_libraries(internal)
    if info["embedded_packages"] != embedded_packages(app / "pyCME.exe", gpu=gpu):
        raise ValueError("Embedded Python inventory differs from the recorded build")
    if info["msvc"] != REDIST or info["signed"] is not False:
        raise ValueError("Build metadata and redistributable inputs differ")
    if gpu and info["cuda"] != image_record(image):
        raise ValueError("GPU image differs from the recorded build")
    found = {str(p.relative_to(internal)) for p in internal.rglob("*")
             if p.suffix.lower() in {".dll", ".pyd", ".exe"}}
    if not found or found != set(native):
        raise ValueError("Native inventory does not match application contents")
    bases = {"venv": Path(sys.prefix).resolve(), "python": Path(sys.base_prefix).resolve(),
             "msvc": app.parents[1].resolve() / "msvc"}
    for name, (label, relative) in native.items():
        source = (bases[label] / relative).resolve(strict=True)
        if (not source.is_relative_to(bases[label])
                or not filecmp.cmp(source, internal / name, shallow=False)):
            raise ValueError(f"Unverified binary: {name}")
    return info, components


def license_files(texts, components):
    verify_texts(texts)
    files = {"Python/LICENSE.txt": Path(sys.base_prefix) / "LICENSE.txt"}
    for name in components:
        dist = metadata.distribution(name)
        for item in dist.files:
            if (".." not in item.parts and not item.is_absolute()
                    and any(s in item.name.lower() for s in ("license", "copying", "notice"))):
                files[f"{name}/{item.as_posix()}"] = dist.locate_file(item)
    for name in TEXTS:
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
    verify_qt_sources(ROOT / "build/redistribution")
    info, components = verify_build(app)
    target = "gpu" if "cuda" in info else "cpu"
    entries = {p.relative_to(app).as_posix(): p for p in app.rglob("*") if p.is_file()}
    if set(p.parts[0] for p in map(Path, entries)) != {
            "BUILD.json", "binaries.json", "_internal", "pyCME.exe"}:
        raise ValueError("Unexpected application layout")
    entries["LICENSE"] = ROOT / "LICENSE"
    entries["COMPONENTS.txt"] = ROOT / "tools/windows-components.txt"
    readmes = {}
    for edition, filename in (("", "使用说明.txt"), ("-en", "README.txt")):
        content = (ROOT / f"tools/windows-readme{edition}.txt").read_text(encoding="utf-8")
        if target == "gpu":
            gpu = (ROOT / f"tools/windows-gpu{edition}.txt").read_text(encoding="utf-8")
            content = gpu.rstrip() + "\n" + content.split("\n", 1)[1]
        if info["version"] not in content.splitlines()[0]:
            raise ValueError("Update Windows documentation for this version")
        readmes[filename] = content
    for name, source in license_files(texts, components).items():
        entries[f"licenses/{name}"] = source
    notice = (ROOT / "tools/windows-notice.txt").read_text(encoding="utf-8")
    if target == "gpu":
        notice = notice.replace("Windows x64 CPU", "Windows x64 CUDA")
        notice += (
            "\nCuPy and CUDA Python (GPU edition only)\n"
            "CuPy uses the MIT license. cuda-bindings and cuda-pathfinder are Apache-2.0.\n"
            "See their directories under licenses/. cuda-core and nvmath-python are build\n"
            "environment dependencies. Their notices are included for reference.\n"
            "The bindings include CUDA 12.9 static runtime code (cudart_static).\n"
            "pyCME's sm_89 kernel was compiled with Toolkit 12.3.2. The driver, compiler\n"
            "and standalone CUDA Toolkit DLLs are not bundled. See COMPONENTS.txt.\n"
        )
    notice += "\n\n" + "\n".join(f"{k} {v}" for k, v in components.items()) + "\n"
    qt = qt_sources(texts)
    sources = {**TEXTS, QT_INDEX: QT_BASE + QT_INDEX, **qt,
               **{name: origin(name) for name in ARCHIVES}}
    notices = "\n\n".join(url + "\n\n" + license_blocks(texts, name)
                            for name, url in qt.items())
    filename = f"pyCME-{info['version']}-windows-x64-{target}.zip"
    with staged_zip(filename) as staged, ZipFile(staged, "x", compression=ZIP_DEFLATED) as archive:
        for name, source in sorted(entries.items()):
            archive.write(source, "pyCME/" + name)
        for name, readme in readmes.items():
            archive.writestr("pyCME/" + name, readme.encode("utf-8"))
        archive.writestr("pyCME/NOTICE.txt", notice.encode("utf-8"))
        archive.writestr("pyCME/licenses/Qt-6.12.1-notices.txt", notices + "\n")
        archive.writestr("pyCME/licenses/" + CHECKSUMS, checksums())
        archive.writestr("pyCME/licenses/sources.json", json.dumps(sources, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("texts", type=Path, help="Reviewed local copies of TEXTS")
    args = parser.parse_args()
    package(args.build.resolve(), args.texts.resolve())
