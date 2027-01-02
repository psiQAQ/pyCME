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


def test_packaged_workflow_includes_dimensionless_multipump_and_reopened_hold(qt_app, tmp_path):
    target = tmp_path / "参数与停扫"
    code = self_test(target, panel=True)
    report = json.loads((target / "report.json").read_text(encoding="utf-8"))
    assert code == 0, report
    assert report["worker_stopped"] and report["status"] == "passed"
    assert report["workspace"] and report["pumps"] == 3
    project, result = load_result(target / "多泵浦.h5")
    assert result.steps == report["steps"] == 2407 and len(result.time) == report["samples"] == 241
    assert result.final_time > result.time[-1]
    assert report["hold_steps"] == 10
    assert report["runtime"]["backend"] == "cpu"


def test_existing_directory_is_never_reused(tmp_path):
    sentinel = tmp_path / "report.json"
    sentinel.write_bytes(b"existing result")
    assert self_test(tmp_path) != 0
    assert self_test(tmp_path, examples=True) == 2
    assert sentinel.read_bytes() == b"existing result"


def test_missing_lesson_stops_the_examples_check(tmp_path, monkeypatch, qt_app):
    import shutil

    shutil.copy("examples/seven_modes.json", tmp_path)
    (tmp_path / "guide/zh").mkdir(parents=True)
    (tmp_path / "guide/zh/index.html").write_text('<section id="E01"></section>', encoding="utf-8")
    monkeypatch.setattr("pycme.selftest.EXAMPLES", tmp_path)
    output = tmp_path / "示例 自检"
    assert self_test(output, examples=True) == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "failed" and report["worker_stopped"]
    assert "E02" in report["error"]
    assert {p.name for p in output.iterdir()} <= {"report.json", "profile.ini"}


def test_missing_preset_in_both_the_menu_and_catalog_is_detected(tmp_path, monkeypatch, qt_app, guide_file):
    from pycme.literature import TITLES

    monkeypatch.setattr("pycme.selftest.EXAMPLES", guide_file.parents[2])
    monkeypatch.delitem(TITLES, "E02-ramp-v1")
    monkeypatch.setattr("pycme.selftest._run", lambda *a, **kw: pytest.fail("incomplete catalog"))
    output = tmp_path / "incomplete"
    assert self_test(output, examples=True) == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert "E02" in report["error"] and report["worker_stopped"]


def test_stalled_worker_leaves_a_failure_report(tmp_path, monkeypatch):
    from unittest.mock import Mock

    monkeypatch.setenv("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "offscreen"))
    window = Mock()
    window.worker.wait.return_value = False
    workspace = Mock(current=window, pages=[window])
    monkeypatch.setattr("pycme.selftest.Workspace", lambda *args, **kwargs: workspace)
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
    assert report["workspace"]
    assert report["frozen"] is False
    project, actual = load_result(output / "七模 结果.h5")
    assert actual.status == "completed"
    np.testing.assert_array_equal(actual.amplitudes, project.run().amplitudes)
    with (output / "光谱 快照.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 7
    _, partial = load_result(output / "扫频 中止.h5")
    # The CPU solver first reports progress just after the initial frame and one sample.
    assert partial.status == "cancelled"
    assert report["cancelled_samples"] == len(partial.time) == 2
    _, completed = load_result(output / "扫频 完整.h5")
    assert completed.status == "completed" and completed.amplitudes.shape == (641, 97)
    assert report["scan_samples"] == 641
    np.testing.assert_array_equal(partial.amplitudes, completed.amplitudes[:len(partial.time)])
    assert (output / "扫频.png").read_bytes().startswith(b"\x89PNG")


def test_example_self_test_checks_the_actual_local_guide_link(qt_app, monkeypatch, guide_file):
    from pycme import desktop
    from pycme.selftest import _GuideLink

    monkeypatch.setattr(desktop, "EXAMPLES", guide_file.parents[2])
    window = desktop.Window(guide_file.parents[2] / "seven_modes.json")
    links = _GuideLink()
    try:
        window.load_example("E01-pair-v1")
        links.check(window.guide_button.click, guide_file, "run-E01-pair-v1")
        window.set_language("en")
        links.check(window.guide_button.click, guide_file.parents[1] / "en/index.html", "run-E01-pair-v1")
        window.set_language("zh-CN")
        with pytest.raises(ValueError, match="E02"):
            links.check(window.guide_button.click, guide_file, "E02")

        # A source edit during a long example must not open a blocking dialog.
        monkeypatch.setattr("pycme.selftest.guide_build_reason", lambda _: "Changed")
        with pytest.raises(ValueError, match="Rebuild the offline guide"):
            links.check(window.guide_button.click, guide_file, "run-E01-pair-v1")
    finally:
        window.close()


def test_unavailable_device_reports_failure_without_a_cpu_result(qt_app, tmp_path, monkeypatch):
    from pycme import cuda
    from pycme_app import main

    monkeypatch.setattr(cuda, "devices", lambda: [])

    def missing(*args, **kwargs):
        raise cuda.CudaError("CUDA_ERROR_NO_DEVICE")

    monkeypatch.setattr(cuda, "run", missing)
    path = tmp_path / "device rejection"
    assert main(["--self-test", str(path), "--device", "-1"]) == 2
    assert not path.exists()
    assert main(["--self-test", str(path), "--device", "2"]) == 1
    report = json.loads((path / "report.json").read_text(encoding="utf-8"))
    assert report["requested_device"] == 2 and report["worker_stopped"]
    assert "CUDA_ERROR_NO_DEVICE" in report["error"]
    assert not list(path.glob("*.h5"))
