"""End-to-end UI state around the three dark-comb case families."""
import numpy as np
import pytest

pytest.importorskip("PySide6")
from PySide6 import QtCore, QtWidgets

from pycme import Project, example
from pycme.desktop import Window, changed_fields
from pycme.literature import DARK_PRESETS
from pycme.workspace import Workspace


@pytest.fixture
def window(qt_app, monkeypatch):
    box = QtWidgets.QMessageBox
    monkeypatch.setattr(box, "question", lambda *args: box.Discard)
    page = Window("examples/seven_modes.json", language="zh-CN")
    page.show()
    qt_app.processEvents()
    yield page
    page.set_language("zh-CN", remember=False)
    page.close()
    page.deleteLater()
    qt_app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def test_all_presets_reopen_without_losing_switches_or_initial_fields(window):
    for key in sorted(DARK_PRESETS):
        window.load_example(key)
        p = example(key)
        assert window.editor.snapshot().to_json() == p.to_json()
        assert window.eta_value() == p.postprocess_eta
        assert not window.exploring
        assert window.editor.timeline.isVisible() == key.startswith("E07")
        assert window.guide_section() == key[:3]
        assert window.guide_button.text().endswith(key[:3])
        assert not window.editor.modes.isEnabled()
        if p.protocol is not None:
            for control in (window.system, window.default_action, window.grid_action,
                            window.hold_action, window.curve_out, window.editor.source):
                assert not control.isEnabled()
    window.load_example("E01-pair-v1")
    assert not window.editor.timeline.isVisible()
    assert window.editor.source.isEnabled() and window.system.isEnabled()


def test_only_e07_has_editable_cuts_and_survives_half_typed_language_switch(window):
    window.load_example("E07-one-v1")
    editor = window.editor
    table = editor.timeline
    base = editor.snapshot()
    assert table.cells[0][0].isReadOnly()
    assert not table.cells[0][1].isReadOnly()
    assert "μ=0" in table.headers[2].text()
    table.cells[2][3].setText("52")
    modified = editor.snapshot()
    assert modified.protocol.rows[-1].shifts_hz[-1] == (1, 52e6)
    assert window.exploring and changed_fields(modified, base) == ["分段时序"]
    assert not np.array_equal(modified.model_at(modified.time_s[-1]).dint,
                              base.model_at(base.time_s[-1]).dint)
    field = table.cells[2][0]
    field.setText("1e-")
    field.setCursorPosition(1)
    window.set_language("en", remember=False)
    assert field.text() == "1e-" and field.cursorPosition() == 1
    assert "bare" in table.note.text().lower()
    with pytest.raises(ValueError, match="3"):
        editor.snapshot()
    field.setText("0.12")
    moved = editor.snapshot()
    assert moved.protocol.rows[-1].start_s == pytest.approx(120.e-9, abs=1e-20)
    assert len(moved.time_s) == len(base.time_s)
    np.testing.assert_array_equal(moved.initial, base.initial)
    editor.edits["samples"].setText("20")
    p = editor.snapshot()
    assert len(p.requested_time_s) == 20 and len(p.time_s) == 22
    assert not np.any(np.isclose(p.time_s, 105e-9, rtol=1e-12, atol=0.))
    editor.load(p)
    assert editor.snapshot().same_calculation(p)
    editor.timeline.cells[2][0].setText("0.2")
    window.start()
    assert window.status == "failed" and not window.worker.isRunning()
    window.restore_preset(confirm=False)
    assert editor.snapshot().same_calculation(base)
    assert not window.exploring


def test_copied_case_has_its_own_unfinished_schedule(qt_app, tmp_path, monkeypatch):
    monkeypatch.setattr(QtWidgets.QMessageBox, "question", lambda *args: QtWidgets.QMessageBox.Discard)
    win = Workspace(config_path=tmp_path/"workspace.ini", language="zh-CN")
    win.show()
    try:
        p = win.add_document(example("E07-two-v1"))
        p.editor.timeline.cells[1][1].setText("82e")
        q = win.duplicate()
        assert q.editor.timeline.cells[1][1].text() == "82e"
        q.editor.timeline.cells[1][1].setText("820")
        assert q.exploring
        assert q.editor.snapshot().protocol.rows[1].detuning == pytest.approx(820e6*2*np.pi)
        assert p.editor.timeline.cells[1][1].text() == "82e"
        assert win.open_grid(q) is None
        q.restore_preset(confirm=False)
        assert not q.exploring
        assert p.editor.timeline.cells[1][1].text() == "82e"
    finally:
        for page in win.pages:
            page.dirty = False
        win.close()
        win.deleteLater()


