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
    p = yu(modes=33, step=.002, finish=.4, samples=101)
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
    assert page.analysis_actions["case"].isEnabled()
    assert page.analysis_actions["case"].isVisible()
    ordinary = host.documents[0]
    ordinary.analysis_menu.aboutToShow.emit()
    assert not ordinary.analysis_actions["case"].isVisible()


def test_grid_snapshot_uses_its_own_pump_and_cannot_give_a_period(host, qt_app):
    from pycme import Trajectory
    from pycme.analysis_ui import AnalysisDialog
    from pycme.grid import GridSpec, GridPoint, GridResult, analysis_input
    page = host.current
    p = page.project.with_analysis_eta(.5)
    spec = GridSpec((4.,), (9.,), p.time_s[-1], 51, units="normalized")
    point = GridPoint(0, 0, "forward", 4., 9., None, None, 4., 9., spec.duration_s,
                      field=p.initial, status="completed")
    project, r = analysis_input(GridResult(p, spec, [point]), point)
    assert isinstance(r, Trajectory)
    dialog = AnalysisDialog(page, project, r, None, "space")
    dialog.show()
    wait_for(lambda: dialog.report is not None)
    assert dialog.report.metrics["alpha"] == pytest.approx(4.)
    assert dialog.report.metrics["x"] == pytest.approx(9.)
    assert dialog.report.metrics["period"] is None
    assert dialog.interval is None
    assert not dialog.tabs.isTabEnabled(0)
    assert dialog.report.metrics["eta"] == .5
    dialog.close()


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


def study_page(host, preset):
    from pycme import example
    from pycme.case_ui import open_study
    page = host.add_document(example(preset))
    page.analysis_menu.aboutToShow.emit()
    page.analysis_actions["case"].trigger()
    assert page.case_panel.isVisible()
    assert open_study(page) is page.case_panel
    return page, page.case_panel


@pytest.fixture
def short_studies(monkeypatch):
    from pycme import case_study, case_protocols
    from dataclasses import replace

    def quick(name, **options):
        changes = {"selection": dict(end=.1, sample=.01),
                   "alternating": dict(end=.1, sample=.01),
                   "map-b": dict(finish=.2, modes=33, samples=11)}
        return [replace(p, values={**p.values, **changes.get(name, {})})
                for p in case_protocols.experiments(name, **options)]
    monkeypatch.setattr(case_study, "experiments", quick)


def test_lesson_help_distinguishes_the_visible_report_from_the_next_study(
        host, tmp_path, short_studies, monkeypatch, qt_app):
    opened = []
    monkeypatch.setattr(host, "open_guide", lambda *, section, rebuild=False: opened.append(section))
    page = host.open_lesson("E10-study-selection")
    panel = page.case_panel
    panel.pairs.setValue(2)
    panel.submit_study(tmp_path / "两对")
    wait_for(lambda: not host.queue.busy(page))
    assert panel.report.status == "completed"
    panel.study.setCurrentIndex(panel.study.findData("alternating"))
    assert panel.report.name == "selection" and panel.study.currentData() == "alternating"
    host.activateWindow()
    for lang in ("zh-CN", "en"):
        host.set_language(lang)
        for control, target in ((panel.study, "alternating"), (panel.table, "selection")):
            control.setFocus()
            qt_app.processEvents()
            QtTest.QTest.keyClick(control, QtCore.Qt.Key_F1)
            QtTest.QTest.mouseClick(page.guide_button, QtCore.Qt.LeftButton)
            assert opened == ["run-E10-study-" + target] * 2
            opened.clear()
    panel.back.click()
    assert page.guide_section() == "run-E10-free-v1"


