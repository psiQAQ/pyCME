"""Prepare the shared Qt source attachments for the Windows release, without installing them."""

import argparse
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZIP_STORED, ZipFile


VERSION = "6.12.1"
ROOT = "https://download.qt.io/official_releases/"
QT = f"{ROOT}qt/6.12/{VERSION}/submodules/"
PYSIDE = f"{ROOT}QtForPython/pyside6/PySide6-{VERSION}-src/"
ARCHIVES = {
    f"{module}-everywhere-src-{VERSION}.tar.xz": digest for module, digest in {
        "qtbase": "cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53",
        "qtsvg": "6a7157a9a0556a129ae6582c7fbe57a0d6c0b83083cfcbd38d5d4a93b30c46e1",
        "qtimageformats": "20a40732228cf0734c5b2335d4a816c1cab97dcdcc6d13073c0b1065e1c6c608",
        "qttranslations": "5d537a0b849df9a0586fb20435ce232bc3e21e95025134f6ea8f5cc19622158a",
        "pyside-setup": "0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300",
    }.items()
}
CHECKSUMS = f"Qt-{VERSION}-SHA256SUMS.txt"


def origin(name):
    return (PYSIDE if name.startswith("pyside-") else QT) + name


def checksums():
    return "".join(f"{digest}  {name}\n" for name, digest in sorted(ARCHIVES.items()))


def verify_sources(folder):
    for name, expected in ARCHIVES.items():
        with (folder / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Unexpected SHA-256 for {name}. Preserve and review the file.")


def verify_bundle(path):
    """Require exactly the unmodified archives and their public manifest."""
    with ZipFile(path) as archive:
        names = archive.namelist()
        if (len(names) != len(ARCHIVES)+1 or set(names) != set(ARCHIVES) | {CHECKSUMS}
                or archive.read(CHECKSUMS) != checksums().encode("ascii")):
            raise ValueError("Unexpected Qt source bundle contents")
        for name, digest in ARCHIVES.items():
            with archive.open(name) as original:
                if hashlib.file_digest(original, "sha256").hexdigest() != digest:
                    raise ValueError(f"Qt source checksum mismatch for {name}")


def bundle_sources(folder, destination):
    """Keep compressed upstream files intact. Do not replace an unrelated archive."""
    verify_sources(folder)
    if destination.exists():
        verify_bundle(destination)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder, prefix="qt-bundle-") as work:
        staged = Path(work) / destination.name
        with ZipFile(staged, "x", compression=ZIP_STORED) as archive:
            for name in sorted(ARCHIVES):
                archive.write(folder / name, name)
            archive.writestr(CHECKSUMS, checksums())
        verify_bundle(staged)
        staged.rename(destination)
    print(destination, destination.stat().st_size, flush=True)


def prepare(folder, fetch):
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in ARCHIVES.items():
        path = folder / name
        if not fetch or path.exists():
            continue
        print(f"Fetching {origin(name)}", flush=True)
        with urlopen(origin(name), timeout=90) as response:
            if not response.url.startswith("https://"):
                raise ValueError("Expected an HTTPS mirror")
            data = response.read(64 * 1024 * 1024)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected SHA-256 from mirror for {name}")
        with path.open("xb") as stream:
            stream.write(data)
    verify_sources(folder)
    manifest = folder / CHECKSUMS
    if not manifest.exists():
        with manifest.open("x", encoding="ascii", newline="\n") as stream:
            stream.write(checksums())
    if manifest.read_text(encoding="ascii") != checksums():
        raise ValueError("Existing source checksums differ")
    print(f"Verified {len(ARCHIVES)} archives in {folder}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing files from Qt")
    args = parser.parse_args()
    print(f"Source verification PID {os.getpid()}", flush=True)
    prepare(Path(__file__).resolve().parents[1] / "build" / "redistribution", args.fetch)
