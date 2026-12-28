"""Qt help events at the cursor, independent of the native hover delay."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires the gui extra")
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from pycme.desktop import Window
from pycme import messages
from pycme.localization import install_language


@pytest.fixture
def win(qt_app, tmp_path, monkeypatch):
    previous = messages.language
    box = W.QMessageBox
    monkeypatch.setattr(box, "question", lambda *args: box.Discard)
    window = Window("examples/seven_modes.json", config_path=tmp_path / "偏好.ini", language="zh-CN")
    window.show()
    qt_app.processEvents()
    yield window
    window.close()
    qt_app.processEvents()
    install_language(previous)


def hover(window, widget, pos=None, global_pos=None):
    window.hints.hide()
    if pos is None:
        pos = widget.rect().center()
    if global_pos is None:
        global_pos = widget.mapToGlobal(pos)
    event = QtGui.QHelpEvent(Qt.QEvent.ToolTip, pos, global_pos)
    W.QApplication.sendEvent(widget, event)
    tip = window.hints.tip
    return tip.text() if tip.isVisible() else ""


def test_setting_is_immediate_persistent_and_preserves_input_and_status(win, qt_app):
    field = win.editor.edits["detuning"]
    field.setText("2e-")
    field.setFocus()
    focus = qt_app.focusWidget()
    assert win.hover_action.isChecked()
    assert "红" in hover(win, field)
    assert qt_app.focusWidget() is focus
    win.set_language("en")
    assert not win.hints.tip.isVisible() and field.text() == "2e-"
    assert "red" in hover(win, field)
    assert "hover" in win.hover_action.text().lower()
    win.hover_action.trigger()
    assert not win.hints.tip.isVisible() and not hover(win, field)
    assert win.filename.toolTip().endswith("seven_modes.json")
    assert field.text() == "2e-" and qt_app.focusWidget() is focus
    win.close()
    again = Window("examples/seven_modes.json", config_path=win.preferences.fileName())
    try:
        again.show()
        assert not again.hover_action.isChecked()
        assert not hover(again, again.editor.edits["power"])
        again.hover_action.trigger()
        assert "mW" in hover(again, again.editor.edits["power"])
    finally:
        again.close()


def test_pointer_offsets_and_dismissal_do_not_consume_shortcuts(win):
    widget = win.panels[0].reset
    screen = widget.screen().availableGeometry()
    pos = screen.center()
    assert "缩放" in hover(win, widget, global_pos=pos)
    rect = win.hints.tip.frameGeometry()
    assert rect.left() > pos.x() and rect.bottom() < pos.y()
    for point in (screen.topLeft(), screen.topRight(), screen.bottomLeft(), screen.bottomRight()):
        assert hover(win, widget, global_pos=point)
        assert screen.contains(win.hints.tip.frameGeometry())
    for kind in (Qt.QEvent.Leave, Qt.QEvent.KeyPress, Qt.QEvent.MouseButtonPress, Qt.QEvent.Wheel):
        assert hover(win, widget)
        if kind == Qt.QEvent.KeyPress:
            event = QtGui.QKeyEvent(kind, Qt.Qt.Key_Escape, Qt.Qt.NoModifier)
        else:
            event = Qt.QEvent(kind)
        assert not win.hints.eventFilter(widget, event)
        assert not win.hints.tip.isVisible()


def axis_help(win, plot, side):
    pos = plot.mapFromScene(plot.getAxis(side).geometry().center())
    return hover(win, plot.viewport(), pos)


def test_physics_hints_follow_columns_options_spectrum_and_waveform(win, qt_app):
    editor = win.editor
    assert "Δ₀" in hover(win, editor.label("detuning"))
    assert "32767" in hover(win, editor.modes)
    assert "D₃" in hover(win, editor.edits["d3"])
    assert "mW" in hover(win, editor.edits["power"])
    assert "X" in hover(win, win.system.buttons[True])
    spectrum, wave, power = win.panels
    assert "μ" in axis_help(win, spectrum.plot, "bottom")
    spectrum.frequency.setCurrentIndex(2)
    spectrum.scale.setCurrentIndex(1)
    qt_app.processEvents()
    assert "THz" in axis_help(win, spectrum.plot, "bottom")
    assert "1 光子" in axis_help(win, spectrum.plot, "left")
    assert "相位" in axis_help(win, spectrum.plot, "right")
    assert "归一化" in axis_help(win, wave.plot, "left")
    assert "θ/2π" in axis_help(win, wave.plot, "bottom")
    wave.wave_axis.setCurrentIndex(1)
    assert "ps" in axis_help(win, wave.plot, "bottom")
    assert "半高" in hover(win, wave.info)
    assert "FSR" in axis_help(win, power.plot, "left")
    wave.wave_unit.setCurrentIndex(2)
    power.content.setCurrentIndex(3)
    assert "W" in axis_help(win, wave.plot, "left")
    assert "mW" in axis_help(win, power.plot, "left")
    assert "干涉" in hover(win, power.info)
    win.set_language("en")
    win.switch_system(True)
    spectrum, wave, power = win.panels
    qt_app.processEvents()
    assert "α" in hover(win, editor.label("detuning"))
    assert "X" in hover(win, editor.edits["power"])
    assert "θ/2π" in axis_help(win, wave.plot, "bottom")
    assert "|uμ|²" in axis_help(win, spectrum.plot, "left")
    win.new_project(True, 7, True)
    port = win.panels[2]
    port.content.setCurrentIndex(3)
    qt_app.processEvents()
    assert "η" in hover(win, win.eta_edit)
    assert "photon" in axis_help(win, port.plot, "left")
    assert "η" in hover(win, port.info)


def test_workspace_help_explains_independent_inputs_and_queued_jobs(qt_app):
    from pycme.workspace import Workspace

    previous = messages.language
    desk = Workspace("examples/fixed_power.json", language="zh-CN")
    desk.show()
    qt_app.processEvents()

    def help_for(action):
        menu = action.parent()
        menu.popup(desk.mapToGlobal(Qt.QPoint(40, 35)))
        qt_app.processEvents()
        try:
            return hover(desk, menu, menu.actionGeometry(action).center())
        finally:
            menu.hide()

    try:
        page = desk.current
        assert "标签" in hover(desk, desk.new_button)
        assert "更新" in help_for(page.grid_action)
        assert "dint_hz" in help_for(page.curve_in)
        page.editor.modes.setText("99")
        page.backend.setCurrentIndex(page.backend.findData("cuda"))
        assert page.editor.gpu_modes.currentIndex() == -1
        assert "FFT" in hover(desk, page.editor.gpu_modes)
        assert "FFT" in hover(desk, page.editor.mode_label)
        page.backend.setCurrentIndex(page.backend.findData("cpu"))
        assert "32767" in hover(desk, page.editor.mode_label)
        page.switch_system(True)
        desk.set_language("en")
        assert "dint_normalized" in help_for(page.curve_in)
        assert "independent" in help_for(page.parameters_out)
        page.switch_system(False)
        assert "dint_hz" in help_for(page.curve_in)
        assert page.switch_system(True, choice="keep")
        assert "dint_normalized" in help_for(page.curve_in)
        assert "queue" in hover(desk, page.run_button)
        assert "η" in hover(desk, page.editor.reset_button)
        case = page.load_example("E02-rk4-v1")
        assert "preset" in hover(desk, case.editor.mode_label)
        study = desk.open_study(2)
        assert "E02" in help_for(study.case_actions["E02-rk4-v1"])
    finally:
        for page in desk.documents:
            page.dirty = False
            page.drafts.clear()
        desk.close()
        desk.deleteLater()
        qt_app.processEvents()
        install_language(previous)


def test_heading_help_tracks_drive_representation_and_model_units(win, qt_app):
    editor = win.editor
    win.load_project("examples/fixed_power.json")

    def headings():
        return {name: hover(win, card.header) for name, card in editor.cards.items()
                if card.header.isVisible()}

    hints = headings()
    assert "mW" in hints["pump"] and "THz" in hints["device"]
    assert "√光子" in hints["noise"]
    win.switch_system(True)
    qt_app.processEvents()
    hints = headings()
    assert "σᵤ" in hints["noise"] and "d₂" in hints["dispersion"]
    assert "X" in hints["pump"] and "mW" not in hints["pump"]
    win.new_project(True, 7, True)
    win.set_language("en")
    editor.drive.setCurrentIndex(1)
    qt_app.processEvents()
    hints = headings()
    assert "σᵤ" in hints["noise"] and "d₂" in hints["dispersion"]
    assert "amplitude" in hints["pump"]
    assert "amplitude" in hover(win, editor.label("power"))


def test_english_review_buttons_and_new_project_protocol_use_their_own_help(win, qt_app, monkeypatch):
    win.set_language("en")

    def inspect(dialog):
        dialog.show()
        qt_app.processEvents()
        label = next(w for w in dialog.findChildren(W.QLabel) if w.text() == "Protocol")
        text = hover(win, label)
        dialog.reject()
        assert "detuning" in text and "grid" not in text
        for button in dialog.findChildren(W.QPushButton):
            if button.isCheckable():
                font = button.font()
                font.setBold(True)
                assert QtGui.QFontMetrics(font).horizontalAdvance(button.text()) + 8 <= button.width()
        return 0

    monkeypatch.setattr(W.QDialog, "exec", inspect)
    win.create_dialog()
    win.open_grid()
    assert "Save the corresponding result" in hover(win, win.grid.review_button)
    win.grid.reject()
    win.open_study(2)
    assert "selected task" in hover(win, win.study.review_button)
    win.study.reject()


def test_help_repositions_inside_the_target_and_clears_when_a_child_dialog_moves(win, qt_app):
    dialog = W.QDialog(win)
    layout = W.QVBoxLayout(dialog)
    target = W.QPushButton("复位")
    layout.addWidget(target)
    dialog.resize(180, 90)
    dialog.show()
    qt_app.processEvents()
    try:
        assert hover(win, target)
        tip = win.hints.tip
        original = tip.pos()
        tip.move(0, 0)
        win.hints.eventFilter(target, Qt.QEvent(Qt.QEvent.ScreenChangeInternal))
        assert tip.isVisible() and tip.pos() == original
        dialog.resize(210, 90)
        qt_app.processEvents()
        assert tip.isVisible()
        dialog.move(dialog.pos() + Qt.QPoint(240, 0))
        qt_app.processEvents()
        assert not tip.isVisible()
    finally:
        dialog.close()


def test_drop_down_rows_own_their_hints_and_menu_uses_the_same_units(win, qt_app):
    box = win.frequency
    box.showPopup()
    qt_app.processEvents()
    try:
        view = box.view()
        for i, term in enumerate(("μ", "冷腔", "参考", "GHz")):
            pos = view.visualRect(box.model().index(i, 0)).center()
            assert term in hover(win, view.viewport(), pos)
    finally:
        box.hidePopup()
    menu = win.frequency_menu
    menu.popup(win.mapToGlobal(Qt.QPoint(40, 35)))
    qt_app.processEvents()
    try:
        assert "GHz" in hover(win, menu, menu.actionGeometry(menu.actions()[3]).center())
    finally:
        menu.hide()
    assert not win.hints.tip.isVisible()
    win.hover_action.trigger()
    for item in (box, win.backend, win.panels[0].reset):
        assert not hover(win, item) and not item.toolTip()


def header_help(win, table, column):
    header = table.horizontalHeader()
    x = header.sectionViewportPosition(column) + header.sectionSize(column)//2
    return hover(win, header.viewport(), Qt.QPoint(x, header.height()//2))


def test_mode_import_config_about_and_update_explain_without_network(win, tmp_path, qt_app, monkeypatch):
    from pycme import about
    from pycme.mode_import import ModeImport
    from pycme.preferences import edit_preferences

    path = tmp_path / "测试表.csv"
    path.write_bytes(b"mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv\n"
                     b"-1,0,200000000,100000000\n0,0,200000000,100000000\n1,0,200000000,100000000\n")
    for language in ("zh-CN", "en"):
        win.set_language(language)
        dialog = ModeImport(win, path)
        dialog.show()
        qt_app.processEvents()
        try:
            cancel = dialog.findChild(W.QDialogButtonBox).button(W.QDialogButtonBox.Cancel)
            assert ("放弃" if language == "zh-CN" else "discard") in hover(win, cancel)
            assert "μ" in header_help(win, dialog.table, 0)
            assert "rad/s" in header_help(win, dialog.table, 1)
            assert "MHz" in header_help(win, dialog.table, 4)
            assert "THz" in hover(win, dialog.fields["omega0"])
            assert "PCG64" in hover(win, dialog.fields["seed"])
        finally:
            dialog.close()
        seen = []

        def inspect(dialog):
            dialog.show()
            qt_app.processEvents()
            candidates = [*dialog.findChildren(W.QLineEdit), *dialog.findChildren(W.QCheckBox),
                          *dialog.findChildren(W.QComboBox), *dialog.findChildren(W.QLabel)]
            seen.append([hover(win, w) for w in candidates])
            dialog.reject()
            return 0

        monkeypatch.setattr(W.QDialog, "exec", inspect)
        win.create_dialog()
        edit_preferences(win)
        monkeypatch.setattr(W.QMessageBox, "exec", inspect)
        about.about(win)
        about.show_release(win, "current", "")
        assert len(seen) == 4
        for group, keyword in zip(seen, ("FFT", "DPI", "CPU", "GitHub"), strict=True):
            assert any(keyword in tip for tip in group), group


def test_open_grid_and_blind_study_keep_state_while_switching_hints(win, qt_app):
    win.open_grid()
    grid = win.grid
    win.open_study(2)
    study = win.study
    qt_app.processEvents()
    try:
        grid.power_min.setText("3e-")
        study.seed.setValue(43)
        study.manual.setCurrentText("SMI")
        for language in ("zh-CN", "en"):
            win.set_language(language)
            assert "mW" in hover(win, grid.power_min)
            assert "CPU" in hover(win, grid.workers)
            assert "GPU" in hover(win, grid.batch)
            assert hover(win, grid.mode) and hover(win, grid.direction)
            assert hover(win, grid.hold_duration)
            assert "E04" in hover(win, study.mode)
            assert "PCG64" in hover(win, study.seed)
            assert hover(win, study.suggest)
            assert "SMI" in hover(win, study.manual)
            assert not study.suggest.isChecked()
            assert study.seed.value() == 43 and study.manual.currentText() == "SMI"
            assert grid.power_min.text() == "3e-"
            win.hover_action.trigger()
            for item in (grid.save_button, study.suggest, grid.hold_button, study.workers):
                assert not hover(win, item) and not item.toolTip()
            win.hover_action.trigger()
    finally:
        study.close()
        grid.close()


def test_help_catalogue_pairs_use_both_languages_and_cover_all_parameter_keys():
    from pycme.editor import FIELDS, NORMAL
    from pycme.grid_ui import METRICS
    from pycme.help_topics import TOPICS

    for name, (zh, en) in TOPICS.items():
        assert zh.strip() != en.strip() and en.strip()
        assert any("一" <= c <= "鿿" for c in zh), name
        assert not any("一" <= c <= "鿿" for c in en), name
    assert set(FIELDS) <= TOPICS.keys()
    assert {"norm." + k for k in NORMAL} <= TOPICS.keys()
    assert set(METRICS) <= TOPICS.keys()


def test_grid_layer_and_metric_hints_preserve_selection_and_unsaved_review(win, qt_app):
    from PySide6.QtTest import QTest

    win.open_grid()
    grid = win.grid
    try:
        grid.columns.setValue(2)
        grid.rows.setValue(2)
        grid.samples.setValue(5)
        grid.duration.setText("250000")
        grid.units.setCurrentIndex(grid.units.findData("normalized"))
        grid.detuning_min.setText("-1")
        grid.detuning_max.setText("2")
        grid.power_min.setText("1")
        grid.power_max.setText("2")
        assert "X" in hover(win, grid.power_min)
        grid.run_button.click()
        assert grid.worker.wait(15000)
        QTest.qWait(50)
        assert grid.result.status == "completed", grid.status.text()
        grid.point_number.setValue(2)
        grid.layer.setCurrentIndex(grid.layer.findData("energy_j"))
        grid.point_number.setValue(3)
        grid.manual.setCurrentText("UCS")
        selected = grid.selected.copy()
        for language in ("zh-CN", "en"):
            win.set_language(language)
            qt_app.processEvents()
            assert "α" in axis_help(win, grid.overview, "bottom")
            assert "pJ" in hover(win, grid.layer)
            assert "pJ" in hover(win, grid.legend)
            grid.views.setCurrentIndex(2)
            qt_app.processEvents()
            pos = grid.metrics.visualItemRect(grid.metrics.item(0, 1)).center()
            assert hover(win, grid.metrics.viewport(), pos)
            win.hover_action.setChecked(False)
            assert not hover(win, grid.legend)
            win.hover_action.setChecked(True)
            grid.views.setCurrentIndex(0)
            assert grid.manual.currentText() == "UCS" and grid.selected == selected
    finally:
        grid.close()


def test_blind_result_headers_and_hints_reveal_no_answers(win, qt_app, tmp_path):
    from PySide6.QtTest import QTest
    from pycme.replay import SeedBatch
    from pycme.study import Study

    folder = tmp_path / "盲评"
    SeedBatch.create(folder, Study(targets=((0., 6.3),)), radius=3, step=5e-10)
    win.open_study(2)
    study = win.study
    try:
        study.reopen(folder)
        assert study.worker.wait(15000)
        QTest.qWait(50)
        assert study.report.rows[0].paper is None and not study.suggest.isChecked()
        assert study.layer.findData("candidate") == -1
        study.manual.setCurrentText("UCS")
        for language in ("zh-CN", "en"):
            win.set_language(language)
            qt_app.processEvents()
            assert study.manual.currentText() == "UCS"
            for col in (7, 8):
                assert study.table.item(0, col).text() == "—"
                hint = header_help(win, study.table, col)
                assert hint and "SMI" not in hint
            assert "SMI" not in hover(win, study.overview.viewport())
            assert study.report.rows[0].paper is None
    finally:
        study.close()
