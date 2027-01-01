"""Observe the input curve independently from the last integration snapshot."""
import os
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires gui")
from PySide6 import QtWidgets as W

from pycme.desktop import Window
from pycme.herr import herr
from pycme.normalized import from_device


@pytest.fixture
def page(qt_app, monkeypatch):
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: W.QMessageBox.Discard)
    win = Window(Path("examples/seven_modes.json"), language="zh-CN")
    win.show()
    qt_app.processEvents()
    yield win
    win.close()
    qt_app.processEvents()


def choose(box, key):
    index = box.findData(key)
    assert index >= 0, key
    box.setCurrentIndex(index)


def test_axes_and_independent_dispersion_units(page):
    p = herr()
    page.display_project(p, "E02")
    a, b, c = page.panels
    for panel in (a, b, c):
        choose(panel.content, "dispersion")
    m = p.model
    hz = 10000*m.mu**2/2 - 130*m.mu**3/6
    omega = m.omega0/(2*np.pi)
    fsr = m.d1/(2*np.pi)
    pump = omega - m.detuning/(2*np.pi)
    for key, expected in (("cold", (omega+fsr*m.mu+hz)/1e12),
                          ("reference", (pump+fsr*m.mu)/1e12),
                          ("relative", fsr*m.mu/1e9), ("mode", m.mu)):
        choose(a.frequency, key)
        x, y = a.curve.getData()
        np.testing.assert_allclose(x, expected, rtol=1e-14)
        np.testing.assert_allclose(y, hz*1e-6, rtol=1e-14)
        assert y[50] == 0.
    choose(a.dispersion_unit, "kHz")
    np.testing.assert_allclose(a.curve.getData()[1], b.curve.getData()[1]*1000, rtol=1e-14)
    assert "kHz" in a.plot.getAxis("left").labelText
    assert "MHz" in b.plot.getAxis("left").labelText
    page.set_language("en")
    assert "Initial" in a.info.text()
    page.display_project(from_device(p), "normalized")
    a = page.panels[0]
    choose(a.content, "dispersion")
    assert a.dispersion_unit.isHidden() and not a.frequency.isEnabled()
    x, y = a.curve.getData()
    np.testing.assert_array_equal(x, m.mu)
    np.testing.assert_allclose(y, 2*hz*2*np.pi/m.kappa[50], rtol=1e-14)
    assert "Hz" not in a.plot.getAxis("left").labelText


def test_dispersion_comparison_only_shows_distinct_curves_on_identical_modes(page):
    other = page.project
    p = herr()
    page.display_project(p, "E02")
    panel = page.panels[0]
    choose(panel.content, "dispersion")
    right = panel.plot.getAxis("right")
    assert not right.isVisible() and panel.link_axes.isHidden()
    page.editor.source.buttons["polynomial"].click()
    page.edits["d2"].setText(".011")
    assert right.isVisible() and panel.link_axes.isChecked()
    assert right.linkedView() is panel.plot.getViewBox()
    np.testing.assert_array_equal(panel.curve.getData()[0], panel.original.getData()[0])
    np.testing.assert_allclose(panel.original.getData()[1], p.model.dint/(2*np.pi*1e6))
    panel.link_axes.click()
    assert right.linkedView() is panel.right.view
    assert panel.original.getViewBox() is panel.right.view
    panel.draw_dispersion(p, preset=p)
    assert not right.isVisible() and panel.link_axes.isHidden()
    assert panel.original.getData()[0] is None
    panel.draw_dispersion(p, preset=other)
    assert not right.isVisible()


