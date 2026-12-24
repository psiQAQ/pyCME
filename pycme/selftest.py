"""Opt-in offline desktop smoke check for a new, user-selected directory."""

import csv
import json
import os
from pathlib import Path
import platform
import sys
import time

import numpy as np
from PySide6 import QtCore, QtWidgets

from .archive import load_result
from .desktop import EXAMPLES, Window, check_output_path
from .solve import solve


def _run(window, app, expected):
    window.run_button.click()
    deadline = time.monotonic() + 60
    while window.status == "running":
        app.processEvents()
        if time.monotonic() > deadline:
            raise TimeoutError("Desktop job timed out")
        time.sleep(.005)
    if window.status != expected or window.worker.isRunning():
        raise RuntimeError(window.message.text())


def _exercise(window, app, folder, report):
    window.show()
    app.processEvents()
    path = folder / "初始 项目.json"
    window.save_file(path, "json")
    window.load_project(path)
    _run(window, app, "completed")
    seven_path = folder / "七模 结果.h5"
    window.save_file(seven_path, "h5")
    window.save_file(folder / "光谱 快照.csv", "csv")
    p, saved = load_result(seven_path)
    reference = solve(p.model, p.initial, p.time_s, nonlinear="direct", rtol=1e-12, atol=1e-13)
    if (saved.status != "completed" or reference.status != "completed"
            or saved.amplitudes.shape != (81, 7) or not np.array_equal(saved.time, reference.time)):
        raise ValueError("Seven-mode output did not complete on the expected grid")
    error = np.linalg.norm(saved.amplitudes - reference.amplitudes, axis=1).max()
    if not np.isfinite(error):
        raise ValueError("Non-finite seven-mode reference error")
    report.update(max_reference_error=float(error), runtime=dict(saved.runtime),
                  samples=len(saved.time), steps=saved.steps)
    if not error <= 1e-8:
        raise ValueError("Seven-mode reference error exceeds 1e-8")
    with (folder / "光谱 快照.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    values = [complex(float(row["real_sqrt_photon"]), float(row["imag_sqrt_photon"]))
              for row in rows]
    if not np.array_equal(values, saved.amplitudes[-1]):
        raise ValueError("Saved CSV and HDF5 fields differ")

    window.load_project(EXAMPLES / "fixed_power.json")
    # The queued click requires a running worker and a responsive GUI thread.
    connection = window.worker.progress.connect(
        window.cancel_button.click, QtCore.Qt.ConnectionType.QueuedConnection)
    _run(window, app, "cancelled")
    QtCore.QObject.disconnect(connection)
    partial_path = folder / "扫频 中止.h5"
    window.save_file(partial_path, "h5")
    scan, partial = load_result(partial_path)
    if (partial.status != "cancelled" or not 1 < len(partial.time) < len(scan.time_s)
            or not np.array_equal(partial.amplitudes, window.result.amplitudes)):
        raise ValueError("Invalid cancelled trajectory")
    report["cancelled_samples"] = len(partial.time)

    _run(window, app, "completed")
    completed_path = folder / "扫频 完整.h5"
    window.save_file(completed_path, "h5")
    _, completed = load_result(completed_path)
    if (completed.status != "completed" or completed.amplitudes.shape != (641, 97)
            or window.worker.hold is None or not np.isfinite(completed.amplitudes).all()
            or not np.array_equal(completed.amplitudes[:len(partial.time)], partial.amplitudes)):
        raise ValueError("Full scan did not reproduce the cancelled prefix or hold analysis")
    report.update(scan_samples=len(completed.time), scan_steps=completed.steps)
    window.sample_slider.setValue(len(completed.time) // 2)
    window.scale.setCurrentIndex(1)
    app.processEvents()
    # PyQtGraph measures tick widths on paint, including in a hidden window.
    window.grab()
    app.processEvents()
    if not window.grab().save(str(folder / "扫频.png")):
        raise OSError("Cannot save the scan preview")


def self_test(directory):
    """Return a process exit code. Only create files inside a fresh directory."""
    try:
        folder = Path(directory).resolve()
        check_output_path(folder)
        folder.mkdir()
    except (OSError, ValueError):
        return 2
    report = dict(status="failed", frozen=bool(getattr(sys, "frozen", False)),
                  pid=os.getpid(), os=platform.platform())
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([sys.argv[0]])
    report["qt_platform"] = app.platformName()
    window = None
    try:
        window = Window(EXAMPLES / "seven_modes.json")
        _exercise(window, app, folder, report)
        report["status"] = "passed"
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
    finally:
        if window is not None:
            window.close()
            stopped = window.worker.wait(5000)
            if stopped:
                app.processEvents()
            else:
                report["error"] = "Worker did not stop within 5 seconds of cancellation"
            report["worker_stopped"] = stopped and not window.isVisible()
            if not report["worker_stopped"]:
                report["status"] = "failed"
        with (folder / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
    return 0 if report["status"] == "passed" else 1
