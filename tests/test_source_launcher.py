"""Exercise the source entry without starting an interactive event loop."""

import os
from pathlib import Path
import subprocess
import sys

import pytest

import pycme_app


def answers(monkeypatch, *values):
    prompts = iter(values)

    def read(prompt):
        value = next(prompts)
        if value is None:
            raise EOFError
        return value

    monkeypatch.setattr("builtins.input", read)


@pytest.mark.parametrize("inputs", [("0",), (None,), ("2", "0"), ("", None)])
def test_quit_or_closed_input_does_not_start_the_desktop(monkeypatch, inputs):
    answers(monkeypatch, *inputs)
    assert pycme_app.main([]) == 0


@pytest.fixture
def source(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from pycme import messages

    monkeypatch.setattr(messages, "language", "zh-CN")
    monkeypatch.setattr(pycme_app, "PROFILE_DIR", tmp_path / "Source trial")
    return tmp_path


def test_two_choices_load_only_the_sweep_then_examples_are_available(source, monkeypatch, qt_app, capsys):
    from pycme import messages
    from pycme.workspace import Workspace

    seen = []

    def visit():
        win, = [w for w in qt_app.topLevelWidgets() if isinstance(w, Workspace) and w.isVisible()]
        page = win.current
        try:
            assert not win.queue.active and page.result is None
            assert Path(win.preferences.fileName()).parent == pycme_app.PROFILE_DIR
            assert win.pages == [page]
            assert page.filename.caption == "soliton_sweep.json"
            assert page.guide_section() == "run-soliton_sweep"
            assert page.editor.base.model.mu.size == 97
            assert page.editor.snapshot().perturbation.seed == 5
            assert len(page.editor.snapshot().scan.knots) == 8
            seen.append((messages.language, page.backend.currentData()))
            page.presets["E09-yu-v1"].trigger()
            assert win.current.editor.base.preset == "E09-yu-v1"
            assert win.pages == [page, win.current]
            assert win.open_lesson("seven_modes").editor.base.model.mu.size == 7
        finally:
            win.close()
            win.deleteLater()
        return 0

    monkeypatch.setattr(qt_app, "exec", visit)
    answers(monkeypatch, "", "")
    assert pycme_app.main([]) == 0
    out = capsys.readouterr().out
    assert "English" in out and "CPU" in out and "Soliton" in out
    answers(monkeypatch, "bad", "-1", "4", "2", "1")
    assert pycme_app.main([]) == 0
    assert "Choose a number" in capsys.readouterr().out
    assert seen == [("en", "cpu"), ("zh-CN", "cpu")]


def test_unavailable_cuda_does_not_switch_to_cpu(source, monkeypatch, capsys):
    missing = source / "missing.cubin"
    monkeypatch.setenv("PYCME_CUDA_IMAGE", str(missing))
    answers(monkeypatch, "1", "2", "0")
    assert pycme_app.main([]) == 0
    out = capsys.readouterr().out
    assert "PYCME_CUDA_IMAGE" in out
    assert out.count("Desktop language") == 1 and out.count("Compute backend") == 2
    assert os.environ["PYCME_CUDA_IMAGE"] == str(missing)
    assert not pycme_app.PROFILE_DIR.exists()


def test_frozen_desktop_uses_its_existing_preferences_without_prompts(source, monkeypatch):
    from pycme import desktop

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(desktop, "launch", lambda: 17)
    answers(monkeypatch)
    assert pycme_app.main([]) == 17


@pytest.mark.skipif(sys.platform != "win32", reason="Windows batch launcher")
def test_batch_finds_its_own_environment_from_another_directory(source):
    entry = Path(__file__).resolve().parents[1] / "start-pyCME.cmd"
    if not (entry.parent / ".venv/Scripts/python.exe").is_file():
        pytest.skip("The batch launcher uses the checkout's .venv")
    elsewhere = source / "启动 目录"
    elsewhere.mkdir()
    result = subprocess.run([os.environ["COMSPEC"], "/d", "/c", str(entry)],
                            cwd=elsewhere, input="\n0\n", capture_output=True,
                            encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Soliton" in result.stdout and "Compute backend" in result.stdout
    assert "Exiting the launcher" in result.stdout


def test_source_menu_picks_visible_device_by_number(source, monkeypatch):
    from pycme import cuda, desktop
    from PySide6.QtCore import QSettings

    cards = [dict(index=i, device=f"Card {i}", compute=a, supported=True)
             for i, a in enumerate(("sm_75", "sm_89"))]
    monkeypatch.setattr(cuda, "devices", lambda: cards)
    monkeypatch.setattr(cuda, "info", lambda device: cards[device])
    monkeypatch.setattr(desktop, "launch", lambda **opts: QSettings(
        str(opts["config_path"]), QSettings.IniFormat).value("cuda/device", type=int))
    answers(monkeypatch, "1", "2", "2")
    assert pycme_app.main([]) == 1
