# Build with tools/build_windows.py using the locked Windows environment.
import json
import os
from pathlib import Path
import sys
from PyInstaller.utils.win32 import versioninfo as vi

root = Path(SPECPATH).parent
sys.path.insert(0, str(root / "tools"))
from windows_runtime import runtime_origin

datas = [(str(root / "examples" / name), "examples")
         for name in ("soliton_sweep.json", "seven_modes.json", "fixed_power.json", "multi_pump.json")]
datas.append((str(root / "pycme/icon.svg"), "pycme"))
for language in ("en", "zh"):
    book = Path(os.environ["PYCME_BUILD_GUIDE"]) / language / "index.html"
    datas.append((str(book), "examples/guide/" + language))
native = Path(os.environ["PYCME_BUILD_CUDA"])
datas += [(str(path), ".") for path in sorted(native.glob("*.cubin"))]
site = Path(sys.prefix) / "Lib" / "site-packages"
folder = "cuda_bindings.libs"
binaries = [(str(site / folder / "msvcp140-*.dll"), folder)]
# These modules are imported dynamically by the compiled driver extension.
hidden = ["cuda.pathfinder", "cuda.bindings.driver", "cuda.bindings.cydriver",
          "cuda.bindings._internal.driver", "cuda.bindings._internal.utils",
          "cuda.bindings._internal._fast_enum", "cuda.bindings.utils._ptx_utils"]
# PyQtGraph probes the CUDA runtime for optional OpenGL image transfers.
# pyCME uses raster plots and only the driver bindings for simulation.
exclude = ["pytest", "_pytest", "setuptools", "_distutils_hack", "packaging", "nvmath",
           "cuda.core", "cuda.bindings.runtime", "cupy", "cupyx", "cupy_backends"]

analysis = Analysis(
    [str(root / "pycme_app.py")],
    pathex=[str(root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=exclude,
    module_collection_mode={"PySide6": "py", "shiboken6": "py"},
)

# pyCME uses raster plots. Keep the Qt DLLs replaceable and omit the optional
# Mesa fallback. Only Qt's built-in Chinese UI translation is loaded.
analysis.datas = [entry for entry in analysis.datas
                  if not entry[0].endswith(".qm") or Path(entry[0]).name == "qtbase_zh_CN.qm"]

# PyInstaller can pick up DLLs belonging to unrelated programs on PATH.
# Check resolved sources before collecting anything into the application.
origins = {}
collected = []
for name, source, kind in analysis.binaries:
    if Path(name).name.lower() == "opengl32sw.dll":
        continue
    path = Path(source).resolve(strict=True)
    for label, base in (("venv", sys.prefix), ("python", sys.base_prefix)):
        if path.is_relative_to(Path(base).resolve()):
            origins[name] = [label, path.relative_to(Path(base).resolve()).as_posix()]
            break
    else:
        raise SystemExit(f"Unexpected binary source for {name}: {path}")
    replacement = runtime_origin(name)
    if replacement:
        source = str(Path(os.environ["PYCME_BUILD_MSVC"]) / replacement)
        origins[name] = ["msvc", replacement]
    collected.append((name, source, kind))
if not origins:
    raise SystemExit("Missing native library inventory")

version = os.environ["PYCME_BUILD_VERSION"]
numbers = (*map(int, version.split(".")), 0)
properties = vi.VSVersionInfo(
    ffi=vi.FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        vi.StringFileInfo([vi.StringTable("040904B0", [
            vi.StringStruct("FileDescription", "pyCME · Kerr microresonator simulator (CPU + CUDA)"),
            vi.StringStruct("FileVersion", version),
            vi.StringStruct("OriginalFilename", "pyCME.exe"),
            vi.StringStruct("ProductName", "pyCME"),
            vi.StringStruct("ProductVersion", version),
        ])]),
        vi.VarFileInfo([vi.VarStruct("Translation", [1033, 1200])]),
    ],
)
exe = EXE(PYZ(analysis.pure), analysis.scripts, [], name="pyCME", version=properties,
          icon=os.environ["PYCME_BUILD_ICON"], exclude_binaries=True, upx=False, console=False)
COLLECT(exe, collected, analysis.datas, upx=False, name="pyCME")
(Path(DISTPATH) / "pyCME" / "binaries.json").write_text(
    json.dumps(origins, indent=2, sort_keys=True) + "\n", encoding="utf-8")
