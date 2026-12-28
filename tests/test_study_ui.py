import os
from types import SimpleNamespace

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
    assert "250 组" in dialog.estimate.text()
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
    main.set_language("en")
    assert "Added review" in dialog.status.text() and "UCS" in dialog.status.text()
    assert dialog.table.currentRow() == 1
    main.set_language("zh-CN")
    assert "已追加人工复核" in dialog.status.text()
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


def test_seed_only_desktop_opens_without_a_solve_and_replays_selected_row(tmp_path, qt_app, monkeypatch):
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
    assert "1000 条，1000 组" in d.estimate.text()
    assert "3 条，3 组" in d.replay_info.text()
    copies = []
    monkeypatch.setattr(QtWidgets.QApplication, "clipboard", lambda: SimpleNamespace(setText=copies.append))
    assert not d.copy_counts.isVisible()
    assert d.report.distribution is None and not d.export_button.isEnabled()
    assert d.replay_one.isEnabled() and d.replay_all.isEnabled()
    assert "复算" in d.frame.text()
    assert "重复" not in d.summary.text()
    assert d.overview.isHidden() and d.fields.isHidden() and d.playback.isHidden()
    assert "77" in d.empty_title.text()
    d.table.selectRow(1)
    assert "78" in d.empty_title.text()
    d.seed.setValue(134)
    progress = []
    d.worker.update.connect(progress.append)
    d.replay_one.click()
    wait_idle(d)
    assert any("单条复算" in update and "编号 2" in update for update in progress)
    assert not any("预计" in update for update in progress)
    assert d.table.currentRow() == 1
    assert d.report.distribution.samples == 1
    assert d.copy_counts.isVisible() and copies == []
    d.copy_counts.trigger()
    assert copies == [str(d.report.distribution.counts.tolist())]
    assert "1/3" in d.status.text()
    assert d.overview.isVisible() and d.fields.isVisible()
    expected = fixed_power(78, radius=3, step=5e-10).run()
    np.testing.assert_array_equal(d.record.fields,expected.amplitudes)
    assert d.slider.maximum() == 800 and d.export_button.isEnabled()
    counts = d.report.distribution.counts.copy()
    assert d.link_axes.isChecked()
    right = d.overview.getAxis("right")
    assert right.isVisible() and right.linkedView() is d.overview.getViewBox()
    d.layer.setCurrentIndex(1)
    np.testing.assert_allclose(d.overview.listDataItems()[0].getData()[1][::2], counts.cumsum())
    d.link_axes.click()
    assert right.linkedView() is d.comparison.view
    d.slider.setValue(300)
    np.testing.assert_allclose(d.fields.spectrum.phase_curve.getData()[1],
                               np.angle(expected.amplitudes[300])/(2*np.pi))
    assert d.marker.value() == expected.time[300]*1e6
    d.playback.speed.setText("1")
    d.playback.play.click()
    window.set_language("en")
    assert d.playback.playing and d.slider.value() == 300
    window.set_language("zh-CN")
    d.table.selectRow(0)
    assert not d.slider.isEnabled() and d.record is None
    assert d.overview.isVisible() and d.fields.isHidden()
    assert not d.playback.playing and d.playback.isHidden()
    assert d.fields.spectrum.spectral_data is None and d.marker is None
    np.testing.assert_array_equal(d.report.distribution.counts, counts)
    assert [p.name for p in path.iterdir()] == ["seeds.json"]
    progress.clear()
    d.replay_all.click()
    wait_idle(d)
    assert not any("第 1/3 组" in update and "预计" in update for update in progress)
    assert any("第 2/3 组" in update and "预计" in update for update in progress)
    assert d.report.distribution.samples == 3
    assert len(copies) == 1
    d.copy_counts.trigger()
    assert copies[-1] == str(d.report.distribution.counts.tolist())
    import json
    meta = path/"seeds.json"
    data = json.loads(meta.read_text(encoding="utf-8"))
    data["environment"]["scipy"] = "different"
    meta.write_text(json.dumps(data), encoding="utf-8")
    d.reopen(path)
    wait_idle(d)
    assert not d.replay_one.isEnabled() and not d.replay_all.isEnabled()
    assert not d.copy_counts.isVisible()
    assert "scipy" in d.replay_info.text()
    assert "环境" in d.frame.text() and "点击" not in d.frame.text()
    d.close()
    window.close()
    app.processEvents()


def test_stored_tail_uses_original_time_and_statistics_when_replayed(tmp_path, qt_app):
    import numpy as np
    from pycme.jaramillo import fixed_power

    jobs = [fixed_power(seed, radius=3, step=5e-10) for seed in (42, 43)]
    path = tmp_path/"尾段"
    run_batch(path, jobs, window_s=10e-9, keep=(0,))
    window = Window("examples/seven_modes.json")
    window.open_study(0)
    d = window.study
    try:
        d.reopen(path)
        wait_idle(d)
        assert d.slider.maximum() == 800
        d.table.selectRow(1)
        r = d.record
        assert r.indices[0] > 0 and len(r.indices) == 5
        # Reduced mode windows are deliberately excluded from the paper statistics.
        assert d.report.distribution is None
        peaks = [row.diagnosis.peaks for row in d.report.rows]
        d.playback.home.click()
        for k in (0, 2, 4):
            d.slider.setValue(k)
            i = r.indices[k]
            assert d.marker.value() == r.time[i]*1e6
            assert str(i+1) in d.frame.text()
            np.testing.assert_allclose(d.fields.spectrum.curve.getData()[1],
                                       20*np.log10(abs(r.fields[k])), rtol=1e-13, atol=1e-12)
        assert d.report.distribution is None
        assert [row.diagnosis.peaks for row in d.report.rows] == peaks
    finally:
        d.close()
        window.close()
        qt_app.processEvents()


def test_group_estimate_uses_parallel_rounds_and_excludes_preparation(tmp_path, qt_app, monkeypatch):
    from pycme import study_ui
    from pycme.replay import SeedBatch
    from pycme.study import Study

    clock = SimpleNamespace(now=0., monotonic=lambda: clock.now)
    monkeypatch.setattr(study_ui, "time", clock)
    worker = study_ui.StudyWorker()
    study = Study(targets=tuple((x, 6.3) for x in range(5)), workers=2)
    worker.batch = SeedBatch.create(tmp_path/"timing", study)
    worker.task = worker.job = None
    worker.suggest = False
    updates = []
    worker.update.connect(updates.append)

    def replay(index, *, progress, completed, cancelled):
        progress(-1, 1, 81)
        clock.now = 300.
        progress(0, 1, 721)
        clock.now += 125.
        completed(0, "completed")
        completed(1, "completed")
        progress(2, 1, 721)
        clock.now += 175.
        completed(2, "completed")
        completed(3, "completed")
        progress(4, 1, 721)

    monkeypatch.setattr(worker.batch, "run", replay)
    worker.run()
    assert not worker.error
    assert "预计" not in updates[0] and "预计" not in updates[1]
    assert "第 2/3 组" in updates[2] and "预计剩余 5 分钟" in updates[2]
    assert "第 3/3 组" in updates[3] and "预计剩余 3 分钟" in updates[3]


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
    assert d.overview.isVisible() and d.fields.isHidden()
    assert "6.3" in d.empty_title.text()
    d.replay_all.click()
    wait_idle(d)
    assert d.report.rows[0].diagnosis.candidate is None
    assert not d.copy_counts.isVisible()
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
