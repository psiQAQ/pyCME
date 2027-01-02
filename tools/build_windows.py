"""Build a Windows x64 universal directory from the locked project environment."""

import argparse
from datetime import datetime
import filecmp
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import tomllib
from importlib import metadata

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ["pycme", "pycme_app.py", "examples", "pyproject.toml", "uv.lock", "LICENSE",
          "docs", "native", "tools/guide", "tools/build_cuda.py", "tools/build_windows.py", "tools/pyCME.spec",
          "tools/package_windows.py", "tools/windows_notices.py", "tools/windows-readme.txt",
          "tools/windows-gpu.txt", "tools/windows-notice.txt", "tools/windows_runtime.py",
          "tools/windows_sources.py", "tools/windows-readme-en.txt", "tools/windows-gpu-en.txt",
          "tools/windows-components.txt", "tools/windows_toolchain.ps1",
          "tools/check_windows_release.py", "tools/test-gpu.ps1", ".github/workflows/windows.yml"]


COMPONENTS = {
    "numpy": "2.5.5", "scipy": "1.18.1", "h5py": "3.16.0", "pyqtgraph": "0.14.0",
    "PySide6-Essentials": "6.12.1", "shiboken6": "6.12.1", "colorama": "0.4.6",
    "pyinstaller": "6.22.3", "pyinstaller-hooks-contrib": "2026.11",
    "cuda-bindings": "12.9.11", "cuda-pathfinder": "1.10.2",
}


def verify_sources():
    check_inputs(subprocess.check_output(
        ["git", "status", "--porcelain", "-z", "-uall", "--", *INPUTS], cwd=ROOT))


def project_version():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from pycme.version import __version__

    with (ROOT / "pyproject.toml").open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]
    if version != __version__:
        raise ValueError("Application and project versions differ")
    return version


def component_versions():
    components = COMPONENTS
    if (platform.python_version() != "3.12.13"
            or any(metadata.version(name) != version for name, version in components.items())):
        raise ValueError("Review runtime versions and notices before packaging")
    return components


def cuda_images(native):
    from pycme.cuda_plan import ARCHITECTURES, image_name

    return {arch: native / image_name(arch) for arch in ARCHITECTURES}


def image_record(native):
    return dict(toolkit="12.8.1", kernels={
        arch: hashlib.sha256(image.read_bytes()).hexdigest()
        for arch, image in cuda_images(native).items()
    })


def project_packages():
    site_packages = Path(sys.prefix) / "Lib" / "site-packages"
    return {d.name: d.version for d in metadata.distributions(path=[str(site_packages)])}


def check_inputs(status):
    # Ignore only untracked bytecode for existing modules. The isolated build
    # uses a new cache root, so these files cannot supply the bundled code.
    package = ROOT / "pycme"
    cache = package / "__pycache__"
    allowed = {f"{path.stem}.{sys.implementation.cache_tag}.pyc" for path in package.glob("*.py")}
    caches = {f"?? pycme/__pycache__/{name}".encode() for name in allowed}
    # Git normally hides this directory. Apply the same allowlist to its actual files.
    if (any(row and row not in caches for row in status.split(b"\0"))
            or any(p.name not in allowed or not p.is_file() for p in cache.glob("*"))):
        raise SystemExit("Use a clean checkout for application, dependencies and build recipe")


def verify_target(internal, native):
    # Check the collected runtime, independently of what was in the build venv.
    nvidia = ("nvcuda", "cudart", "cufft", "cublas", "nvrtc", "nvjitlink", "curand", "cusolver",
              "cusparse", "cutensor", "cupti", "nvml", "nvfatbin", "nvjpeg", "npp", "nvvm")
    for dll in internal.rglob("*.dll"):
        if dll.name.lower().startswith(nvidia):
            raise ValueError(f"Unexpected NVIDIA driver or Toolkit DLL: {dll.name}")
    images = list(cuda_images(native).values())
    if (set(internal.rglob("*.cubin")) != {internal / p.name for p in images}
            or any(not p.is_file() or p.stat().st_size == 0 or
                   not filecmp.cmp(internal / p.name, p, shallow=False) for p in images)):
        raise ValueError("Missing, unexpected or unverified CUDA image")
    forbidden = ("cupy", "nvmath", "nvidia", "cuda_core.")
    if any(p.is_file() and p.relative_to(internal).parts[0].lower().startswith(forbidden)
           for p in internal.rglob("*")):
        raise ValueError("CuPy or another unreviewed GPU library in the universal package")
    bindings = internal / "cuda" / "bindings"
    required = {"driver", "cydriver", "_internal/driver", "_internal/utils"}
    extensions = {p.relative_to(bindings).as_posix().split(".")[0] for p in bindings.rglob("*.pyd")}
    if extensions != required:
        raise ValueError(f"CUDA driver bindings mismatch: missing {sorted(required - extensions)}, "
                         f"unexpected {sorted(extensions - required)}")
    if not any((internal / "cuda_bindings.libs").glob("msvcp140-*.dll")):
        raise ValueError("Missing private msvcp140 DLL for CUDA driver bindings")


def create_build_directory(out=None):
    root = ROOT / "build"
    automatic = out is None
    if automatic:
        out = root / "windows"
    out = out.resolve()
    if root.resolve() != root or root not in out.parents:
        raise ValueError(f"Choose a new build directory inside {root}")
    if automatic:
        out.mkdir(parents=True, exist_ok=True)
        # The Windows clock may repeat even across consecutive directory creations.
        prefix = datetime.now().strftime("%Y%m%d-%H%M%S-")
        return Path(tempfile.mkdtemp(prefix=prefix, dir=out))
    out.mkdir(parents=True)
    return out