def test_dispersion_uses_current_input_not_a_stale_result(page, edit_nodes):
    p = page.project
    page.worker.result = p.run()
    page.changed = False
    page.show_result()
    page.sample_slider.setValue(2)
    a, b = page.panels[:2]
    choose(a.content, "dispersion")
    choose(b.content, "dispersion")
    choose(a.frequency, "reference")
    old = a.curve.getData()[0].copy()
    edit_nodes(page.editor, [(0, "DELTA", "1e-7")])
    assert page.pending.isVisible()
    new = page.editor.snapshot()
    expected = (new.model.omega0-new.model.detuning+new.model.d1*new.model.mu)/(2*np.pi*1e12)
    np.testing.assert_allclose(a.curve.getData()[0], expected, rtol=1e-13, atol=0)
    assert not np.array_equal(old, expected)
    page.edits["d2"].setText("1e-")
    for panel in (a, b):
        assert panel.curve.getData()[0] is None
        assert "输入" in panel.info.text()
    page.edits["d2"].setText("3e-8")
    np.testing.assert_allclose(b.curve.getData()[1], 3e-8*new.model.mu**2/2)
    assert page.result is not None and page.sample_slider.value() == 2


def test_normalized_waveform_explains_a_saved_physical_unit_without_back_conversion(page):
    page.switch_system(True)
    wave = page.panels[1]
    wave.preferred_wave = "watts"
    page.change_units()
    assert wave.wave_unit.currentData() == "normalized"
    assert "无量纲" in wave.info.text()
    page.set_language("en")
    assert "dimensionless" in wave.info.text()
    assert page.switch_system(False)
    assert page.switch_system(True, choice="keep")
    assert page.panels[1].preferred_wave == "watts"
    assert page.panels[1].wave_unit.currentData() == "normalized"


def test_manual_e02_and_preserving_file_after_selecting_builtin(page, tmp_path, edit_nodes):
    from pycme import Dispersion, Project, dispersion_curve

    page.load_example("E02-rk4-v1")
    editor = page.editor
    base = editor.base
    assert not editor.modes.isEnabled()
    assert editor.source.currentData() == "builtin"
    choose(page.panels[0].content, "dispersion")
    panel = page.panels[0]
    np.testing.assert_allclose(panel.curve.getData()[1][[0, -1]], [15.2083333333, 9.7916666667])
    editor.source.buttons["polynomial"].click()
    assert editor.snapshot().same_calculation(base)
    assert float(page.edits["d3"].text()) == -130
    for unit in ("mHz", "μHz", "Hz", "kHz", "MHz", "Hz"):
        choose(editor.units["d3"], unit)
        assert editor.snapshot().same_calculation(base)
    page.edits["d3"].setText("0")
    edit_nodes(editor, [(0, "POWER", 120)])
    np.testing.assert_allclose(panel.curve.getData()[1][[0, -1]], [12.5, 12.5])
    assert page.exploring
    src = tmp_path/"色散 文件.dispersion.json"
    curve = Dispersion(base.model.mu, base.model.mu**2*3)
    curve.save(src)
    page.import_curve(src, confirm=False)
    assert editor.source.currentData() == "file" and str(src) in editor.file_name.toolTip()
    np.testing.assert_allclose(dispersion_curve(editor.snapshot()).values, curve.values)
    editor.source.buttons["builtin"].click()
    m = editor.snapshot().model
    assert m.power == .12
    np.testing.assert_array_equal(m.dint, base.model.dint)
    assert page.exploring
    editor.source.buttons["polynomial"].click()
    assert float(page.edits["d3"].text()) == 0
    editor.source.buttons["file"].click()
    path = tmp_path/"探索.json"
    page.save_file(path, "json")
    assert str(src) not in path.read_text(encoding="utf-8")
    saved = Project.load(path)
    src.unlink()
    page.load_project(path)
    assert editor.snapshot().to_json() == saved.to_json()
    assert page.exploring
    editor.source.buttons["builtin"].click()
    editor.reset_button.click()
    assert editor.snapshot().same_calculation(saved)
    page.restore_preset(confirm=False)
    assert editor.snapshot().to_json() == base.to_json() and not page.exploring


