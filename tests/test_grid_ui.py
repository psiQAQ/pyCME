"""Exercise the independent scan window through Qt and real projects."""

import os
import sys

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires GUI")
from PySide6 import QtCore, QtTest, QtWidgets

from pycme import Project
from pycme.grid_ui import GridDialog


@pytest.fixture
def dialog(qt_app):
    window = GridDialog(Project.load("examples/seven_modes.json"))
    window.resize(1000, 680)
    window.show()
    qt_app.processEvents()
    yield window
    window.close()
    if window.busy:
        wait_idle(window)
    qt_app.processEvents()


def choose(box, value):
    index = box.findData(value)
    assert index >= 0
    box.setCurrentIndex(index)


def test_cpu_package_shows_its_only_backend_in_the_grid_form(qt_app, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    window = GridDialog(Project.load("examples/seven_modes.json"))
    try:
        window.show()
        qt_app.processEvents()
        assert window.backend.isVisible()
        assert window.backend.currentText() == "CPU"
        assert not window.backend.isEnabled()
    finally:
        window.close()


def test_scan_controls_use_the_current_project_and_only_offer_applicable_settings(dialog):
    assert not dialog.isModal()
    assert dialog.width() <= 1000 and dialog.height() <= 680
    assert dialog.backend.currentData() == "cpu"
    assert dialog.storage.currentData() == "fields"
    assert float(dialog.duration.text()) == 1e6
    assert float(dialog.step.text()) == 1.25e10
    assert dialog.mode.currentData() == "independent"
    assert not dialog.direction.isEnabled() and not dialog.pre.isVisible()
    choose(dialog.mode, "branch")
    assert dialog.pre.isVisible()
    choose(dialog.mode, "dwell")
    assert dialog.direction.isEnabled()
    choose(dialog.direction, "roundtrip")
    choose(dialog.mode, "scan")
    assert dialog.direction.currentData() == "roundtrip"
    assert not dialog.units.isEnabled() and dialog.units.currentData() == "engineering"
    assert "固定" in dialog.mode_hint.text() and "功率" in dialog.mode_hint.text()
    assert not dialog.tail.isEnabled()
    choose(dialog.backend, "cuda")
    assert dialog.batch.isVisible() and not dialog.workers.isVisible()
    assert "显存" in dialog.estimate.text() and "MiB" in dialog.estimate.text()


def test_proposed_grid_is_legible_and_previews_the_entered_coordinates(dialog):
    for edit in dialog.bounds:
        assert edit.fontMetrics().horizontalAdvance(edit.text()) + 6 < edit.width()
    assert not dialog.panel.isVisible() and dialog.proposal.isVisible()
    dialog.columns.setValue(3)
    dialog.rows.setValue(2)
    x, y = dialog.proposal.listDataItems()[0].getData()
    left, right, bottom, top = [float(edit.text()) for edit in dialog.bounds]
    np.testing.assert_array_equal(x, np.tile(np.linspace(left, right, 3), 2))
    np.testing.assert_array_equal(y, [bottom] * 3 + [top] * 3)
    dialog.power_min.setText("invalid")
    assert not dialog.proposal.listDataItems()
    choose(dialog.units, "normalized")
    assert "α" in dialog.proposal.getAxis("bottom").labelText


def test_preflight_tracks_edits_and_preserves_project_and_per_unit_bounds(dialog):
    before = dialog.project.to_dict()
    assert dialog.run_button.isEnabled()
    dialog.columns.setValue(2)
    dialog.rows.setValue(3)
    assert "6 点" in dialog.estimate.text() and "MiB" in dialog.estimate.text()
    dialog.power_min.setText("-1")
    assert not dialog.run_button.isEnabled()
    dialog.power_min.setText("0")
    dialog.step.setText("0")
    assert not dialog.run_button.isEnabled()
    dialog.step.setText("6250000000")
    assert "960 步" in dialog.estimate.text()
    choose(dialog.units, "normalized")
    dialog.detuning_min.setText("-5")
    choose(dialog.units, "engineering")
    assert dialog.power_min.text() == "0"
    choose(dialog.units, "normalized")
    assert dialog.detuning_min.text() == "-5"
    assert dialog.project.to_dict() == before


def wait_idle(window):
    deadline = QtCore.QDeadlineTimer(15000)
    while window.busy:
        assert not deadline.hasExpired()
        QtTest.QTest.qWait(10)
    assert not window.worker.isRunning()


def test_independent_grid_has_true_coordinates_and_keeps_its_result_on_display_changes(dialog):
    dialog.columns.setValue(2)
    dialog.rows.setValue(2)
    choose(dialog.units, "normalized")
    dialog.detuning_min.setText("-1")
    dialog.detuning_max.setText("2")
    dialog.power_min.setText("1")
    dialog.power_max.setText("2")
    dialog.duration.setText("250000")
    dialog.samples.setValue(5)
    dialog.run_button.click()
    assert dialog.busy and not dialog.mode.isEnabled() and dialog.stop_button.isEnabled()
    wait_idle(dialog)
    result = dialog.result
    assert result.status == "completed", dialog.status.text()
    assert "4/4" in dialog.status.text()
    assert result.spec.duration_s == .25
    assert all(p.field is not None for p in result.points)
    assert dialog.display_units.currentData() == "normalized"
    np.testing.assert_allclose(dialog.scatter.getData(), [[-1, 2, -1, 2], [1, 1, 2, 2]])
    choose(dialog.layer, "energy_j")
    choose(dialog.display_units, "engineering")
    assert dialog.result is result and not dialog.busy
    positions = np.array(dialog.scatter.getData())
    np.testing.assert_array_equal(positions[0], [p.detuning_mhz for p in result.points])
    np.testing.assert_array_equal(positions[1], [p.power_mw for p in result.points])
    assert positions[1, 0] != positions[1, 1]
    assert dialog.playback.isHidden()
    dialog.views.setCurrentIndex(1)
    dialog.select_number(2)
    panel = dialog.fields.spectrum
    choose(panel.frequency, "reference")
    point = result.points[dialog.current]
    m = result.project.model
    expected = (m.omega0 - 2*np.pi*1e6*point.detuning_mhz + m.d1*m.mu)/(2*np.pi*1e12)
    np.testing.assert_allclose(panel.curve.getData()[0], expected, rtol=1e-13, atol=0)
    dialog.select([])
    assert dialog.fields.spectrum.spectral_data is None
    assert dialog.fields.wave.curve.getData()[0] is None and not dialog.frame.text()


def test_cancel_and_close_leave_no_background_task(dialog):
    dialog.step.setText("1e7")
    dialog.run_button.click()
    QtCore.QTimer.singleShot(0, dialog.stop_button.click)
    wait_idle(dialog)
    assert "取消" in dialog.status.text()
    assert dialog.run_button.isEnabled()
    dialog.run_button.click()
    assert dialog.busy
    dialog.close()
    wait_idle(dialog)
    assert not dialog.isVisible()
    assert dialog.result is None


def plot_pixel(dialog, index):
    x, y = dialog.scatter.getData()
    point = QtCore.QPointF(x[index], y[index])
    scene = dialog.overview.getViewBox().mapViewToScene(point)
    return dialog.overview.mapFromScene(scene)


def test_reverse_leg_single_point_hold_keeps_the_original_dynamic_map(dialog, qt_app):
    choose(dialog.mode, "scan")
    choose(dialog.direction, "roundtrip")
    choose(dialog.storage, "full")
    dialog.rows.setValue(2)
    dialog.columns.setValue(3)
    dialog.samples.setValue(5)
    dialog.run_button.click()
    wait_idle(dialog)
    dynamic = dialog.result
    assert len(dynamic.points) == 12
    assert dialog.layer.findData("candidate") == -1
    choose(dialog.display_direction, "reverse")
    choose(dialog.display_units, "normalized")
    qt_app.processEvents()
    QtTest.QTest.mouseClick(dialog.overview.viewport(), QtCore.Qt.MouseButton.LeftButton,
                           pos=plot_pixel(dialog, 1))
    assert dialog.selected == [4]
    dialog.views.setCurrentIndex(1)
    run = dynamic.points[4].trajectory
    assert dialog.slider.value() == 2
    dialog.playback.home.click()
    assert dialog.slider.value() == 0
    choose(dialog.display_units, "engineering")
    assert dialog.slider.value() == 0
    panel = dialog.fields.spectrum
    choose(panel.frequency, "reference")
    p = Project.from_json(run.project_json)
    for k in (0, 2, 4, 1):
        dialog.slider.setValue(k)
        expected = (p.model.omega0 - p.detuning_at(run.time[k]) + p.model.mu*p.model.d1)/(2*np.pi*1e12)
        np.testing.assert_allclose(panel.curve.getData()[0], expected, rtol=1e-13, atol=0)
        np.testing.assert_allclose(panel.phase_curve.getData()[1], np.angle(run.amplitudes[k])/(2*np.pi))
    assert dialog.selected == [4] and dialog.slider.value() == 1
    dialog.hold_duration.setText("250000")
    dialog.hold_samples.setValue(11)
    dialog.hold_button.click()
    wait_idle(dialog)
    held = dialog.result
    assert held.kind == "hold" and len(held.points) == 1, dialog.status.text()
    assert held.points[0].source_index == 4
    assert dialog.display_direction.currentData() == "reverse"
    assert dialog.layer.findData("candidate") != -1
    np.testing.assert_array_equal(held.points[0].trajectory.amplitudes[0], dynamic.points[4].field)
    assert held.points[0].trajectory.time[-1] == .25
    assert "停扫" in dialog.source.text() and "未保存" in dialog.source.text()
    choose(dialog.dataset, "grid")
    assert dialog.result is dynamic and not dialog.busy
    assert "连续扫频" in dialog.source.text() and "未保存" in dialog.source.text()
    assert dynamic.points[4].candidate is None


def test_drag_selection_on_map_and_all_directions_hold(dialog, qt_app):
    choose(dialog.mode, "scan")
    choose(dialog.direction, "roundtrip")
    dialog.rows.setValue(3)
    dialog.columns.setValue(5)
    dialog.samples.setValue(5)
    dialog.run_button.click()
    wait_idle(dialog)
    choose(dialog.display_units, "normalized")
    qt_app.processEvents()
    area = dialog.overview.viewport()
    first = plot_pixel(dialog, 6) - QtCore.QPoint(9, 9)
    last = plot_pixel(dialog, 8) + QtCore.QPoint(9, 9)
    button = QtCore.Qt.MouseButton.LeftButton
    QtTest.QTest.mousePress(area, button, pos=first)
    QtTest.QTest.mouseMove(area, last)
    QtTest.QTest.mouseRelease(area, button, pos=last)
    assert dialog.selected == [11, 12, 13]
    dialog.hold_samples.setValue(5)
    dialog.hold_duration.setText("25000")
    dialog.hold_button.click()
    wait_idle(dialog)
    assert [p.source_index for p in dialog.result.points] == [11, 12, 13]
    choose(dialog.dataset, "grid")
    dialog.select_all_button.click()
    assert len(dialog.selected) == 30 and "30 点" in dialog.hold_estimate.text()
    dialog.hold_button.click()
    wait_idle(dialog)
    assert [p.source_index for p in dialog.result.points] == list(range(30))
    choose(dialog.display_direction, "reverse")
    assert len(dialog.scatter.getData()[0]) == 15


def test_review_survives_reopening_and_failed_replacement_preserves_result(dialog, tmp_path, monkeypatch):
    choose(dialog.mode, "branch")
    dialog.columns.setValue(2)
    dialog.rows.setValue(1)
    dialog.samples.setValue(5)
    dialog.run_button.click()
    wait_idle(dialog)
    assert dialog.result.prepared is not None
    dialog.point_number.setValue(2)
    dialog.manual.setCurrentText("SCS")
    dialog.review_button.click()
    choose(dialog.layer, "label")
    assert dialog.result.points[1].label == "SCS" and dialog.result.points[1].candidate == "?"
    assert "SCS" in dialog.readout.text() and "未保存" in dialog.status.text()

    path = tmp_path/"工作区间 测试.h5"
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    dialog.save_button.click()
    wait_idle(dialog)
    assert path.is_file() and "已保存" in dialog.status.text()
    assert "未保存" not in dialog.source.text()
    before = dialog.result
    dialog.save_button.click()
    wait_idle(dialog)
    assert "失败" in dialog.status.text() and dialog.result is before
    dialog.select([])
    dialog.translate_results()
    assert dialog.selected == [] and "失败" in dialog.status.text()
    assert not dialog.review_button.isEnabled()
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    dialog.open_button.click()
    wait_idle(dialog)
    assert dialog.result is not before and dialog.result.spec.mode == "branch"
    assert [p.label for p in dialog.result.points] == ["", "SCS"]
    np.testing.assert_array_equal(dialog.result.points[1].field, before.points[1].field)
    dialog.samples.setValue(13)
    choose(dialog.mode, "scan")
    assert "共用制备态" in dialog.source.text() and "5 帧" in dialog.source.text()
    assert "未保存" not in dialog.source.text()
    dialog.manual.setCurrentText("UMI")
    dialog.review_button.click()
    assert "未保存" in dialog.source.text()


def test_unscaled_dwell_displays_the_real_inherited_field_without_si_values(qt_app):
    from pycme.normalized import normalized_project, scales

    project = normalized_project(modes=7, finish=.1, stop=.05, samples=9)
    dialog = GridDialog(project)
    dialog.show()
    choose(dialog.mode, "dwell")
    choose(dialog.storage, "full")
    choose(dialog.direction, "reverse")
    dialog.rows.setValue(1)
    dialog.columns.setValue(3)
    assert not dialog.units.isEnabled()
    assert float(dialog.duration.text()) == pytest.approx(.1)
    assert float(dialog.step.text()) == pytest.approx(.005)
    dialog.step.setText("2")
    dialog.duration.setText("20")
    assert not dialog.run_button.isEnabled()
    assert "ΔT" in dialog.estimate.text() and " s " not in dialog.estimate.text()
    dialog.duration.setText(".1")
    dialog.step.setText(".005")
    dialog.run_button.click()
    wait_idle(dialog)
    assert dialog.result.status == "completed", dialog.status.text()
    assert dialog.display_units.findData("engineering") == -1
    for selector in (dialog.dataset, dialog.display_units, dialog.display_direction):
        assert selector.count() == 1 and selector.isHidden()
    for layer in ("energy_j", "peak_w", "width_s", "bandwidth_hz"):
        assert dialog.layer.findData(layer) == -1
    dialog.point_number.setValue(2)
    assert dialog.result.points[1].col == 1
    dialog.views.setCurrentIndex(1)
    assert dialog.slider.maximum() == 8
    dialog.slider.setValue(0)
    previous = dialog.result.points[0].field
    factor = scales(project.model)[1]
    panel = dialog.fields.spectrum
    np.testing.assert_allclose(panel.curve.getData()[1], 20*np.log10(abs(previous*factor)), atol=1e-12)
    choose(panel.scale, "linear")
    np.testing.assert_allclose(panel.curve.getData()[1], abs(previous*factor)**2)
    assert "T" in dialog.frame.text() and dialog.fields.wave.plot.getAxis("bottom").labelText == "θ/2π"
    assert panel.frequency.isHidden() and dialog.fields.wave.wave_unit.isHidden()
    for unit in ("MHz", "mW", "µs", "ps", "pJ", "fs", "光子"):
        assert unit not in dialog.readout.text() + dialog.frame.text()
    dialog.close()


def test_estimated_runtime_only_reuses_measurements_for_the_same_protocol(dialog):
    dialog.columns.setValue(2)
    dialog.rows.setValue(1)
    dialog.samples.setValue(5)
    assert "耗时未测" in dialog.estimate.text()
    dialog.run_button.click()
    wait_idle(dialog)
    assert "上次实测" in dialog.estimate.text()
    dialog.step.setText("6250000000")
    assert "耗时未测" in dialog.estimate.text()
    dialog.step.setText("12500000000")
    assert "上次实测" in dialog.estimate.text()
    dialog.rows.setValue(3)
    assert "耗时未测" in dialog.estimate.text()


def test_light_archive_does_not_recompute_until_requested(dialog, tmp_path):
    choose(dialog.mode, "scan")
    choose(dialog.storage, "light")
    dialog.rows.setValue(1)
    dialog.columns.setValue(3)
    dialog.samples.setValue(7)
    dialog.run_button.click()
    wait_idle(dialog)
    path = tmp_path/"轻量.h5"
    original = dialog.result
    dialog.save_path(path)
    wait_idle(dialog)
    dialog.open_path(path)
    wait_idle(dialog)
    assert all(p.field is None for p in dialog.result.points)
    assert not dialog.hold_button.isEnabled() and "复场" in dialog.hold_estimate.text()
    assert not dialog.views.isTabEnabled(1)
    assert dialog.playback.isHidden() and dialog.fields.spectrum.spectral_data is None
    dialog.columns.setValue(7)
    dialog.replay_button.click()
    wait_idle(dialog)
    assert len(dialog.result.points) == 3
    assert "差异 0" in dialog.status.text()
    np.testing.assert_array_equal(dialog.result.points[1].field, original.points[1].field)
    assert dialog.hold_button.isEnabled() and dialog.views.isTabEnabled(1)
