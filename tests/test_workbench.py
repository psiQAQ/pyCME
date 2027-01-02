"""Desktop language, commands and preferences as experienced by a user."""

import math
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6 import QtCore, QtTest, QtWidgets

from pycme.desktop import Window


EXAMPLE = Path("examples/seven_modes.json")


def wait_for(check):
    deadline = QtCore.QDeadlineTimer(8000)
    while not check():
        assert not deadline.hasExpired()
        QtTest.QTest.qWait(10)


@pytest.fixture(autouse=True)
def restore_language(qt_app):
    from pycme.localization import install_language
    from pycme import messages

    language = messages.language
    yield
    install_language(language)


def test_language_changes_in_place_and_survives_relaunch(qt_app, tmp_path):
    config = tmp_path / "preferences.ini"
    win = Window(EXAMPLE, config_path=config, language="zh-CN")
    win.show()
    try:
        win.load_example("E01-pair-v1")
        win.run_button.click()
        wait_for(lambda: win.status == "completed")
        win.sample_slider.setValue(2)
        result = win.result
        win.edits["sample_every"].setText("1e-")
        win.set_language("en")
        assert win.run_button.text() == "Run"
        assert win.editor.label("sample_every").text() == "Stride K"
        assert "gain" in win.guide_info.text()
        assert "samples" in win.message.text()
        assert win.sample_slider.value() == 2 and win.result is result
        assert win.edits["sample_every"].text() == "1e-" and win.pending.isVisible()
        win.editor.reset_button.click()
    finally:
        win.close()
    reopened = Window(EXAMPLE, config_path=config)
    try:
        assert reopened.run_button.text() == "Run"
        reopened.set_language("zh-CN")
        assert reopened.run_button.text() == "运行仿真"
        assert "光子" in reopened.scale.currentText()
    finally:
        reopened.close()


def test_restore_loaded_parameters_after_save_as_marks_old_output_and_protects_changes(
        qt_app, tmp_path, monkeypatch):
    win = Window(EXAMPLE, language="en")
    win.show()
    box = QtWidgets.QMessageBox
    monkeypatch.setattr(box, "question", lambda *_: box.Cancel)
    try:
        assert win.system.currentData() is False
        win.edits["sample_every"].setText("2")
        win.run_button.click()
        wait_for(lambda: win.status == "completed")
        output = win.result
        win.save_file(tmp_path / "adjusted.json", "json")
        assert not win.dirty
        win.editor.reset_button.click()
        assert win.dirty and win.pending.isVisible() and win.result is output
        assert not win.confirm_changes()
        assert win.system.currentData() is False
    finally:
        win.dirty = False
        win.close()


def test_failed_input_is_not_replaced_by_previous_success_on_translation(qt_app):
    win = Window(EXAMPLE, language="en")
    win.show()
    try:
        win.run_button.click()
        wait_for(lambda: win.status == "completed")
        output = win.result
        win.edits["sample_every"].setText("1e-")
        win.run_button.click()
        assert win.status == "failed"
        win.set_language("zh-CN")
        assert win.status == "failed" and "请检查参数" in win.message.text()
        assert "每 K 步采样" in win.message.text()
        win.backend_changed()
        assert win.status == "failed" and "请检查参数" in win.message.text()
        win.set_language("en")
        assert "Check inputs" in win.message.text()
        assert win.result is output and win.edits["sample_every"].text() == "1e-"
    finally:
        win.dirty = False
        win.close()


def test_changed_noise_description_translates_both_ways(qt_app, edit_nodes):
    win = Window(EXAMPLE, language="en")
    win.load_example("E01-noise-v1")
    try:
        win.edits["seed"].setText("321")
        edit_nodes(win.editor, [(1, "TIME", .001)])
        win.run_button.click()
        wait_for(lambda: win.status != "running")
        assert "initial state or perturbation" in win.message.text()
        win.set_language("zh-CN")
        assert "初态或微扰" in win.message.text()
    finally:
        win.dirty = False
        win.close()


