"""Desktop language, commands and preferences as experienced by a user."""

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
        win.edits["power"].setText("1e-")
        win.set_language("en")
        assert win.run_button.text() == "Run"
        assert win.editor.form.labelForField(win.editor.rows["power"]).text().startswith("Pump")
        assert "gain" in win.guide_info.text()
        assert "samples" in win.message.text()
        assert win.sample_slider.value() == 2 and win.result is result
        assert win.edits["power"].text() == "1e-" and win.pending.isVisible()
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


def test_translating_open_scans_preserves_inputs_and_blind_review(qt_app):
    win = Window(EXAMPLE, language="zh-CN")
    win.show()
    win.open_grid()
    grid = win.grid
    grid.power_min.setText("3e-")
    win.open_study(2)
    study = win.study
    study.seed.setValue(43)
    study.manual.setCurrentText("SMI")
    try:
        win.set_language("en")
        assert grid.power_min.text() == "3e-"
        assert "scan" in grid.run_button.text().lower()
        assert study.seed.value() == 43 and study.manual.currentText() == "SMI"
        assert not study.suggest.isChecked()
        assert "Replay" in study.replay_one.text()
        assert "513 modes" in study.estimate.text()
        win.set_language("zh-CN")
        assert grid.run_button.text() == "运行扫描"
    finally:
        study.close()
        grid.close()
        win.close()