def build_guide(out):
    """Generate into this build only. A source-tree preview is never a fallback."""
    target = out / "guide"
    log = out / "guide.log"
    if target.exists():
        raise SystemExit("Use an empty guide build directory")
    command = ["node", ROOT / "tools" / "guide" / "build.mjs", "--out", target]
    with log.open("xb") as stream:
        try:
            with subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=stream) as child:
                print(f"Guide PID {child.pid}, see {log}", flush=True)
                status = child.wait()
        except OSError as error:
            raise SystemExit(f"Cannot launch Node.js for the guide: {error}") from error
    editions = [target / lang / "index.html" for lang in ("zh", "en")]
    if status or any(not path.is_file() or not path.stat().st_size for path in editions):
        raise SystemExit(f"Cannot build guide, see {log} and examples/guide/README.md")
    return target


def verify_guide(internal, generated):
    for lang in ("zh", "en"):
        bundled = internal / "examples" / "guide" / lang / "index.html"
        source = generated / lang / "index.html"
        if (not source.is_file() or not bundled.is_file()
                or not filecmp.cmp(bundled, source, shallow=False)):
            raise ValueError(f"Missing or stale offline guide ({lang})")


def build(out=None):
    if (sys.platform != "win32" or platform.machine() != "AMD64"
            or sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32
            or Path(sys.prefix).resolve() != ROOT / ".venv"):
        raise SystemExit("Use 64-bit Python 3.12 from the Windows project .venv")
    command = ["uv", "sync", "--locked", "--offline", "--check", "--extra", "gui", "--group", "build"]
    packages = project_packages()
    command.extend(["--extra", "gpu"])
    subprocess.run(command, check=True, cwd=ROOT,
                   env={**os.environ, "UV_PROJECT_ENVIRONMENT": sys.prefix})
    verify_sources()
    version = project_version()
    from tools.windows_runtime import (REDIST, application_icon, embedded_packages,
                                       prepare_runtime, verify_libraries)

    component_versions()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    out = create_build_directory(out)
    print(f"Build directory: {out}", flush=True)
    guide = build_guide(out)
    from tools.build_cuda import compile_images
    from pycme.cuda_plan import ARCHITECTURES

    native = out / "native"
    with (out / "nvcc.log").open("xb") as log:
        compile_images(native, architectures=ARCHITECTURES, log=log, release_build=True)
    env = os.environ.copy()
    env["PYCME_BUILD_GUIDE"] = str(guide)
    env["PYCME_BUILD_ICON"] = str(application_icon(out))
    env["PYCME_BUILD_VERSION"] = version
    env["PYCME_BUILD_MSVC"] = str(prepare_runtime(out / "msvc"))
    for name in ("PYTHONHOME", "PYTHONPATH", "CONDA_PREFIX", "VIRTUAL_ENV", "QT_PLUGIN_PATH",
                 "QT_QPA_PLATFORM", "QML2_IMPORT_PATH", "PYINSTALLER_RESET_ENVIRONMENT",
                 "PYCME_CUDA_IMAGE", "PYCME_BUILD_CUDA", "CUDA_HOME", "CUPY_CUDA_LIB_PATH", "NVCC"):
        env.pop(name, None)
    for name in list(env):
        if name.startswith("CUDA_PATH"):
            del env[name]
    env["PYCME_BUILD_CUDA"] = str(native)
    system = Path(os.environ["SystemRoot"])
    python = Path(sys.base_prefix)
    env["PATH"] = os.pathsep.join(map(str, [ROOT / ".venv" / "Scripts", python / "DLLs",
                                            python, system / "System32", system]))
    (out / "tmp").mkdir()
    env.update(TEMP=str(out / "tmp"), TMP=str(out / "tmp"),
               CUDA_CACHE_PATH=str(out / "tmp"),
               PYINSTALLER_CONFIG_DIR=str(out / "cache"), PYTHONDONTWRITEBYTECODE="1")
    env["PYTHONPYCACHEPREFIX"] = str(out / "bytecode")
    command = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + env["PYTHONPYCACHEPREFIX"],
               "-m", "PyInstaller",
               "--distpath", out / "dist", "--workpath", out / "work", ROOT / "tools/pyCME.spec"]
    with (out / "build.log").open("x", encoding="utf-8") as log:
        with subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=log) as child:
            print(f"PyInstaller PID {child.pid}, see {log.name}", flush=True)
            if child.wait():
                raise SystemExit("PyInstaller failed, see build.log")
    app = out / "dist" / "pyCME"
    verify_guide(app / "_internal", guide)
    verify_target(app / "_internal", native)
    verify_libraries(app / "_internal")
    info = dict(version=version, application_revision=revision, python=platform.python_version(),
                os=platform.platform(), architecture="Windows x64", default_backend="cpu",
                format="onedir", environment=packages, msvc=REDIST, signed=False,
                embedded_packages=embedded_packages(app / "pyCME.exe"), cuda=image_record(native))
    (app / "BUILD.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8")
    print(app)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?",
                        help="New directory inside build/ (default: build/windows, per run)")
    args = parser.parse_args()
    build(args.out)
