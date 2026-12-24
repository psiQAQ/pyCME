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
