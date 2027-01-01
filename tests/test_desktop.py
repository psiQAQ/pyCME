"""Exercise the actual Qt client and its worker when the gui extra is present."""

from pathlib import Path
import os
import sys
from time import sleep

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires the gui extra")
from PySide6 import QtCore, QtTest, QtWidgets

from pycme import Project, reconstruct, spectrum
from pycme.desktop import Window


EXAMPLE = Path("examples/seven_modes.json")


@pytest.fixture
def window(qt_app, monkeypatch):
    # These scenarios deliberately discard unsaved edits between examples.
    box = QtWidgets.QMessageBox
    monkeypatch.setattr(box, "question", lambda *args: box.Discard)
    print("Qt", qt_app.platformName(), "PID", os.getpid())
    win = Window(EXAMPLE)
    win.show()
    qt_app.processEvents()
    yield win
    win.close()
    qt_app.processEvents()
    assert not win.worker.isRunning()
    win.deleteLater()
    qt_app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def wait_until(check, milliseconds=5000):
    deadline = QtCore.QDeadlineTimer(milliseconds)
    while not check():
        assert not deadline.hasExpired(), "timed out waiting for Qt signal"
        QtWidgets.QApplication.processEvents()
        sleep(.005)


def test_spectrum_starts_with_two_axes_and_keeps_phase_in_turns(window, qt_app):
    window.load_example("E06-axis6-v1")
    panel = window.panels[0]
    qt_app.processEvents()
    assert panel.scale.currentData() == "db"
    right = panel.plot.getAxis("right")
    assert right.isVisible() and right.labelText == "phase / 2π"
    np.testing.assert_allclose(right.range, [-.5, .5])
    x, y = panel.curve.getData()
    mu, turns = panel.phase_curve.getData()
    np.testing.assert_array_equal(mu, x)
    assert y[x == 0].item() == pytest.approx(5.55473804219)
    assert turns[mu == 0].item() == pytest.approx(.058359067687)
    panel.plot.setYRange(-30, -10)
    qt_app.processEvents()
    np.testing.assert_allclose(right.range, [-.5, .5])
    panel.show_intensity.click()
    assert not panel.plot.getAxis("left").isVisible() and right.isVisible()
    assert panel.scale.isHidden() and not window.scale_menu.isEnabled()
    panel.show_phase.click()
    assert panel.show_phase.isChecked()
    panel.show_intensity.click()
    panel.show_phase.click()
    assert not right.isVisible() and panel.phase_options.isHidden()
    assert panel.plot.getAxis("left").isVisible() and window.scale_menu.isEnabled()


def test_phase_only_reset_and_gate_use_the_whole_spectrum(window, qt_app):
    panel = window.panels[0]
    panel.show_intensity.click()
    panel.plot.setXRange(-1, 1)
    panel.reset.click()
    qt_app.processEvents()
    lo, hi = panel.plot.viewRange()[0]
    assert lo <= -3 and hi >= 3
    panel.relative_phase.trigger()
    panel.gate.setChecked(True)
    panel.threshold.setValue(0)
    x, turns = panel.phase_curve.getData()
    np.testing.assert_array_equal(x, [0])
    np.testing.assert_array_equal(turns, [0])
    panel.show_intensity.click()
    panel.scale.setCurrentIndex(panel.scale.findData("peak"))
    assert max(panel.curve.getData()[1]) == 0
    panel.setFocus()
    panel.plot.setXRange(.25, 2.75, padding=0)
    qt_app.processEvents()
    np.testing.assert_allclose(panel.right.view.viewRange()[0], [.25, 2.75])


def test_small_desktop_keeps_the_decibel_label_inside_the_axis(window):
    window.resize(1000, 680)
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    window.scale.setCurrentIndex(1)
    QtTest.QTest.qWait(80)
    axis = window.panels[0].plot.getAxis("left")
    assert axis.label.sceneBoundingRect().height() <= axis.geometry().height()
    assert "dB" in axis.labelText and "1 光子" in window.scale.currentText()
    assert window.width() <= 1000 and window.height() <= 680


def test_playback_paints_each_selected_field_and_freezes_the_export(window, monkeypatch, tmp_path):
    import csv
    player = window.playback
    assert player.isHidden()
    window.start()
    wait_until(lambda: window.status == "completed")
    assert player.isVisible() and window.sample_slider is player.slider
    result = window.result
    painted = []

    class PaintLog(QtCore.QObject):
        def eventFilter(self, obj, event):
            if event.type() == QtCore.QEvent.Paint:
                painted.append(player.slider.value())
            return False

    log = PaintLog()
    window.panels[0].plot.viewport().installEventFilter(log)
    player.home.click()
    player.speed.setText("40")
    player.play.click()
    wait_until(lambda: player.slider.value() >= 4)
    player.play.click()
    assert not player.playing and set(range(1, 5)) <= set(painted)
    i = player.slider.value()
    assert f"{i+1} / {len(result.time)}" in window.sample_info.text()
    assert window.panels[2].cursor.value() == result.time[i]*1e6
    path = tmp_path/"回放 频谱.csv"
    player.speed.setText("-20")
    player.play.click()
    window.set_language("en")
    assert player.playing and player.slider.value() == i
    assert player.play.accessibleName() == "Pause"

    def choose(kind):
        assert not player.playing
        QtTest.QTest.qWait(120)
        assert player.slider.value() == i
        player.slider.setValue(0)
        return path

    monkeypatch.setattr(window, "export_destination", choose)
    assert window.save_dialog("csv")
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(window.project.model.mu)
    assert float(rows[0]["time_s"]) == result.time[i]
    np.testing.assert_allclose([float(row["phase_rad"]) for row in rows], np.angle(result.amplitudes[i]))
    player.play.click()
    monkeypatch.setattr(window, "export_destination", lambda kind: "")
    assert not window.save_dialog("csv") and not player.playing
    window.set_language("zh-CN")


def test_calibrated_fixed_drive_keeps_physical_waveform_units(window):
    p = Project.load(EXAMPLE)
    old = Project(p.model, p.initial, p.time_s, normalized=True, calibrated=True)
    window.display_project(Project.from_json(old.to_json()))
    wave = window.panels[1]
    assert not wave.wave_unit.isHidden() and not wave.wave_axis.isHidden()
    wave.wave_axis.setCurrentIndex(wave.wave_axis.findData("ps"))
    wave.wave_unit.setCurrentIndex(wave.wave_unit.findData("watts"))
    assert "W" in wave.plot.getAxis("left").labelText
    assert "ps" in wave.plot.getAxis("bottom").labelText
    half = np.pi/p.model.d1*1e12
    np.testing.assert_allclose(wave.plot.viewRange()[0], [-half, half])


def test_each_plot_keeps_manual_zoom_until_its_own_reset(window):
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    plots = [panel.plot for panel in window.panels]
    for plot in plots:
        plot.setRange(xRange=(.1, .2), yRange=(.1, .2), padding=0)
    window.sample_slider.setValue(7)
    window.set_language("en")
    QtTest.QTest.qWait(40)
    for plot in plots:
        np.testing.assert_allclose(plot.viewRange(), [[.1, .2], [.1, .2]])
    for index, plot in enumerate(plots):
        panel = plot.parentWidget()
        reset = next(b for b in panel.findChildren(QtWidgets.QPushButton)
                     if b.text() == "Reset zoom")
        reset.click()
        QtTest.QTest.qWait(25)
        assert plot.viewRange()[0][0] <= 0
        assert window.sample_slider.value() == 7
        for other in plots[index+1:]:
            np.testing.assert_allclose(other.viewRange(), [[.1, .2], [.1, .2]])
    window.set_language("zh-CN")