def test_mode_window_does_not_implicitly_change_on_backend_switch(page, tmp_path):
    from pycme import Dispersion, Project

    p = Project.load("examples/fixed_power.json")
    page.display_project(p, "fixed")
    editor = page.editor
    assert editor.source.buttons["builtin"].isHidden()
    editor.modes.setText("100")
    editor.modes.editingFinished.emit()
    assert editor.modes.text() == "101"
    full = editor.snapshot()
    mu = np.arange(-50, 51)
    src = tmp_path/"curve.dispersion.json"
    Dispersion(mu, 6000*mu**2).save(src)
    page.import_curve(src, confirm=False)
    editor.modes.setText("97")
    cropped = editor.snapshot()
    np.testing.assert_array_equal(cropped.initial, full.initial[2:-2])
    assert len(cropped.modal_data.curve.mu) == 101
    editor.modes.setText("129")
    with pytest.raises(ValueError, match="14"):
        editor.snapshot()
    editor.modes.setText("95")
    choose(page.backend, "cuda")
    assert editor.gpu_modes.isVisible() and editor.gpu_modes.currentIndex() == -1
    assert len(editor.snapshot().initial) == 95
    assert editor.gpu_modes.findData(129) < 0 and editor.gpu_modes.findData(101) >= 0
    choose(editor.gpu_modes, 101)
    np.testing.assert_array_equal(editor.snapshot().initial, full.initial)
    choose(page.backend, "cpu")
    assert editor.modes.text() == "101"


def test_drafts_never_back_convert_inputs_even_when_the_other_side_is_invalid(page, tmp_path):
    from pycme import Project, load_parameters

    p = Project.load("examples/fixed_power.json")
    page.display_project(p, "demo")
    e = page.editor
    base = e.snapshot()
    page.system.buttons[True].click()
    assert e.snapshot().normalized and not e.snapshot().physical
    assert float(e.edits["d2"].text()) == .12
    assert e.units["d2"].isHidden() and not e.edits["omega0"].isVisible()
    np.testing.assert_array_equal(e.snapshot().initial, p.initial)
    e.edits["d2"].setText(".15")
    page.eta_edit.setText(".3")
    normalized = e.snapshot()
    page.save_file(tmp_path/"归一化.parameters.json", "parameters")
    with pytest.raises(ValueError, match="representation"):
        load_parameters(tmp_path/"归一化.parameters.json", normalized=False)
    page.switch_system(False)
    assert e.snapshot().to_json() == base.to_json() and not page.eta_edit.isVisible()
    e.edits["kappa0"].setText("1e-")
    assert not page.switch_system(True, choice="convert")
    assert e.edits["kappa0"].text() == "1e-" and page.system.currentData() is False
    page.switch_system(True, choice="keep")
    assert e.snapshot().to_json() == normalized.to_json() and page.eta_value() == .3
    assert page.eta_changed and page.dirty
    page.switch_system(False)
    assert e.edits["kappa0"].text() == "1e-"
    e.edits["kappa0"].setText("0")
    assert not page.switch_system(True, choice="cancel")
    assert page.switch_system(True, choice="convert")
    assert float(e.edits["d2"].text()) == .24 and e.snapshot().model.fixed_x
    assert page.eta_value() == 1.
    assert page.switch_system(False)
    assert e.snapshot().model.kappa0[0] == 0


def test_file_replacement_and_reference_prompt_are_transactional(page, monkeypatch, tmp_path):
    from pycme import Dispersion, Project

    p = Project.load("examples/fixed_power.json")
    page.display_project(p, "fixed")
    e = page.editor
    path = tmp_path/"实测.dispersion.json"
    curve = Dispersion(p.model.mu, p.model.mu**2*1.2e7, metadata={"omega0_hz": 193e12})
    curve.save(path)
    def cancel(box):
        assert any("参考频率不同" in label.text() for label in box.findChildren(W.QLabel))
        return W.QDialog.Rejected
    monkeypatch.setattr(W.QDialog, "exec", cancel)
    assert not page.import_curve(path)
    assert not page.dirty and e.snapshot().to_json() == p.to_json()
    monkeypatch.setattr(W.QDialog, "exec", lambda box: W.QDialog.Accepted)
    assert page.import_curve(path)
    original = e.snapshot().to_json()
    path.write_text("{}", encoding="utf-8")
    assert not page.import_curve(path)
    assert e.snapshot().to_json() == original
    path.unlink()
    Dispersion(p.model.mu, -p.model.mu**2*3).save(path)
    assert page.import_curve(path)
    assert e.snapshot().to_json() != original
    page.switch_system(True)
    earlier = e.snapshot().to_json()
    assert not page.import_curve(path)
    assert e.snapshot().to_json() == earlier
    dst = tmp_path/"无量纲.dispersion.json"
    page.save_file(dst, "dispersion")
    assert Dispersion.load(dst, normalized=True).normalized