def test_paired_study_queued_cancelled_reopened_and_replayed(host, tmp_path, short_studies):
    page, panel = study_page(host, "E10-free-v1")
    assert panel.study.currentData() == "selection"
    assert panel.logicalDpiX() > 0 and callable(panel.metric)
    panel.mode.setCurrentIndex(1)
    assert panel.pairs.value() == 64
    panel.mode.setCurrentIndex(0)
    assert panel.pairs.value() == 3
    panel.pairs.setValue(2)
    panel.seed.setValue(50)
    original = page.editor.snapshot().to_json()
    host.queue.paused = True
    target = tmp_path/"两对"
    panel.submit_study(target)
    assert host.queue.waiting == [page]
    assert not panel.seed.isEnabled()
    host.set_language("en")
    assert panel.seed.value() == 50
    panel.cancel.click()
    assert not host.queue.waiting and not target.exists()
    assert panel.seed.isEnabled()
    host.queue.paused = False
    panel.submit_study(target)
    wait_for(lambda: not host.queue.busy(page))
    assert panel.report.status == "completed", page.message.text()
    assert panel.table.rowCount() == 4
    assert "95%" in panel.statistics.toPlainText()
    panel.table.selectRow(2)
    panel.replay.click()
    wait_for(lambda: not host.queue.busy(page))
    assert panel.trajectory.status == "completed"
    assert panel.playback.slider.maximum() == 10
    assert panel.fields.current is not None
    host.set_language("zh-CN")
    assert panel.table.currentRow() == 2
    assert panel.playback.slider.maximum() == 10
    assert page.result is None
    panel.back.click()
    assert page.splitter.isVisible() and page.run_button.isEnabled()
    assert page.editor.snapshot().to_json() == original
    reopened, other = study_page(host, "E10-roll-v1")
    other.read_folder(target)
    wait_for(lambda: not host.queue.busy(reopened))
    assert other.report.statistics == panel.report.statistics
    assert other.pairs.value() == 2 and other.seed.value() == 50


def test_alternating_local_probes_have_separate_readings_and_curves(host, tmp_path, short_studies):
    page, panel = study_page(host, "E10-train-v1")
    panel.study.setCurrentIndex(panel.study.findData("alternating"))
    panel.submit_study(tmp_path/"交替")
    wait_for(lambda: not host.queue.busy(page))
    assert panel.report.status == "completed", page.message.text()
    assert panel.table.rowCount() == 6
    host.set_language("en")
    headers = [panel.table.horizontalHeaderItem(i).text() for i in range(panel.table.columnCount())]
    assert "Local period" in headers and "Total span" in headers
    assert panel.table.item(5, headers.index("End T")).text() == "1200"
    for column in (0, headers.index("End T"), headers.index("F")):
        width = panel.table.fontMetrics().horizontalAdvance(panel.table.item(5, column).text())
        # The Windows 11 style draws rounded selection insets on both sides.
        assert panel.table.columnWidth(column) >= width + panel.table.fontMetrics().horizontalAdvance("00")
    panel.table.selectRow(5)
    panel.replay.click()
    wait_for(lambda: not host.queue.busy(page))
    assert panel.trajectory.status == "completed"
    panel.inspect()
    dialog = page.analysis_dialog
    wait_for(lambda: dialog.report is not None)
    assert dialog.series.model().item(3).isEnabled()
    assert dialog.series.currentIndex() == 3
    items = dialog.plot.listDataItems()
    assert len(items) == 2
    for item, key in zip(items, ("even", "odd")):
        np.testing.assert_array_equal(item.yData, dialog.report.traces[key])
    host.set_language("zh-CN")
    assert "固定角度" in dialog.series.currentText()
    dialog.close()


