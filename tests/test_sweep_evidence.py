"""Observation windows are classified from the field, including negative controls."""

from dataclasses import replace

import numpy as np
import pytest

from pycme.normalized import scales
from pycme.solve import Trajectory
from pycme.sweep import classify_sweep, soliton_sweep


def fixture():
    project = soliton_sweep()
    model = project.model
    rate, factor = scales(model)
    time = project.time_s * rate
    u = np.zeros((len(time), len(model.mu)), complex)
    u[:, model.pump_index] = .3
    edges = [point*rate for point, _ in project.scan.knots]
    windows = [(time > a-.001) & (time < b+.001) for a, b in zip(edges[::2], edges[1::2])]
    p, mi, breath, single = windows
    u[p, model.pump_index-3] = .15
    u[p, model.pump_index+3] = .15
    rng = np.random.default_rng(42)
    u[mi] += .012*(rng.normal(size=u[mi].shape)+1j*rng.normal(size=u[mi].shape))
    localized = .15*np.exp(-(model.mu/6.)**2)
    u[breath] += (1+.3*np.sin(2*np.pi*time[breath, None]))*localized
    u[single] += localized
    return project, Trajectory(project.time_s, u/factor, "completed"), windows


def test_plateaus_use_field_evidence_and_not_the_terminal_frame():
    p, r, _ = fixture()
    report = classify_sweep(p, r)
    assert report.complete and report.captured
    assert [s.name for s in report.stages] == ["primary", "mi", "breather", "single", "off"]
    assert report.stages[0].metrics["spacing"] == 3
    assert report.stages[2].metrics["period_T"] == pytest.approx(1., rel=.005)
    assert report.stages[3].last < len(r.time)-1
    assert report.stages[4].frame == len(r.time)-1
    assert all(s.first <= s.frame <= s.last for s in report.stages)


@pytest.mark.parametrize("error", ["two", "faint", "breathing", "vanishing"])
def test_a_half_height_count_of_one_does_not_certify_a_stationary_single_soliton(error):
    p, r, (_, _, _, single) = fixture()
    _, factor = scales(p.model)
    if error in ("two", "faint"):
        strength = 1. if error == "two" else .45
        r.amplitudes[single] += strength*.15*np.exp(-(p.model.mu/6.)**2)*(-1.)**p.model.mu/factor
    elif error == "breathing":
        r.amplitudes[single] *= (1+.2*np.sin(np.arange(sum(single))*.4))[:, None]
    else:
        r.amplitudes[np.flatnonzero(single)[-2]] = r.amplitudes[-1]
    report = classify_sweep(p, r)
    assert not report.captured and not report.complete
    assert report.stages[3].status == "absent"


def test_do_not_call_uniform_or_missing_data_a_complete_sweep():
    p, r, (_, mi, breath, _) = fixture()
    r.amplitudes[mi] = r.amplitudes[-1]
    r.amplitudes[breath] = r.amplitudes[-1]
    report = classify_sweep(p, r)
    assert report.captured and not report.complete
    assert not any(stage.detected for stage in report.stages[1:3])
    partial = replace(r, time=r.time[:-1], amplitudes=r.amplitudes[:-1], status="cancelled")
    assert all(stage.status == "unresolved" for stage in classify_sweep(p, partial).stages)
    with pytest.raises(ValueError, match="project"):
        classify_sweep(p, replace(r, project_json="{}"))


def test_evolution_maps_preserve_global_levels_and_five_windows(tmp_path):
    import csv
    from pycme.evolution import evolution, export_stages
    from pycme.fourier import reconstruct

    project, result, _ = fixture()
    result = replace(result, runtime={"backend": "cpu"}, project_json=project.to_json())
    data = evolution(project, result)
    rate, factor = scales(project.model)
    assert data.report.complete
    assert data.time == pytest.approx(result.time*rate)
    assert data.alpha[-1] == pytest.approx(13.5)
    for stage in data.report.stages:
        i = stage.frame
        assert data.nearest(data.time[i]+.01) == i
        _, a = reconstruct(project.model, result.amplitudes[i], size=512)
        expected = np.fft.fftshift(abs(a*factor)**2)
        np.testing.assert_allclose(data.intensity[:, i], expected, rtol=1e-6, atol=1e-10)
        scaled = abs(result.amplitudes[i])/abs(result.amplitudes).max()
        np.testing.assert_allclose(data.spectrum[:, i], 20*np.log10(np.maximum(scaled, 1e-4)), atol=1e-5)
    path = tmp_path/"stages.csv"
    export_stages(path, data)
    with path.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5
    assert rows[3]["stage"] == "single" and rows[3]["status"] == "detected"
    assert int(rows[3]["frame"]) == data.report.stages[3].frame+1
    assert float(rows[3]["T"]) == pytest.approx(197.)
    assert float(rows[3]["alpha"]) == pytest.approx(7.5)
    assert int(rows[0]["seed"]) == 54
    with pytest.raises(FileExistsError):
        export_stages(path, data)
    with pytest.raises(InterruptedError):
        evolution(project, result, cancelled=lambda: True)


def test_stage_navigation_follows_this_trajectory(qt_app, tmp_path, monkeypatch):
    from pycme.desktop import Window, DEFAULT_EXAMPLE, _tail_measurement
    from pycme.localization import install_language
    from pycme import messages
    from PySide6 import QtWidgets as W

    previous = messages.language
    win = Window(DEFAULT_EXAMPLE, config_path=tmp_path/"window.ini", language="en")
    try:
        project, result, _ = fixture()
        assert win.result is None and win.sweep_panel.isHidden()
        win.worker.project = project
        win.worker.result = replace(result, runtime={"backend": "cpu", "device": "test"})
        win.worker.hold = _tail_measurement(project, win.worker.result, None)
        win.show_result()
        view = win.sweep_panel
        assert not view.isHidden() and win.sample_slider.value() == view.data.preferred
        assert "T = 197" in win.sample_info.text()
        details = []
        monkeypatch.setattr(W.QDialog, "exec", lambda d: details.append(d.findChild(W.QTextBrowser).toPlainText()))
        view.info.click()
        assert "Seed 54\n" in details[-1]
        assert "Three-bin AC fraction" in details[-1] and "r3" in details[-1]
        assert "FWHM" in details[-1] and "fwhm_turns" in details[-1]
        for button, stage in zip(view.buttons, view.data.report.stages, strict=True):
            button.click()
            assert win.sample_slider.value() == stage.frame
            assert view.cursor.value() == pytest.approx(view.data.time[stage.frame])
        view.mode.setCurrentIndex(1)
        assert np.array_equal(view.image.image, view.data.spectrum)
        win.sample_slider.setValue(20)
        assert view.cursor.value() == pytest.approx(1.)
        view.toggle.click()
        assert view.plot.isHidden()
        win.set_language("zh-CN")
        assert "单孤子" in view.buttons[3].text()
        view.info.click()
        assert "交流主峰三格占比" in details[-1] and "平均半高全宽" in details[-1]
        win.save_file(tmp_path/"data.csv", "stages")
        win.load_project("examples/seven_modes.json")
        assert view.isHidden() and view.data is None
    finally:
        win.close()
        win.deleteLater()
        install_language(previous)
