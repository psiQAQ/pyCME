"""Use real system font metrics when the Windows offscreen plugin has no fonts."""

import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def qt_app():
    from PySide6 import QtGui, QtWidgets

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    fonts = QtGui.QFontDatabase
    if (os.name == "nt" and app.platformName() == "offscreen" and not fonts.families()):
        directory = Path(os.environ["SystemRoot"])/"Fonts"
        for name in ("msyh.ttc", "msyhbd.ttc", "segoeui.ttf", "segoeuib.ttf", "consola.ttf"):
            if (directory/name).is_file():
                fonts.addApplicationFont(str(directory/name))
    return app


@pytest.fixture(scope="session")
def guide_file(tmp_path_factory):
    """Exercise the current manuscript, independent of any local preview."""
    import shutil
    import subprocess

    root = Path(__file__).resolve().parents[1]
    examples = tmp_path_factory.mktemp("textbook") / "examples"
    path = examples / "guide"
    subprocess.run(["node", "tools/guide/build.mjs", "--out", path], cwd=root, check=True)
    for name in ("soliton_sweep.json", "seven_modes.json", "fixed_power.json"):
        shutil.copyfile(root / "examples" / name, examples / name)
    return path / "zh/index.html"