def test_changed_eta_updates_only_selected_output_and_keeps_the_trajectory(window):
    p = example("E08-dark-v1")
    short = Project(p.model, p.initial, p.time_s[:3], normalized=True, preset=p.preset,
                    **p.solver).with_analysis_eta(1.)
    window.display_project(short)
    window.worker.result = short.run()
    window.show_result()
    before = window.result
    window.sample_slider.setValue(1)
    text = window.guide_info.text()
    assert "外效率" in text
    window.eta_edit.setText("0.5")
    assert window.exploring and window.guide_info.text() != text
    assert "零内损耗" in window.guide_info.text()
    assert window.result is before and window.sample_slider.value() == 1
    window.restore_preset(confirm=False)
    assert window.eta_value() == 1. and not window.exploring


def test_first_page_with_efficiency_and_restoring_a_saved_custom_eta(qt_app, monkeypatch):
    box = QtWidgets.QMessageBox
    monkeypatch.setattr(box, "question", lambda *args: box.Cancel)
    p = example("E08-dark-v1").with_analysis_eta(.8)
    page = Window(p, language="zh-CN")
    try:
        assert page.eta_value() == .8 and not page.eta_changed
        page.restore_preset(confirm=False)
        assert page.eta_value() == 1. and page.eta_changed
        assert not page.confirm_active()
    finally:
        page.dirty = page.eta_changed = False
        page.close()
        page.deleteLater()


def test_preflight_reports_each_bad_row_in_both_languages(window):
    from pycme.desktop import diagnostic

    window.load_example("E07-one-v1")
    window.editor.timeline.cells[-1][1].setText("300000")
    with pytest.raises(ValueError, match="segment 3") as raised:
        window.editor.snapshot()
    for language, phrase in [("zh-CN", "第 3 段"), ("en", "Segment 3")]:
        window.set_language(language)
        assert phrase in diagnostic(raised.value, window.project)


def test_tail_is_measured_once_off_the_gui_thread_and_recovered_on_open(window, qt_app, tmp_path):
    from pycme.dark import Tail, fronts

    p = fronts(4, finish=.3, samples=31)
    p.preset = "E06-w4-v1"
    window.display_project(p)
    window.start()
    for _ in range(200):
        qt_app.processEvents()
        if window.result is not None:
            break
        QtCore.QThread.msleep(5)
    assert isinstance(window.hold, Tail)
    assert window.worker.hold is window.hold
    path = tmp_path/"暗谷 末段.h5"
    window.save_file(path, "h5")
    window.load_project(path)
    for _ in range(200):
        qt_app.processEvents()
        if window.hold_reader is None:
            break
        QtCore.QThread.msleep(5)
    assert isinstance(window.hold, Tail)


def test_cached_power_traces_use_each_active_segment():
    from pycme.dark import fronts
    from pycme.observables import circulating_trace, through_power, relative_output
    from pycme.plots import SlowTraces

    p = example("E07-one-v1")
    from dataclasses import replace
    rows = tuple(replace(row, start_s=row.start_s/1000) for row in p.protocol.rows)
    q = Project(p.model, p.initial, np.linspace(0., 180.e-12, 10),
                protocol=replace(p.protocol, rows=rows), **p.solver)
    r = q.run()
    traces = SlowTraces(q, r)
    np.testing.assert_equal(traces.get("port", False).comb,
                            1e3*through_power(q, r.time, r.amplitudes).comb)
    np.testing.assert_equal(traces.get("cavity", False).total,
                            circulating_trace(q, r.time, r.amplitudes).total)
    p = fronts(2, modes=33, change="drive", step=.02, finish=35., samples=71)
    result = p.run()
    traces = SlowTraces(p, result)
    traces.set_eta(.6)
    expected = relative_output(p, result.amplitudes, .6, times=result.time)
    np.testing.assert_equal(traces.get("port", True).total, expected.total)
