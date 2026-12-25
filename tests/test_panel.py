"""Engineering and normalized work together through the desktop editor."""
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from pycme import Project
from pycme.editor import Editor


def test_mixed_locks_keep_mw_and_alpha_across_linewidth_change(qt_app):
    p = Project.load("examples/fixed_power.json")
    e = Editor()
    e.load(p)
    assert float(e.normal["detuning"].text()) == -2
    assert float(e.normal["power"].text()) == pytest.approx(2.9999968992)
    assert float(e.normal["stop_s"].text()) == 60
    for _ in range(100):
        for view in range(3):
            e.view.setCurrentIndex(view)
    assert e.snapshot().to_json() == p.to_json()
    e.locks["detuning"].setChecked(True)
    e.locks["step"].setChecked(True)
    e.edits["kappa0"].setText("300")
    assert float(e.edits["detuning"].text()) == -400
    assert float(e.normal["d2"].text()) == .06
    q = e.snapshot()
    assert q.model.power == p.model.power
    assert q.model.detuning == 2*p.model.detuning
    assert q.solver["step"] == p.solver["step"]/2
    e.normal["d2"].setText("0.05")
    assert float(e.edits["d2"].text()) == 20
    assert e.snapshot().model.d2 == pytest.approx(2*np.pi*20e6)
    e.load(Project.from_json(e.snapshot().to_json()))
    assert e.locks["step"].isChecked() and not e.locks["power"].isChecked()


def test_drive_amplitude_and_squared_drive_share_one_value(qt_app):
    e = Editor()
    e.load(Project.load("examples/fixed_power.json"))
    e.drive.setCurrentIndex(1)
    e.normal["power"].setText("2")
    held = e.snapshot()
    e.drive.setCurrentIndex(0)
    assert float(e.normal["power"].text()) == 4.
    assert held.to_json() == e.snapshot().to_json()
    e.normal["kappa_ex"].setText("0.75")
    assert float(e.edits["kappa_ex"].text()) == 300
    e.locks["kappa_ex"].setChecked(True)
    e.edits["kappa0"].setText("40")
    assert float(e.edits["kappa_ex"].text()) == 120
    e.normal["kappa0"].setText("0.1")
    with pytest.raises(ValueError, match="损耗比"):
        e.snapshot()


def test_offline_grid_exercise_counts_crossings_and_retained_fields(qt_app):
    from pathlib import Path
    from PySide6.QtQml import QJSEngine

    html = Path("examples/guide/index.html").read_text(encoding="utf-8")
    script = html.split('<script id="gridPractice">')[1].split('</script>')[0]
    engine = QJSEngine()
    assert not engine.evaluate(script).isError()
    exercise = engine.globalObject().property("gridPractice")
    assert exercise.call([513, 17, 17, 1]).toVariant() == {
        "points": 289, "sweeps": 17, "bytes": 2372112}
    assert exercise.call([97, 5, 3, 2]).toVariant() == {
        "points": 30, "sweeps": 6, "bytes": 46560}


def test_switching_axes_uses_the_completed_run_without_editing_or_solving(qt_app):
    from pycme.desktop import Window
    from PySide6 import QtTest

    w = Window("examples/seven_modes.json")
    w.show()
    try:
        w.run_button.click()
        assert w.worker.wait(5000)
        QtTest.QTest.qWait(25)
        result = w.result
        w.editor.view.setCurrentIndex(2)
        assert w.result is result and not w.pending.isVisible()
        x, y = w.energy_curve.getData()
        np.testing.assert_allclose(x, result.time*.2)
        np.testing.assert_allclose(y, 4*np.sum(abs(result.amplitudes)**2, axis=1))
        assert "α" in w.sample_info.text() and "pJ" not in w.energy_plot.getAxis("left").labelText
        w.editor.view.setCurrentIndex(1)
        assert "MHz" in w.sample_info.text()
        w.frequency.setCurrentIndex(1)
        np.testing.assert_allclose(w.modes_curve.getData()[0], w.project.model.omega/(2*np.pi*1e12))
        assert w.editor.snapshot().to_json() == w.project.to_json()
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


def test_dimensionless_project_hides_internal_units_and_keeps_x_after_calibration(qt_app):
    from pycme.desktop import Window
    from pycme.normalized import scales

    w = Window("examples/seven_modes.json")
    w.show()
    try:
        w.new_project(True, 97, True)
        e = w.editor
        assert not e.edits["omega0"].isVisible() and not e.edits["power"].isVisible()
        assert "MHz" not in e.summary.text() and "光子" not in w.details.text()
        assert e.normal["power"].isVisible()
        e.normal["step"].setText("1")
        w.run_button.click()
        assert w.status == "failed" and "归一化步长" in w.message.text()
        e.normal["step"].setText(".005")
        e.normal["power"].setText("4.5")
        e.normal["stop_s"].setText("0.03")
        e.normal["finish_s"].setText("0.05")
        e.edits["samples"].setText("11")
        p = e.snapshot()
        assert not p.physical
        w.apply_reference(193.5, 100., 2., 100., 300.)
        q = e.snapshot()
        assert q.normalized and q.physical and q.model.fixed_x
        assert float(e.normal["power"].text()) == 4.5
        assert float(e.edits["d2"].text()) == 48
        assert float(e.edits["g0"].text()) == 2
        assert q.power_at(q.time_s[-1]) < q.model.power
        np.testing.assert_allclose(q.time_s*2, p.time_s)
        np.testing.assert_allclose(q.run().amplitudes*scales(q.model)[1],
                                   p.run().amplitudes*scales(p.model)[1], atol=1e-13)
        w.new_project(False, 7, False)
        assert e.snapshot().model.mu.size == 7 and e.snapshot().scan is None
    finally:
        w.close()
