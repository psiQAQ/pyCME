"""Engineering and normalized work together through the desktop editor."""
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from pycme import Project
from pycme.editor import Editor


def test_device_changes_and_conversion_keep_separate_scales(qt_app):
    from pycme.normalized import from_device
    p = Project.load("examples/fixed_power.json")
    e = Editor()
    e.load(p)
    assert e.snapshot().to_json() == p.to_json()
    e.edits["kappa0"].setText("300")
    q = e.snapshot()
    assert q.model.power == p.model.power
    assert q.model.detuning == p.model.detuning
    assert q.solver["step"] == p.solver["step"]
    e.load(from_device(q))
    assert float(e.edits["detuning"].text()) == -1
    assert float(e.edits["d2"].text()) == .06
    assert float(e.edits["stop_s"].text()) == 120
    e.edits["d2"].setText("0.05")
    assert e.snapshot().model.d2 == pytest.approx(2*np.pi*20e6)
    assert q.model.d2 == p.model.d2
    e.load(from_device(p))
    assert float(e.edits["power"].text()) == pytest.approx(2.9999968992)
    assert float(e.edits["stop_s"].text()) == 60


def test_drive_amplitude_and_squared_drive_share_one_value(qt_app):
    from pycme.normalized import from_device
    e = Editor()
    e.load(from_device(Project.load("examples/fixed_power.json")))
    e.drive.setCurrentIndex(1)
    e.edits["power"].setText("2")
    held = e.snapshot()
    e.drive.setCurrentIndex(0)
    assert float(e.edits["power"].text()) == 4.
    assert held.to_json() == e.snapshot().to_json()
    e.edits["detuning"].setText("1.5")
    assert e.snapshot().model.drive == pytest.approx(held.model.drive)
    assert e.edits["kappa0"].isReadOnly() and e.edits["kappa_ex"].isReadOnly()

def test_offline_grid_exercise_counts_crossings_and_retained_fields(qt_app, guide_file):
    from PySide6.QtQml import QJSEngine

    html = guide_file.read_text(encoding="utf-8")
    script = html.split('<script id="gridPractice">')[1].split('</script>')[0]
    engine = QJSEngine()
    assert not engine.evaluate(script).isError()
    exercise = engine.globalObject().property("gridPractice")
    assert exercise.call([513, 17, 17, 1]).toVariant() == {
        "points": 289, "sweeps": 17, "bytes": 2372112}
    assert exercise.call([97, 5, 3, 2]).toVariant() == {
        "points": 30, "sweeps": 6, "bytes": 46560}


def test_switching_drafts_retains_each_axis_and_result(qt_app):
    from pycme.desktop import Window
    from PySide6 import QtTest

    w = Window("examples/seven_modes.json")
    w.show()
    try:
        w.run_button.click()
        assert w.worker.wait(5000)
        QtTest.QTest.qWait(25)
        result = w.result
        w.sample_slider.setValue(3)
        w.switch_system(True)
        assert w.result is None and not w.pending.isVisible()
        w.run_button.click()
        assert w.worker.wait(5000)
        QtTest.QTest.qWait(25)
        normalized = w.result
        assert normalized is not None and normalized is not result
        power = w.panels[2]
        x, y = power.curve.getData()
        np.testing.assert_allclose(x, normalized.time*.2)
        np.testing.assert_allclose(y, 4*np.sum(abs(normalized.amplitudes)**2, axis=1))
        assert "α" in w.sample_info.text() and "pJ" not in power.plot.getAxis("left").labelText
        w.switch_system(False)
        assert "MHz" in w.sample_info.text() and w.sample_slider.value() == 3
        assert w.result is result and not w.pending.isVisible()
        w.frequency.setCurrentIndex(1)
        np.testing.assert_allclose(w.panels[0].curve.getData()[0], w.project.model.omega/(2*np.pi*1e12))
        assert w.editor.snapshot().to_json() == w.project.to_json()
        w.switch_system(True, choice="keep")
        assert w.result is normalized and w.sample_slider.value() == len(normalized.time)-1
    finally:
        w.close()

def test_reload_dimensionless_result_keeps_fields_and_initial_seed(qt_app, tmp_path):
    from pycme.archive import save_result
    from pycme.desktop import Window
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, seed=2**63+1, start=0, stop=.05, finish=.1, samples=9)
    r = p.run()
    path = tmp_path / "复场 重开.h5"
    save_result(path, p, r)
    w = Window(path)
    try:
        assert not w.worker.isRunning()
        assert w.editor.snapshot().to_json() == p.to_json()
        assert "MHz" not in w.sample_info.text()
        np.testing.assert_array_equal(w.result.amplitudes, r.amplitudes)
    finally:
        w.close()


def test_dimensionless_draft_has_no_reverse_conversion_and_api_keeps_calibration(qt_app):
    from pycme.desktop import Window
    from pycme.device import calibrate
    from pycme.normalized import scales

    w = Window("examples/seven_modes.json")
    w.show()
    try:
        w.new_project(True, 97, True)
        e = w.editor
        assert not e.edits["omega0"].isVisible() and not e.units["power"].isVisible()
        assert "MHz" not in e.summary.text() and "光子" not in w.panels[0].info.text()
        assert e.edits["power"].isVisible()
        e.edits["step"].setText("1")
        w.run_button.click()
        assert w.status == "failed" and "归一化步长" in w.message.text()
        e.edits["step"].setText(".005")
        e.edits["power"].setText("4.5")
        e.edits["stop_s"].setText("0.03")
        e.edits["finish_s"].setText("0.05")
        e.edits["samples"].setText("11")
        p = e.snapshot()
        assert not p.physical
        q = calibrate(p, omega0=2*np.pi*193.5e12, d1=2*np.pi*100e9, g0=4*np.pi,
                      kappa0=2*np.pi*100e6, kappa_ex=2*np.pi*300e6)
        assert q.normalized and q.physical and q.model.fixed_x
        assert float(e.edits["power"].text()) == 4.5
        assert q.model.d2/(2*np.pi*1e6) == pytest.approx(48)
        assert q.model.g0 == pytest.approx(4*np.pi)
        assert q.power_at(q.time_s[-1]) < q.model.power
        np.testing.assert_allclose(q.time_s*2, p.time_s)
        np.testing.assert_allclose(q.run().amplitudes*scales(q.model)[1],
                                   p.run().amplitudes*scales(p.model)[1], atol=1e-13)
        w.switch_system(False)
        assert not e.snapshot().normalized and e.snapshot().model.power != q.model.power
        w.switch_system(True, choice="keep")
        assert e.snapshot().to_json() == p.to_json()
        w.new_project(False, 7, False)
        assert e.snapshot().model.mu.size == 7 and e.snapshot().scan is None
    finally:
        w.dirty = False
        w.close()
