"""Interact with the actual tab bar, menus and background threads."""
import os
from threading import Event
from time import monotonic, sleep

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires GUI")
from PySide6 import QtCore, QtGui, QtTest, QtWidgets as W

from pycme.desktop import EXAMPLES
from pycme.replay import SeedBatch
from pycme.study import Study
from pycme.workspace import Workspace


def wait(predicate, seconds=12):
    deadline = monotonic() + seconds
    while not predicate():
        assert monotonic() < deadline
        W.QApplication.processEvents()
        sleep(.005)


def press(keys):
    target = W.QApplication.focusWidget() or W.QApplication.activeWindow()
    assert target is not None, "A transient window took focus from the active tab"
    QtTest.QTest.keySequence(target, QtGui.QKeySequence(keys))
    W.QApplication.processEvents()


@pytest.fixture
def desk(qt_app, tmp_path, monkeypatch):
    from pycme import messages
    from pycme.localization import install_language

    previous = messages.language
    box = W.QMessageBox
    monkeypatch.setattr(box, "question", lambda *a: box.Yes if a[3] & box.Yes else box.Discard)
    host = Workspace(EXAMPLES/"seven_modes.json", config_path=tmp_path/"设置.ini", language="zh-CN")
    host.show()
    host.activateWindow()
    qt_app.processEvents()
    yield host
    monkeypatch.setattr(box, "question", lambda *a: box.Yes if a[3] & box.Yes else box.Discard)
    host.close()
    wait(lambda: not host.isVisible() and host.queue.active is None)
    host.deleteLater()
    qt_app.processEvents()
    install_language(previous)


def test_compact_three_panel_workspace_keeps_the_complete_phase_label(desk, qt_app):
    page = desk.current
    page.guide_info.setText("E06 · T = 33")
    page.guide_info.show()
    page.hold_text.setText("呼吸候选")
    page.hold_text.show()
    page.sample_info.setText("331 / 801")
    page.sample_info.show()
    page.playback.set_frames(801, 330)
    for lang in ("zh-CN", "en"):
        desk.set_language(lang)
        page.guide_info.show()
        desk.resize(1000, 680)
        qt_app.processEvents()
        right = page.panels[0].plot.getAxis("right")
        assert right.isVisible() and right.labelText == "phase / 2π"
        assert right.label.sceneBoundingRect().top() >= -1
        assert desk.height() <= 680 and desk.width() <= 1000


def test_file_groups_and_view_commands_follow_the_current_plot(desk):
    page = desk.current
    file = desk.menuBar().actions()[0].menu()
    groups = {a.text(): a.menu().actions() for a in file.actions() if a.menu()}
    assert groups == {"导入": [page.import_action, page.parameters_in, page.curve_in],
                      "导出": [page.parameters_out, page.curve_out, page.h5_action, page.csv_action]}
    assert not page.csv_action.isEnabled() and not page.h5_action.isEnabled()
    assert "CSV" in page.csv_action.text()
    desk.set_language("en")
    assert [a.text() for a in file.actions() if a.menu()] == ["Import", "Export"]
    panel = page.active_spectrum
    page.scale_menu.aboutToShow.emit()
    old_scale = page.scale_menu.actions()[0]
    panel.show_intensity.click()
    assert not page.scale_menu.menuAction().isVisible()
    old_scale.trigger()
    assert panel.scale.currentData() == "db"
    panel.show_intensity.click()
    assert page.scale_menu.menuAction().isVisible()
    assert page.switch_system(True, choice="default")
    assert not page.frequency_menu.menuAction().isVisible()
    page.remove_panel(page.active_spectrum)
    assert not page.scale_menu.menuAction().isVisible()
    old_scale.trigger()


def test_example_submenus_match_documents_and_research_in_both_languages(desk):
    from pycme.literature import TITLES, preset_title

    def cases(page):
        menu = next(a.menu() for a in page.bar.actions() if a.text() in ("示例", "Examples"))
        groups = {a.text()[:3]: a.menu() for a in menu.actions() if a.menu()}
        assert list(groups) == [f"E{i:02d}" for i in range(1, 13)]
        assert menu.actions()[0].text() in ("孤子形成与消失", "Soliton formation and extinction")
        assert menu.actions()[1].text() in ("七模短时验证", "Seven-mode check")
        presets = page.presets if hasattr(page, "presets") else page.case_actions
        assert list(presets) == list(TITLES)
        for key, action in presets.items():
            assert action in groups[key[:3]].actions() and action.text() == preset_title(key)
        return groups

    doc = desk.current
    cases(doc)["E03"].actions()[-1].trigger()
    seeds = desk.current
    assert seeds.section == "E03" and seeds.suggest.isHidden()
    cases(seeds)["E04"].actions()[-1].trigger()
    review = desk.current
    assert review.section == "E04" and not review.suggest.isHidden()
    desk.set_language("en")
    cases(review)["E03"].actions()[-1].trigger()
    assert desk.current is seeds
    assert all(group.title().replace("·", "").isascii() for group in cases(seeds).values())
    cases(seeds)["E07"].actions()[1].trigger()
    page = desk.current
    assert page.editor.base.preset == "E07-one-v1"
    assert not page.refresh_grid_action.isEnabled()
    page.refresh_grid_action.trigger()
    assert "grid" not in desk.research
    desk.tabs.setCurrentWidget(doc)
    assert not doc.refresh_grid_action.isVisible()
    doc.grid_action.trigger()
    assert desk.current.section == "grid"
    cases(desk.current)["E04"].actions()[-1].trigger()
    assert desk.current is review
    desk.tabs.setCurrentWidget(doc)
    assert doc.refresh_grid_action.isVisible() and doc.refresh_grid_action.isEnabled()
    desk.tabs.setCurrentWidget(page)
    assert page.refresh_grid_action.isVisible() and not page.refresh_grid_action.isEnabled()


