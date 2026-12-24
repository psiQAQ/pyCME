import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires GUI")
from PySide6 import QtCore, QtTest, QtWidgets

from pycme.desktop import Window
from pycme.ensemble import run_batch
from pycme.jaramillo import prepare, jump


def test_entry_points_preview_review_cancel_reopen(tmp_path, monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    main = Window("examples/seven_modes.json")
    main.show()
    main.load_example("E03-ramp-v1")
    assert main.editor.snapshot().to_dict() == main.editor.base.to_dict()
    main.open_study(0)
    dialog = main.study
    app.processEvents()
    assert dialog.isVisible()
    dialog.resize(1000, 680)
    assert dialog.width() <= 1000 and dialog.height() <= 680
    assert dialog.settings().tasks == 2
    before = dialog.settings().estimate()
    dialog.workers.setCurrentText("4")
    assert dialog.settings().workers == 4
    assert dialog.settings().estimate()[0] > before[0]
    assert dialog.settings().estimate()[1] == before[1]
    dialog.mode.setCurrentIndex(1)
    assert dialog.settings().tasks == 1000
    dialog.mode.setCurrentIndex(3)
    assert dialog.settings().tasks == 9
    dialog.bounds[2].setValue(5)
    assert dialog.settings().tasks == dialog.count.value() == 15
    assert "MiB" in dialog.estimate.text()
    dialog.keep.setText("0")
    assert not dialog.run_button.isEnabled()
    dialog.keep.clear()
    assert dialog.run_button.isEnabled()
    dialog.mode.setCurrentIndex(0)
    dialog.start(tmp_path/"cancelled")
    assert dialog.stop_button.isEnabled()
    dialog.stop_button.click()
    wait_idle(dialog)
    assert "取消" in dialog.status.text()

    s = prepare(radius=4, step=20e-12)
    initial = s.run()
    jobs = [jump(s, initial, d, x, times=[2.001e-7]) for d, x in [(0, 6.3), (4.8, 6.3)]]
    folder = tmp_path/"工作区间"
    run_batch(folder, jobs, window_s=0, preparation=(s, initial))
    dialog.suggest.setChecked(False)
    dialog.reopen(folder)
    wait_idle(dialog)
    assert dialog.table.rowCount() == 2
    assert dialog.report.rows[0].paper is None
    dialog.table.selectRow(1)
    dialog.manual.setCurrentText("UCS")
    dialog.save_review()
    assert dialog.report.rows[1].human == "UCS"
    dialog.suggest.setChecked(True)
    wait_idle(dialog)
    assert dialog.report.rows[1].human == "UCS"
    assert dialog.report.rows[1].paper == "SCS"
    assert dialog.slider.maximum() == 0
    for i in range(dialog.layer.count()):
        dialog.layer.setCurrentIndex(i)
    monkeypatch.setattr(QtWidgets.QInputDialog, "getText", lambda *a: ("对照", True))
    dialog.save_chart()
    assert (folder/"对照"/"overview.png").read_bytes().startswith(b"\x89PNG")
    assert "UCS,?,1" in (folder/"对照"/"review.csv").read_text(encoding="utf-8-sig")
    assert "../preparation.h5" in (folder/"对照"/"protocol.json").read_text(encoding="utf-8")
    dialog.close()
    main.close()
    app.processEvents()
    assert not dialog.worker.isRunning()


def wait_idle(dialog):
    assert dialog.worker.wait(15000)
    deadline = QtCore.QDeadlineTimer(15000)
    while not dialog.mode.isEnabled():
        assert not deadline.hasExpired()
        QtTest.QTest.qWait(10)
