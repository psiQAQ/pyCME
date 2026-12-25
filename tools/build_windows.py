"""Build a Windows x64 CPU test directory from the locked project environment."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tomllib
from importlib import metadata

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ["pycme", "pycme_app.py", "examples", "pyproject.toml", "uv.lock", "LICENSE",
          "docs", "tools/build_windows.py", "tools/pyCME.spec"]


def project_packages():
    site_packages = Path(sys.prefix) / "Lib" / "site-packages"
    return {d.name: d.version for d in metadata.distributions(path=[str(site_packages)])}


def check_inputs(status):
    # Ignore only untracked bytecode for existing modules. The isolated build
    # uses a new cache root, so these files cannot supply the bundled code.
    caches = {
        f"?? pycme/__pycache__/{path.stem}.{sys.implementation.cache_tag}.pyc".encode()
        for path in (ROOT / "pycme").glob("*.py")
    }
    if any(row and row not in caches for row in status.split(b"\0")):
        raise SystemExit("Use a clean checkout for application, dependencies and build recipe")


def build(out):
    if (sys.platform != "win32" or platform.machine() != "AMD64"
            or sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32
            or Path(sys.prefix).resolve() != ROOT / ".venv"):
        raise SystemExit("Use 64-bit Python 3.12 from the Windows project .venv")
    subprocess.run(["uv", "sync", "--locked", "--offline", "--check", "--extra", "gui",
                    "--group", "build"], check=True, cwd=ROOT,
                   env={**os.environ, "UV_PROJECT_ENVIRONMENT": sys.prefix})
    check_inputs(subprocess.check_output(
        ["git", "status", "--porcelain", "-z", "-uall", "--", *INPUTS], cwd=ROOT))
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    out.mkdir()
    env = os.environ.copy()
    for name in ("PYTHONHOME", "PYTHONPATH", "CONDA_PREFIX", "VIRTUAL_ENV", "QT_PLUGIN_PATH",
                 "QT_QPA_PLATFORM", "QML2_IMPORT_PATH", "PYINSTALLER_RESET_ENVIRONMENT"):
        env.pop(name, None)
    system = Path(os.environ["SystemRoot"])
    python = Path(sys.base_prefix)
    env["PATH"] = os.pathsep.join(map(str, [ROOT / ".venv" / "Scripts", python / "DLLs",
                                            python, system / "System32", system]))
    (out / "tmp").mkdir()
    env.update(TEMP=str(out / "tmp"), TMP=str(out / "tmp"),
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
    with (ROOT / "pyproject.toml").open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]
    info = dict(version=version, application_revision=revision, python=platform.python_version(),
                os=platform.platform(), architecture="Windows x64 CPU", format="onedir",
                environment=project_packages())
    (app / "BUILD.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8")
    print(app)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New directory for intermediates and dist")
    build(parser.parse_args().out.resolve())
