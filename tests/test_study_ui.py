import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires GUI")
from PySide6 import QtCore, QtTest, QtWidgets

from pycme.desktop import Window
from pycme.ensemble import run_batch
from pycme.jaramillo import prepare, jump


def test_entry_points_preview_review_cancel_reopen(tmp_path, monkeypatch, qt_app):
    app = qt_app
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
    dialog.storage.setCurrentText("分层保存")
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


def test_seed_only_desktop_opens_without_a_solve_and_replays_selected_row(tmp_path, qt_app):
    from pycme.replay import SeedBatch
    from pycme.study import Study
    from pycme.jaramillo import fixed_power
    import numpy as np

    app = qt_app
    window = Window("examples/seven_modes.json")
    window.open_study(1)
    d = window.study
    app.processEvents()
    assert "种子" in d.storage.currentText()
    assert "KiB" in d.estimate.text() and not d.keep.isEnabled()
    path = tmp_path/"种子复算"
    SeedBatch.create(path, Study(seed=77,count=3), radius=3, step=5e-10)
    d.reopen(path)
    wait_idle(d)
    assert d.record is None
    assert d.report.distribution is None and not d.export_button.isEnabled()
    assert d.replay_one.isEnabled() and d.replay_all.isEnabled()
    assert "复算" in d.frame.text()
    assert "重复" not in d.summary.text()
    assert d.overview.isHidden() and d.wave.isHidden()
    assert "77" in d.empty_title.text()
    d.table.selectRow(1)
    assert "78" in d.empty_title.text()
    d.seed.setValue(134)
    d.replay_one.click()
    wait_idle(d)
    assert d.table.currentRow() == 1
    assert d.report.distribution.samples == 1
    assert d.overview.isVisible() and d.wave.isVisible()
    expected = fixed_power(78, radius=3, step=5e-10).run()
    np.testing.assert_array_equal(d.record.fields,expected.amplitudes)
    assert d.slider.maximum() == 800 and d.export_button.isEnabled()
    d.table.selectRow(0)
    assert not d.slider.isEnabled() and d.record is None
    assert d.overview.isVisible() and d.wave.isHidden()
    assert [p.name for p in path.iterdir()] == ["seeds.json"]
    import json
    meta = path/"seeds.json"
    data = json.loads(meta.read_text(encoding="utf-8"))
    data["environment"]["scipy"] = "different"
    meta.write_text(json.dumps(data), encoding="utf-8")
    d.reopen(path)
    wait_idle(d)
    assert not d.replay_one.isEnabled() and not d.replay_all.isEnabled()
    assert "scipy" in d.replay_info.text()
    assert "环境" in d.frame.text() and "点击" not in d.frame.text()
    d.close()
    window.close()
    app.processEvents()


def test_seed_only_review_has_no_hidden_solve_and_close_releases_fields(tmp_path, monkeypatch, qt_app):
    import json
    from pycme.replay import SeedBatch
    from pycme.study import Study

    app = qt_app
    main = Window("examples/seven_modes.json")
    main.open_study(2)
    d = main.study
    app.processEvents()
    cancelled = tmp_path/"cancel"
    d.start(cancelled)
    d.stop_button.click()
    wait_idle(d)
    assert "取消" in d.status.text()
    assert not d.export_button.isEnabled()
    assert [p.name for p in cancelled.iterdir()] == ["seeds.json"]
    assert d.batch.last_status == "cancelled"

    folder = tmp_path/"grid"
    SeedBatch.create(folder, Study(targets=((0., 6.3),)), radius=3, step=5e-10)
    assert not d.suggest.isChecked()
    d.reopen(folder)
    wait_idle(d)
    assert d.report.rows[0].paper is None
    assert not d.review_button.isEnabled()
    assert d.overview.isVisible() and d.wave.isHidden()
    assert "6.3" in d.empty_title.text()
    d.replay_all.click()
    wait_idle(d)
    assert d.report.rows[0].diagnosis.candidate is None
    original = d.record
    d.manual.setCurrentText("SMI")
    d.review_button.click()
    d.suggest.setChecked(True)
    assert d.record is original and d.report.rows[0].paper == "SMI"
    assert not d.worker.isRunning()
    d.suggest.setChecked(False)
    assert d.record is original and d.report.rows[0].human == "SMI"
    assert d.report.rows[0].diagnosis.candidate is None
    monkeypatch.setattr(QtWidgets.QInputDialog, "getText", lambda *args: ("chart", True))
    d.save_chart()
    info = json.loads((folder/"chart"/"protocol.json").read_text(encoding="utf-8"))
    assert info["input_file"] == "../seeds.json"
    assert len((folder/"chart"/"review.csv").read_text(encoding="utf-8-sig").splitlines()) == 1
    d.close()
    app.processEvents()
    assert d.batch is None and d.record is None and d.worker.batch is None
    main.close()


def test_closing_main_window_waits_for_seed_worker_and_keeps_only_input(tmp_path, qt_app):
    app = qt_app
    main = Window("examples/seven_modes.json")
    main.show()
    main.open_study(0)
    app.processEvents()
    d = main.study
    path = tmp_path/"immediate"
    d.start(path)
    assert d.worker.isRunning()
    main.close()
    assert d.worker.wait(15000)
    deadline = QtCore.QDeadlineTimer(5000)
    while main.isVisible():
        assert not deadline.hasExpired()
        QtTest.QTest.qWait(10)
    assert d.batch is None and d.worker.batch is None
    assert [p.name for p in path.iterdir()] == ["seeds.json"]
