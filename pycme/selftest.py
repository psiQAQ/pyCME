"""Opt-in offline desktop smoke check for a new, user-selected directory."""

import csv
import json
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
from .solve import solve
from .sweep import classify_sweep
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


class _GuideLink(QtCore.QObject):
    """Capture Qt's actual file URL without starting the user's default browser."""

    @QtCore.Slot(QtCore.QUrl)
    def receive(self, url):
        self.urls.append(url)

    def check(self, trigger, path, fragment):
        # An edit during a long run could make the next click open a modal prompt.
        if not getattr(sys, "frozen", False) and guide_build_reason(path):
            raise ValueError("Rebuild the offline guide with node tools/guide/build.mjs")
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
    if 'id="script-index"' not in guide or "<math " not in guide or "data:font/woff2;base64," not in guide:
        raise ValueError("Offline mathematics or fonts missing")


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
        if backend == "cuda":
            window.select_device(report["requested_device"])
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
        _run(window, app, "completed", timeout=1800)
        result = window.result
        if (window.changed or not np.array_equal(result.time, project.time_s)
                or not np.isfinite(result.amplitudes).all()):
            raise ValueError(f"Incomplete preset {name}")
        if (result.runtime["backend"] != backend or
                (backend == "cuda" and result.runtime["device_index"] != report["requested_device"])):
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
        host.close_page(window)
        app.processEvents()
        if host.current is not home:
            raise ValueError("Failed to restore the original document")

    # Exercise the same file the portable desktop opens, independently of the presets.
    home.load_project(EXAMPLES / "soliton_sweep.json")
    _run(home, app, "completed", timeout=600)
    sweep = home.result
    stages = classify_sweep(home.project, sweep)
    if (sweep.runtime["backend"] != chosen or sweep.steps != 95_200
            or sweep.amplitudes.shape != (4761, 97) or not stages.complete):
        raise ValueError("Default soliton sweep failed its five-stage check")
    report["runtime"] = dict(sweep.runtime)
    report["soliton_sweep"] = dict(steps=sweep.steps, samples=len(sweep.time), backend=chosen,
                                   stages=[stage.name for stage in stages.stages])


def _exercise_panel(window, app, folder, report):
    """Reopen paths with sparse controls, an unsampled tail and a real continuation."""
    from .normalized import scales

    window.workspace.show()
    window.load_project(EXAMPLES / "fixed_power.json")
    editor = window.editor

    def first_alpha():
        p = editor.snapshot()
        return p.pumps[0].nodes[0].detuning / scales(p.model)[0]

    if float(editor.edits["d2"].text()) != 24 or not np.isclose(first_alpha(), -2):
        raise ValueError("The engineering panel does not match the example")
    window.switch_system(True)
    if not np.isclose(first_alpha(), -2) or float(editor.edits["d2"].text()) != .12:
        raise ValueError("The initial normalized copy does not match the example")
    window.switch_system(False)
    editor.edits["kappa0"].setText("300")
    window.switch_system(True, choice="keep")
    if not np.isclose(first_alpha(), -2):
        raise ValueError("Editing the device mutated the independent draft")
    window.switch_system(False)
    window.switch_system(True, choice="convert")
    if not np.isclose(first_alpha(), -1):
        raise ValueError("Reconversion ignored the updated linewidth")

    window.load_project(EXAMPLES / "multi_pump.json")
    original = editor.snapshot()
    if [p.mu for p in original.pumps] != [0, 2, 2] or original.sampling.every != 10:
        raise ValueError("The three pump paths or the sampling interval were lost")
    _run(window, app, "completed")
    result = window.result
    if result.steps != 2407 or len(result.time) != 241 or result.final_time <= result.time[-1]:
        raise ValueError("The integral tail was dropped or added to the sampled trajectory")
    runtime = dict(result.runtime)
    report.update(runtime=runtime, pumps=3, steps=result.steps, samples=len(result.time))
    path = folder / "多泵浦.h5"
    window.save_file(path, "h5")
    window.load_project(path)
    if (not original.same_calculation(window.project)
            or not np.array_equal(result.amplitudes, window.result.amplitudes)
            or not np.array_equal(result.final_field, window.result.final_field)
            or runtime["backend"] != window.backend.currentData()):
        raise ValueError("Inconsistent pump paths, fields or backend")
    held = window.project.hold(window.result, duration=10*original.sampling.step)
    if not np.array_equal(held.initial, result.final_field):
        raise ValueError("The continuation did not use the integrated terminal field")
    window.display_project(held)
    _run(window, app, "completed")
    report["hold_steps"] = window.result.steps
    if report["hold_steps"] != 10:
        raise ValueError("The continuation duration changed")
    if not window.workspace.grab().save(str(folder / "停扫.png")):
        raise OSError("Cannot save the continuation preview")


def self_test(directory, *, examples=False, panel=False, backend=None, device=0,
              gpu_check=False, archive=None):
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
        workspace = Workspace(EXAMPLES / "seven_modes.json", config_path=folder / "profile.ini",
                              language="zh-CN")
        window = workspace.current
        report["workspace"] = True
        if backend is not None:
            index = window.backend.findData(backend)
            if index < 0:
                raise ValueError("Requested backend unavailable")
            window.backend.setCurrentIndex(index)
            if backend == "cuda":
                report["requested_device"] = device
                window.select_device(device)
        if panel:
            _exercise_panel(window, app, folder, report)
        elif examples:
            _exercise_examples(window, app, folder, report)
        else:
            _exercise(window, app, folder, report)
        if gpu_check:
            from .gpu_check import examine

            report["panel"] = {}
            _exercise_panel(window, app, folder, report["panel"])
            if report["panel"]["runtime"] != report["runtime"]:
                raise ValueError("Panel and seven-mode checks used different devices")
            examine(folder, EXAMPLES / "soliton_sweep.json", report, archive)
        if backend == "cuda" and report["runtime"].get("device_index") != device:
            raise ValueError("The desktop did not use the requested CUDA device")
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
                workspace.close()
                app.processEvents()
            else:
                report["error"] = "Worker did not stop within 5 seconds of cancellation"
            report["worker_stopped"] = stopped and not workspace.isVisible()
            if not report["worker_stopped"]:
                report["status"] = "failed"
        if gpu_check:
            from .gpu_check import write_summary
            write_summary(folder, report)
        with (folder / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
    return 0 if report["status"] == "passed" else 1