def test_only_active_document_replays_and_queue_submission_cancels_the_timer(desk, qt_app):
    source = desk.current
    source.start()
    wait(lambda: source.status == "completed")
    player = source.playback
    player.speed.setText("-1")
    player.play.click()
    assert player.playing
    clone = desk.duplicate()
    assert not player.playing and not clone.playback.playing
    assert source.sample_slider.value() == clone.sample_slider.value()
    clone.playback.play.click()
    assert clone.playback.playing
    desk.tabs.setCurrentWidget(source)
    assert not clone.playback.playing
    player.play.click()
    source.start()
    assert not player.playing and not player.timer.isActive()
    wait(lambda: source.status == "completed")
    player.play.click()
    source.switch_system(True, choice="default")
    assert not player.playing and player.isHidden()
    player.advance()
    assert source.result is None and player.slider.value() == 0


def test_copy_preserves_both_drafts_result_view_and_independent_edits(desk, qt_app):
    source = desk.current
    source.start()
    wait(lambda: source.status == "completed")
    source.sample_slider.setValue(14)
    source.panels[0].plot.setXRange(-1., 1., padding=0)
    source.panels[2].right.view.setYRange(.21, .43, padding=0)
    source.edits["d5"].setText("4e-")
    source.switch_system(True, choice="default")
    source.edits["d2"].setText(".09")
    source.switch_system(False)
    duplicate = desk.duplicate()
    qt_app.processEvents()
    assert desk.current is duplicate and len(desk.documents) == 2
    assert duplicate.edits["d5"].text() == "4e-" and duplicate.sample_slider.value() == 14
    assert duplicate.panels[0].plot.viewRange()[0] == pytest.approx([-1, 1])
    assert duplicate.panels[2].right.view.viewRange()[1] == pytest.approx([.21, .43])
    duplicate.panels[2].reset.click()
    assert source.panels[2].right.view.viewRange()[1] == pytest.approx([.21, .43])
    duplicate.edits["d5"].setText("0")
    duplicate.sample_slider.setValue(42)
    assert source.edits["d5"].text() == "4e-" and source.sample_slider.value() == 14
    np.testing.assert_array_equal(source.result.amplitudes, duplicate.result.amplitudes)
    assert not (duplicate.result.amplitudes.flags.writeable and
                np.shares_memory(duplicate.result.amplitudes, source.result.amplitudes))
    duplicate.switch_system(True, choice="keep")
    assert duplicate.edits["d2"].text() == ".09"
    duplicate.edits["d2"].setText(".5")
    desk.tabs.setCurrentWidget(source)
    source.switch_system(True, choice="keep")
    assert source.edits["d2"].text() == ".09"
    assert source.editor.isEnabled() and duplicate.editor.isEnabled()


def test_shortcuts_only_affect_active_tab_and_switch_language_in_place(desk, qt_app, tmp_path, monkeypatch):
    first = desk.current
    first.load_example("E02-rk4-v1")
    second = desk.current
    assert second is not first and second.editor.base.preset == "E02-rk4-v1"
    assert not second.editor.modes.isEnabled()
    second.edits["power"].setText("120")
    desk.tabs.setCurrentWidget(first)
    first.set_language("en")
    assert second.edits["power"].text() == "120"
    assert desk.menuBar().actions()[0].text() == "File"
    assert second.run_button.text() == first.run_button.text()
    first.hover_action.setChecked(False)
    assert not second.hover_action.isChecked() and not desk.hover_action.isChecked()
    first.run_button.setFocus()
    press("F5")
    wait(lambda: first.status == "completed")
    assert second.status == "ready" and desk.queue.active is None
    target = tmp_path/"sample.json"
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    press("Ctrl+Shift+S")
    assert target.is_file()
    monkeypatch.setattr(W.QFileDialog, "getOpenFileName", lambda *a, **k: (str(target), ""))
    press("Ctrl+O")
    assert desk.current not in (first, second) and len(desk.documents) == 3
    press("Ctrl+W")
    assert len(desk.documents) == 2
    monkeypatch.setattr(W.QDialog, "exec", lambda self: W.QDialog.Accepted)
    press("Ctrl+N")
    assert len(desk.documents) == 3 and desk.current.editor.base.model.mu.size == 97


