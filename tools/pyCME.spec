# Build with tools/build_windows.py using the locked Windows environment.
import json
from pathlib import Path
import sys

root = Path(SPECPATH).parent
analysis = Analysis(
    [str(root / "pycme_app.py")],
    pathex=[str(root)],
    datas=[(str(root / "examples" / name), "examples")
           for name in ("seven_modes.json", "fixed_power.json")]
          + [(str(root / "examples" / "guide" / "index.html"), "examples/guide")],
    excludes=["pytest"],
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