def test_portable_exports_stay_outside_the_application(window, tmp_path, monkeypatch):
    app = tmp_path / "软件 目录"
    (app / "_internal").mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(app / "pyCME.exe"))
    for kind in ("json", "h5", "csv"):
        target = app / "_internal" / f"结果.{kind}"
        with pytest.raises(ValueError, match="程序目录"):
            window.save_file(target, kind)
        assert not target.exists()
    window.save_file(tmp_path / "项目.json", "json")
    assert Project.load(tmp_path / "项目.json").model.mu.size == 7


def test_plots_follow_the_real_worker_and_invalid_input_is_localized(window):
    p = Project.load(EXAMPLE)
    actual = p.run()
    window.run_button.click()
    wait_until(lambda: window.status != "running")
    assert window.status == "completed", window.message.text()
    np.testing.assert_array_equal(window.result.amplitudes, actual.amplitudes)
    a = actual.amplitudes[-1]
    np.testing.assert_allclose(window.panels[0].curve.getData()[1], 20*np.log10(abs(a)), rtol=1e-13)
    window.scale.setCurrentIndex(window.scale.findData("linear"))
    x, y = window.panels[0].curve.getData()
    np.testing.assert_array_equal(x, p.model.mu)
    np.testing.assert_array_equal(y, spectrum(p.model, a).photons)
    wave = window.panels[1]
    x, y = wave.curve.getData()
    tau, field = reconstruct(p.model, a, size=len(x))
    np.testing.assert_array_equal(x, (np.arange(len(x))-len(x)//2)/len(x))
    assert wave.plot.getAxis("bottom").labelText == "θ/2π"
    assert wave.plot.viewRange()[0] == pytest.approx([-.5, .5])
    field = np.fft.fftshift(field)
    np.testing.assert_allclose(y, 4*abs(field)**2, rtol=1e-13)
    wave.wave_axis.setCurrentIndex(wave.wave_axis.findData("ps"))
    np.testing.assert_allclose(wave.curve.getData()[0], (tau-tau[len(tau)//2])*1e12, rtol=1e-11)
    np.testing.assert_array_equal(wave.curve.getData()[1], y)
    assert "|u|²" in wave.plot.getAxis("left").labelText
    wave.wave_unit.setCurrentIndex(wave.wave_unit.findData("envelope"))
    x, y = wave.curve.getData()
    np.testing.assert_allclose(y, abs(field)**2, rtol=1e-13)
    assert "|A|²" in wave.plot.getAxis("left").labelText
    assert " W" not in wave.info.text()
    wave.wave_unit.setCurrentIndex(wave.wave_unit.findData("watts"))
    from scipy.constants import hbar
    np.testing.assert_allclose(wave.curve.getData()[1], abs(field)**2*hbar*1000*10/(2*np.pi),
                               rtol=1e-13)
    assert " W" in wave.info.text() and "W" in wave.plot.getAxis("left").labelText
    assert not window.pending.isVisible()
    window.edits["sample_every"].setText("-1")
    window.run_button.click()
    assert window.status == "failed"
    assert "sample_every" in window.message.text()
    assert not window.worker.isRunning()


def test_desktop_exports_use_the_start_snapshot_even_after_further_edits(window, tmp_path, edit_nodes):
    from pycme.archive import load_result

    edit_nodes(window.editor, [(0, "DELTA", .45 / (2*np.pi*1e6))])
    case = tmp_path / "新 项目.json"
    window.save_file(case, "json")
    window.load_project(case)
    window.run_button.click()
    wait_until(lambda: window.status != "running")
    assert window.status == "completed"
    edit_nodes(window.editor, [(0, "DELTA", .9 / (2*np.pi*1e6))])
    output = tmp_path / "有 空格.h5"
    window.save_file(output, "h5")
    project, actual = load_result(output)
    assert project.model.detuning == .45
    np.testing.assert_array_equal(Project.load(case).run().amplitudes, actual.amplitudes)
    csv = tmp_path / "仿真.csv"
    window.save_file(csv, "csv")
    assert len(csv.read_text(encoding="utf-8-sig").splitlines()) == 8


@pytest.mark.parametrize("close", [False, True])
def test_window_handles_events_and_stops_a_real_job_at_a_controlled_point(window, tmp_path, close):
    from threading import Event
    from pycme.archive import load_result

    entered, release, handled = Event(), Event(), Event()
    observed = []

    def checkpoint(done, total):
        observed.append((done, total))
        entered.set()
        release.wait(8)

    window.worker.progress.connect(checkpoint, QtCore.Qt.ConnectionType.DirectConnection)
    window.run_button.click()
    try:
        wait_until(entered.is_set)
        QtCore.QTimer.singleShot(0, handled.set)
        wait_until(handled.is_set)
        assert window.status == "running" and window.worker.isRunning()
        assert not window.run_button.isEnabled()
        window.set_language("en")
        assert "Running" in window.message.text()
        assert window.worker.isRunning() and not window.run_button.isEnabled()
        window.set_language("zh-CN")
        assert "计算" in window.message.text()
        assert window.cancel_button.isEnabled()
        if close:
            window.close()
        else:
            window.cancel_button.click()
        assert window.worker.isInterruptionRequested()
    finally:
        release.set()
    wait_until(lambda: window.status != "running")
    assert window.status == "cancelled" and not window.worker.isRunning()
    assert observed == [(2, 81)]
    if close:
        assert not window.isVisible()
    else:
        partial = tmp_path / "中止.h5"
        window.save_file(partial, "h5")
        p, result = load_result(partial)
        assert result.status == "cancelled"
        np.testing.assert_array_equal(result.amplitudes, p.run().amplitudes[:2])
        window.run_button.click()
        wait_until(lambda: window.status != "running")
        assert window.status == "completed"


def test_numerical_failure_reaches_the_window_without_losing_the_initial_state(window):
    window.edits["g0"].setText("1e200")
    window.run_button.click()
    wait_until(lambda: window.status != "running")
    assert window.status == "failed" and window.result.message
    assert window.result.time.size == 1
    assert not window.worker.isRunning()


@pytest.mark.parametrize("key,text", [
    ("sample_every", "1.1"), ("d2", "900"), ("kappa0", "[[0.2],0.2]"),
])
def test_editor_identifies_an_invalid_model_field(window, key, text):
    window.edits[key].setText(text)
    window.run_button.click()
    assert window.status == "failed" and key in window.message.text()


def test_long_loss_vectors_survive_a_desktop_round_trip(window):
    from pycme import CME

    m = CME(mu=np.arange(7000), omega0=1e9, d1=1e3, kappa0=[.1, .2]*3500, kappa_ex=0)
    window.editor.load(Project(m, np.zeros(7000), [0, 1]))
    p = window.editor.snapshot()
    np.testing.assert_array_equal(p.model.kappa0, m.kappa0)


def test_table_project_roundtrips_without_injecting_polynomial_controls(window):
    from pycme import CME

    table = "mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv\n0,0,1,1\n"
    p = Project(CME(mode_table_csv=table, omega0=100, d1=2), [1], [0, .1]).as_path()
    window.editor.load(p)
    assert window.edits["d2"].isReadOnly()
    assert window.editor.snapshot().to_json() == p.to_json()


def test_selecting_a_sample_updates_power_fields_and_export(window, tmp_path):
    import csv
    from pycme import CME, Scan, Perturbation
    from pycme.observables import cavity_energy

    m = CME(mu=[-1,0,1], omega0=100, d1=10, kappa0=1, kappa_ex=0, detuning=0)
    p = Project(m, Perturbation(seed=2, rms=.1, mu_min=-1, mu_max=1),
                [0,.2,.4,.6], scan=Scan(start_s=0, stop_s=.4, end_rad_s=2)).as_path()
    path = tmp_path / "扫描.json"
    p.save(path)
    window.load_project(path)
    window.run_button.click()
    wait_until(lambda: window.status != "running")
    assert window.status == "completed"
    panel = window.panels[2]
    x, y = panel.curve.getData()
    np.testing.assert_array_equal(x, p.time_s*1e6)
    np.testing.assert_allclose(y*(2*np.pi/m.d1), cavity_energy(m, p.run().amplitudes), rtol=1e-12)
    assert "W" in panel.plot.getAxis("left").labelText
    assert "μs" in panel.plot.getAxis("bottom").labelText
    assert "包络强度" in window.panels[1].wave_unit.currentText()
    assert window.panels[1].wave_unit.view().isRowHidden(0)
    window.sample_slider.setValue(1)
    window.scale.setCurrentIndex(window.scale.findData("linear"))
    _, photons = window.panels[0].curve.getData()
    np.testing.assert_allclose(photons, abs(p.run().amplitudes[1])**2)
    output = tmp_path / "一帧.csv"
    window.save_file(output, "csv")
    with output.open(encoding="utf-8-sig") as f:
        row = next(csv.DictReader(f))
    assert float(row["time_s"]) == pytest.approx(.2) and float(row["reference_rad_s"]) == 89


def test_power_axes_zoom_independently_or_share_one_scale(window, qt_app):
    from PySide6.QtGui import QWheelEvent
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    panel = window.panels[2]
    plot = panel.plot
    qt_app.processEvents()
    right = plot.getAxis("right")
    left = plot.getAxis("left")
    assert right.isVisible() and left.isVisible()
    assert right.linkedView() is panel.right.view
    assert panel.comb.getViewBox() is panel.right.view
    plot.setXRange(.1, .25, padding=0)
    np.testing.assert_allclose(panel.right.view.viewRange()[0], [.1, .25])

    def zoom(axis):
        pos = plot.mapFromScene(axis.mapToScene(axis.rect().center()))
        viewport = plot.viewport()
        wheel = QWheelEvent(pos, viewport.mapToGlobal(pos), QtCore.QPoint(), QtCore.QPoint(0, 120),
                            QtCore.Qt.NoButton, QtCore.Qt.NoModifier, QtCore.Qt.NoScrollPhase, False)
        qt_app.sendEvent(viewport, wheel)
        qt_app.processEvents()

    a, b = tuple(left.range), tuple(right.range)
    zoom(right)
    assert tuple(right.range) != b and tuple(left.range) == a
    b = tuple(right.range)
    zoom(left)
    assert tuple(right.range) == b and tuple(left.range) != a
    panel.reset.click()
    qt_app.processEvents()
    assert plot.getViewBox().autoRangeEnabled()[1] and panel.right.view.autoRangeEnabled()[1]
    panel.link_axes.click()
    assert right.linkedView() is plot.getViewBox()
    plot.setYRange(.02, .04, padding=0)
    np.testing.assert_array_equal(left.range, right.range)
    assert panel.comb.getViewBox() is plot.getViewBox()
    panel.slow.right.kind.setCurrentIndex(panel.slow.right.kind.findData("none"))
    assert not right.isVisible() and left.isVisible() and panel.link_axes.isHidden()
    panel.slow.right.kind.setCurrentIndex(panel.slow.right.kind.findData("detuning"))
    assert right.isVisible() and left.isVisible() and panel.link_axes.isHidden()
    assert right.linkedView() is panel.right.view
    panel.content.setCurrentIndex(panel.content.findData("spectrum"))
    assert right.linkedView() is panel.right.view
    np.testing.assert_allclose(right.range, [-.5, .5])
    assert len(panel.right.view.addedItems) == 1


def test_switching_to_through_port_shows_coherent_pump_and_weak_comb(window):
    from scipy.constants import hbar
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    result = window.result
    panel = window.panels[2]
    window.sample_slider.setValue(3)
    panel.content.setCurrentIndex(panel.content.findData("port"))
    m = window.project.model
    omega = m.omega0-m.detuning+m.mu*m.d1
    f = -np.sqrt(m.kappa_ex)*result.amplitudes
    f[:, m.pump_index] += np.sqrt(m.power/(hbar*(m.omega0-m.detuning)))
    watts = abs(f)**2*(hbar*omega)
    np.testing.assert_allclose(panel.curve.getData()[1], 1e3*watts.sum(axis=1), rtol=1e-12)
    np.testing.assert_allclose(panel.comb.getData()[1], 1e3*watts[:, m.mu != 0].sum(axis=1), rtol=1e-12)
    assert "mW" in panel.plot.getAxis("left").labelText
    assert panel.cursor.value() == result.time[3]*1e6
    panel.slow.left.kind.setCurrentIndex(panel.slow.left.kind.findData("through_comb"))
    panel.slow.right.kind.setCurrentIndex(panel.slow.right.kind.findData("none"))
    assert panel.curve.isVisible() and not panel.comb.isVisible()
    np.testing.assert_allclose(panel.curve.getData()[1], 1e3*watts[:, m.mu != 0].sum(axis=1), rtol=1e-12)
    assert window.result is result and not window.pending.isVisible()


def test_engineering_panel_preserves_source_and_converts_edits(window, edit_nodes):
    window.load_project("examples/fixed_power.json")
    edits = window.edits
    assert [float(edits[k].text()) for k in
            ("omega0", "d1", "d2", "g0", "kappa0", "kappa_ex")] == [193.5, 100, 24, 1, 100, 100]
    assert float(edits["step"].text()) == pytest.approx(7.9577471546)
    assert window.editor.snapshot().to_json() == window.editor.base.to_json()

    def modify(d):
        assert [float(d.table.item(i, d.DELTA).text()) for i in (0, 1)] == [-200, 310]
        assert float(d.table.item(0, d.POWER).text()) == pytest.approx(24.1678558476)
        d.table.item(0, d.POWER).setText("-1")
        assert d.error.text()
        d.table.item(0, d.POWER).setText("32")
        d.table.item(0, d.DELTA).setText("-50")
        d.phase.setText("1.1")
        d.phase.editingFinished.emit()
        assert d.error.text() and d.pump.phase == 0.
        d.phase.setText("0.25")
        d.phase.editingFinished.emit()

    p = edit_nodes(window.editor, modify)
    assert p.model.power == .032 and p.model.phase == np.pi/2
    assert p.model.detuning == pytest.approx(-np.pi*1e8)


def test_scan_editor_updates_and_restores_seed_ramp_and_observation_window(window, edit_nodes):
    path = Path("examples/fixed_power.json")
    original = Project.load(path)
    window.load_project(path)
    assert window.editor.snapshot().to_json() == original.to_json()
    window.edits["rms"].setText("0.02")
    end = 1e9 / (2*np.pi*1e6)
    changed = edit_nodes(window.editor, [(1, "DELTA", end), (1, "TIME", .12),
                                          (2, "DELTA", end), (2, "TIME", .3)])
    np.testing.assert_array_equal(changed.initial, 2*original.initial)
    assert changed.scan.end_rad_s == pytest.approx(1e9) and changed.scan.stop_s == 1.2e-7
    assert changed.program.end == 3e-7
    assert len(changed.time_s) == 1 + int(.3e-6 / original.sampling.interval)
    assert changed.time_s[-1] < changed.program.end < changed.time_s[-1] + changed.sampling.interval
    window.edits["seed"].setText("4")
    assert window.editor.snapshot().perturbation.seed == 4
    window.editor.reset_button.click()
    assert window.editor.snapshot().to_json() == original.to_json()


def test_log_spectrum_preserves_weak_modes_and_hides_only_zeros(window):
    window.scale.setCurrentIndex(1)
    x, y = window.panels[0].curve.getData()
    p = Project.load(EXAMPLE)
    active = p.initial != 0
    np.testing.assert_array_equal(x, p.model.mu[active])
    np.testing.assert_allclose(y, 20*np.log10(abs(p.initial[active])), atol=1e-12)
    window.run_button.click()
    wait_until(lambda: window.status != "running")
    window.sample_slider.setValue(0)
    np.testing.assert_array_equal(window.panels[0].curve.getData()[0], p.model.mu[active])
    window.scale.setCurrentIndex(0)
    np.testing.assert_array_equal(window.panels[0].curve.getData()[0], p.model.mu)


def test_unlabelled_scan_reports_hold_without_assuming_a_literature_source(window, tmp_path, edit_nodes):
    from pycme import CME, Scan

    m = CME(mu=[0,1], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=0)
    p = Project(m, [1,1], [0,.25,.5,.75,1], scan=Scan(start_s=0, stop_s=.5, end_rad_s=2)).as_path()
    case = tmp_path / "variant.json"
    p.save(case)
    window.load_project(case)
    window.run_button.click()
    wait_until(lambda: window.status != "running")
    assert window.status == "completed"
    assert not window.changed and not window.guide_info.isVisible()
    end = 3 / (2*np.pi*1e6)
    edit_nodes(window.editor, [(1, "DELTA", end), (2, "DELTA", end)])
    assert "3" in window.hold_text.text()
    hold = window.worker.hold
    assert hold.samples == 3 and hold.count_range == (1,1)
    assert hold.energy_span_j > 0 and hold.peak_span_w > 0 and hold.width_span_s < 1e-12
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    assert "输入光与扫频路径" in window.message.text()


def test_changing_only_rms_scales_loaded_older_numpy_perturbation(window):
    import json

    data = Project.load("examples/fixed_power.json").to_dict()
    data["initial"]["perturbation"]["numpy_version"] = "1.26.4"
    data["initial"]["real"][48] += .001
    p = Project.from_json(json.dumps(data))
    window.editor.load(p)
    window.edits["rms"].setText("0.02")
    np.testing.assert_array_equal(window.editor.snapshot().initial, p.initial*2)


def test_bundled_examples_load_from_a_foreign_directory_without_creating_outputs(window, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    menu = window.examples_button.menu()
    projects = [("孤子形成与消失", 97, 5), ("七模短时验证", 7, None), ("固定功率扫频", 97, 42)]
    for action, (title, modes, seed) in zip(menu.actions()[:3], projects, strict=True):
        assert action.text() == title
        action.trigger()
        assert window.editor.base.model.mu.size == modes
        if seed is not None:
            assert window.editor.base.perturbation.seed == seed
        assert window.status == "ready"
    assert not list(tmp_path.iterdir())


def test_literature_pair_reports_measured_growth_and_preserves_changed_inputs(window, tmp_path):
    actions = window.examples_button.menu().actions()
    group = next(a.menu() for a in actions if a.text().startswith("E01"))
    next(a for a in group.actions() if "增益" in a.text()).trigger()
    assert window.editor.snapshot().preset == "E01-pair-v1"
    assert "±8" in window.guide_info.text()
    assert window.guide_button.isVisible()
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    assert "实测 0.193985" in window.guide_info.text()
    window.editor.source.buttons["polynomial"].click()
    window.edits["d2"].setText(str(1e7 / (2*np.pi*1e6)))
    assert window.pending.isVisible()
    path = tmp_path / "改色散.json"
    window.save_file(path, "json")
    window.open_path(path)
    assert "d2" in window.guide_info.text()
    window.restore_preset(confirm=False)
    assert window.editor.snapshot().model.d2 != 10000000
    assert Project.load(path).model.d2 == 10000000


def test_noise_readings_export_and_guide_url(window, tmp_path, monkeypatch, guide_file):
    import csv
    from pycme.desktop import QtGui

    window.load_example("E01-noise-v1")
    monkeypatch.setattr("pycme.desktop.EXAMPLES", guide_file.parents[2])
    opened = []
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl", lambda url: opened.append(url) or True)
    window.guide_button.click()
    assert opened[0].fragment() == "run-E01-noise-v1"
    assert 'id="run-E01-noise-v1"' in Path(opened[0].toLocalFile()).read_text(encoding="utf-8")
    window.run_button.click()
    assert window.worker.wait(15000)
    wait_until(lambda: window.status != "running")
    assert window.status == "completed", window.message.text()
    for item in ("E01-noise-v1", "8 FSR", "T=49", "8, 16, 24"):
        assert item in window.guide_info.text()
    path = tmp_path / "复算.csv"
    window.save_file(path, "csv")
    with path.open(encoding="utf-8-sig") as stream:
        assert next(csv.DictReader(stream))["preset"] == "E01-noise-v1"


def test_opening_foundations_and_case_lessons_keeps_the_live_project(window, monkeypatch, guide_file, edit_nodes):
    from pycme.desktop import QtGui
    from pycme.literature import TITLES

    monkeypatch.setattr("pycme.desktop.EXAMPLES", guide_file.parents[2])
    opened = []
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl", lambda url: opened.append(url) or True)
    edit_nodes(window.editor, [(0, "DELTA", .45 / (2*np.pi*1e6))])
    project = window.editor.snapshot().to_json()
    menu = window.examples_button.menu()
    assert not any("教程" in a.text() for a in menu.actions())
    window.help_action.trigger()
    assert len(opened) == 1
    assert opened[-1].isLocalFile() and opened[-1].fragment() == "run-seven_modes"
    assert window.editor.snapshot().to_json() == project
    guide = Path(opened[-1].toLocalFile()).read_text(encoding="utf-8")
    for section in ("model", "units", "numerics", "observations", "replay", "evidence"):
        assert f'id="{section}"' in guide
    for n, name in enumerate(TITLES, start=2):
        window.load_example(name)
        window.guide_button.click()
        assert len(opened) == n
        assert opened[-1].toLocalFile() == opened[0].toLocalFile()
        assert opened[-1].fragment() == "run-" + name
        assert f'id="run-{name}"' in guide


def test_guide_matches_the_histogram_script(qt_app, guide_file):
    from PySide6.QtQml import QJSEngine
    from examples.guide.data.histograms import FIGURE_COUNTS, distribution

    guide = guide_file.read_text(encoding="utf-8")
    script = guide.split('<script id="frequencyCheck">')[1].split('</script>')[0]
    engine = QJSEngine()
    loaded = engine.evaluate(script)
    assert not loaded.isError(), loaded.toString()
    read = engine.globalObject().property("readDistribution")
    compare = engine.globalObject().property("comparisonRows")
    for peaks in ([0], [5, 5], [1, 1], [0, 1, 1, 5, 13], [8, 9, 10, 10, 22], [0]*9999+[1]):
        expected = distribution(peaks)
        result = read.call([str(expected.counts.tolist())])
        actual = result.toVariant()
        assert (actual["n"], actual["single"]) == (len(peaks), peaks.count(1))
        np.testing.assert_allclose(actual["interval"], expected.interval, rtol=0, atol=1e-11)
        assert actual["distance"] == pytest.approx(expected.distance, abs=1e-14)
        assert [r["k"] for r in actual["rows"]] == sorted(set(range(9)) | set(peaks))
        for row in actual["rows"]:
            assert row["count"] == expected.counts[row["k"]]
            assert row["cdf"] == expected.cdf[row["k"]]
        local = np.bincount(np.minimum(peaks, 9), minlength=10)
        paper = np.array([*FIGURE_COUNTS, 0])
        for cumulative in (False, True):
            plotted = compare.call([result, cumulative]).toVariant()
            assert [row["label"] for row in plotted] == [*map(str, range(9)), "≥9"]
            np.testing.assert_array_equal([row["local"] for row in plotted],
                                          (local.cumsum() if cumulative else local) / len(peaks))
            np.testing.assert_array_equal([row["paper"] for row in plotted],
                                          (paper.cumsum() if cumulative else paper) / 1000)
    for invalid in ("[0, 0]", "[10001]", "[-1, 2]", "[0.5]", "[true]", "null", "abc"):
        assert read.call([invalid]).isNull()


def test_guide_rk4_damping_matches_complex_propagation(qt_app, guide_file):
    from PySide6.QtQml import QJSEngine
    from pycme.jaramillo import D2, KAPPA

    guide = guide_file.read_text(encoding="utf-8")
    script = guide.split('<script id="linearResponse">')[1].split('</script>')[0]
    engine = QJSEngine()
    loaded = engine.evaluate(script)
    assert not loaded.isError(), loaded.toString()
    response = engine.globalObject().property("modeResponse")
    for level in range(7):
        steps = 1000*2**level
        for mu in (0, 13, 200, 256):
            z = (-KAPPA/2 - .5j*D2*mu**2)*2.5e-9/steps
            factor = 1 + z + z**2/2 + z**3/6 + z**4/24
            exact_ratio = factor**steps/np.exp(z*steps)
            result = response.call([mu, level]).toVariant()
            assert result["steps"] == steps
            assert result["gain"] == pytest.approx(abs(factor), abs=1e-14)
            assert result["ratio"] == pytest.approx(abs(exact_ratio), abs=2e-11)
            angle = steps*(np.angle(factor) - z.imag)
            assert result["phase"] == pytest.approx(angle, abs=2e-11)


def test_guide_preserves_gpu_time_slices_and_unknown_grid_points(qt_app, guide_file):
    import json
    import re
    from itertools import zip_longest

    from PySide6.QtQml import QJSEngine
    from examples.guide.data.histograms import distribution

    guide = guide_file.read_text(encoding="utf-8")
    engine = QJSEngine()

    def evaluate(script):
        result = engine.evaluate(script)
        assert not result.isError(), result.toString()
        return result.toVariant()

    def options(name):
        menu = guide.split(f'<select id="{name}">')[1].split('</select>')[0]
        return re.findall(r'<option value="([^"]+)">([^<]+)</option>', menu)

    # Supply the minimal DOM used by the actual event handlers, with the HTML defaults.
    initial = re.search(r'<input id="peakCounts"[^>]+value="([^"]+)"', guide)[1]
    fields = {key: {} for key in re.findall(r'\bid="([^"]+)"', guide)}
    fields["peakCounts"] = dict(value=initial, defaultValue=initial)
    for key in ("data-histograms", "data-atlas"):
        fields[key] = dict(textContent=guide.split(f'id="{key}">')[1].split("</script>")[0])
    fields["cutDelta"] = dict(value=options("cutDelta")[0][0])
    evaluate("var controls = " + json.dumps(fields) + """
        controls.peakCounts.setAttribute = function(k,v) {this[k] = v}
        var document = {getElementById: id => controls[id]}
    """)
    for name in ("frequencyCheck", "gpuObservations"):
        script = guide.split(f'<script id="{name}">')[1].split('</script>')[0]
        evaluate(script)

    menu = options("gpuTime")
    assert [label.split()[0] for value, label in menu] == ["2.00", "1.825", "1.65", "1.475", "1.30"]
    final = [0, 10, 46, 125, 230, 312, 207, 63, 7]
    for (value, label), changed in zip(menu, [0, 31, 71, 134, 227], strict=True):
        evaluate(f'controls.gpuTime.value = "{value}"; controls.loadCounts.onclick()')
        origin, raw, readout = evaluate(
            "[controls.countOrigin.textContent, controls.peakCounts.value, controls.countReadout.textContent]")
        counts = json.loads(raw)
        assert "GPU" in origin and label.split()[0]+" µs" in origin
        assert sum(counts) == 1000
        # One changed seed can remove and add at most one count.
        movement = sum(abs(a-b) for a, b in zip_longest(counts, final, fillvalue=0))
        assert movement <= 2*changed
        if changed:
            assert f"有 {changed} 条计数不同" in origin
        else:
            assert counts == final and "末态主对照" in origin
        observed = distribution(np.repeat(np.arange(len(counts)), counts))
        assert f"D = {observed.distance:.5f}" in readout
    assert counts == [0, 2, 21, 72, 169, 319, 278, 117, 21, 1]
    evaluate("controls.peakCounts.value='[]'; controls.peakCounts.oninput()")
    assert evaluate("controls.countTable.hidden") and "手动" in evaluate("controls.countOrigin.textContent")
    evaluate("controls.resetCounts.onclick()")
    assert "CPU" in evaluate("controls.countOrigin.textContent")
    assert evaluate("controls.peakCounts.value") == initial and not evaluate("controls.countTable.hidden")

    # Each unknown interval belongs to a specific transition on a specific cut.
    cases = {
        0: [("CW→SMI", 1.96875, 2.625, 0), ("SMI→UMI", None, None, 0)],
        2.5: [("CW→SCS", 1.96875, 2.625, 0), ("SCS→SMI", 2.625, 3.28125, 0),
              ("SMI→UMI", 3.9375, 6.5625, 3)],
        3.9: [("CW→SCS", 3.9375, 4.59375, 0), ("SCS→UCS", 5.25, 8.53125, 4),
              ("UCS→UMI", 8.53125, 10.5, 2)],
        4.8: [("CW→SCS", 5.25, 5.90625, 0), ("SCS→UCS", 7.21875, 8.53125, 1)],
    }
    cuts = options("cutDelta")
    assert [float(label) for _, label in cuts] == list(cases)
    total = 0
    for value, label in cuts:
        evaluate(f'controls.cutDelta.value = "{value}"; controls.cutDelta.onchange()')
        rows = evaluate("controls.cutResults.innerHTML").split('<div class="cut">')[1:]
        total += len(rows)
        for row, (transition, low, high, missing) in zip(rows, cases[float(label)], strict=True):
            assert f"<b>{transition}</b>" in row
            match = re.search(r"GPU 取样\s*([\d.]+)–([\d.]+)", row)
            if low is None:
                assert match is None and "没有观察到" in row
                continue
            assert match and tuple(map(float, match.groups())) == (low, high)
            assert 0 < low < high <= 10.5 and high-low == (missing + 1)*10.5/16
            if missing:
                assert f"中间 {missing} 个未定点" in row and 'class="gap"' in row
            else:
                assert "相邻两点" in row and 'class="local"' in row
    assert total == 10


def comparison_fields(window):
    window.compare_action.trigger()
    panel = QtWidgets.QApplication.activeModalWidget()
    assert panel and panel.isVisible()
    layout = panel.layout()
    fields = {"标题": layout.itemAtPosition(0, 0).widget().text(),
              "说明": layout.itemAtPosition(3, 0).widget().text()}
    for frame in panel.findChildren(QtWidgets.QFrame, "panel"):
        heading, content = frame.findChildren(QtWidgets.QLabel)
        fields[heading.text()] = content.text()
    panel.close()
    return fields


def test_references_keep_the_published_target_separate_from_each_run(window, edit_nodes):
    from pycme.literature import TITLES

    assert not window.compare_action.isVisible()
    for preset in TITLES:
        window.load_example(preset)
        initial = window.editor.snapshot().to_json()
        fields = comparison_fields(window)
        assert preset in fields["标题"] and "尚未计算" in fields["本次输出"]
        assert fields["文献目标"] and fields["解析预期"] and "CPU" in fields["本地基准"]
        both_devices = preset in ("E02-rk4-v1", "E03-ramp-v1") or preset[:3] in (
            "E06", "E07", "E08", "E09", "E10", "E11", "E12")
        assert ("GPU" in fields["本地基准"].splitlines()[0]) == both_devices, preset
        assert window.editor.snapshot().to_json() == initial
    window.load_example("E05-x10d10-v1")
    point = comparison_fields(window)
    assert "1.695" in point["文献目标"] and "1.693" in point["本地基准"]
    assert "1.763" in point["解析预期"]
    window.load_example("E01-pair-v1")
    window.run_button.click()
    assert not window.compare_action.isEnabled()
    wait_until(lambda: window.status == "completed")
    original = comparison_fields(window)
    assert "实测 0.193985" in original["本次输出"]
    assert "CPU" in original["本次输出"]
    window.backend.setCurrentIndex(window.backend.findData("cuda"))
    switching = comparison_fields(window)
    assert "计算后端" in switching["说明"] and "尚未重算" in switching["说明"]
    assert switching["本次输出"] == original["本次输出"]
    window.backend.setCurrentIndex(window.backend.findData("cpu"))
    window.editor.source.buttons["polynomial"].click()
    window.edits["d2"].setText(str(1e7 / (2*np.pi*1e6)))
    pending = comparison_fields(window)
    assert "上次运行" in pending["说明"] and "d2" in pending["说明"]
    assert pending["本次输出"] == original["本次输出"]
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    changed = comparison_fields(window)
    assert "探索" in changed["本次输出"] and "d2" in changed["本次输出"]
    assert "0.193984924528" in changed["解析预期"]
    assert "实测 -0.146372" in changed["本次输出"]
    for heading in ("文献目标", "解析预期", "本地基准"):
        assert original[heading] == changed[heading]
    edit_nodes(window.editor, [(0, "POWER", .02)])
    pending = comparison_fields(window)
    assert pending["本次输出"] == changed["本次输出"]
    assert "输入光与扫频路径" in pending["说明"] and "d2" not in pending["说明"]
    window.edits["sample_every"].setText("-1")
    window.run_button.click()
    failed = comparison_fields(window)
    assert "失败" in failed["本次输出"] and "实测" not in failed["本次输出"]
    assert "上次运行" in failed["说明"]
    window.restore_preset(confirm=False)
    assert "尚未计算" in comparison_fields(window)["本次输出"]


def test_power_step_comparison_tracks_the_frame_not_the_last_sample(window):
    window.load_example("E02-ramp-v1")
    assert "CPU" in window.guide_info.text() and "DOP853" in window.guide_info.text()
    window.run_button.click()
    assert window.worker.wait(30000)
    wait_until(lambda: window.status == "completed")
    for frame, delta, intensity, peaks in [(721, "23.75", "3.0163", 7), (769, "26.00", "1.908", 4)]:
        window.sample_slider.setValue(frame-1)
        text = comparison_fields(window)["本次输出"]
        assert f"第 {frame} 帧" in text and f"ζ₀ = {delta}" in text
        assert f"平均强度 {intensity}" in text and f"半高峰区 {peaks}" in text


def test_rk4_steps_use_the_selected_frame_and_survive_archive_round_trip(window, tmp_path):
    from pycme.archive import save_result
    from pycme.observables import pulse_metrics

    window.presets["E02-rk4-v1"].trigger()
    assert window.editor.snapshot().preset == "E02-rk4-v1"
    assert "RK4" in window.guide_info.text()
    window.run_button.click()
    assert window.worker.wait(60000)
    wait_until(lambda: window.status == "completed")
    assert not window.changed and window.result.steps == 50000
    assert window.result.runtime["backend"] == "cpu"
    path = tmp_path/"台阶 RK4.h5"
    save_result(path, window.project, window.result)
    window.load_example("E02-ramp-v1")
    window.load_project(path)
    for frame in (913, 961):
        window.sample_slider.setValue(frame-1)
        count = pulse_metrics(window.project.model, window.result.amplitudes[frame-1]).count
        readout = comparison_fields(window)
        assert "E02-rk4-v1" in readout["标题"]
        assert f"第 {frame} 帧 · 半高峰区 {count}" in readout["本次输出"]
        assert f"第 {frame} 帧" in window.guide_info.text()


def test_incomplete_and_invalid_trajectories_have_no_final_measurement(window):
    window.load_example("E03-ramp-v1")
    window.run_button.click()
    window.cancel_button.click()
    wait_until(lambda: window.status == "cancelled")
    text = comparison_fields(window)["本次输出"]
    assert "取消" in text and "末帧半高峰区" not in text
    window.edits["sample_every"].setText("-1")
    window.run_button.click()
    assert window.status == "failed"
    assert "暂无可对照的结果" in comparison_fields(window)["本次输出"]


def test_source_guide_build_is_explicit_and_preserves_target(window, tmp_path, monkeypatch):
    from pycme import desktop

    examples = tmp_path / "examples"
    folder = examples / "guide" / "zh"
    folder.mkdir(parents=True)
    (folder / "book.json").write_bytes(b"{}")
    builder = tmp_path / "tools/guide/build.mjs"
    builder.parent.mkdir(parents=True)
    builder.write_text(
        "import fs from 'node:fs'; fs.writeFileSync('examples/guide/zh/index.html','fresh');",
        encoding="utf-8")
    monkeypatch.setattr(desktop, "EXAMPLES", examples)
    opened = []
    monkeypatch.setattr(desktop.QtGui.QDesktopServices, "openUrl",
                        lambda url: opened.append(url.fragment()) or True)
    monkeypatch.setattr(window, "confirm_guide_build", lambda reason: False)
    window.open_guide(section="E02")
    index = folder / "index.html"
    assert not index.exists() and not opened
    monkeypatch.setattr(window, "confirm_guide_build", lambda reason: True)
    window.open_guide(section="E02")
    wait_until(lambda: opened == ["E02"])
    assert index.read_bytes() == b"fresh"
    index.write_bytes(b"stale")
    os.utime(index, ns=(1_000_000_000, 1_000_000_000))
    builder.write_text("process.exit(1)", encoding="utf-8")
    window.open_guide(section="E03")
    wait_until(lambda: "构建失败" in window.statusBar().currentMessage())
    assert opened == ["E02"] and index.read_bytes() == b"stale"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    window.open_guide(section="E04")
    assert opened == ["E02", "E04"]


def test_close_cancels_a_slow_guide_build_and_running_solver(window, tmp_path, monkeypatch):
    from threading import Event
    from pycme import desktop

    examples = tmp_path / "examples"
    (examples / "guide").mkdir(parents=True)
    builder = tmp_path / "tools/guide/build.mjs"
    builder.parent.mkdir(parents=True)
    builder.write_text("setInterval(() => {}, 1000);", encoding="utf-8")
    monkeypatch.setattr(desktop, "EXAMPLES", examples)
    opened = []
    monkeypatch.setattr(desktop.QtGui.QDesktopServices, "openUrl",
                        lambda url: opened.append(url.fragment()) or True)
    entered, release = Event(), Event()

    def checkpoint(done, total):
        entered.set()
        release.wait(8)

    window.worker.progress.connect(checkpoint, QtCore.Qt.ConnectionType.DirectConnection)
    window.run_button.click()
    try:
        wait_until(entered.is_set)
        original = window.message.text()
        window.open_guide(section="E02", rebuild=True)
        wait_until(lambda: window.guide_job and window.guide_job.state() == QtCore.QProcess.Running)
        print("Guide subprocess", window.guide_job.processId())
        assert window.message.text() == original
        window.close()
        assert window.worker.isInterruptionRequested()
    finally:
        release.set()
        if window.guide_job and not window.worker.isInterruptionRequested():
            window.guide_job.kill()
    # A finished process posts the close event. The process exiting alone
    # cannot tell us whether the window handled it.
    wait_until(lambda: window.guide_job is None and not window.worker.isRunning()
               and not window.isVisible())
    assert not window.isVisible() and not opened
    assert window.status == "cancelled"


def test_uncalibrated_output_uses_optional_eta_without_reintegrating(window):
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, stop=.02, finish=.03, samples=7, phase=.31).as_path()
    window.display_project(p, title="新建归一化工程")
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    panel = window.panels[2]
    window.sample_slider.setValue(3)
    result = window.result
    assert window.eta_edit.isVisible() and not window.eta_edit.text()
    panel.content.setCurrentIndex(panel.content.findData("port"))
    assert "η" in panel.info.text() and panel.series is None
    assert "W" not in panel.plot.getAxis("left").labelText
    window.eta_edit.setText("0.25")
    comb = panel.comb.getData()[1].copy()
    assert np.all(comb > 0) and panel.series is not None
    panel.plot.setXRange(.01, .02, padding=0)
    window.eta_edit.setText("0.5")
    np.testing.assert_allclose(panel.comb.getData()[1], 4*comb, rtol=1e-12)
    np.testing.assert_allclose(panel.plot.viewRange()[0], [.01, .02])
    assert window.result is result and window.sample_slider.value() == 3
    assert not window.worker.isRunning() and not window.pending.isVisible()
    assert "α" in window.sample_info.text()
    window.eta_edit.setText("1e-")
    assert panel.series is None and panel.curve.getData()[0] is None
    window.set_language("en")
    assert window.eta_edit.text() == "1e-" and "η" in panel.info.text()
    window.eta_edit.clear()
    window.set_language("zh-CN")
    window.load_project(EXAMPLE)
    assert not window.eta_edit.isVisible()


def test_rerun_shows_one_new_initial_field_even_if_backend_rejects_it(window, monkeypatch):
    from threading import Event
    from pycme.normalized import normalized_project, scales

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6).as_path()
    window.display_project(p, title="test")
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    window.edits["seed"].setText("43")
    snapshot = window.editor.snapshot()
    assert not np.array_equal(snapshot.initial, p.initial)
    expected = 20*np.log10(abs(snapshot.initial) * scales(snapshot.model)[1])
    release = Event()

    def unavailable(*args, **kwargs):
        release.wait(5)
        raise ValueError("no device")

    monkeypatch.setattr("pycme.desktop.run_project", unavailable)
    first, second, slow = window.panels
    window.run_button.click()
    try:
        assert window.status == "running" and not window.sample_slider.isVisible()
        second.content.setCurrentIndex(second.content.findData("spectrum"))
        for panel in (first, second):
            np.testing.assert_allclose(panel.curve.getData()[1], expected, rtol=1e-13)
        window.set_language("en")
        np.testing.assert_allclose(first.curve.getData()[1], expected, rtol=1e-13)
        assert slow.times is None and slow.series is None
    finally:
        release.set()
        wait_until(lambda: window.status != "running")
        window.set_language("zh-CN")
    assert window.result is None and window.status == "failed"
    assert not window.h5_action.isEnabled()
    np.testing.assert_allclose(second.curve.getData()[1], expected, rtol=1e-13)


def test_port_series_follows_device_draft_and_is_released_on_load(window):
    panel = window.panels[-1]
    panel.content.setCurrentIndex(panel.content.findData("port"))
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    series, times = panel.series, panel.times
    window.switch_system(True)
    assert window.traces is None and window.result is None
    window.switch_system(False)
    panel = window.panels[-1]
    np.testing.assert_array_equal(panel.series, series)
    np.testing.assert_array_equal(panel.times, times)
    window.load_project(EXAMPLE)
    assert window.result is None and window.worker.result is None and window.traces is None
    assert panel.series is None and panel.times is None


def test_one_sample_prefix_has_power_markers_and_no_stale_hold(window, tmp_path):
    from pycme.archive import save_result
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6).as_path()
    path = tmp_path / "单帧.h5"
    save_result(path, p, p.run(cancelled=lambda: True))
    window.load_project(path)
    power = window.panels[-1]
    assert window.status == "cancelled" and not window.hold_text.text()
    for line in (power.curve, power.comb):
        assert line.scatter.isVisible() and len(line.scatter.points()) == 1
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    assert "峰区" in window.hold_text.text()
    assert len(power.curve.scatter.points()) == len(power.comb.scatter.points()) == len(p.time_s)
    window.load_project(path)
    assert not window.hold_text.text() and power.comb.scatter.isVisible()


def test_reopened_scan_recovers_hold_without_reintegrating_or_changing_frame(window, tmp_path, monkeypatch):
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=11).as_path()
    window.display_project(p, title="test")
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    expected = window.hold_text.text()
    assert "峰区" in expected
    window.panels[-1].remove.click()
    window.panels[-1].remove.click()
    path = tmp_path / "扫频.h5"
    window.save_file(path, "h5")
    monkeypatch.setattr("pycme.desktop.run_project", lambda *a, **k: pytest.fail("reran solver"))
    window.load_project(path)
    window.sample_slider.setValue(3)
    wait_until(lambda: window.hold_text.isVisible() and window.hold_text.text() == expected, 2000)
    assert window.sample_slider.value() == 3 and len(window.panels) == 1
    window.set_language("en")
    assert "Hold" in window.hold_text.text()
    window.set_language("zh-CN")


def test_switching_project_abandons_old_hold_summary(window, tmp_path, monkeypatch, qt_app):
    from threading import Event
    from pycme.archive import save_result
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, stop=.02, finish=.05, samples=11).as_path()
    path = tmp_path / "重新载入.h5"
    save_result(path, p, p.run())
    started, stopped = Event(), Event()

    def read_saved_field(project, result, *, cancelled):
        started.set()
        for _ in range(200):
            if cancelled():
                stopped.set()
                return
            stopped.wait(.005)
        raise TimeoutError("abandoned hold summary kept running")

    monkeypatch.setattr("pycme.desktop.hold_statistics", read_saved_field)
    window.load_project(path)
    wait_until(started.is_set)
    window.sample_slider.setValue(2)
    assert "3 / 11" in window.sample_info.text()
    window.load_project(EXAMPLE)
    qt_app.processEvents()
    assert stopped.is_set() and window.status == "ready"
    assert window.result is None and not window.hold_text.text()


def test_discard_eta_while_stopping_does_not_prompt_again_on_prefix(window, monkeypatch):
    from threading import Event
    from pycme.normalized import normalized_project

    window.display_project(normalized_project(modes=7, stop=.02, finish=.05, samples=11), title="test")
    window.eta_edit.setText("0.4")
    box = QtWidgets.QMessageBox
    prompts = []
    monkeypatch.setattr(box, "question", lambda *args: prompts.append(args[2]) or box.Discard)
    entered, release = Event(), Event()

    def checkpoint(*args):
        entered.set()
        release.wait(5)

    window.worker.progress.connect(checkpoint, QtCore.Qt.ConnectionType.DirectConnection)
    window.run_button.click()
    try:
        wait_until(entered.is_set)
        window.close()
    finally:
        release.set()
    wait_until(lambda: not window.isVisible())
    assert len(prompts) == 1 and "η" in prompts[0]


def test_replacing_or_removing_panels_does_not_own_the_timeline_or_hold(window):
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, stop=.02, finish=.05, samples=11).as_path()
    window.display_project(p, title="新建归一化工程")
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    old_hold = window.hold_text.text()
    assert "峰区" in old_hold
    assert len(window.panels) == 3 and not window.add_plot.isEnabled()
    window.panels[-1].remove.click()
    window.panels[-1].remove.click()
    assert len(window.panels) == 1 and not window.panels[0].remove.isEnabled()
    window.sample_slider.setValue(3)
    assert "4 / 11" in window.sample_info.text() and window.hold_text.text() == old_hold
    window.set_language("en")
    assert "Hold" in window.hold_text.text() and window.sample_slider.isVisible()
    first = window.panels[0]
    first.content.setCurrentIndex(first.content.findData("cavity"))
    assert window.frequency is None and not window.frequency_menu.isEnabled()
    window.add_plot.click()
    window.add_plot.click()
    assert len(window.panels) == 3
    for panel in window.panels:
        panel.content.setCurrentIndex(panel.content.findData("cavity"))
    assert window.frequency is None
    window.sample_slider.setValue(5)
    assert all(panel.cursor.value() == pytest.approx(.025) for panel in window.panels)
    for panel in window.panels:
        left, right = panel.slow.marks
        assert set(panel.plot.listDataItems()) == {panel.curve, left}
        assert panel.right.view.addedItems == [panel.comb]
        assert right.getViewBox() is panel.right.view
        assert left.getData()[0][0] == right.getData()[0][0] == panel.times[5]
    marker = window.panels[1].slow.marks[1]
    window.panels[1].content.setCurrentIndex(window.panels[1].content.findData("wave"))
    assert marker.scene() is None
    assert len(window.panels[1].plot.listDataItems()) == 1
    assert not window.panels[1].right.view.addedItems
    assert first.info.text() and window.sample_slider.value() == 5
    window.set_language("zh-CN")


