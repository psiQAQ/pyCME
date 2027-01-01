"""Use real system font metrics when the Windows offscreen plugin has no fonts."""

import os
from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def qt_app():
    pytest.importorskip("PySide6", reason="requires the gui extra")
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
    for name in ("soliton_sweep.json", "seven_modes.json", "fixed_power.json", "multi_pump.json"):
        shutil.copyfile(root / "examples" / name, examples / name)
    return path / "zh/index.html"


@pytest.fixture
def edit_nodes(monkeypatch):
    """Exercise the actual dialog and editor apply path without modal event loops."""
    from PySide6.QtWidgets import QDialog
    from pycme.scan_editor import ScanDialog

    def apply(editor, changes, *, accept=True):
        def edit(dialog):
            if callable(changes):
                changes(dialog)
            else:
                for row, name, value in changes:
                    dialog.table.item(row, getattr(dialog, name)).setText(str(value))
                    assert not dialog.error.text(), dialog.error.text()
            if not accept:
                return QDialog.Rejected
            dialog.accept()
            assert dialog.result() == QDialog.Accepted, dialog.error.text()
            return dialog.result()

        with monkeypatch.context() as patch:
            patch.setattr(ScanDialog, "exec", edit)
            editor.edit_scan()
        return editor.snapshot()

    return apply