def test_singletons_capacity_and_explicit_grid_refresh(desk, qt_app):
    a = desk.current
    for _ in range(9):
        desk.duplicate()
    assert len(desk.documents) == desk.tabs.count() == 10
    b = desk.current
    assert not desk.copy_button.isEnabled() and not desk.new_button.isEnabled()
    assert not b.new_action.isEnabled() and not b.presets["E05-x10d8-v1"].isEnabled()
    assert not b.examples_button.menu().actions()[0].isEnabled()
    assert b.parameters_in.isEnabled()
    b.edits["phase"].setText(".2")
    g = desk.open_grid(b)
    assert g.project.same_calculation(b.editor.snapshot())
    assert g is desk.open_grid(a)
    assert not g.project.same_calculation(a.editor.snapshot())
    g = desk.open_grid(a, refresh=True)
    assert g.project.same_calculation(a.editor.snapshot())
    e3 = desk.open_study(0)
    e3.seed.setValue(93)
    e4 = desk.open_study(2)
    assert e3 is desk.open_study(0) and e3.seed.value() == 93
    assert e4 is desk.open_study(2) and e4.seed.value() == 42
    assert e3.mode.count() == e4.mode.count() == 2
    assert not e3.case_actions["E03-ramp-v1"].isEnabled()
    assert e3.case_actions["E03-ramp-v1"].parent().actions()[-1].isEnabled()
    assert not e3.settings().targets and len(e4.settings().targets) == 4
    desk.tabs.setCurrentWidget(a)
    before = desk.documents
    assert desk.duplicate() is None and desk.tabs.count() == 13
    assert "10" in desk.statusBar().currentMessage() and desk.documents == before
    desk.find_lesson()
    qt_app.processEvents()
    finder = qt_app.activeModalWidget()
    finder.query.setText("E10-study-selection")
    finder.open_button.click()
    assert "10" in finder.note.text() and desk.current is a and desk.documents == before
    finder.query.setText("E03-study")
    finder.open_button.click()
    assert desk.current is e3 and e3.seed.value() == 93 and desk.documents == before
    desk.close_page(b)
    qt_app.processEvents()
    desk.tabs.setCurrentWidget(a)
    assert desk.copy_button.isEnabled() and a.presets["E05-x10d8-v1"].isEnabled()
    assert desk.duplicate() is not None and desk.tabs.count() == 13


def test_research_tab_refuses_an_archive_from_the_other_study(desk, tmp_path):
    folder = tmp_path/"多种子"
    SeedBatch.create(folder, Study(seed=42, count=1), radius=3, step=5e-10)
    e3, e4 = desk.open_study(0), desk.open_study(2)
    e3.reopen(folder)
    e4.reopen(folder)
    wait(lambda: desk.queue.active is None)
    assert e3.batch is not None and e3.report.rows[0].seed == 42
    assert e4.report is None and "E03" in e4.status.text()
    e3.repeat(0)
    desk.set_language("en")
    wait(lambda: desk.queue.active is None)
    assert e3.report.rows[0].status == "completed"
    assert e4.report is None


def test_close_running_and_queued_pages_never_reassigns_a_result(desk, qt_app, monkeypatch):
    a = desk.current
    entered, release = Event(), Event()

    def checkpoint(*args):
        entered.set()
        release.wait(12)

    order = []
    desk.queue.started.connect(order.append)
    a.worker.progress.connect(checkpoint, QtCore.Qt.DirectConnection)
    a.start()
    wait(entered.is_set)
    try:
        b = desk.duplicate()
        assert b.editor.isEnabled()
        b.edits["phase"].setText(".1")
        b.start()
        c = desk.duplicate()
        c.start()
        desk.tabs.tabBar().moveTab(2, 0)
        assert desk.queue.waiting == [b, c]
        desk.tabs.setCurrentWidget(b)
        b.cancel_button.setFocus()
        press("Shift+F5")
        assert desk.queue.waiting == [c]
        b.start()
        assert desk.queue.waiting == [c, b]
        box = W.QMessageBox
        monkeypatch.setattr(box, "question", lambda *args: box.Cancel)
        assert not desk.close()
        assert desk.queue.waiting == [c, b] and not a.worker.isInterruptionRequested()
        monkeypatch.setattr(box, "question", lambda *args: box.Yes if args[3] & box.Yes else box.Discard)
        desk.close_page(a)
        assert a.worker.isInterruptionRequested() and order == [a]
    finally:
        release.set()
    wait(lambda: desk.queue.active is None and desk.tabs.count() == 2)
    assert order == [a, c, b] and b.status == c.status == "completed"
    assert b.project.same_calculation(b.editor.snapshot())
    assert b is not c and a not in desk.documents