def test_small_english_workspace_keeps_units_on_each_visible_axis(window):
    window.resize(1000, 680)
    window.set_language("en")
    try:
        window.run_button.click()
        wait_until(lambda: window.status == "completed")
        last = window.panels[-1]
        last.content.setCurrentIndex(last.content.findData("port"))
        QtTest.QTest.qWait(100)
        for panel in window.panels:
            axis = panel.plot.getAxis("left")
            assert axis.label.sceneBoundingRect().height() <= axis.geometry().height(), axis.labelText
            for box in (panel.content, panel.scale, panel.frequency, panel.wave_unit,
                        panel.slow.left.kind, panel.slow.right.kind, panel.slow.x):
                if box.isVisible():
                    style = QtWidgets.QStyle
                    option = QtWidgets.QStyleOptionComboBox()
                    box.initStyleOption(option)
                    area = box.style().subControlRect(style.CC_ComboBox, option, style.SC_ComboBoxEditField, box)
                    assert box.fontMetrics().horizontalAdvance(box.currentText()) <= area.width(), box.currentText()
        assert "mW" in last.plot.getAxis("left").labelText
        assert "μs" in last.plot.getAxis("bottom").labelText
        assert window.panels[1].plot.getAxis("bottom").labelText == "θ/2π"
    finally:
        window.set_language("zh-CN")


