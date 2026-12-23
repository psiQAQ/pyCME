"""Fetch upstream notices for review. The app and the packager stay offline."""

import argparse
import html
from pathlib import Path
import re
from urllib.request import urlopen


TEXTS = {
    "LGPL-3.0.txt": "https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/LGPL-3.0-only.txt",
    "GPL-3.0.txt": "https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/GPL-3.0-only.txt",
    "OpenSSL-3.5.6.txt": "https://raw.githubusercontent.com/openssl/openssl/openssl-3.5.6/LICENSE.txt",
    "zlib-1.3.2.txt": "https://raw.githubusercontent.com/madler/zlib/v1.3.2/LICENSE",
    "zlib-1.3.1.txt": "https://raw.githubusercontent.com/madler/zlib/v1.3.1/LICENSE",
    "Expat-2.7.4.txt": "https://raw.githubusercontent.com/libexpat/libexpat/R_2_7_4/expat/COPYING",
    "libffi.txt": "https://raw.githubusercontent.com/libffi/libffi/v3.4.4/LICENSE",
    "GPL-2.0.txt": "https://raw.githubusercontent.com/qt/qtbase/v6.12.1/LICENSES/GPL-2.0-only.txt",
    "HDF5-2.0.0.txt": "https://raw.githubusercontent.com/HDFGroup/hdf5/2.0.0/LICENSE",
    "Mesa-11.2.2.html": "https://gitlab.freedesktop.org/mesa/mesa/-/raw/mesa-11.2.2/docs/license.html"
}
QT_BASE = "https://doc.qt.io/qt-6.12/"
QT_INDEX = "licenses-used-in-qt.html"


def qt_sources(folder):
    index = (folder / QT_INDEX).read_text(encoding="utf-8")
    names = re.findall(
        r'href="((?:qtcore|qtgui|qtimageformats|qtnetwork|qttestlib)-attribution-[-a-z0-9.]+html)"',
        index)
    links = {name: QT_BASE + name for name in sorted(set(names))}
    if len(links) != 55:
        raise ValueError("Qt notice index changed. Review the required component list.")
    return links


def collect(folder):
    folder.mkdir(exist_ok=True)

    def fetch(name, url):
        path = folder / name
        if path.exists():
            return
        with urlopen(url, timeout=30) as response:
            data = response.read(500_000)
        if not 600 < len(data) < 500_000 or not re.search(b"license|copyright", data, re.I):
            raise ValueError(f"Unexpected response for {name}")
        with path.open("xb") as stream:
            stream.write(data)

    fetch(QT_INDEX, QT_BASE + QT_INDEX)
    for name, url in {**TEXTS, **qt_sources(folder)}.items():
        fetch(name, url)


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