def test_exit_can_save_the_inactive_draft_while_its_sibling_runs(desk, tmp_path, monkeypatch):
    a = desk.current
    a.switch_system(True)
    a.edits["phase"].setText(".2")
    a.eta_edit.setText(".33")
    target = a.editor.snapshot().with_analysis_eta(.33)
    a.switch_system(False)
    b = desk.duplicate()
    b.drafts.clear()
    entered, release = Event(), Event()

    def checkpoint(*args):
        entered.set()
        release.wait(12)

    a.worker.progress.connect(checkpoint, QtCore.Qt.DirectConnection)
    a.start()
    wait(entered.is_set)
    expected = a.worker.project
    path = tmp_path/"另一套草稿.json"
    monkeypatch.setattr(W.QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    box = W.QMessageBox
    replies = iter([box.Save, box.Cancel, box.Yes])
    monkeypatch.setattr(box, "question", lambda *args: next(replies))
    seen = []
    desk.queue.started.connect(seen.append)
    try:
        b.start()
        assert not desk.close()
        assert a.worker.project is expected
        assert type(target).load(path).to_json(include_analysis=True) == target.to_json(include_analysis=True)
        assert desk.queue.waiting == [b] and not a.editor.isEnabled()
        assert not desk.close() and a.worker.isInterruptionRequested()
        assert desk.queue.waiting == [] and b.status == "withdrawn"
    finally:
        release.set()
    wait(lambda: not desk.isVisible())
    assert seen == [] and a.status == "cancelled" and not a.worker.isRunning()


def test_hold_uses_submitted_indices_and_fields_while_selection_changes(desk):
    a = desk.current
    g = desk.open_grid(a)
    g.mode.setCurrentIndex(g.mode.findData("scan"))
    g.columns.setValue(2)
    g.rows.setValue(3)
    g.direction.setCurrentIndex(g.direction.findData("roundtrip"))
    g.start()
    wait(lambda: not g.busy)
    assert len(g.result.points) == 12
    entered, release = Event(), Event()

    def checkpoint(*args):
        entered.set()
        release.wait(12)

    a.worker.progress.connect(checkpoint, QtCore.Qt.DirectConnection)
    a.start()
    wait(entered.is_set)
    try:
        chosen = [0, 1]
        g.select(chosen)
        fields = np.stack([g.result.points[i].field for i in chosen])
        g.hold_button.click()
        assert g in desk.queue.waiting and g.overview.isEnabled()
        assert not g.hold_button.isEnabled() and not g.hold_duration.isEnabled()
        g.point_number.setValue(4)
        desk.set_language("en")
        assert g.selected == [3]
        assert g.status.text().startswith("Queued")
        assert g.origin.text().startswith("1  ")
    finally:
        release.set()
    wait(lambda: desk.queue.active is None)
    assert g.result.kind == "hold" and len(g.result.points) == 2
    np.testing.assert_array_equal(g.result.hold_inputs, fields)
    assert len(g.maps["grid"].points) == 12 and g.maps["hold"] is g.result


def test_find_a_lesson_by_id_or_either_title_keeps_unsaved_edits(desk, qt_app):
    original = desk.current
    original.edits["detuning"].setText(str(.45 / (2*np.pi*1e6)))
    edited = original.editor.snapshot().to_json()
    menu = original.examples_button.menu()
    next(a for a in menu.actions() if a.text() == "查找教材示例…").trigger()
    qt_app.processEvents()
    dialog = qt_app.activeModalWidget()
    for query in ("E05-x10d10-v1", "单脉冲 X = 10，Δ = 10", "Single pulse X = 10, Δ = 10"):
        dialog.query.setText(query)
        assert dialog.results.count() == 1
        assert "E05-x10d10-v1" in dialog.results.item(0).text()
    dialog.query.setText("../seven_modes.json")
    assert not dialog.results.count() and not dialog.open_button.isEnabled()
    dialog.query.setText("E05")
    assert dialog.results.count() == 6 and not dialog.open_button.isEnabled()
    for key in ("E05-x10d10-v10", "E11-study-selection", "E03-study/../other"):
        dialog.query.setText(key)
        assert dialog.results.count() == 0 and not dialog.open_button.isEnabled()
        with pytest.raises(ValueError, match="Unknown"):
            desk.open_lesson(key)
    dialog.query.setText("E05-x10d10-v1")
    dialog.open_button.click()
    qt_app.processEvents()
    assert len(desk.documents) == 2
    assert desk.current.editor.base.preset == "E05-x10d10-v1"
    assert desk.current.result is None and desk.queue.active is None
    assert desk.current.guide_section() == "run-E05-x10d10-v1"
    assert original.editor.snapshot().to_json() == edited


@pytest.mark.parametrize("language", ["zh-CN", "en"])
def test_each_book_entry_opens_its_own_input_and_returns_to_the_same_row(
        language, desk, qt_app, guide_file, monkeypatch):
    import json

    from pycme.lesson_ui import lesson_titles, search_text
    from pycme.literature import example

    entries = json.loads((EXAMPLES / "guide/lessons.json").read_text("utf8"))
    book = {key: names for group in entries.values() for key, names in group.items()}
    titles = lesson_titles()
    assert len(book) == len(titles) == sum(len(group) for group in entries.values()) == 78
    assert {key: list(map(search_text, names)) for key, names in titles.items()} == {
        key: list(map(search_text, names)) for key, names in book.items()
    }
    seen = []
    monkeypatch.setattr("pycme.desktop.EXAMPLES", guide_file.parents[2])
    monkeypatch.setattr("pycme.workspace.EXAMPLES", guide_file.parents[2])
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl",
                        lambda url: seen.append((url.toLocalFile(), url.fragment())) or True)
    desk.set_language(language)
    first = desk.current
    first.edits["detuning"].setText(str(.45 / (2*np.pi*1e6)))
    edited = first.editor.snapshot().to_json()
    for key, names in book.items():
        desk.find_lesson()
        qt_app.processEvents()
        finder = qt_app.activeModalWidget()
        for query in (*names, key):
            finder.query.setText(query)
            hits = [finder.results.item(i).data(QtCore.Qt.UserRole) for i in range(finder.results.count())]
            assert key in hits, (query, key, hits)
        assert hits == [key] and finder.open_button.isEnabled()
        finder.open_button.click()
        qt_app.processEvents()
        page = desk.current
        assert page is not first and desk.queue.active is None
        if "-study-" in key:
            assert page.case_panel.isVisible()
            assert page.case_panel.study.currentData() == key.split("-study-")[1]
            assert page.case_panel.report is None
        elif key in ("sweep-stability", "sweep-capture"):
            assert page.section == key and desk.open_lesson(key) is page and page.study is None
        elif key.endswith("-study"):
            assert page.section == key[:3] and desk.open_lesson(key) is page
        elif key.startswith("E"):
            assert page.editor.base.to_json() == example(key).to_json()
            assert page.result is None
        else:
            assert page.basic_lesson == key
        desk.activateWindow()
        qt_app.processEvents()
        page.guide_button.setFocus()
        press("F1")
        page.guide_button.click()
        assert len(seen) == 2 and all(section == "run-" + key for _, section in seen), (key, seen)
        assert all(("/en/" if language == "en" else "/zh/") in path.replace("\\", "/")
                   for path, _ in seen)
        seen.clear()
        desk.close_page(page)
        qt_app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
        qt_app.processEvents()
        assert desk.current is first and first.editor.snapshot().to_json() == edited