def test_analysis_changes_are_saved_independently_of_unsolved_edits(window, tmp_path, monkeypatch, edit_nodes):
    from pycme.archive import load_result
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6).as_path()
    window.display_project(p, title="新建归一化工程")
    window.run_button.click()
    wait_until(lambda: window.status == "completed")
    result = window.result
    window.eta_edit.setText(".25")
    assert "未保存" in window.eta_notice.text()
    assert not window.dirty and not window.pending.isVisible()
    assert not window.worker.isRunning()
    box = QtWidgets.QMessageBox
    with monkeypatch.context() as patch:
        patch.setattr(box, "question", lambda *args: box.Cancel)
        assert not window.open_path(EXAMPLE)
        assert window.result is result and window.eta_edit.text() == ".25"
    project_file = tmp_path / "独立 工程.json"
    window.save_file(project_file, "json")
    assert Project.load(project_file).postprocess_eta == .25 and not window.eta_notice.text()
    window.eta_edit.setText(".5")
    window.set_language("en")
    assert "unsaved" in window.eta_notice.text().lower()
    edit_nodes(window.editor, [(0, "POWER", 4)])
    assert window.dirty and window.pending.isVisible()
    archive = tmp_path / "上次 结果.h5"
    window.save_file(archive, "h5")
    q, reloaded = load_result(archive)
    assert window.dirty and window.pending.isVisible() and not window.eta_notice.text()
    assert q.postprocess_eta == .5 and reloaded.project_json == result.project_json == p.to_json()
    np.testing.assert_array_equal(reloaded.amplitudes, result.amplitudes)
    changed = tmp_path / "新工程.json"
    window.save_file(changed, "json")
    assert Project.load(changed).to_json() != p.to_json()
    assert Project.load(changed).postprocess_eta == .5
    assert not window.dirty and window.result is result and window.pending.isVisible()
    window.load_project(project_file)
    assert window.eta_value() == .25 and not window.eta_notice.text()
    window.load_project(archive)
    assert window.eta_value() == .5 and not window.eta_notice.text()
    panel = window.panels[2]
    panel.content.setCurrentIndex(panel.content.findData("port"))
    assert panel.series is not None
    window.eta_edit.setText("1e-")
    for kind in ("h5", "json"):
        with pytest.raises(ValueError, match="η"):
            window.save_file(tmp_path / f"invalid.{kind}", kind)
    assert window.result.project_json == result.project_json
    window.eta_edit.clear()
    assert "unsaved" in window.eta_notice.text().lower() and panel.series is None
    missing = tmp_path / "无假定.h5"
    window.save_file(missing, "h5")
    window.eta_edit.setText("0.25")
    window.load_project(missing)
    assert window.eta_edit.text() == "" and panel.series is None
    window.set_language("zh-CN")


