"""Fetch upstream notices for review. The app and the packager stay offline."""

import argparse
import hashlib
import html
from pathlib import Path
import re
import tarfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen


TEXTS = {
    "CPython-3.12.13-license.rst": "https://raw.githubusercontent.com/python/cpython/v3.12.13/Doc/license.rst",
    "liblzma-5.8.1.txt": ("https://raw.githubusercontent.com/astral-sh/python-build-standalone/"
                          "20260602/LICENSE.liblzma.txt"),
    "LGPL-3.0.txt": "https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/LGPL-3.0-only.txt",
    "GPL-3.0.txt": "https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/GPL-3.0-only.txt",
    "OpenSSL-3.5.6.txt": "https://raw.githubusercontent.com/openssl/openssl/openssl-3.5.6/LICENSE.txt",
    "zlib-1.3.2.txt": "https://raw.githubusercontent.com/madler/zlib/v1.3.2/LICENSE",
    "zlib-1.3.1.txt": "https://raw.githubusercontent.com/madler/zlib/v1.3.1/LICENSE",
    "Expat-2.7.4.txt": "https://raw.githubusercontent.com/libexpat/libexpat/R_2_7_4/expat/COPYING",
    "libffi-3.4.2.txt": ("https://raw.githubusercontent.com/python/cpython-source-deps/"
                         "16fad4855b3d8c03b5910e405ff3a04395b39a98/LICENSE"),
    "PSF-3.7.0.txt": ("https://code.qt.io/cgit/pyside/pyside-setup.git/plain/sources/shiboken6/"
                      "shibokenmodule/files.dir/shibokensupport/signature/PSF-3.7.0.txt?h=v6.12.1"),
    "GPL-2.0.txt": "https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/GPL-2.0-only.txt",
    "HDF5-2.0.0.txt": "https://raw.githubusercontent.com/HDFGroup/hdf5/2.0.0/LICENSE",
}
REVIEWED = {
    "CPython-3.12.13-license.rst": "341832873fd316a37927e79385093fbbfd40a467428480835fe435a80cadf4e5",
    "liblzma-5.8.1.txt": "9a4062de0a2c388a98cf35a35d348b62fa97c838a71c3c28ee1a2d7d0a565b02",
    "OpenSSL-3.5.6.txt": "7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a",
    "zlib-1.3.2.txt": "e32ff4e00d9d94930537635291da39e7e612703334bf6fde8c7f1686fe8a45a2",
    "zlib-1.3.1.txt": "845efc77857d485d91fb3e0b884aaa929368c717ae8186b66fe1ed2495753243",
    "Expat-2.7.4.txt": "31b15de82aa19a845156169a17a5488bf597e561b2c318d159ed583139b25e87",
    "GPL-2.0.txt": "8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643",
    "HDF5-2.0.0.txt": "b384492d25c6e4a49f371b646d9a81bc0a4b97cf0c66c2f3ed1b35f78a148732",
    "PSF-3.7.0.txt": "e5bdc4b568f0016df16652c4769bafde76641b61409149100ee53b708c8f1219",
    "libffi-3.4.2.txt": "a61d06e8f7be57928e71e800eb9273b05cb8868c484108afe41e4305bb320dde",
    "LGPL-3.0.txt": "da7eabb7bafdf7d3ae5e9f223aa5bdc1eece45ac569dc21b3b037520b4464768",
    "GPL-3.0.txt": "8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903",
}
QT_BASE = "https://doc.qt.io/qt-6.12/"
QT_INDEX = "licenses-used-in-qt.html"


def verify_texts(folder):
    for name, expected in REVIEWED.items():
        content = (folder / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f"Incorrect or changed notice: {name}")


def qt_sources(folder):
    index = (folder / QT_INDEX).read_text(encoding="utf-8")
    names = re.findall(
        r'href="((?:qtcore|qtgui|qtimageformats|qtnetwork|qttestlib)-attribution-[-a-z0-9.]+html)"',
        index)
    links = {name: QT_BASE + name for name in sorted(set(names))}
    if len(links) != 55:
        raise ValueError("Qt notice index changed. Review the required component list.")
    return links


def copy_binding_licenses(folder):
    """Prefer the reviewed release sources to downloading duplicate license texts."""
    prefix = "pyside-setup-everywhere-src-6.12.1"
    source = Path(__file__).resolve().parents[1] / "build/redistribution" / (prefix + ".tar.xz")
    wanted = {f"{prefix}/LICENSES/{license_id}-only.txt": license_id + ".txt"
              for license_id in ("GPL-2.0", "GPL-3.0", "LGPL-3.0")}
    wanted[f"{prefix}/sources/shiboken6/shibokenmodule/files.dir/shibokensupport/"
           "signature/PSF-3.7.0.txt"] = "PSF-3.7.0.txt"
    if not source.is_file() or all((folder / name).exists() for name in wanted.values()):
        return
    with tarfile.open(source, "r|xz") as archive:
        for member in archive:
            name = wanted.get(member.name)
            if name and not (folder / name).exists() and member.isfile() and member.size < 500_000:
                data = archive.extractfile(member).read()
                if hashlib.sha256(data).hexdigest() != REVIEWED[name]:
                    raise ValueError(f"Unexpected license in the PySide6 sources: {name}")
                with (folder / name).open("xb") as stream:
                    stream.write(data)


def read_notice(url):
    try:
        with urlopen(url, timeout=30) as response:
            return response.read(500_000)
    except HTTPError as error:
        # GitHub's raw file CDN sometimes responds with 503. Ask the contents
        # API for exactly the same path and revision, still subject to REVIEWED.
        prefix = "https://raw.githubusercontent.com/"
        if error.code not in (502, 503, 504) or not url.startswith(prefix):
            raise
        error.close()
        owner, repo, ref, path = url.removeprefix(prefix).split("/", 3)
        api = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}?ref={ref}"
        request = Request(api, headers={"Accept": "application/vnd.github.raw+json"})
        with urlopen(request, timeout=30) as response:
            return response.read(500_000)


def collect(folder):
    folder.mkdir(parents=True, exist_ok=True)
    copy_binding_licenses(folder)

    def fetch(name, url):
        path = folder / name
        if path.exists():
            return
        data = read_notice(url)
        if not 600 < len(data) < 500_000 or not re.search(b"license|copyright", data, re.I):
            raise ValueError(f"Unexpected response for {name}")
        if name in REVIEWED and hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() != REVIEWED[name]:
            raise ValueError(f"Unexpected notice from {url}")
        with path.open("xb") as stream:
            stream.write(data)

    fetch(QT_INDEX, QT_BASE + QT_INDEX)
    for name, url in {**TEXTS, **qt_sources(folder)}.items():
        fetch(name, url)
    verify_texts(folder)


def license_blocks(folder, name):
    doc = (folder / name).read_text(encoding="utf-8")
    if name.startswith("qt") and "Qt 6.12.1</title>" not in doc:
        raise ValueError(f"Unexpected Qt version in {name}")
    blocks = re.findall(r"<pre[^>]*>(.*?)</pre>", doc, flags=re.DOTALL)
    if not blocks:
        raise ValueError(f"Missing license notices in {name}")
    return "\n\n".join(html.unescape(re.sub(r"<[^>]*>", "", block)).strip() for block in blocks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Local license inputs, existing files are kept")
    collect(parser.parse_args().folder)
