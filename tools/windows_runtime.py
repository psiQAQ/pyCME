"""Reviewed application-local libraries for the Windows onedir builds."""

import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys

# Byte-for-byte originals from Microsoft's signed x64 v14 runtime. Upgrading
# this set requires rechecking provenance, signatures and the extracted app.
REDIST = "14.44.35211"
MICROSOFT = {
    "msvcp140.dll": "0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9",
    "msvcp140_1.dll": "bfad5aef4c63a669e3c140655cdfdf395b6c979b400a447bd5dcb65ed8826c3d",
    "msvcp140_2.dll": "3ea06f0ee098b4823cb79599df3780e7f23cce52c19aac31d2a0d47efe33a5e9",
    "vcruntime140.dll": "d5e4d9a3e835fa679450145d6a7d94e36573a509317111904d9b3712c30d9066",
    "vcruntime140_1.dll": "1f2d41c4aa5db0bc33ebf7b66d72943a817d7ce6cbe880502a9403823633093f",
}
# Compiled extensions import private aliases by filename. Keep the newer
# Microsoft-signed copy supplied by cuda-bindings (14.44.35230).
NUMPY_ALIAS = "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll"
GPU_ALIAS = "msvcp140-19e7201c25bff372ad918022fb62814a.dll"
GPU_DIGEST = "19e7201c25bff372ad918022fb62814a428554fd1e83f13fd0a727bec1264513"


def reviewed_imports(modules):
    """Cross-check the frozen Python archive separately from wheel and DLL inventories."""
    reviewed = {"_pyi_rth_utils", "colorama", "h5py", "numpy", "pycme", "pyqtgraph", "scipy"}
    reviewed.add("cuda")
    packages = {name.partition(".")[0] for name in modules} - sys.stdlib_module_names
    extra = packages - reviewed
    extra.update(name for name in modules if name.startswith("cuda.")
                 and name.split(".")[1] not in ("bindings", "pathfinder"))
    if extra:
        raise ValueError(f"Unreviewed Python packages: {sorted(extra)}")
    return sorted(packages)


def embedded_packages(executable):
    from PyInstaller.archive.readers import CArchiveReader

    archive = CArchiveReader(executable)
    modules = archive.open_embedded_archive("PYZ.pyz").toc
    return reviewed_imports(modules)


def application_icon(folder):
    """Render the desktop SVG at each Windows shell scale without a separate image tool."""
    from PySide6.QtCore import QBuffer, QIODevice, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(str(Path(__file__).resolve().parents[1] / "pycme/icon.svg"))
    if not renderer.isValid():
        raise ValueError("Invalid application icon")
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    # ICONDIR is 6 bytes, followed by one 16-byte ICONDIRENTRY per PNG.
    entries = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    data = bytearray()
    for size in sizes:
        image = QImage(size, size, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        with QPainter(image) as painter:
            renderer.render(painter)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buf, "PNG"):
            raise ValueError("Could not render the application icon")
        offset = 6 + 16 * len(sizes) + len(data)
        side = size if size < 256 else 0
        entries.extend(struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, buf.size(), offset))
        data.extend(bytes(buf.data()))
    icon = folder / "pyCME.ico"
    icon.write_bytes(entries + data)
    return icon


def runtime_origin(name):
    """Select a pinned original while retaining the import name used by each wheel."""
    dll = Path(name).name.lower()
    if dll in MICROSOFT:
        return dll
    if dll == NUMPY_ALIAS:
        return "msvcp140.dll"
    if dll == GPU_ALIAS:
        return None
    if dll.endswith(".dll") and dll.startswith(("msvcp", "vcruntime", "concrt", "vcomp", "vcamp")):
        raise ValueError(f"Unreviewed Microsoft runtime: {name}")
    return None


def verify_runtime_dll(path):
    source = runtime_origin(path)
    if source:
        digest = MICROSOFT[source]
    elif path.name.lower() == GPU_ALIAS:
        digest = GPU_DIGEST
    else:
        return
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected Microsoft runtime: {path.name}")


def prepare_runtime(folder):
    """Read an explicit REDIST directory or the locally installed x64 package cache."""
    directory = os.environ.get("PYCME_CRT_DIR")
    if not directory:
        root = Path(os.environ["ProgramData"]) / "Package Cache"
        cabinets = list(root.glob(f"*v{REDIST}/packages/vcRuntimeMinimum_amd64/cab1.cab"))
        if len(cabinets) != 1:
            raise ValueError(f"Set PYCME_CRT_DIR to the reviewed x64 Microsoft CRT {REDIST}")
        tar = Path(os.environ["SystemRoot"]) / "System32/tar.exe"
    folder.mkdir()
    for name in MICROSOFT:
        if directory:
            data = (Path(directory) / name).read_bytes()
        else:
            data = subprocess.check_output([tar, "-xOf", cabinets[0], name + "_amd64"])
        dest = folder / name
        dest.write_bytes(data)
        verify_runtime_dll(dest)
    return folder


def verify_qt(internal):
    if any(p.name.lower() == "opengl32sw.dll" for p in internal.rglob("*.dll")):
        raise ValueError("Unexpected Mesa software OpenGL fallback")
    for name in ("PySide6/__init__.py", "shiboken6/__init__.py", "PySide6/Qt6Core.dll",
                 "PySide6/translations/qtbase_zh_CN.qm", "PySide6/QtWidgets.pyd",
                 "PySide6/pyside6.abi3.dll", "shiboken6/shiboken6.abi3.dll"):
        path = internal / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing external Qt component: {name}")


def verify_libraries(internal):
    verify_qt(internal)
    for dll in internal.rglob("*.dll"):
        verify_runtime_dll(dll)
