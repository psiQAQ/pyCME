"""Explicit desktop checks on a real GPU. No CPU emulation."""

from pathlib import Path

import numpy as np

from pycme import cuda
from pycme.archive import load_result
from pycme.cuda_replay import CudaBatch
from pycme.desktop import Window
from pycme.study import Study


def test_single_and_seed_replay(qt_app, tmp_path):
    w = Window(Path("examples/seven_modes.json"))
    w.show()
    try:
        w.backend.setCurrentIndex(w.backend.findData("cuda"))
        w.start()
        assert not w.backend.isEnabled()
        assert w.worker.wait(30000)
        qt_app.processEvents()
        assert w.status == "completed", w.message.text()
        assert "CUDA" in w.message.text()
        assert w.result.runtime["backend"] == "cuda"
        np.testing.assert_array_equal(w.result.amplitudes, cuda.run(w.project).amplitudes)
        w.save_file(tmp_path/"结果.h5", "h5")
        assert load_result(tmp_path/"结果.h5")[1].runtime == w.result.runtime

        w.load_example("E01-pair-v1")
        w.start()
        assert w.worker.wait(30000)
        qt_app.processEvents()
        assert w.status == "completed"
        w.backend.setCurrentIndex(w.backend.findData("cpu"))
        assert w.compare_action.isVisible() and w.compare_action.isEnabled()
        w.compare_action.trigger()
        panel = qt_app.activeModalWidget()
        assert panel and panel.isVisible()
        layout = panel.layout()
        assert "计算后端" in layout.itemAtPosition(3, 0).widget().text()
        value = layout.itemAtPosition(2, 1).widget().layout().itemAt(1).widget().text()
        assert "CUDA" in value and "实测 0.193985" in value
        panel.close()
        w.backend.setCurrentIndex(w.backend.findData("cuda"))
        w.open_study(1)
        dialog = w.study
        assert dialog.backend.currentData() == "cuda"
        assert not dialog.workers.isEnabled()
        assert not dialog.storage.isEnabled()
        assert "16 组" in dialog.estimate.text() and "CUDA" in dialog.estimate.text()
        batch = CudaBatch.create(tmp_path/"批次", Study(seed=30001, count=3),
                                 radius=3, step=5e-10)
        dialog.reopen(batch.folder)
        assert dialog.worker.wait(30000)
        qt_app.processEvents()
        assert "CUDA" in dialog.replay_info.text()
        assert dialog.batch.last_status == "inputs_only"
        dialog.repeat(1)
        assert dialog.worker.wait(30000)
        qt_app.processEvents()
        assert dialog.batch.record(1).status == "completed"
        assert dialog.batch.record(0) is None
        dialog.reject()
        w.load_example("E02-ramp-v1")
        w.start()
        assert w.worker.wait(30000)
        qt_app.processEvents()
        assert w.status == "failed" and "CUDA" in w.message.text()
        assert w.result is None
        w.presets["E02-rk4-v1"].trigger()
        assert w.backend.currentData() == "cuda"
        w.start()
        assert w.worker.wait(30000)
        qt_app.processEvents()
        assert w.status == "completed" and w.result.runtime["backend"] == "cuda"
        assert w.result.steps == 50000 and len(w.result.time) == 1001
        w.sample_slider.setValue(912)
        assert "第 913 帧" in w.guide_info.text()
        w.set_language("en")
        assert w.sample_slider.value() == 912 and "913" in w.guide_info.text()
        assert "RK4" in w.presets["E02-rk4-v1"].text()
        assert "DOP853" in w.presets["E02-ramp-v1"].text()
        w.set_language("zh-CN")
    finally:
        w.close()
        qt_app.processEvents()

def test_gpu_teaching_preview_and_portable_smoke(qt_app, tmp_path, monkeypatch):
    import json
    from pycme import desktop, selftest
    factory = desktop.backend_selector
    def gpu_selector():
        picker = factory()
        picker.setCurrentIndex(picker.findData("cuda"))
        return picker
    monkeypatch.setattr(desktop, "backend_selector", gpu_selector)
    window = Window(Path("examples/seven_modes.json"))
    try:
        for mode, spatial, count in [(0, False, 2), (2, True, 4)]:
            window.open_study(mode)
            assert selftest._check_preview(window.study, spatial) == count
            assert window.study.settings().workers == 1
            window.study.reject()
    finally:
        window.close()
        qt_app.processEvents()
    folder = tmp_path/"CUDA 快速自检"
    status = selftest.self_test(folder)
    report = json.loads((folder/"report.json").read_text(encoding="utf-8"))
    assert status == 0, report
    assert report["runtime"]["backend"] == "cuda"
    assert report["scan_steps"] == 32000 and report["worker_stopped"]

def test_gpu_events_and_controlled_cancellation(qt_app, tmp_path):
    from threading import Event
    from PySide6 import QtCore, QtTest
    w = Window(Path("examples/fixed_power.json"))
    w.show()
    w.backend.setCurrentIndex(w.backend.findData("cuda"))
    entered, release, handled = Event(), Event(), Event()

    def checkpoint(*_):
        entered.set()
        release.wait(12)

    def wait_for(event):
        deadline = QtCore.QDeadlineTimer(10000)
        while not event.is_set() and not deadline.hasExpired():
            QtTest.QTest.qWait(10)
        assert event.is_set()

    w.worker.progress.connect(checkpoint, QtCore.Qt.ConnectionType.DirectConnection)
    try:
        w.run_button.click()
        try:
            wait_for(entered)
            QtCore.QTimer.singleShot(0, handled.set)
            wait_for(handled)
            assert w.status == "running" and w.worker.isRunning()
            w.cancel_button.click()
            assert w.worker.isInterruptionRequested()
        finally:
            release.set()
        assert w.worker.wait(30000)
        qt_app.processEvents()
        assert w.status == "cancelled" and not w.worker.isRunning()
        path = tmp_path/"停止.h5"
        w.save_file(path, "h5")
        p, r = load_result(path)
        assert 1 < len(r.time) < len(p.time_s) and r.status == "cancelled"
        assert r.runtime["backend"] == "cuda"
        np.testing.assert_array_equal(r.amplitudes, w.result.amplitudes)
    finally:
        w.close()
        qt_app.processEvents()
