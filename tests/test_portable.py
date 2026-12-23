"""Exercise the same desktop acceptance path as the frozen executable."""

import csv
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6", reason="requires the gui extra")
from pycme.archive import load_result
from pycme.selftest import self_test


def test_existing_directory_is_never_reused(tmp_path):
    sentinel = tmp_path / "report.json"
    sentinel.write_bytes(b"existing result")
    assert self_test(tmp_path) != 0
    assert sentinel.read_bytes() == b"existing result"


def test_stalled_worker_leaves_a_failure_report(tmp_path, monkeypatch):
    from unittest.mock import Mock

    monkeypatch.setenv("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "offscreen"))
    window = Mock()
    window.worker.wait.return_value = False
    monkeypatch.setattr("pycme.selftest.Window", lambda _: window)
    monkeypatch.setattr("pycme.selftest._exercise", Mock(side_effect=TimeoutError))
    output = tmp_path / "timeout"
    assert self_test(output) == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "failed" and not report["worker_stopped"]
    assert "did not stop" in report["error"]
    window.worker.wait.assert_called_once_with(5000)


def test_desktop_self_test_from_unrelated_working_directory(tmp_path):
    output = tmp_path / "微腔 结果"
    env = os.environ.copy()
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    entry = Path("pycme_app.py").resolve()
    run = subprocess.run([sys.executable, "-B", str(entry), "--self-test", str(output)],
                         env=env, cwd=tmp_path, capture_output=True, timeout=90)
    assert run.returncode == 0, run.stderr
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "passed" and report["worker_stopped"]
    assert report["max_reference_error"] <= 1e-8
    assert report["frozen"] is False
    project, actual = load_result(output / "七模 结果.h5")
    assert actual.status == "completed"
    np.testing.assert_array_equal(actual.amplitudes, project.run().amplitudes)
    with (output / "光谱 快照.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 7
    _, partial = load_result(output / "扫频 中止.h5")
    assert partial.status == "cancelled" and 1 < len(partial.time) < 641
    _, completed = load_result(output / "扫频 完整.h5")
    assert completed.status == "completed" and completed.amplitudes.shape == (641, 97)
    assert report["scan_samples"] == 641
    np.testing.assert_array_equal(partial.amplitudes, completed.amplitudes[:len(partial.time)])
    assert (output / "扫频.png").read_bytes().startswith(b"\x89PNG")