def test_current_layout_and_project_title_follow_the_selected_view(qt_app, tmp_path):
    config = tmp_path / "settings.ini"
    settings = QtCore.QSettings(str(config), QtCore.QSettings.IniFormat)
    settings.setValue("view/layout", 1)
    settings.sync()
    win = Window(EXAMPLE, config_path=config, language="en")
    try:
        assert win.system.currentData() is False
        win.switch_system(True)
        assert win.system.currentData() is True
        win.load_example("E01-pair-v1")
        assert win.system.currentData() == win.editor.base.normalized
        win.new_project(False, 97, True)
        win.set_language("zh-CN")
        assert win.filename.text() == "新建器件工程"
        win.new_project(True, 97, True)
        assert win.system.currentData() is True
        win.load_project(EXAMPLE)
        assert win.system.currentData() is False
    finally:
        win.dirty = False
        win.close()


def test_single_backend_build_hides_the_backend_selector_in_both_places(qt_app, monkeypatch):
    import sys

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    win = Window(EXAMPLE, language="en")
    try:
        assert win.backend.count() == 1 and win.backend.isHidden()
        simulation = win.menuBar().actions()[3].menu()
        assert not [a for a in simulation.actions() if a.text() == "Compute backend" and a.isVisible()]
    finally:
        win.close()


def test_menus_shortcuts_and_unsaved_project_guard(qt_app, tmp_path, monkeypatch, edit_nodes):
    win = Window(EXAMPLE, config_path=tmp_path / "ui.ini", language="en")
    win.show()
    qt_app.processEvents()
    menus = win.menuBar().actions()
    assert [a.text() for a in menus] == ["File", "Edit", "View", "Simulation",
                                         "Analysis", "Examples", "Settings", "Help"]
    menus[4].menu().aboutToShow.emit()
    assert not win.analysis_actions["time"].isEnabled()
    file = menus[0].menu()
    assert {"Ctrl+N", "Ctrl+O", "Ctrl+Shift+S"} <= {a.shortcut().toString() for a in file.actions()}
    simulate = menus[3].menu()
    run = next(a for a in simulate.actions() if a.shortcut().toString() == "F5")
    stop = next(a for a in simulate.actions() if a.shortcut().toString() == "Shift+F5")
    run.trigger()
    assert not run.isEnabled() and stop.isEnabled()
    wait_for(lambda: win.status == "completed")
    assert run.isEnabled() and not stop.isEnabled()
    menus[4].menu().aboutToShow.emit()
    assert win.analysis_actions["time"].isEnabled()
    def phase(dialog):
        dialog.phase.setText("0.25")
        dialog.phase.editingFinished.emit()

    edit_nodes(win.editor, phase)
    box = QtWidgets.QMessageBox
    choices = iter((box.Cancel, box.Save, box.Save))
    monkeypatch.setattr(box, "question", lambda *_: next(choices))
    win.open_path("examples/fixed_power.json")
    assert win.editor.snapshot().pumps[0].phase == pytest.approx(math.pi/2)
    saved = tmp_path / "new.json"
    paths = iter(("", str(saved)))
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *a, **kw: (next(paths), ""))
    assert not win.close()
    win.open_path("examples/fixed_power.json")
    assert win.editor.base.model.mu.size == 97
    from pycme import Project
    assert Project.load(saved).model.phase == pytest.approx(1.57079632679)
    assert win.close()


def test_preferences_create_independent_templates_and_preserve_loaded_inputs(qt_app, tmp_path):
    path = tmp_path / "defaults.ini"
    win = Window(EXAMPLE, config_path=path, language="en")
    win.new_project(True, 17, False)
    win.edits["seed"].setText("51")
    win.remember_project()
    win.new_project(False, 33, True)
    win.edits["seed"].setText("52")
    win.remember_project()
    win.save_file(tmp_path / "template.json", "json")
    win.editor.cards["noise"].header.click()
    win.frequency.setCurrentIndex(2)
    win.scale.setCurrentIndex(1)
    win.close()
    other = Window(EXAMPLE, config_path=path, language="en")
    assert other.editor.snapshot().model.mu.size == 7
    assert not other.editor.cards["noise"].header.isChecked()
    assert other.frequency.currentIndex() == 2 and other.scale.currentIndex() == 1
    for normalized, seed, size in ((True, 51, 17), (False, 52, 33)):
        saved = other.project_defaults(normalized)
        assert saved.normalized == normalized and saved.model.mu.size == size
        assert saved.perturbation.seed == seed and saved.preset is None
    other.load_example("E01-pair-v1")
    assert other.editor.base.preset == "E01-pair-v1"
    assert other.editor.base.model.mu.size == 97
    other.close()