def test_reorder_is_non_destructive_and_each_draft_prompts_before_close(page, qt_app, monkeypatch):
    from PySide6 import QtCore, QtTest

    e = page.editor
    head = e.cards["device"].header
    head.click()
    assert not e.cards["device"].content.isVisible()
    e.edits["d4"].setText("3e-")
    target = e.cards["dispersion"].header
    qt_app.processEvents()
    start = head.rect().center()
    finish = head.mapFromGlobal(target.mapToGlobal(target.rect().center()))
    QtTest.QTest.mousePress(head, QtCore.Qt.LeftButton, pos=start)
    QtTest.QTest.mouseMove(head, finish)
    QtTest.QTest.mouseRelease(head, QtCore.Qt.LeftButton, pos=finish)
    assert e.layout_state()[0][0] == "dispersion" and not head.isChecked()
    page.set_language("en")
    assert e.edits["d4"].text() == "3e-" and not e.units["d4"].isEnabled()
    e.edits["d4"].setText("0")
    e.edits["sample_every"].setText("3")
    page.switch_system(True)
    e.edits["sample_every"].setText("5")
    page.switch_system(False)
    answers = iter([W.QMessageBox.Discard, W.QMessageBox.Cancel])
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: next(answers))
    assert not page.confirm_changes()
    assert e.edits["sample_every"].text() == "3"
    page.switch_system(True, choice="keep")
    assert e.edits["sample_every"].text() == "5"
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: W.QMessageBox.Discard)


def test_exchange_normalized_case_preserves_the_preset_in_its_new_units(page, tmp_path):
    from pycme import load_parameters

    page.load_example("E02-rk4-v1")
    page.switch_system(True)
    original = page.editor.snapshot()
    path = tmp_path/"说明.parameters.json"
    page.save_file(path, "parameters")
    p = load_parameters(path, normalized=True)
    assert p.preset == original.preset
    page.display_project(p, path)
    assert page.editor.source.currentData() == "builtin"
    assert page.editor.snapshot().to_json() == p.to_json()
    page.editor.source.select("polynomial")
    rate = original.model.kappa[50]
    assert float(page.edits["d3"].text()) == pytest.approx(-2*np.pi*130/rate)
    assert page.editor.snapshot().same_calculation(p)
    page.edits["d3"].setText("0")
    assert page.editor.snapshot().model.dint[0] == page.editor.snapshot().model.dint[-1]
    page.editor.source.select("builtin")
    assert page.editor.snapshot().same_calculation(p)


def test_legacy_default_converts_on_new_but_never_on_open(page, tmp_path):
    from PySide6 import QtCore
    from dataclasses import replace
    from pycme import Project, configure_modes, preferences
    from pycme.project import LEGACY_NOISE, CENTER_NOISE
    p = Project.load("examples/fixed_power.json")
    old = Project(p.model, replace(p.perturbation, algorithm=LEGACY_NOISE), p.time_s, scan=p.scan,
                  **p.solver)
    old = configure_modes(old, modes=33).as_path()
    settings = QtCore.QSettings(str(tmp_path/"prefer.ini"), QtCore.QSettings.IniFormat)
    settings.setValue(preferences.template_key(False), old.to_json())
    template = preferences.load_template(settings, False)
    assert template.perturbation.algorithm == CENTER_NOISE
    np.testing.assert_array_equal(template.initial_full, p.initial_full)
    assert len(template.initial) == 33
    assert settings.value(preferences.template_key(False)) == old.to_json()
    page.display_project(old, "old")
    assert page.editor.snapshot().to_json() == old.to_json()


