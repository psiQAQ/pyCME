"""Opt-in offline desktop smoke check for a new, user-selected directory."""

import csv
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

from .archive import load_result
from .desktop import EXAMPLES, check_output_path, guide_build_reason
from .workspace import Workspace
from .literature import TITLES
from .replay import SeedBatch
from .cuda_replay import CudaBatch, GROUP_SIZE
from .solve import solve
from .study import Study, grid, representatives
from .version import host_info


def _run(window, app, expected, *, timeout=60):
    window.run_button.click()
    deadline = time.monotonic() + timeout
    while window.status == "running":
        app.processEvents()
        if time.monotonic() > deadline:
            raise TimeoutError("Desktop job timed out")
        time.sleep(.005)
    if window.status != expected or window.worker.isRunning():
        raise RuntimeError(window.message.text())


def _exercise(window, app, folder, report):
    window.workspace.show()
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
    if saved.runtime["backend"] != window.backend.currentData():
        raise ValueError("The selected solver and archived backend differ")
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
    # During this check only, hold the worker at its first saved sample until
    # the GUI thread handles the real click. A slow first paint can otherwise
    # delay the request until after the entire scan has finished.
    connection = window.worker.progress.connect(
        window.cancel_button.click, QtCore.Qt.ConnectionType.BlockingQueuedConnection)
    try:
        _run(window, app, "cancelled")
    finally:
        QtCore.QObject.disconnect(connection)
    partial_path = folder / "扫频 中止.h5"
    window.save_file(partial_path, "h5")
    scan, partial = load_result(partial_path)
    if (partial.runtime != saved.runtime or partial.status != "cancelled"
            or not 1 < len(partial.time) < len(scan.time_s)
            or not np.array_equal(partial.amplitudes, window.result.amplitudes)):
        raise ValueError("Invalid cancelled trajectory")
    report["cancelled_samples"] = len(partial.time)

    _run(window, app, "completed")
    completed_path = folder / "扫频 完整.h5"
    window.save_file(completed_path, "h5")
    _, completed = load_result(completed_path)
    if (completed.runtime != saved.runtime or completed.status != "completed"
            or completed.amplitudes.shape != (641, 97)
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
    if not window.workspace.grab().save(str(folder / "扫频.png")):
        raise OSError("Cannot save the scan preview")


def _wait_for_study(dialog, app):
    children = set()
    deadline = time.monotonic() + 3600
    while dialog.worker.isRunning():
        children.update(child.pid for child in multiprocessing.active_children())
        dialog.worker.wait(100)
        app.processEvents()
        if time.monotonic() >= deadline:
            dialog.worker.requestInterruption()
            raise TimeoutError("Teaching batch timed out")
    app.processEvents()
    if dialog.worker.error or dialog.report is None:
        raise RuntimeError(dialog.worker.error or "Missing teaching batch report")
    if multiprocessing.active_children():
        raise RuntimeError("Teaching batch process still running")
    return sorted(children)


def _check_preview(dialog, spatial):
    if dialog.storage.currentIndex() != 0 or dialog.suggest.isChecked():
        raise ValueError("Unexpected storage or review defaults")
    default = representatives() if spatial else Study()
    mode = 2 if spatial else 0
    if dialog.mode.currentData() != mode or dialog.settings() != default:
        raise ValueError("Teaching menu opened the wrong study")
    dialog.mode.setCurrentIndex(dialog.mode.findData(mode+1))
    plan = grid(0., 6.21, 3, 0., 10.5, 3) if spatial else Study(seed=10000, count=1000)
    gpu = dialog.backend.currentData() == "cuda"
    ram, disk = (CudaBatch if gpu else SeedBatch).estimate(plan)
    groups = (plan.tasks+GROUP_SIZE-1)//GROUP_SIZE if gpu else plan.tasks
    preview = dialog.estimate.text()
    expected = (f"{plan.tasks} 条，{groups} 组", f"{ram/2**20:.0f} MiB", f"{disk/1024:.1f} KiB")
    if (dialog.settings() != plan or not dialog.run_button.isEnabled()
            or not all(item in preview for item in expected)):
        raise ValueError("Wrong study preview or budget")
    dialog.mode.setCurrentIndex(dialog.mode.findData(mode))
    workers = 1 if gpu else default.tasks
    dialog.workers.setCurrentText(str(workers))
    if (dialog.settings().tasks != default.tasks or dialog.settings().workers != workers
            or dialog.settings().seed != 42):
        raise ValueError("Teaching batch size or seed mismatch")
    return default.tasks


def _check_batch(dialog, app, path, report, *, ramp=None, preparation=None):
    case = path.name
    spatial = case == "E04"
    count = _check_preview(dialog, spatial)
    gpu = dialog.backend.currentData() == "cuda"
    dialog.start(path)
    if not spatial:
        connection = dialog.worker.update.connect(
            dialog.stop_button.click, QtCore.Qt.ConnectionType.QueuedConnection)
        report["cancel_processes"] = _wait_for_study(dialog, app)
        QtCore.QObject.disconnect(connection)
        if dialog.batch.last_status != "cancelled":
            raise ValueError("Expected E03 cancellation")
        report["batch_cancelled"] = True
        dialog.replay_all.click()
    children = _wait_for_study(dialog, app)
    if (dialog.batch.last_status != "completed" or len(dialog.report.rows) != count
            or isinstance(dialog.batch, CudaBatch) != gpu
            or len(children) != (0 if gpu else count) or dialog.table.rowCount() != count):
        raise ValueError(f"Incomplete {case} process batch")
    frames = 721 if spatial else 801
    for i, row in enumerate(dialog.report.rows):
        dialog.table.selectRow(i)
        app.processEvents()
        record = dialog.record
        if (record is None or record is not dialog.batch.record(i) or row.status != "completed"
                or record.fields.shape != (frames, 513) or not np.isfinite(record.fields).all()
                or row.diagnosis.peaks != record.counts[-1] or row.diagnosis.candidate is not None
                or row.paper is not None or dialog.slider.maximum()+1 != frames):
            raise ValueError(f"Invalid {case} teaching result {i+1}")
        if spatial and not np.array_equal(preparation, record.fields[0]):
            raise ValueError("E04 branches did not start from the prepared field")
    if not spatial:
        if (dialog.report.distribution.samples != count
                or dialog.batch.record(0).project.to_json() != ramp.to_json()):
            raise ValueError("Incorrect E03 denominator or ramp")
        expected_replay_fields = dialog.record.fields.copy()
    report[case] = dict(tasks=count, samples=frames, processes=children,
                        backend=dialog.backend.currentData(),
                        peaks=[int(row.diagnosis.peaks) for row in dialog.report.rows])
    dialog.reopen(path)
    _wait_for_study(dialog, app)
    if (dialog.worker.changed or dialog.batch.last_status != "inputs_only" or dialog.record
            or any(row.status != "not_run" for row in dialog.report.rows)):
        raise ValueError("Seed manifest did not reopen in input-only mode")
    if not spatial:
        dialog.table.selectRow(count-1)
        dialog.replay_one.click()
        _wait_for_study(dialog, app)
        if (dialog.report.rows[0].status != "not_run" or dialog.record is None
                or not np.array_equal(expected_replay_fields, dialog.record.fields)):
            raise ValueError("Single-task replay did not reproduce the process result")
        report["replay_equal"] = True
    host = dialog.workspace
    host.close_page(dialog)
    app.processEvents()
    if (case in host.research or dialog.batch is not None or dialog.worker.batch is not None
            or dialog.record is not None or [p.name for p in path.iterdir()] != ["seeds.json"]):
        raise ValueError("Expected released fields and one seed manifest")


class _GuideLink(QtCore.QObject):
    """Capture Qt's actual file URL without starting the user's default browser."""

    @QtCore.Slot(QtCore.QUrl)
    def receive(self, url):
        self.urls.append(url)

    def check(self, trigger, path, fragment):
        self.urls = []
        QtGui.QDesktopServices.setUrlHandler("file", self, "receive")
        try:
            trigger()
        finally:
            QtGui.QDesktopServices.unsetUrlHandler("file")
        if (len(self.urls) != 1 or Path(self.urls[0].toLocalFile()) != path
                or self.urls[0].fragment() != fragment):
            raise ValueError(f"Wrong offline guide link for {fragment}")


def _check_book(path):
    from .lesson_ui import lesson_titles
    guide = path.read_text(encoding="utf-8")
    for section in ("E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "model", "units",
                    "panel", "drive", "noise", "grid", "hold", "storage", "gpuWindows",
                    "numerics", "observations", "replay", "evidence", "search", "printBook",
                    "fig-causal", "fig-steps", "fig-waveform", "answers", "J",
                    "windowModes", "data-staircase-rk4", "data-windows",
                    "data-darkCases", "front-path", "shift-path", "port-path", "welcome",
                    "E09", "E10", "E11", "E12", *("run-" + key for key in lesson_titles())):
        if f'id="{section}"' not in guide:
            raise ValueError(f"Missing offline chapter {section}")
    if "<math " not in guide or "data:font/woff2;base64," not in guide:
        raise ValueError("Offline mathematics or fonts missing")
    if not getattr(sys, "frozen", False) and guide_build_reason(path):
        raise ValueError("Rebuild the offline guide with node tools/guide/build.mjs")


def _exercise_examples(window, app, folder, report):
    path = EXAMPLES / "guide/zh/index.html"
    alternate = EXAMPLES / "guide/en/index.html"
    _check_book(path)
    _check_book(alternate)
    host = window.workspace
    host.show()
    app.processEvents()

    def commands(menu):
        for action in menu.actions():
            if action.menu():
                yield from commands(action.menu())
            elif not action.isSeparator():
                yield action

    actions = {a.text(): a for a in commands(window.examples_button.menu())}
    if any("教程" in name for name in actions) or not window.help_action.isEnabled():
        raise ValueError("The Help menu must own the guide commands")
    required = {"E01-pair-v1", "E01-noise-v1", "E02-ramp-v1", "E02-rk4-v1",
                "E03-ramp-v1", "E04-prep-v1",
                "E05-x10d8-v1", "E05-x10d10-v1", "E05-x10d11-v1",
                "E05-x30d24-v1", "E05-x30d30-v1", "E05-x30d33-v1",
                "E06-w6-v1", "E06-w4-v1", "E06-w2-v1", "E06-detune-v1", "E06-drive-v1",
                "E06-w4detune-v1", "E06-w4drive-v1",
                "E06-axis6-v1", "E06-axis4-v1", "E06-axis2-v1",
                "E06-axisdetune-v1", "E06-axisdrive-v1",
                "E07-two-v1", "E07-one-v1", "E07-shifted-v1",
                "E08-bright-v1", "E08-dark-v1", "E08-widebright-v1", "E08-widedark-v1",
                "E08-samplebright-v1", "E08-sampledark-v1"}
    if missing := required.difference(TITLES):
        raise ValueError(f"Missing presets: {sorted(missing)}")
    links = _GuideLink()
    links.check(window.help_action.trigger, path, "run-seven_modes")
    links.check(window.gpu_guide_action.trigger, path, "gpuWindows")
    window.set_language("en")
    links.check(window.help_action.trigger, alternate, "run-seven_modes")
    links.check(window.gpu_guide_action.trigger, alternate, "gpuWindows")
    window.set_language("zh-CN")
    report["guide_links"] = ["run-seven_modes", "gpuWindows"]
    report["guide_languages"] = ["zh-CN", "en"]
    report["presets"] = {}
    chosen = window.backend.currentData()
    home = window
    for name, title in TITLES.items():
        # Only the original adaptive ramp requires CPU. Exercise RK4 on the chosen device.
        backend = "cpu" if name == "E02-ramp-v1" else chosen
        if actions.get(title) is not home.presets[name]:
            raise ValueError(f"Missing preset menu item for {name}")
        home.presets[name].trigger()
        app.processEvents()
        window = host.current
        if len(host.documents) != 2 or window is home:
            raise ValueError(f"Missing independent preset tab for {name}")
        window.backend.setCurrentIndex(window.backend.findData(backend))
        project = window.editor.snapshot()
        if project.preset != name or not window.guide_button.isVisible():
            raise ValueError(f"Missing example or guide for {name}")
        links.check(window.guide_button.click, path, "run-" + name)
        window.set_language("en")
        links.check(window.guide_button.click, alternate, "run-" + name)
        if window.editor.snapshot().to_json() != project.to_json():
            raise ValueError(f"Language change modified {name}")
        window.set_language("zh-CN")
        report["guide_links"].append("run-" + name)
        if name == "E03-ramp-v1":
            ramp = project
        _run(window, app, "completed", timeout=1800)
        result = window.result
        if (window.changed or not np.array_equal(result.time, project.time_s)
                or not np.isfinite(result.amplitudes).all()):
            raise ValueError(f"Incomplete preset {name}")
        if result.runtime["backend"] != backend:
            raise ValueError(f"Wrong backend for {name}")
        if name == "E02-rk4-v1":
            if (len(result.time), result.steps) != (1001, 50000):
                raise ValueError("Unexpected RK4 sweep grid")
            window.sample_slider.setValue(912)
            if "913" not in window.guide_info.text():
                raise ValueError("E02 reading did not track the selected frame")
        archive = folder / (name+".h5")
        window.save_file(archive, "h5")
        window.load_project(archive)
        if (not project.same_calculation(window.project)
                or not np.array_equal(result.amplitudes, window.result.amplitudes)):
            raise ValueError(f"Failed to reopen {name}")
        report["presets"][name] = dict(samples=len(result.time), steps=result.steps, backend=backend,
                                       archive=archive.name, reopened=True)
        if name == "E04-prep-v1":
            preparation = result.amplitudes[-1].copy()
        host.close_page(window)
        app.processEvents()
        if host.current is not home:
            raise ValueError("Failed to restore the original document")
    for case, title, inputs in (("E03", "E03   多种子统计…", dict(ramp=ramp)),
                                ("E04", "E04   工作区间与复核…", dict(preparation=preparation))):
        actions[title].trigger()
        app.processEvents()
        study = host.research[case]
        if study.backend.currentData() != chosen:
            raise ValueError(f"Wrong backend for {case} study")
        _check_batch(study, app, folder / case, report, **inputs)


def _exercise_panel(window, app, folder, report):
    """Check real controls and frozen imports on a bounded two-row experiment."""
    window.workspace.show()
    window.load_project(EXAMPLES / "fixed_power.json")
    editor = window.editor
    if float(editor.edits["d2"].text()) != 24 or float(editor.edits["detuning"].text()) != -200:
        raise ValueError("The engineering panel does not match the example")
    window.switch_system(True)
    if float(editor.edits["detuning"].text()) != -2 or float(editor.edits["d2"].text()) != .12:
        raise ValueError("The initial normalized copy does not match the example")
    window.switch_system(False)
    editor.edits["kappa0"].setText("300")
    window.switch_system(True, choice="keep")
    if float(editor.edits["detuning"].text()) != -2:
        raise ValueError("Editing the device mutated the independent draft")
    window.switch_system(False)
    window.switch_system(True, choice="convert")
    if float(editor.edits["detuning"].text()) != -1:
        raise ValueError("Reconversion ignored the updated linewidth")
    window.new_project(True, 97, True)
    editor.edits["stop_s"].setText("0.05")
    editor.edits["finish_s"].setText("0.1")
    editor.edits["samples"].setText("21")
    _run(window, app, "completed")
    runtime = dict(window.result.runtime)
    report["runtime"] = runtime
    path = folder / "归一化.h5"
    window.save_file(path, "h5")
    saved = window.result.amplitudes
    window.load_project(path)
    if (window.project.physical or not np.array_equal(saved, window.result.amplitudes)
            or runtime["backend"] != window.backend.currentData()):
        raise ValueError("Inconsistent normalized project or backend")
    window.grid_action.trigger()
    d = window.workspace.research["grid"]

    def wait():
        deadline = time.monotonic()+60
        while d.busy:
            app.processEvents()
            if time.monotonic() > deadline:
                raise TimeoutError("Grid task timed out")
            time.sleep(.005)
        if d.worker.error or d.result is None or d.result.status != "completed":
            raise RuntimeError(d.status.text())

    d.mode.setCurrentIndex(d.mode.findData("scan"))
    d.columns.setValue(2)
    d.rows.setValue(2)
    d.duration.setText("0.1")
    d.samples.setValue(21)
    d.run_button.click()
    wait()
    report["grid_points"] = len(d.result.points)
    if d.result.runtime["backend"] != runtime["backend"] or report["grid_points"] != 4:
        raise ValueError("Wrong grid size or backend")
    path = folder / "扫描.h5"
    d.save_path(path)
    wait()
    original = d.result
    d.open_path(path)
    wait()
    if d.result is original or any(not np.array_equal(a.field, b.field)
                                   for a, b in zip(original.points, d.result.points, strict=True)):
        raise ValueError("Grid archive failed to preserve fields")
    d.hold_duration.setText("0.05")
    d.hold_samples.setValue(11)
    d.select_all_button.click()
    d.hold_button.click()
    wait()
    report["hold_points"] = len(d.result.points)
    if (d.result.kind != "hold" or report["hold_points"] != 4
            or not np.array_equal(d.result.hold_inputs, np.stack([p.field for p in original.points]))):
        raise ValueError("The held branches did not start at the saved fields")
    holds = d.result
    d.save_path(folder / "独立停扫.h5")
    wait()
    d.open_path(folder / "独立停扫.h5")
    wait()
    if (d.result is holds or not np.array_equal(d.result.hold_inputs, holds.hold_inputs)
            or any(not np.array_equal(a.field, b.field)
                   for a, b in zip(holds.points, d.result.points, strict=True))):
        raise ValueError("Reopening the hold archive changed the input or output fields")
    report["grid_reopened"] = True
    if not d.grab().save(str(folder / "停扫.png")):
        raise OSError("Cannot save the grid preview")
    window.workspace.close_page(d)


def self_test(directory, *, examples=False, panel=False, backend=None):
    """Return a process exit code. Only create files inside a fresh directory."""
    try:
        folder = Path(directory).resolve()
        check_output_path(folder)
        folder.mkdir()
    except (OSError, ValueError):
        return 2
    report = dict(status="failed", frozen=bool(getattr(sys, "frozen", False)),
                  pid=os.getpid(), os=host_info()[0])
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([sys.argv[0]])
    report["qt_platform"] = app.platformName()
    workspace = None
    try:
        workspace = Workspace(EXAMPLES / "seven_modes.json")
        window = workspace.current
        report["workspace"] = True
        if backend is not None:
            index = window.backend.findData(backend)
            if index < 0:
                raise ValueError("Requested backend unavailable")
            window.backend.setCurrentIndex(index)
        if panel:
            _exercise_panel(window, app, folder, report)
        elif examples:
            _exercise_examples(window, app, folder, report)
        else:
            _exercise(window, app, folder, report)
        report["status"] = "passed"
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
    finally:
        if workspace is not None:
            workspace.queue.paused = True
            # All pages in this private workspace are synthetic. Never block an
            # unattended failure report on a modal discard or cancellation prompt.
            stopped = True
            for page in workspace.pages:
                if workspace.queue.busy(page):
                    page.stop()
                stopped = page.worker.wait(5000) and stopped
            if stopped:
                app.processEvents()
                for page in workspace.documents:
                    page.dirty = page.eta_changed = False
                    page.drafts.clear()
                if "grid" in workspace.research:
                    workspace.research["grid"].unsaved.clear()
                workspace.close()
                app.processEvents()
            else:
                report["error"] = "Worker did not stop within 5 seconds of cancellation"
            report["worker_stopped"] = stopped and not workspace.isVisible()
            if not report["worker_stopped"]:
                report["status"] = "failed"
        with (folder / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
    return 0 if report["status"] == "passed" else 1
