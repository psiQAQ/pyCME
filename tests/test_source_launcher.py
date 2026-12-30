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


@pytest.mark.parametrize("stop", ["0", None])
def test_quit_or_closed_input_does_not_start_the_desktop(monkeypatch, stop):
    answers(monkeypatch, stop)
    assert pycme_app.main([]) == 0


@pytest.fixture
def source(monkeypatch, tmp_path):
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from pycme import messages

    monkeypatch.setattr(messages, "language", "zh-CN")
    monkeypatch.setattr(pycme_app, "PROFILE_DIR", tmp_path / "Source trial")
    return tmp_path


def test_english_cpu_defaults_and_changed_choices_reach_real_tabs(source, monkeypatch, qt_app, capsys):
    from pycme import messages
    from pycme.workspace import Workspace

    seen = []

    def visit():
        win, = [w for w in qt_app.topLevelWidgets() if isinstance(w, Workspace) and w.isVisible()]
        page = win.current
        try:
            assert not win.queue.active and page.result is None
            assert Path(win.preferences.fileName()).parent == pycme_app.PROFILE_DIR
            if page.editor.base.preset:
                assert page.editor.base.preset[:3] in page.filename.caption
            seen.append((messages.language, page.backend.currentData(),
                         page.editor.base.preset, page.editor.base.model.mu.size))
        finally:
            win.close()
            win.deleteLater()
        return 0

    monkeypatch.setattr(qt_app, "exec", visit)
    answers(monkeypatch, "bad", "-1", "4", "", "", "", "")
    assert pycme_app.main([]) == 0
    out = capsys.readouterr().out
    assert "English" in out and "CPU" in out and "Seven" in out
    assert "Choose a number" in out
    answers(monkeypatch, "1", "1", "2", "3", "2", "1", "3", "9", "1", "1")
    assert pycme_app.main([]) == 0
    assert "E09-yu-v1" in capsys.readouterr().out
    assert seen == [("en", "cpu", None, 7), ("zh-CN", "cpu", "E09-yu-v1", 257)]


def test_check_only_and_quoted_json_path_leave_settings_untouched(source, monkeypatch, capsys):
    from pycme import desktop

    def unexpected(*args, **kwargs):
        pytest.fail("Check mode must not open a window")

    monkeypatch.setattr(desktop, "launch", unexpected)
    target = source / "项目 A.json"
    target.write_bytes((desktop.EXAMPLES / "fixed_power.json").read_bytes())
    answers(monkeypatch, "1", "1", "4", f'"{target}"', "2")
    assert pycme_app.main([]) == 0
    out = capsys.readouterr().out
    assert target.name in out and "97 modes" in out
    assert not pycme_app.PROFILE_DIR.exists()


def test_unavailable_cuda_does_not_switch_to_cpu(source, monkeypatch, capsys):
    missing = source / "missing.cubin"
    monkeypatch.setenv("PYCME_CUDA_IMAGE", str(missing))
    answers(monkeypatch, "1", "2", "1", "1", "0")
    assert pycme_app.main([]) == 0
    assert "PYCME_CUDA_IMAGE" in capsys.readouterr().out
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
                            cwd=elsewhere, input="\n\n\n2\n", capture_output=True,
                            encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "English | CPU | 7 modes" in result.stdout
    assert "Setup check passed" in result.stdout