def test_incomplete_first_draft_can_use_defaults_or_cancel(page, monkeypatch, tmp_path):
    from PySide6 import QtCore
    page.preferences = QtCore.QSettings(str(tmp_path/"默认.ini"), QtCore.QSettings.IniFormat)
    page.edits["kappa0"].setText("1e-")
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: W.QMessageBox.Cancel)
    assert not page.switch_system(True)
    assert page.edits["kappa0"].text() == "1e-"
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: W.QMessageBox.Yes)
    assert page.switch_system(True)
    assert page.editor.snapshot().normalized
    page.eta_edit.setText(".21")
    page.remember_project()
    assert page.project_defaults(True).postprocess_eta == .21
    assert page.switch_system(False)
    assert page.edits["kappa0"].text() == "1e-"


@pytest.mark.parametrize("kind,action", [("dispersion", "导入 → 色散"), ("parameters", "导入 → 参数")])
def test_file_open_recognizes_exchange_files_without_the_suffix(page, tmp_path, kind, action):
    path = tmp_path/"test.json"
    page.save_file(path, kind)
    snapshot = page.editor.snapshot().to_json()
    assert not page.open_path(path)
    assert action in page.message.text()
    assert page.editor.snapshot().to_json() == snapshot


def test_preflight_applies_only_the_final_window_and_fsr(page, tmp_path):
    from pycme import Project

    page.display_project(Project.load("examples/fixed_power.json"))
    page.edits["d2"].setText("0.1")
    page.edits["d1"].setText("1")
    p = page.editor.snapshot()
    assert np.diff(p.model.omega[:2])[0]/(2*np.pi*1e6) == pytest.approx(995.25)
    page.save_file(tmp_path/"fsr.json", "json")
    assert Project.load(tmp_path/"fsr.json").same_calculation(p)
    page.edits["d2"].setText("24")
    assert page.preview is None
    page.editor.modes.setText("65")
    page.editor.modes.editingFinished.emit()
    assert page.editor.snapshot().model.mu.size == 65


def test_undo_restores_eta_and_a_disabled_field_cannot_steal_the_error(page):
    from pycme.normalized import normalized_project

    p = normalized_project().with_analysis_eta(.3)
    page.display_project(p)
    page.eta_edit.setText(".6")
    page.editor.reset_button.click()
    assert page.eta_value() == .3 and not page.eta_changed
    page.load_example("E02-rk4-v1")
    page.editor.source.select("polynomial")
    page.edits["d3"].setText("1e-")
    page.editor.source.select("builtin")
    page.edits["sample_every"].setText("1e-")
    page.start()
    assert page.status == "failed" and "sample_every" in page.message.text() and "d3" not in page.message.text()


def test_both_textbooks_exchange_the_five_mode_curve_in_the_correct_units(page, tmp_path):
    import re
    from pycme import Project
    from pycme.dispersion import Dispersion, dispersion_curve
    from pycme.mode_import import ModeImport

    def inputs(language):
        chapters = Path("examples/guide") / language / "chapters"
        marker = "<!-- anchor:five-modes -->"
        lesson, = (text.split(marker, 1)[1] for path in chapters.glob("*.md")
                   if marker in (text := path.read_text(encoding="utf-8")))
        return re.findall(r"```(?:csv|json)\n([\s\S]*?)\n```", lesson.split("\n## ", 1)[0])

    csv, device, normalized = inputs("")
    assert inputs("") == inputs("en")
    paths = [tmp_path/name for name in ("器件.csv", "工程.json", "无量纲.json")]
    for path, content in zip(paths, (csv, device, normalized), strict=True):
        path.write_text(content+"\n", encoding="utf-8")
    modal = ModeImport(page, paths[0])
    modal.validate()
    assert modal.project is not None, modal.notice.text()
    page.display_project(modal.project)
    losses = page.project.model.kappa.copy()
    np.testing.assert_allclose(losses/(2*np.pi*1e6), 200)
    for index in (1, 2):
        if index == 2:
            assert page.switch_system(True)
        before = page.editor.snapshot()
        expected = Dispersion.load(paths[index], normalized=index==2)
        np.testing.assert_allclose(dispersion_curve(before).values, expected.values, rtol=2e-15)
        assert not page.import_curve(paths[3-index], confirm=False)
        assert page.editor.snapshot().same_calculation(before)
        assert page.import_curve(paths[index], confirm=False)
        np.testing.assert_array_equal(page.editor.snapshot().model.kappa, losses)
        page.save_file(tmp_path/f"export{index}.json", "dispersion")
        loaded = Dispersion.load(tmp_path/f"export{index}.json", normalized=index==2)
        np.testing.assert_array_equal(loaded.values, expected.values)

    assert page.switch_system(False)
    page.editor.modes.setText("3")
    page.editor.modes.editingFinished.emit()
    for kind, rows in (("active", 3), ("dispersion", 5)):
        path = tmp_path/f"{kind}.json"
        page.save_file(path, kind)
        curve = Dispersion.load(path, normalized=False)
        assert len(curve.values) == rows and curve.active_window == (-1, 1)
    path = tmp_path/"project.json"
    page.save_file(path, "json")
    page.display_project(Project.load(path))
    page.editor.modes.setText("5")
    page.editor.modes.editingFinished.emit()
    p = page.editor.snapshot()
    np.testing.assert_array_equal(p.model.kappa, losses)
    np.testing.assert_allclose(p.model.dint/(2*np.pi), [48e6, 12e6, 0., 12e6, 48e6], rtol=2e-15)