def test_invalid_settings_cannot_change_the_scientific_project(qt_app, tmp_path):
    path = tmp_path / "broken.ini"
    path.write_text("[General]\nlanguage=unknown\n[view]\nfrequency=bad\n[defaults]\nphysical={oops", "utf-8")
    win = Window(EXAMPLE, config_path=path)
    assert win.project_defaults(False) is None
    assert win.editor.snapshot().model.mu.size == 7
    assert win.frequency.currentIndex() == 0
    win.close()


def test_gpu_mode_guidance_is_reachable_in_both_languages(qt_app, tmp_path, monkeypatch):
    from pycme import cuda
    from pycme.desktop import diagnostic
    from pycme.normalized import normalized_project

    project = normalized_project(modes=99)
    with pytest.raises(ValueError, match="centered modes") as rejected:
        cuda.validate(project)
    win = Window(EXAMPLE, config_path=tmp_path / "modes.ini", language="zh-CN")
    opened = []
    monkeypatch.setattr(win, "open_guide", lambda *, section: opened.append(section))
    try:
        for language, label in (("zh-CN", "GPU 模式数与 FFT"), ("en", "GPU mode counts and FFT")):
            win.set_language(language)
            actions = win.menuBar().actions()[-1].menu().actions()
            action, = [item for item in actions if item.text() == label]
            action.trigger()
            message = diagnostic(rejected.value, project)
            assert label in message and "CPU" in message and "101" in message
        assert opened == ["gpuWindows", "gpuWindows"]
    finally:
        win.close()


def test_unavailable_backend_and_missing_history_disable_run_and_hold(qt_app, tmp_path):
    from pycme.preferences import backend_key
    path = tmp_path / "settings.ini"
    settings = QtCore.QSettings(str(path), QtCore.QSettings.IniFormat)
    settings.setValue(backend_key(), "removed-device")
    settings.sync()
    win = Window(EXAMPLE, config_path=path, language="en")
    win.show()
    win.set_language("zh-CN")
    win.load_example("E02-ramp-v1")
    assert win.backend.currentIndex() == -1
    assert not win.run_button.isEnabled() and not win.hold_action.isEnabled()
    assert "后端" in win.message.text()
    win.backend.setCurrentIndex(0)
    assert win.run_button.isEnabled() and not win.hold_action.isEnabled()
    win.close()


def test_measured_csv_preview_and_preflight_use_the_original_rows(qt_app, tmp_path):
    from pycme.mode_import import ModeImport
    from pycme import Project
    path = tmp_path / "扫描 表.csv"
    text = ("mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv\n"
            "-1,1.5,200000000,300000000\n0,0,300000000,200000000\n"
            "1,2,410000000,100000000\n2,100000000000,510000000,210000000\n")
    path.write_bytes(text.encode())
    window = Window(EXAMPLE, language="en")
    dialog = ModeImport(window, path)
    assert dialog.table.model().rowCount() == 4
    assert dialog.table.model().index(2, 1).data() == "2"
    assert dialog.table.model().headerData(4, QtCore.Qt.Horizontal).endswith("MHz")
    assert window.editor.base.model.mu.size == 7
    dialog.fields["step"].setText("100000")
    dialog.validate()
    assert dialog.project is None and "unstable" in dialog.notice.text()
    dialog.fields["step"].setText("1")
    dialog.validate()
    assert dialog.project.model.mu.tolist() == [-1, 0, 1, 2]
    assert dialog.project.model.mode_table_csv == text
    assert dialog.project.perturbation.mu_min == -1
    assert dialog.project.perturbation.mu_max == 2
    assert Project.from_json(dialog.project.to_json()).model.mode_table_csv == text
    assert "samples" not in dialog.fields and dialog.project.sampling.step == 1e-12
    assert dialog.project.sampling.every == 50
    assert "5093" in dialog.notice.text()
    for field in ("omega0", "seed", "sample_every", "rms"):
        edit = dialog.fields[field]
        old = edit.text()
        edit.clear()
        dialog.validate()
        assert dialog.project is None and not dialog.confirm.isEnabled()
        assert dialog.form.labelForField(edit).text() in dialog.notice.text()
        edit.setText(old)
    path.write_bytes(text.replace("0,0,", "0,1,").encode())
    bad = ModeImport(window, path)
    assert bad.project is None and not bad.confirm.isEnabled()
    window.set_language("zh-CN")
    path.write_bytes(text.replace("0,0,300000000,200000000\n", "").encode())
    gap = ModeImport(window, path)
    assert not gap.confirm.isEnabled() and "零模" in gap.notice.text()
    window.close()


