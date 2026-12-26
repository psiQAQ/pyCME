# Build with tools/build_windows.py using the locked Windows environment.
import json
import os
from pathlib import Path
import sys

root = Path(SPECPATH).parent
datas = [(str(root / "examples" / name), "examples")
         for name in ("seven_modes.json", "fixed_power.json")]
for language in ("en", "zh"):
    book = Path(os.environ["PYCME_BUILD_GUIDE"]) / language / "index.html"
    datas.append((str(book), "examples/guide/" + language))
binaries = []
hidden = []
exclude = ["pytest", "nvmath", "cuda.core"]
if "PYCME_BUILD_CUDA" in os.environ:
    site = Path(sys.prefix) / "Lib" / "site-packages"
    datas.append((os.environ["PYCME_BUILD_CUDA"], "."))
    datas.append((str(site / "cupy" / ".data" / "*.json"), "cupy/.data"))
    datas.append((str(site / "cupy/_core/_header_cache_keys.json"), "cupy/_core"))
    # Dependencies of the compiled extensions are invisible to static Python analysis.
    # This application loads precompiled kernels without cuFFT, cuTENSOR or the JIT.
    exclude += ["cupy.cuda.cufft", "cupy.cuda.jitify", "cupy._core.numpy_allocator",
                "cupy_backends.cuda.libs._cutensor", "cupy_backends.cuda.libs.cublas",
                "cupy_backends.cuda.libs.curand", "cupy_backends.cuda.libs.cusolver",
                "cupy_backends.cuda.libs.cusparse"]
    for package in ("cupy", "cupy_backends", "cuda/pathfinder"):
        for path in sorted((site / package).rglob("*")):
            if path.suffix not in {".pyd", ".py"} or path.name == "__init__.py":
                continue
            module = ".".join((*path.relative_to(site).parts[:-1], path.name.split(".")[0]))
            if module not in exclude:
                hidden.append(module)
    hidden += ["graphlib", "cupyx", "cuda.bindings.cyruntime", "cuda.bindings.cydriver",
               "cuda.bindings.cynvrtc", "cuda.bindings.utils._ptx_utils"]
    hidden += ["cuda.bindings._internal." + name
               for name in ("driver", "runtime", "runtime_ptds", "nvrtc", "utils")]
    for folder in ("cupy_cuda12x.libs", "cuda_bindings.libs"):
        binaries.append((str(site / folder / "msvcp140-*.dll"), folder))
else:
    exclude += ["cupy", "cupy_backends", "cupyx", "cuda"]

analysis = Analysis(
    [str(root / "pycme_app.py")],
    pathex=[str(root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=exclude,
)

# PyInstaller can pick up DLLs belonging to unrelated programs on PATH.
# Check resolved sources before collecting anything into the application.
origins = {}
for name, source, kind in analysis.binaries:
    path = Path(source).resolve(strict=True)
    for label, base in (("venv", sys.prefix), ("python", sys.base_prefix)):
        if path.is_relative_to(Path(base).resolve()):
            origins[name] = [label, path.relative_to(Path(base).resolve()).as_posix()]
            break
    else:
        raise SystemExit(f"Unexpected binary source for {name}: {path}")
if not origins:
    raise SystemExit("Missing native library inventory")

exe = EXE(PYZ(analysis.pure), analysis.scripts, [], name="pyCME",
          exclude_binaries=True, upx=False, console=False)
COLLECT(exe, analysis.binaries, analysis.datas, upx=False, name="pyCME")
(Path(DISTPATH) / "pyCME" / "binaries.json").write_text(
    json.dumps(origins, indent=2, sort_keys=True) + "\n", encoding="utf-8")