def test_book_build_ignores_generated_index_and_detects_changed_script_or_data(tmp_path):
    from pycme.desktop import guide_build_reason
    guide = tmp_path/"examples"/"guide"
    page = guide/"zh"/"index.html"
    page.parent.mkdir(parents=True)
    page.write_text("book")
    os.utime(page, (100, 100))
    (guide/"script-index.json").write_text("{}")
    assert not guide_build_reason(page)
    for name in ("scripts/one.py", "data/reproduction/one.csv"):
        source = guide/name
        source.parent.mkdir(parents=True)
        source.write_text("data")
        assert guide_build_reason(page)
        os.utime(source, (90, 90))
        assert not guide_build_reason(page)


def test_spectrum_references_the_first_driven_tooth_off_center(window):
    from dataclasses import replace

    base = Project.load(EXAMPLE)
    p = base.with_pumps([replace(base.pumps[0], mu=-1), replace(base.pumps[0], key=2, mu=2)])
    panel = window.panels[0]
    panel.scale.setCurrentIndex(panel.scale.findData("pump"))
    panel.relative_phase.setChecked(True)
    state = np.zeros(7, complex)
    state[p.model.mu == -1] = 2j
    state[p.model.mu == 2] = 1
    window.draw(p, state, 0., [panel])
    np.testing.assert_allclose(panel.curve.getData()[1], [0., -20*np.log10(2)])
    np.testing.assert_allclose(panel.phase_curve.getData()[1], [0., -.25])
    assert "μ = -1" in panel.info.text()