def test_built_in_origin_is_not_inferred_from_an_external_filename(desk, tmp_path):
    from shutil import copyfile

    assert desk.current.guide_section() == "run-seven_modes"
    assert desk.duplicate().guide_section() == "run-seven_modes"
    assert desk.open_path(EXAMPLES / "fixed_power.json").guide_section() == "run-fixed_power"
    external = tmp_path / "fixed_power.json"
    copyfile(EXAMPLES / "fixed_power.json", external)
    assert desk.open_path(external).guide_section() == "welcome"


def test_missing_file_and_browser_error_give_distinct_recovery_paths(desk, tmp_path, monkeypatch):
    import sys
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr("pycme.desktop.EXAMPLES", tmp_path)
    attempts = []
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl", lambda url: attempts.append(url) or False)
    for lang, folder, word in (("zh-CN", "zh", "浏览器"), ("en", "en", "browser")):
        desk.set_language(lang)
        attempts.clear()
        desk.open_guide()
        file = tmp_path / "guide" / folder / "index.html"
        missing = desk.statusBar().currentMessage()
        assert not attempts and str(file) in missing and word not in missing.split(str(file))[0]
        file.parent.mkdir(parents=True)
        file.write_text("local file", encoding="utf8")
        desk.open_guide()
        message = desk.statusBar().currentMessage()
        assert len(attempts) == 1 and attempts[0].fragment() == "run-seven_modes"
        assert word in message.split(str(file))[0] and str(file) in message and "#run-seven_modes" in message


def test_guides_follow_each_active_tab_even_after_a_language_change(desk, monkeypatch, tmp_path):
    seen = []
    for folder in ("en", "zh"):
        chapter = tmp_path/"guide"/folder/"index.html"
        chapter.parent.mkdir(parents=True)
        chapter.write_text("guide", encoding="utf-8")
    monkeypatch.setattr("pycme.desktop.EXAMPLES", tmp_path)
    monkeypatch.setattr("pycme.desktop.guide_build_reason", lambda path: "")
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl",
                        lambda url: seen.append((url.toLocalFile(), url.fragment())) or True)
    doc = desk.current
    case = doc.load_example("E04-prep-v1")
    pages = [(doc, "run-seven_modes"), (case, "run-E04-prep-v1"), (desk.open_grid(case), "grid"),
             (desk.open_study(0), "run-E03-study"), (desk.open_study(2), "run-E04-study")]
    for lang in ("en", "zh-CN"):
        desk.set_language(lang)
        for page, target in pages:
            desk.tabs.setCurrentWidget(page)
            page.guide_button.setFocus()
            press("F1")
            page.guide_button.click()
            assert len(seen) == 2
            assert all(section == target for _, section in seen)
            assert all(("/en/" if lang == "en" else "/zh/") in p.replace("\\", "/") for p, _ in seen)
            seen.clear()


def test_in_progress_guide_build_keeps_the_requested_page_and_language(desk, tmp_path, monkeypatch):
    examples = tmp_path/"examples"
    for folder in ("en", "zh"):
        path = examples/"guide"/folder/"index.html"
        path.parent.mkdir(parents=True)
        path.write_text("offline", encoding="utf-8")
    script = tmp_path/"tools/guide/build.mjs"
    script.parent.mkdir(parents=True)
    script.write_text("setTimeout(()=>{}, 100)", encoding="utf-8")
    seen = []
    monkeypatch.setattr("pycme.desktop.EXAMPLES", examples)
    monkeypatch.setattr(QtGui.QDesktopServices, "openUrl", lambda u: seen.append(u.toString()) or True)
    old = desk.current
    case = old.load_example("E01-noise-v1")
    case.open_guide(rebuild=True)
    assert desk.guide_job is not None
    desk.tabs.setCurrentWidget(old)
    desk.close_page(case)
    desk.set_language("en")
    assert desk.guide_job is not None
    print("Guide process", desk.guide_job.processId())
    wait(lambda: desk.guide_job is None)
    assert len(seen) == 1 and seen[0].endswith("/zh/index.html#run-E01-noise-v1")


@pytest.mark.parametrize("hook", ["begin", "finish"])
def test_queue_releases_a_bad_display_and_dispatches_the_next_page(desk, monkeypatch, hook):
    a = desk.current
    b = desk.duplicate()
    started, ended = [], []
    desk.queue.started.connect(started.append)
    desk.queue.settled.connect(ended.append)

    def broken():
        raise FloatingPointError("spectrum overflow")

    monkeypatch.setattr(a, hook, broken)
    desk.queue.paused = True
    a.start()
    b.start()
    desk.queue.paused = False
    try:
        desk.queue.dispatch()
        wait(lambda: not desk.queue.active)
        assert started == ([b] if hook == "begin" else [a, b])
        assert ended == [a, b]
        assert a.status == "failed" and "overflow" in a.message.text()
        assert a.editor.isEnabled() and b.status == "completed"
    finally:
        if desk.queue.active is a and not a.worker.isRunning():
            desk.queue.current = None