def test_remember_each_plot_layout_by_protocol_and_restore_only_one(qt_app, tmp_path):
    path = tmp_path / "图表偏好.ini"
    win = Window(EXAMPLE, config_path=path)
    win.show()
    try:
        win.panels[0].remove.click()
        win.panels[0].wave_unit.setCurrentIndex(2)
        win.panels[1].content.setCurrentIndex(win.panels[1].content.findData("port"))
        controls = win.panels[1].slow
        controls.left.kind.setCurrentIndex(controls.left.kind.findData("through_comb"))
        controls.right.kind.setCurrentIndex(controls.right.kind.findData("none"))
        assert [p.kind for p in win.panels] == ["wave", "port"]
        win.switch_system(True)
        assert [p.kind for p in win.panels] == ["spectrum", "wave", "cavity"]
        win.panels[1].remove.click()
        win.panels[0].remove.click()
        assert win.panels[0].kind == "cavity" and win.frequency is None
        win.switch_system(False)
        assert [p.kind for p in win.panels] == ["wave", "port"]
        win.switch_system(True, choice="keep")
        assert [p.kind for p in win.panels] == ["cavity"]
    finally:
        win.dirty = False
        win.close()
    win = Window(EXAMPLE, config_path=path, language="en")
    try:
        assert [p.kind for p in win.panels] == ["wave", "port"]
        assert win.panels[0].wave_unit.currentData() == "watts"
        assert win.panels[1].slow.left.kind.currentData() == "through_comb"
        assert win.panels[1].slow.right.kind.currentData() == "none"
        win.restore_layout()
        assert [p.kind for p in win.panels] == ["spectrum", "wave", "cavity"]
        win.new_project(True, 7, True)
        assert [p.kind for p in win.panels] == ["cavity"]
    finally:
        win.dirty = False
        win.close()


def test_saved_spectrum_upgrades_once_then_keeps_phase_settings(qt_app, tmp_path):
    path = tmp_path / "历史.ini"
    settings = QtCore.QSettings(str(path), QtCore.QSettings.IniFormat)
    settings.setValue("plots/device", '[{"kind":"spectrum","frequency":"cold","scale":"linear"}]')
    settings.sync()
    w = Window(EXAMPLE, config_path=path)
    try:
        panel, = w.panels
        assert panel.frequency.currentData() == "cold" and panel.scale.currentData() == "db"
        panel.scale.setCurrentIndex(0)
        panel.relative_phase.trigger()
        panel.gate.setChecked(True)
        panel.threshold.setValue(-15)
        panel.show_intensity.click()
    finally:
        w.close()
    w = Window(EXAMPLE, config_path=path, language="en")
    try:
        panel, = w.panels
        assert panel.frequency.currentData() == "cold" and panel.scale.currentData() == "linear"
        assert panel.relative_phase.isChecked() and panel.gate.isChecked()
        assert panel.threshold.value() == -15
        assert panel.show_phase.isChecked() and not panel.show_intensity.isChecked()
        assert panel.relative_phase.text().isascii()
        w.restore_layout()
        restored = w.panels[0]
        assert restored.scale.currentData() == "db" and restored.raw_phase.isChecked()
        assert restored.show_intensity.isChecked() and not restored.gate.isChecked()
    finally:
        w.close()


