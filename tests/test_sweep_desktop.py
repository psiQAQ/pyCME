"""Desktop contract for the continuous sweep. Qt runs offscreen."""

import os
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6 import QtWidgets as W

from pycme.editor import Editor
from pycme.sweep import soliton_sweep
from pycme.normalized import scales


def test_knot_editor_roundtrip_rejects_duplicate_time_and_preserves_a_draft(qt_app, monkeypatch):
    from pycme.scan_editor import ScanDialog

    project = soliton_sweep()
    editor = Editor()
    editor.load(project)
    assert editor.snapshot().same_calculation(project)

    def edit(dialog):
        assert dialog.snapshot().same_calculation(project)
        table = dialog.table
        table.item(2, 0).setText(table.item(1, 0).text())
        assert dialog.error.text() and table.item(2, 0).text() == "29"
        table.item(2, 0).setText("28")
        assert dialog.ok.isEnabled() and not dialog.error.text()
        table.selectRow(2)
        dialog.insert()
        assert table.rowCount() == len(project.pumps[0].nodes)+1
        dialog.remove()
        assert table.rowCount() == len(project.pumps[0].nodes)
        return W.QDialog.Accepted

    monkeypatch.setattr(ScanDialog, "exec", edit)
    editor.edit_scan()
    rate, _ = scales(project.model)
    expected = editor.snapshot()
    assert expected.scan.knots[1][0]*rate == pytest.approx(28.)
    saved = editor.capture()
    editor.restore_loaded()
    assert editor.snapshot().same_calculation(project)
    editor.restore(saved)
    assert editor.snapshot().same_calculation(expected)
    editor.close()