def test_exit_rechecks_the_grid_completed_in_a_modal_prompt(desk, monkeypatch):
    a = desk.current
    g = desk.open_grid(a)
    g.columns.setValue(2)
    g.rows.setValue(2)
    g.start()
    prompts = []
    box = W.QMessageBox

    def question(_, title, *args):
        prompts.append(title)
        if title == "停止任务":
            wait(lambda: not g.busy)
            return box.Yes
        return box.Cancel

    monkeypatch.setattr(box, "question", question)
    assert not desk.close()
    assert prompts == ["停止任务", "二维扫描"]
    assert desk.isVisible() and not desk.exiting and g.unsaved == {"grid"}


def test_preferences_with_only_a_research_page_open(desk, qt_app, monkeypatch):
    a = desk.current
    e4 = desk.open_study(2)
    desk.close_page(a)
    assert desk.current is e4 and not desk.documents

    def choose(dialog):
        language = next(w for w in dialog.findChildren(W.QComboBox) if w.findData("en") >= 0)
        language.setCurrentIndex(language.findData("en"))
        return 1

    monkeypatch.setattr(W.QDialog, "exec", choose)
    desk.show_preferences()
    qt_app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    assert desk.preferences.value("language") == "en" and desk.copy_button.text() != "复制页"
    assert not e4.findChildren(W.QDialog, options=QtCore.Qt.FindDirectChildrenOnly)


def test_only_loaded_inputs_and_unsuccessful_replays_never_report_completion(desk, tmp_path, monkeypatch):
    e3 = desk.open_study(0)
    folder = tmp_path/"种子"
    SeedBatch.create(folder, Study(seed=77, count=1), radius=3, step=5e-10)
    e3.reopen(folder)
    wait(lambda: not desk.queue.active)
    assert e3.last_status == "ready"

    def failed(batch, *args, **kwargs):
        batch.last_status = "failed"

    monkeypatch.setattr(SeedBatch, "run", failed)
    e3.repeat(0)
    wait(lambda: not desk.queue.active)
    assert e3.last_status == "failed" and "失败" in e3.status.text()
    assert "失败" in desk.tabs.tabText(desk.tabs.indexOf(e3))


def test_grid_archive_io_does_not_wait_for_an_unrelated_simulation(desk, tmp_path):
    a = desk.current
    g = desk.open_grid(a)
    g.columns.setValue(2)
    g.rows.setValue(2)
    g.start()
    wait(lambda: not g.busy)
    desk.queue.paused = True
    try:
        a.start()
        file = tmp_path/"网格.h5"
        g.save_path(file)
        assert desk.queue.waiting == [a]
        wait(lambda: not g.busy)
        assert file.is_file() and not g.unsaved
        g.open_path(file)
        wait(lambda: not g.busy)
        assert g.result.status == "completed"
    finally:
        desk.queue.paused = False
        desk.queue.dispatch()
    wait(lambda: not desk.queue.active)


def test_failure_keeps_the_last_result_browsable_and_follows_the_document(desk, monkeypatch):
    a = desk.current
    a.start()
    wait(lambda: not desk.queue.active)
    first, old = a.result, a.project
    release = Event()

    def unavailable(*args, **kwargs):
        release.wait(7)
        raise ValueError("no device")

    monkeypatch.setattr("pycme.desktop.run_project", unavailable)
    a.edits["phase"].setText(".123")
    a.start()
    try:
        assert a.sample_slider.isVisible() and a.pending.isVisible()
        a.sample_slider.setValue(1)
        assert a.project is old and not a.project.same_calculation(a.worker.project)
    finally:
        release.set()
        wait(lambda: not desk.queue.active)
    assert a.status == "failed" and a.result is first and a.pending.isVisible()
    assert a.sample_slider.value() == 1 and a.project is old
    a.switch_system(True)
    a.switch_system(False)
    assert a.status == "failed" and "no device" in a.message.text()
    b = desk.duplicate()
    desk.close_page(a)
    desk.set_language("en")
    assert b.status == "failed" and "no device" in b.message.text()
    assert b.result.runtime == first.runtime and b.sample_slider.value() == 1


def test_reopening_a_queued_archive_rechecks_ordered_tasks_before_dispatch(desk, tmp_path):
    from pycme import Project
    from pycme.ensemble import run_batch
    from pycme.jaramillo import fixed_power

    document = desk.current
    e3 = desk.open_study(0)
    path = tmp_path/"shared"
    other = tmp_path/"other"
    for seed, directory in [(42, path), (57, other)]:
        p = fixed_power(seed)
        short = Project(p.model, p.perturbation, [0., 1e-12, 2e-12], preset=p.preset, **p.solver)
        run_batch(directory, [short], window_s=0)
    assert (path/"batch.json").read_bytes() == (other/"batch.json").read_bytes()
    desk.queue.paused = True
    try:
        e3.reopen(path)
        document.start()
        desk.tabs.setCurrentWidget(document)
        assert desk.open_lesson("E03-study") is e3
        assert desk.queue.waiting == [e3, document] and "E03" in desk.statusBar().currentMessage()
        for name in ("000000.json", "000000.h5"):
            (path/name).write_bytes((other/name).read_bytes())
    finally:
        desk.queue.paused = False
        desk.queue.dispatch()
    wait(lambda: not desk.queue.active)
    assert "已更改" in e3.status.text() and e3.report is None and document.status == "completed"
    e3.reopen(path)
    wait(lambda: not desk.queue.active)
    assert e3.report.rows[0].seed == 57