def test_two_spectra_follow_focus_and_keep_independent_settings(qt_app):
    w = Window(EXAMPLE, language="en")
    w.show()
    try:
        first, second = w.panels[:2]
        second.content.setCurrentIndex(second.content.findData("spectrum"))
        assert w.frequency is second.frequency
        w.frequency_menu.aboutToShow.emit()
        w.frequency_menu.actions()[1].trigger()
        assert first.frequency.currentIndex() == 0 and second.frequency.currentIndex() == 1
        first.scale.setFocus()
        qt_app.processEvents()
        assert w.scale is first.scale
        w.scale_menu.aboutToShow.emit()
        w.scale_menu.actions()[0].trigger()
        assert first.scale.currentData() == "linear" and second.scale.currentData() == "db"
        first.remove.click()
        assert w.scale is second.scale
        second.remove.click()
        assert not w.scale_menu.isEnabled() and w.scale is None
        w.add_plot.click()
        assert w.scale_menu.isEnabled() and w.scale is not None
    finally:
        w.close()


def test_corrupted_plot_choice_is_local_and_does_not_override_legacy_units(qt_app, tmp_path):
    path = tmp_path / "mixed.ini"
    settings = QtCore.QSettings(str(path), QtCore.QSettings.IniFormat)
    settings.setValue("view/frequency", 2)
    settings.setValue("view/scale", 1)
    settings.setValue("plots/normalized", '[{"kind":"port","lines":true}, {"kind":"unknown"}]')
    settings.sync()
    w = Window(EXAMPLE, config_path=path)
    try:
        assert w.frequency.currentData() == "reference" and w.scale.currentData() == "db"
        w.switch_system(True)
        assert w.frequency is None and [p.kind for p in w.panels] == ["port", "wave"]
        w.switch_system(False)
        assert w.frequency.currentData() == "reference"
        w.new_project(True, 7, True)
        assert [p.kind for p in w.panels] == ["port", "wave"]
        assert w.panels[0].slow.left.kind.currentData() == "through_total"
        assert w.panels[0].slow.right.kind.currentData() == "through_comb"
        assert w.eta_edit.text() == ""
        w.dirty = False
        assert not w.open_path(tmp_path / "missing.h5")
        assert [p.kind for p in w.panels] == ["port", "wave"]
    finally:
        w.dirty = False
        w.close()


def test_cuda_picker_preserves_config_and_queued_device(qt_app, tmp_path, monkeypatch):
    import json
    from pycme import cuda

    probes = []

    def devices():
        probes.append(True)
        return [dict(index=i, device=f"Test {i}", compute=arch, supported=True)
                for i, arch in enumerate(("sm_75", "sm_89"))]

    monkeypatch.setattr(cuda, "devices", devices)
    win = Window(EXAMPLE, config_path=tmp_path / "settings.ini", language="en")
    try:
        assert not probes and win.gpu_device.isHidden()
        win.backend.setCurrentIndex(win.backend.findData("cuda"))
        assert win.gpu_device.currentData() == 0
        assert "Test 0" in win.gpu_device.currentText()
        win.gpu_device.setCurrentIndex(1)
        state = win.capture_state()
        win.gpu_device.setCurrentIndex(0)
        win.restore_state(state)
        assert win.gpu_device.currentData() == 1
        monkeypatch.setattr(win.queue, "submit", lambda *args: None)
        win.start()
        win.gpu_device.setCurrentIndex(0)
        assert win.submission[1:] == ("cuda", 1)
        win.submission = None
    finally:
        win.close()

    config = tmp_path / "gpu.json"
    data = dict(json.loads(EXAMPLE.read_text(encoding="utf-8")), backend="cuda", device=1)
    config.write_text(json.dumps(data), encoding="utf-8")
    w = Window(config, config_path=tmp_path / "user.ini", language="en")
    try:
        assert w.backend.currentData() == "cuda"
        assert w.gpu_device.currentData() == 1
    finally:
        w.close()
