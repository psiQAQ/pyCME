"""Analysis and local studies on real, isolated desktop pages."""
import os
from time import monotonic, sleep

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6 import QtCore, QtTest, QtWidgets as W

from pycme import Project, run_project
from pycme.archive import save_result
from pycme.breathers import yu
from pycme.normalized import scales
from pycme.workspace import Workspace


def wait_for(predicate, seconds=15):
    end = monotonic()+seconds
    while not predicate():
        W.QApplication.processEvents()
        assert monotonic() < end
        sleep(.005)


@pytest.fixture
def host(tmp_path, qt_app, monkeypatch):
    from pycme import messages
    from pycme.localization import install_language

    old = messages.language
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: W.QMessageBox.Discard)
    p = yu(modes=33, step=.002, finish=.4, samples=101).as_path()
    path = tmp_path/"结果.h5"
    save_result(path, p, run_project(p))
    window = Workspace(path, config_path=tmp_path/"settings.ini", language="zh-CN")
    window.show()
    qt_app.processEvents()
    yield window
    window.close()
    wait_for(lambda: not window.isVisible())
    window.deleteLater()
    qt_app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    install_language(old)


def test_analyze_retained_frames_and_mark_the_original_slider(host, qt_app):
    page = host.current
    original = page.result.amplitudes.copy()
    page.analysis_menu.aboutToShow.emit()
    page.analysis_actions["time"].trigger()
    dialog = page.analysis_dialog
    wait_for(lambda: dialog.report is not None)
    assert dialog.report.metrics["period"] is None
    assert dialog.isVisible()
    assert dialog.overview.geometry().bottom() < dialog.ranges.geometry().top()
    assert dialog.frame.geometry().bottom() < dialog.settings.height()
    dialog.interval.setRegion((.1, .3))
    dialog.band_a.setRegion((-9, -2))
    dialog.band_b.setRegion((2, 9))
    qt_app.processEvents()
    assert page.playback.slider.selection == (25, 75)
    dialog.apply_button.click()
    wait_for(lambda: dialog.report is not None and dialog.report.selection["first"] == 25)
    assert dialog.report.selection["bands"] == ((-9, -2), (2, 9))
    host.set_language("en")
    assert dialog.windowTitle().startswith("Trajectory")
    assert dialog.overview.geometry().bottom() < dialog.ranges.geometry().top()
    assert page.playback.slider.selection == (25, 75)
    page.sample_slider.setValue(32)
    assert dialog.frame.value() == 32
    dialog.close()
    assert page.playback.slider.selection is None
    assert np.array_equal(original, page.result.amplitudes)
    assert not page.dirty


def test_unavailable_temporal_tools_are_disabled_without_a_history(host):
    from pycme import example
    page = host.add_document(example("E11-b-v1"))
    page.analysis_menu.aboutToShow.emit()
    assert not page.analysis_actions["time"].isEnabled()
    assert "case" not in page.analysis_actions


def test_reopen_analysis_in_english_and_export_all_four_views(host, tmp_path, monkeypatch):
    page = host.current
    host.set_language("en")
    page.analysis_menu.aboutToShow.emit()
    assert page.analysis_menu.title() == "Analysis"
    page.analysis_actions["spectrum"].trigger()
    dialog = page.analysis_dialog
    wait_for(lambda: dialog.report is not None)
    source = dialog.report.source
    for index in range(4):
        dialog.tabs.setCurrentIndex(index)
        assert dialog.table.rowCount() >= 4
        assert dialog.plot.listDataItems()
        assert not any("一" <= c <= "鿿" for j in range(2) for i in range(dialog.table.rowCount())
                       for c in dialog.table.item(i, j).text())
    sidecar = tmp_path/"分析.json"
    csv = tmp_path/"读数.csv"
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", lambda *a, **kw: (str(sidecar), ""))
    dialog.json_button.click()
    assert sidecar.exists()
    dialog.frame.setValue(15)
    assert not dialog.csv_button.isEnabled()
    monkeypatch.setattr(W.QFileDialog, "getOpenFileName", lambda *a: (str(sidecar), ""))
    dialog.open_button.click()
    wait_for(lambda: dialog.csv_button.isEnabled())
    assert dialog.report.source == source
    assert dialog.frame.value() == 100
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", lambda *a, **kw: (str(csv), ""))
    dialog.csv_button.click()
    assert "metrics,period" in csv.read_text(encoding="utf-8-sig")
    dialog.close()
    assert page.analysis_dialog is None


def test_close_document_with_an_active_readout(host):
    from pycme import example
    page = host.current
    page.analysis_actions["time"].trigger()
    assert page.analysis_dialog.isVisible()
    host.add_document(example("E10-roll-v1"))
    host.remove_page(page)
    assert page.analysis_dialog is None


def test_closing_case_disposes_plot_menus_on_the_gui_thread(host, qt_app):
    """A retained Python graph reference must not leave live top-level QMenus."""
    import pyqtgraph as pg
    from shiboken6 import isValid

    page = host.open_lesson("E11-b-v1")
    graphs = page.findChildren(pg.PlotWidget)
    menus = [graph.getPlotItem().getMenu() for graph in graphs]
    assert menus and all(isValid(menu) for menu in menus)
    host.remove_page(page)
    qt_app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    assert not any(isValid(graph) for graph in graphs)
    assert not any(isValid(menu) for menu in menus)


def test_reopen_python_analysis_keeps_fractional_floor_and_disabled_bands(host, tmp_path):
    from pycme import analyze

    page = host.current
    page.analysis_actions["time"].trigger()
    dialog = page.analysis_dialog
    wait_for(lambda: dialog.report is not None)
    report = analyze(dialog.project, dialog.trajectory, first=13, last=73, frame=34,
                     bands=(), threshold_db=-27.625, far_window=(41, 81))
    path = tmp_path/"无谱带.json"
    report.save(path)
    dialog.apply(path)
    wait_for(lambda: dialog.csv_button.isEnabled())
    assert dialog.threshold.value() == -27.625
    assert dialog.selected_bands() == ()
    assert not dialog.include.isEnabled()
    assert not dialog.band_a.isVisible()
    host.set_language("en")
    dialog.apply()
    wait_for(lambda: dialog.csv_button.isEnabled())
    assert dialog.report.record() == report.record()
    dialog.band_analysis.click()
    assert dialog.band_a.isVisible() and dialog.include.isEnabled()
    assert dialog.selected_bands() == ((-5, -1), (1, 5))
    assert not dialog.csv_button.isEnabled()
    too_large = tmp_path/"oversize.json"
    analyze(dialog.project, dialog.trajectory, main_radius=2**31).save(too_large)
    dialog.apply(too_large)
    wait_for(lambda: dialog.open_button.isEnabled())
    assert "exceeds" in dialog.status.text()
    assert not dialog.csv_button.isEnabled()
    assert dialog.frame.value() == 34


@pytest.mark.parametrize("key,gpu", [("E11-b-v1", True), ("E12-weak-v1", False),
                                      ("E09-lucas90-v1", False), ("E12-herrminus-v1", True)])
def test_refinement_is_a_new_document_with_explicit_backend_limits(host, key, gpu):
    from pycme import example
    from pycme.cuda import validate

    source = host.open_lesson(key)
    original = source.editor.snapshot().to_json()
    refined = example(key, refined=True)
    if gpu:
        validate(refined)
    else:
        with pytest.raises(ValueError):
            validate(refined)
    target = host.add_document(refined)
    assert target is not source and target.exploring
    assert target.editor.snapshot().same_calculation(refined)
    assert source.editor.snapshot().to_json() == original