def test_archived_statistics_follow_a_switched_or_copied_draft(desk, tmp_path, monkeypatch):
    from pycme import CME, Scan, Project
    from pycme.archive import save_result
    from pycme import desktop

    m = CME(mu=[0, 1], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=0)
    p = Project(m, [1, 1], [0, .5, .75, 1], scan=Scan(start_s=0, stop_s=.5, end_rad_s=2))
    path = tmp_path/"旧复场.h5"
    save_result(path, p, p.run())
    original = desktop.hold_statistics
    entered, release = Event(), Event()

    def delayed(*args, **kwargs):
        entered.set()
        while not release.wait(.01):
            if kwargs["cancelled"]():
                return None
        return original(*args, **kwargs)

    monkeypatch.setattr(desktop, "hold_statistics", delayed)
    a = desk.current
    a.load_project(path)
    try:
        wait(entered.is_set)
        b = desk.duplicate()
        assert a.hold_reader is not b.hold_reader and b.hold_reader is not None
        assert a.switch_system(True, choice="default")
        assert a.switch_system(False) and a.hold_reader is not None
    finally:
        release.set()
    wait(lambda: a.hold_reader is None and b.hold_reader is None)
    assert a.hold.samples == b.hold.samples == 3
    assert "3" in a.hold_text.text() and b.hold_text.text() == a.hold_text.text()


def test_grid_save_failure_while_closing_keeps_unsaved_map(desk, tmp_path, monkeypatch):
    from pycme import grid
    g = desk.open_grid(desk.current)
    g.columns.setValue(2)
    g.rows.setValue(2)
    g.start()
    wait(lambda: not g.busy)
    result = g.result

    def denied(*args):
        sleep(.1)
        raise OSError("read-only")

    monkeypatch.setattr(grid, "save_grid", denied)
    g.save_path(tmp_path/"grid.h5")
    assert not desk.close()
    assert g in desk.pages and g.result is result
    assert g.unsaved == {"grid"} and "read-only" in g.status.text()
    assert not g.worker.isRunning() and not desk.queue.paused


def test_overflowing_perturbation_cannot_stick_the_global_queue(desk):
    a = desk.current
    a.load_project(EXAMPLES/"fixed_power.json")
    a.edits["rms"].setText("1e200")
    a.start()
    assert a.status == "failed" and not desk.queue.active and a.editor.isEnabled()
    b = desk.add_document(EXAMPLES/"seven_modes.json")
    b.start()
    wait(lambda: not desk.queue.active)
    assert b.status == "completed"

def test_heading_fits_the_editor_and_preserves_the_case_after_conversion(desk, qt_app):
    page = desk.current.load_example("E02-rk4-v1")
    desk.resize(1000, 680)
    page.splitter.setSizes([315, 660])
    page.edits["power"].setText("120")
    desk.set_language("en")
    qt_app.processEvents()
    heading = page.filename
    assert "E02" in heading.text() and "RK4" in heading.text()
    assert heading.fontMetrics().horizontalAdvance(heading.text()) <= heading.contentsRect().width()
    assert page.switch_system(True)
    qt_app.processEvents()
    assert "E02" in heading.text() and "X" in heading.text()
    assert "E02" in desk.tabs.tabText(desk.tabs.indexOf(page))
    desk.set_language("zh-CN")
    assert "E02" in heading.text() and "X" in heading.text()


def test_system_menu_follows_the_active_draft_and_its_lock(desk, qt_app, monkeypatch):
    page = desk.add_document(EXAMPLES/"fixed_power.json")
    view = next(a.menu() for a in desk.menuBar().actions() if a.text() == "视图")
    physical, normalized = view.actions()[:2]
    assert physical.isChecked() and not normalized.isChecked()
    normalized.trigger()
    assert page.editor.snapshot().normalized
    assert normalized.isChecked() and not physical.isChecked()
    page.system.buttons[False].click()
    assert physical.isChecked() and not normalized.isChecked()
    monkeypatch.setattr(page, "ask_conversion", lambda: "cancel")
    normalized.trigger()
    assert physical.isChecked() and not normalized.isChecked()

    desk.queue.paused = True
    try:
        page.start()
        qt_app.processEvents()
        assert page.status == "queued"
        assert not normalized.isEnabled() and not physical.isEnabled()
        page.stop()
        assert physical.isEnabled() and normalized.isEnabled()
    finally:
        desk.queue.paused = False
        desk.queue.dispatch()