def test_shift_explorer_map_single_snapshot_and_longer_replay(host, tmp_path, short_studies):
    from pycme.shift import controls
    page, panel = study_page(host, "E11-b-v1")
    panel.s.setValue(-4.9)
    assert "0.42" in panel.delta_p.text()
    assert len(panel.dispersion.listDataItems()) == 2
    panel.create_button.click()
    created = host.current
    assert created is not page
    assert controls(created.editor.snapshot()).s == pytest.approx(-4.9)
    assert controls(page.editor.snapshot()).s == pytest.approx(-5.)
    host.tabs.setCurrentWidget(page)
    panel.study.setCurrentIndex(panel.study.findData("map-b"))
    panel.submit_study(tmp_path/"效率")
    wait_for(lambda: not host.queue.busy(page))
    assert panel.report.status == "completed", page.message.text()
    assert panel.layer.count() >= 5
    from pycme.case_ui import MapImage
    panel.layer.setCurrentIndex(4)
    qt_app = W.QApplication.instance()
    qt_app.processEvents()
    item = next(i for i in panel.chart.getPlotItem().items if isinstance(i, MapImage))
    scene = item.mapToScene(QtCore.QPointF(2.5, 1.5))
    QtTest.QTest.mouseClick(panel.chart.viewport(), QtCore.Qt.LeftButton,
                            pos=panel.chart.mapFromScene(scene))
    qt_app.processEvents()
    assert panel.table.currentRow() == 5
    panel.table.selectRow(3)
    assert panel.trajectory.status == "snapshot"
    page.analysis_menu.aboutToShow.emit()
    assert not page.analysis_actions["time"].isEnabled()
    assert page.analysis_actions["power"].isEnabled()
    panel.extend.click()
    wait_for(lambda: not host.queue.busy(page))
    assert panel.trajectory.status == "completed", page.message.text()
    assert len(panel.trajectory.time) == 21
    page.analysis_menu.aboutToShow.emit()
    assert page.analysis_actions["time"].isEnabled()
    page.analysis_actions["power"].trigger()
    wait_for(lambda: page.analysis_dialog.report is not None)
    assert page.analysis_dialog.report.metrics["x"] == pytest.approx(.32)
    page.analysis_dialog.close()
    assert len(panel.report.fields) == 9


def test_closing_case_disposes_plot_menus_on_the_gui_thread(host, qt_app):
    """A retained Python graph reference must not leave live top-level QMenus."""
    import pyqtgraph as pg
    from shiboken6 import isValid

    page, _ = study_page(host, "E11-b-v1")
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
    source, panel = study_page(host, key)
    original = source.editor.snapshot().to_json()
    panel.backend.setCurrentIndex(panel.backend.findData("cuda"))
    assert panel.refine_button.isEnabled() == gpu
    assert str(len(example(key, refined=True).initial)) in panel.refinement.text()
    host.set_language("en")
    assert "Refine" in panel.refine_button.text()
    if not gpu:
        assert "CPU" in panel.refinement.text()
        panel.backend.setCurrentIndex(panel.backend.findData("cpu"))
    panel.refine_button.click()
    target = host.current
    assert target is not source
    assert target.exploring and target.dirty
    assert target.editor.snapshot().same_calculation(example(key, refined=True))
    assert target.backend.currentData() == ("cuda" if gpu else "cpu")
    assert source.editor.snapshot().to_json() == original


def test_change_study_updates_paper_and_coordinates_without_changing_the_document(host):
    page, panel = study_page(host, "E09-yu-v1")
    assert "Yu" in panel.context.text()
    panel.study.setCurrentIndex(panel.study.findData("bao"))
    assert "Bao" in panel.context.text() and "Yu" not in panel.context.text()
    host.set_language("en")
    assert "Bao" in panel.context.text() and "No-Raman" in panel.context.text()
    panel.study.setCurrentIndex(panel.study.findData("lucas-fine"))
    assert "Lucas" in panel.context.text()
    assert page.editor.base.preset == "E09-yu-v1"
    panel.back.click()
    _, panel = study_page(host, "E12-plus-v1")
    panel.study.setCurrentIndex(panel.study.findData("herr"))
    assert "Herr" in panel.context.text() and "Cherenkov" not in panel.context.text()
    panel.back.click()
    _, panel = study_page(host, "E10-roll-v1")
    panel.study.setCurrentIndex(panel.study.findData("instability"))
    assert "Δ = 4" in panel.context.text() and "2.3828" in panel.context.text()
    panel.study.setCurrentIndex(panel.study.findData("alternating"))
    assert "1.537" in panel.context.text() and "+4" in panel.context.text()
    host.set_language("zh-CN")
    assert "交替" in panel.context.text() and "1.537" in panel.context.text()


def test_study_preflight_reports_cuda_batch_buffers_in_both_languages(host):
    _, panel = study_page(host, "E10-free-v1")
    panel.mode.setCurrentIndex(1)
    panel.backend.setCurrentIndex(panel.backend.findData("cuda"))
    host.set_language("en")
    assert "358 MiB" in panel.budget.text() and "VRAM" in panel.budget.text()
    host.set_language("zh-CN")
    assert "显存" in panel.budget.text() and "358 MiB" in panel.budget.text()
    panel.backend.setCurrentIndex(panel.backend.findData("cpu"))
    assert "显存" not in panel.budget.text()