def test_curve_preview_offers_each_window_once(page, monkeypatch):
    from pycme import Dispersion, Project
    from pycme.controls import Selector
    from pycme.exchange_ui import preview

    page.display_project(Project.load("examples/fixed_power.json"), "fixed")
    mu = np.arange(-50, 51)
    windows = []

    def inspect(dialog):
        picker = dialog.findChild(Selector)
        windows.append([picker.itemData(i) for i in range(picker.count())])
        picker.setCurrentIndex(picker.count()-1)
        return W.QDialog.Accepted

    monkeypatch.setattr(W.QDialog, "exec", inspect)
    for active in ((-50, 50), (-48, 48), (-32, 32)):
        curve = Dispersion(mu, 12e6*mu**2, active_window=active)
        assert preview(page, "101.dispersion.json", curve) == (-50, 50)
    assert windows == [[(-48, 48), (-50, 50)], [(-48, 48), (-50, 50)],
                       [(-48, 48), (-32, 32), (-50, 50)]]


def test_real_draft_and_export_prompts_keep_cancel_and_replace(page, monkeypatch, tmp_path, edit_nodes):
    from PySide6 import QtCore
    from pycme import Project, Dispersion, configure_modes, dispersion_curve

    original = configure_modes(Project.load("examples/fixed_power.json"), modes=101)
    cropped = configure_modes(original, curve=dispersion_curve(original), modes=97)
    page.display_project(cropped, "scan")
    choices = iter(["继续使用已有参数", "取消", "从工程重新转换", "使用归一化默认值",
                    "取消", "完整色散表", "当前窗口"])
    execute = W.QMessageBox.exec

    def pick(box):
        name = next(choices)
        button = next(b for b in box.buttons() if b.text() == name)
        QtCore.QTimer.singleShot(0, button.click)
        return execute(box)

    monkeypatch.setattr(W.QMessageBox, "exec", pick)
    assert page.switch_system(True)
    edit_nodes(page.editor, [(0, "POWER", 2.8)])
    edited = page.editor.snapshot()
    assert page.switch_system(False) and page.switch_system(True)
    assert page.editor.snapshot().same_calculation(edited)
    assert page.switch_system(False)
    assert not page.switch_system(True)
    assert page.editor.snapshot().same_calculation(cropped)
    assert page.switch_system(True)
    assert not page.editor.snapshot().same_calculation(edited)
    assert page.switch_system(False) and page.switch_system(True)
    assert page.editor.snapshot().normalized and page.editor.snapshot().modal_data is None
    assert page.switch_system(False)
    monkeypatch.setattr(page, "export_destination", lambda kind: str(tmp_path / (kind+".json")))
    assert not page.export_curve() and not list(tmp_path.iterdir())
    for name, size in (("dispersion", 101), ("active", 97)):
        assert page.export_curve()
        curve = Dispersion.load(tmp_path / (name+".json"), normalized=False)
        assert len(curve.mu) == size and curve.active_window == (-48, 48)
    assert page.editor.snapshot().to_json() == cropped.to_json()
    assert next(choices, None) is None