def test_new_tab_mode_control_tracks_its_backend_and_preserves_templates(desk, qt_app, monkeypatch):
    from pycme import configure_modes, Project
    from pycme.controls import Segments
    from pycme.cuda_plan import RADICES
    from pycme.preferences import backend_key, template_key

    settings = desk.preferences
    original = configure_modes(Project.load(EXAMPLES/"fixed_power.json"), modes=95)
    settings.setValue(template_key(False), original.to_json())
    settings.setValue(backend_key(), "cuda")

    def inspect(dialog):
        dialog.show()
        qt_app.processEvents()
        manual = dialog.findChild(W.QSpinBox)
        default = dialog.findChild(W.QCheckBox)
        assert default.isChecked() and not manual.isEnabled() and manual.value() == 95
        default.click()
        picker = next(box for box in dialog.findChildren(W.QComboBox)
                      if box.accessibleName() == "GPU 模式数")
        assert picker.isVisible() and not manual.isVisible()
        assert [picker.itemData(i) for i in range(picker.count())] == list(RADICES)
        assert picker.currentData() == 97
        kind, protocol = dialog.findChildren(Segments)
        kind.buttons[True].click()
        assert not default.isEnabled()
        picker.setCurrentIndex(picker.findData(101))
        protocol.setCurrentIndex(1)
        dialog.accept()
        return dialog.result()

    monkeypatch.setattr(W.QDialog, "exec", inspect)
    desk.create_dialog()
    p = desk.current.editor.snapshot()
    assert desk.current.backend.currentData() == "cuda"
    assert p.normalized and p.model.mu.size == 101 and p.scan is None
    assert settings.value(template_key(False)) == original.to_json()

    def select_cpu(dialog):
        dialog.show()
        qt_app.processEvents()
        dialog.findChild(W.QCheckBox).click()
        manual = dialog.findChild(W.QSpinBox)
        assert manual.isVisible() and manual.isEnabled()
        manual.setValue(100)
        manual.editingFinished.emit()
        assert manual.value() == 101
        dialog.accept()
        return dialog.result()

    settings.setValue(backend_key(), "cpu")
    monkeypatch.setattr(W.QDialog, "exec", select_cpu)
    desk.create_dialog()
    q = desk.current.editor.snapshot()
    assert desk.current.backend.currentData() == "cpu"
    assert not q.normalized and q.model.mu.size == 101


def test_dispersion_ordinate_keeps_its_unit_when_the_plot_is_short(desk):
    desk.resize(1000, 680)
    page = desk.current
    page.start()
    wait(lambda: page.status == "completed")
    panel = page.panels[0]
    panel.content.setCurrentIndex(panel.content.findData("dispersion"))
    axis = panel.plot.getAxis("left")
    for language, unit in [("zh-CN", "MHz"), ("en", "kHz")]:
        desk.set_language(language)
        panel.dispersion_unit.setCurrentIndex(panel.dispersion_unit.findData(unit))
        QtTest.QTest.qWait(75)
        assert unit in axis.labelText
        assert axis.label.sceneBoundingRect().height() <= axis.geometry().height()
    page.remove_panel(page.panels[-1])
    page.remove_panel(page.panels[-1])
    QtTest.QTest.qWait(75)
    assert "Dᵢₙₜ" in axis.labelText and "kHz" in axis.labelText


def test_segment_schedule_is_locked_and_submitted_as_one_job_per_tab(desk):
    from dataclasses import replace
    from pycme import Project, example

    p = example("E07-one-v1")
    rows = tuple(replace(row, start_s=row.start_s/1000) for row in p.protocol.rows)
    brief = Project(p.model, p.perturbation, np.linspace(0., 180.e-12, 10),
                    protocol=replace(p.protocol, rows=rows), preset=p.preset,
                    pump_background=p.pump_background, **p.solver)
    a = desk.add_document(brief)
    entered, release = Event(), Event()

    def checkpoint(*args):
        entered.set()
        release.wait(12)

    order = []
    desk.queue.started.connect(order.append)
    a.worker.progress.connect(checkpoint, QtCore.Qt.DirectConnection)
    a.start()
    wait(entered.is_set)
    try:
        b = desk.duplicate()
        field = b.editor.timeline.cells[-1][-1]
        assert field.isEnabled()
        field.setText("52")
        b.start()
        desk.set_language("en")
        assert desk.queue.waiting == [b] and order == [a]
        assert not field.isEnabled() and not a.editor.timeline.isEnabled()
        b.cancel_button.click()
        assert not desk.queue.waiting and field.isEnabled()
        assert field.text() == "52"
        b.start()
        assert desk.queue.waiting == [b] and not field.isEnabled()
    finally:
        release.set()
    wait(lambda: desk.queue.active is None)
    assert order == [a, b] and a.status == b.status == "completed"
    assert a.project.same_calculation(brief)
    assert b.project.protocol.rows[-1].shifts_hz[-1] == (1, 52.e6)
    assert b.project.same_calculation(b.editor.snapshot())
    shared = brief.time_s <= rows[-1].start_s
    np.testing.assert_equal(a.result.amplitudes[shared], b.result.amplitudes[shared])
    assert not np.array_equal(a.result.amplitudes[-1], b.result.amplitudes[-1])
    field.setText("54")
    assert not b.pending.isHidden() and a.pending.isHidden()
    assert b.project.protocol.rows[-1].shifts_hz[-1] == (1, 52.e6)


def test_all_dynamics_presets_open_and_preserve_equation_and_time_grid(desk, qt_app):
    from pycme import example
    from pycme.desktop import changed_conditions
    from pycme.literature import DYNAMICS_PRESETS

    home = desk.current
    for key in DYNAMICS_PRESETS:
        home.presets[key].trigger()
        qt_app.processEvents()
        page = desk.current
        assert page is not home, key
        p = page.editor.snapshot()
        q = example(key)
        assert p.same_calculation(q), key
        assert p.postprocess_eta == q.postprocess_eta
        assert not changed_conditions(p, q), key
        assert page.guide_section() == "run-" + key
        assert not page.worker.isRunning()
        desk.close_current()
        wait(lambda: desk.current is home)
