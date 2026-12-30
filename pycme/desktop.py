"""Single-project editor and commands shared by the desktop workspace."""

from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
import sys
import time

import numpy as np
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from . import preferences, messages
from .hints import HoverHelp, bind
from .menus import examples_menu, main_menu
from .plots import PlotPanel, SlowTraces, width_text
from .playback import PlaybackBar
from .localization import StatusLabel, default_config, install_language, system_language, translate_widgets
from .messages import tr, translate_error
from . import Project, run_project, spectrum
from .archive import export_spectrum, load_result, save_result
from .controls import Segments, Selector
from .cuda_plan import RADICES
from .dark import Tail, observe_tail, profile_size
from .dispersion import Dispersion, dispersion_curve
from .editor import Editor, preset_for
from .evolution import Evolution, evolution, export_stages
from .normalized import from_device, normalized_project, scales
from .parameters import load_parameters, save_parameters
from .run_queue import RunQueue
from .literature import (CONVERSION, DARK_PRESETS, DYNAMICS_PRESETS, FRONT_MEASUREMENTS, HERR_PRESETS, TITLES,
                         example, observation, preset_title, reading, references, tail_description)
from .observables import HoldStatistics, hold_statistics, pulse_metrics
from .solve import Trajectory
from .sweep import internal_holds
from .sweep_ui import SweepPanel
from .version import __version__
from .units import analysis_eta


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
DEFAULT_EXAMPLE = EXAMPLES / "soliton_sweep.json"


def guide_build_reason(path):
    """Use file times only for local previews. Portable builds ship a verified book."""
    if not path.is_file():
        return tr("尚未生成离线教材。")
    output_time = path.stat().st_mtime_ns
    tools = path.parents[3] / "tools" / "guide"
    for source in path.parents[1].rglob("*"):
        if (source.suffix.lower() in {".md", ".json", ".css", ".in", ".js", ".svg", ".txt",
                                      ".png", ".jpg", ".jpeg", ".webp"}
                and source.stat().st_mtime_ns > output_time):
            return tr("教材内容已更新。")
    for source in tools.glob("*"):
        if source.suffix in {".mjs", ".json"} and source.stat().st_mtime_ns > output_time:
            return tr("教材构建工具已更新。")
    return ""


def diagnostic(error, project):
    text = str(error)
    prefix, separator, cause = text.partition(": ")
    if separator and prefix.startswith("segment ") and prefix[8:].isdigit():
        return tr("第 {0} 段 · {1}", prefix[8:], diagnostic(cause, project))
    if text.startswith("CUDA requires centered modes, N in "):
        return tr("{0}。如要保留当前窗口，请选 CPU。详见“帮助 → GPU 模式数与 FFT”。", translate_error(text))
    # Solver messages may contain the equivalent cavity's internal seconds.
    if "is linearly unstable for mode " in text:
        detail = text.split("is linearly unstable for mode ")[-1].split(". Reduce")[0]
        step = tr("步长（ps）") if project.physical else tr("归一化步长 ΔT")
        return tr("RK4 线性稳定性检查未通过，模式 {0}。请减小{1}。", detail, step)
    if not project.physical and "photon balance" in text.lower():
        return tr("场强平衡或有限值检查失败。请减小归一化步长 ΔT。")
    return {
        "power must be nonnegative": tr("驱动下限不能为负数。"),
        "duration_s must be positive": tr("时长须大于零。"),
        "step must be positive": tr("步长须大于零。"),
        "scan requires at least two detunings": tr("连续扫频至少需要两个失谐点。"),
        "at most 65536 points including both directions": tr("含往返在内，最多可计算 65536 点。"),
        "use positive pre_s only for a common preparation": tr("制备时长须大于零。"),
    }.get(text, translate_error(text))


def check_output_path(path):
    if getattr(sys, "frozen", False):
        if Path(path).resolve().is_relative_to(Path(sys.executable).resolve().parent):
            raise ValueError(tr("请将项目和结果保存到程序目录以外，以免清理便携版时丢失。"))


def changed_conditions(project, base):
    """Use versioned presets only when their original protocol is known."""
    if project.preset in TITLES:
        base = preset_for(project)
    changed = changed_fields(project, base)
    if (project.preset in TITLES and project.normalized and project.scan is not None
            and not example(project.preset).normalized):
        changed.append("泵浦协议")
    return changed


def changed_fields(project, base):
    if project.same_calculation(base):
        return []
    a, b = project.to_dict(), base.to_dict()
    changed = []
    for section in ("model_si", "solver", "scan"):
        left, right = a.get(section, {}), b.get(section, {})
        for key in sorted(left.keys() | right.keys()):
            if left.get(key) != right.get(key):
                changed.append(key)
    if project.protocol != base.protocol:
        changed.append("分段时序")
    if a["time_s"] != b["time_s"]:
        changed.append("time_s")
    if not np.array_equal(project.initial, base.initial):
        changed.append("初态或微扰")
    if project.normalized != base.normalized:
        changed.append("泵浦协议")
    return changed


def changed_names(names):
    separator = ", " if messages.language == "en" else "、"
    return separator.join(tr(name) for name in names)


STYLE = """
QWidget {font: 13px "Microsoft YaHei UI"; color: #24394c}
QMainWindow, QWidget#canvas {background: #eff3f7}
QMenuBar {background: #ffffff; padding: 3px 8px; border-bottom: 1px solid #dbe4ed}
QMenuBar::item {padding: 4px 10px; border-radius: 4px}
QMenu {background: white; border: 1px solid #cbd8e4; padding: 5px}
QMenu::item {padding: 6px 24px}
QMenu::separator {height: 1px; background: #e2e9ef; margin: 4px 9px}
QMenu::item:disabled {color: #92a2b3}
QMenu::item:selected, QMenuBar::item:selected {background: #d9f3ee; color: #075d56}
QFrame#panel, QWidget#editor {background: white; border-radius: 9px}
QLabel {background: transparent}
QLabel#brand {color: #113959; font: bold 24px "Segoe UI"}
QLabel#title {font-weight: bold; font-size: 15px}
QLabel#group {color: #087970; font-weight: bold; padding-top: 5px}
QLabel#muted {color: #556d80}
QLabel#warning {color: #af3c2d}
QPushButton, QComboBox, QLineEdit {
  border: 1px solid #cdd8e1; border-radius: 5px; background: white; padding: 5px 8px;
}
QPushButton {padding: 7px 15px; font-weight: bold}
QPushButton#resetZoom {padding: 2px 7px; font-size: 12px; font-weight: normal}
QPushButton:hover {background: #e5f5f1; color: #075d56}
QPushButton:disabled {color: #9baab8; background: #f2f6f9}
QPushButton#primary {background: #087970; color: white; border: 1px solid #087970}
QPushButton#primary:hover {background: #066358}
QPushButton#primary:disabled {background: #88aaa9; border-color: #88aaa9}
QLineEdit {font: 13px "Consolas"; padding: 5px; color: #193b50}
QLineEdit:focus, QComboBox:focus {border-color: #07887b; background: #f2fffc}
QLineEdit:read-only, QLineEdit:disabled, QComboBox:disabled {color: #758899; background: #edf2f6}
QWidget#editor QPushButton {padding: 5px 8px}
QScrollArea {border: none; background: white}
QToolTip {background: white; color: #16364a}
"""


def label(text, role="muted"):
    item = W.QLabel(text)
    item.setTextFormat(Qt.Qt.TextFormat.PlainText)
    item.setObjectName(role)
    return item


class DocumentTitle(W.QLabel):
    """Keep the full name independent of the splitter width and tab caption."""

    caption = ""

    def __init__(self):
        super().__init__()
        self.setTextFormat(Qt.Qt.PlainText)
        self.setObjectName("title")
        self.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Preferred)

    def show_name(self, name):
        self.caption = name
        self.setAccessibleName(name)
        self.fit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def fit(self):
        width = self.contentsRect().width()
        self.setText(self.fontMetrics().elidedText(self.caption, Qt.Qt.ElideMiddle, width))


def button(text, action):
    item = W.QPushButton(text)
    item.clicked.connect(action)
    item.setCursor(Qt.Qt.CursorShape.PointingHandCursor)
    return item


def backend_selector():
    picker = W.QComboBox()
    picker.setAccessibleName("计算后端")
    picker.addItem("CPU", "cpu")
    frozen = getattr(sys, "frozen", False)
    if not frozen or (EXAMPLES.parent/"pycme_sm89.cubin").is_file():
        picker.addItem("GPU · CUDA", "cuda")
        if frozen:
            picker.setCurrentIndex(1)
    else:
        picker.hide()
    return picker


def _tail_measurement(project, result, cancelled):
    if result.status != "completed":
        return None
    if project.scan is not None:
        if project.scan.knots and project.model.g0 > 0 and project.model.kappa[project.model.pump_index] > 0:
            return evolution(project, result, cancelled=cancelled)
        return hold_statistics(project, result, cancelled=cancelled)
    if project.preset in FRONT_MEASUREMENTS:
        return observe_tail(project, result, cancelled=cancelled)
    return None


class Worker(Qt.QThread):
    backend = "cpu"
    case_job = None
    progress = Qt.Signal(int, int)

    def run(self):
        last_update = -float("inf")

        def report(done, total):
            nonlocal last_update
            now = time.monotonic()
            if now - last_update >= 0.1:
                last_update = now
                self.progress.emit(done, total)

        if self.case_job is not None:
            self.case_output = None
            self.case_error = ""
            try:
                self.case_output = self.case_job(cancelled=self.isInterruptionRequested, progress=report)
            except Exception as error:
                self.case_error = str(error) or type(error).__name__
            return
        self.result = None
        self.hold = None
        self.error = ""
        try:
            self.result = run_project(self.project, backend=self.backend,
                                      cancelled=self.isInterruptionRequested, progress=report)
            self.hold = _tail_measurement(self.project, self.result, self.isInterruptionRequested)
        except Exception as error:
            self.error = str(error) or type(error).__name__


class ArchivedHold(Qt.QThread):
    """Summarize the stored samples while the user can already inspect the result."""

    def __init__(self, project, result, parent):
        super().__init__(parent)
        self.project, self.result = project, result
        self.hold = None
        self.error = ""

    def run(self):
        try:
            self.hold = _tail_measurement(self.project, self.result, self.isInterruptionRequested)
        except Exception as error:
            self.error = str(error) or type(error).__name__


class PlotRows(W.QVBoxLayout):
    def hasHeightForWidth(self):
        # Scroll only below the plots' minimum heights. Word-wrapped readings
        # would otherwise ask the scroll area for a full-size chart per row.
        return False


class DesktopHost(W.QMainWindow):
    """The source build and file pickers belong to the application window."""

    guide_job = None
    guide_closing = False

    def init_settings(self, config_path, language):
        self.preferences = Qt.QSettings(str(config_path), Qt.QSettings.IniFormat) if config_path else None
        preferred = self.preferences.value("language") if self.preferences else "zh-CN"
        if preferred not in ("en", "zh-CN"):
            preferred = system_language()
        install_language(language or preferred)

    def set_language(self, language, *, remember=True):
        self.hints.hide()
        install_language(language)
        if self.preferences and remember:
            self.preferences.setValue("language", language)
            self.preferences.sync()

    def confirm_guide_build(self, reason):
        dialog = W.QMessageBox(self)
        dialog.setWindowTitle(tr("离线教程"))
        dialog.setText(reason)
        dialog.setInformativeText(tr("使用本机 Node.js 和已安装的教材构建工具。不会自动下载依赖。"))
        build = dialog.addButton(tr("构建并打开"), W.QMessageBox.AcceptRole)
        dialog.addButton(tr("取消"), W.QMessageBox.RejectRole)
        dialog.exec()
        dialog.deleteLater()
        return dialog.clickedButton() == build

    def open_guide(self, checked=False, *, section=None, rebuild=False):
        folder = EXAMPLES / "guide"
        fragment = section or self.guide_section()
        path = folder / ("en" if messages.language == "en" else "zh") / "index.html"

        def show_book():
            url = Qt.QUrl.fromLocalFile(str(path))
            url.setFragment(fragment)
            if not path.is_file():
                self.statusBar().showMessage(tr("缺少离线教材，请检查文件    {0}", path))
            elif not QtGui.QDesktopServices.openUrl(url):
                self.statusBar().showMessage(tr("浏览器未能打开教材。请手动打开 {0}，在网址末尾加 #{1}", path, fragment))

        if getattr(sys, "frozen", False):
            show_book()
            return
        if self.guide_job is not None:
            self.statusBar().showMessage(tr("正在构建离线教材，请稍候。"))
            return
        if not rebuild:
            reason = guide_build_reason(path)
            if not reason:
                show_book()
                return
            if not self.confirm_guide_build(reason):
                return

        job = self.guide_job = Qt.QProcess(self)
        job.setWorkingDirectory(str(EXAMPLES.parent))
        bar = self.statusBar()
        bar.setToolTip("")
        bar.showMessage(tr("正在构建离线教材…"))

        def finished(code, status):
            if self.guide_job is not job:
                return
            self.guide_job = None
            error = bytes(job.readAllStandardError()).decode("utf-8", errors="replace").strip()
            job.deleteLater()
            if self.guide_closing:
                Qt.QTimer.singleShot(0, self.close)
                return
            if code or status != Qt.QProcess.NormalExit or not path.is_file():
                bar.showMessage(tr("教材构建失败。请检查 Node.js 24 和构建依赖，见 examples/guide/README.md。"))
                bar.setToolTip(error or job.errorString())
                return
            bar.showMessage(tr("离线教材已更新。"), 6000)
            show_book()

        def failed(error):
            if error == Qt.QProcess.FailedToStart:
                finished(1, Qt.QProcess.CrashExit)

        job.errorOccurred.connect(failed)
        job.finished.connect(finished)
        job.start("node", ["tools/guide/build.mjs"])

    def stop_guide(self):
        job = self.guide_job
        if job is not None and not self.guide_closing:
            self.guide_closing = True
            self.statusBar().showMessage(tr("正在停止教材构建…"))

            def stop_builder():
                # This QProcess owns the specific builder started by this window.
                if self.guide_job is job and job.state() == Qt.QProcess.Running:
                    job.terminate()
                    Qt.QTimer.singleShot(1500, lambda: self.guide_job is job and job.kill())

            if job.state() == Qt.QProcess.Starting:
                job.started.connect(stop_builder)
            else:
                stop_builder()

    def project_defaults(self, normalized):
        try:
            return preferences.load_template(self.preferences, normalized)
        except (ValueError, TypeError, ArithmeticError, RecursionError):
            self.statusBar().showMessage(tr("该默认工程已损坏，请重新保存。"), 6000)
            return None

    @staticmethod
    def initial_project(normalized, modes, sweep):
        if not 1 <= modes <= 32767:
            raise ValueError(tr("请输入 1 至 32767 的模式数，偶数会加一。"))
        modes += int(modes % 2 == 0)
        # Start within the linear RK4 limit of the default dispersion window.
        step = .005
        while step*.12*(modes//2)**2 > 2.5:
            step /= 2
        p = normalized_project(modes=modes, end_alpha=3.1 if sweep else None, step=step)
        if not normalized:
            p = Project(p.model, p.perturbation, p.time_s, scan=p.scan, **p.solver)
        return p, "新建归一化工程" if normalized else "新建器件工程"

    def create_dialog(self):
        panel = W.QDialog(self)
        panel.setWindowTitle(tr("新建工程"))
        layout = W.QFormLayout(panel)
        kind = Segments([(False, tr("实际器件 · 固定输入功率")),
                         (True, tr("独立归一化 · 固定 X"))], "systems")
        for button_widget, topic in zip(kind.buttons.values(), ("实际器件 · 固定输入功率", "独立归一化 · 固定 X")):
            bind(button_widget, topic)
        backend = (self.backend.currentData() if isinstance(self, Window)
                   else preferences.preferred_backend(self.preferences))
        gpu_modes = Selector()
        gpu_modes.setAccessibleName("GPU 模式数")
        bind(gpu_modes, "modes.gpu")
        for n in RADICES:
            gpu_modes.addItem(str(n), n)
        modes = W.QSpinBox()
        modes.setRange(1, 32767)
        modes.editingFinished.connect(lambda: modes.setValue(modes.value() | 1))
        modes.setSingleStep(2)
        modes.setValue(97)
        protocol = Segments([(True, tr("线性扫频与停扫")),
                             (False, tr("固定工作点"))], "new.protocol")
        use_defaults = W.QCheckBox(tr("使用已保存的默认参数"))
        defaults = [self.project_defaults(False), self.project_defaults(True)]

        def show_defaults():
            template = defaults[kind.currentIndex()]
            active = template is not None and use_defaults.isChecked()
            use_picker = backend == "cuda" and not active
            layout.setRowVisible(gpu_modes, use_picker)
            layout.setRowVisible(modes, not use_picker)
            modes.setEnabled(not active)
            protocol.setEnabled(not active)
            if active:
                modes.setValue(template.model.mu.size)
                protocol.setCurrentIndex(int(template.scan is None))

        def change_model():
            available = defaults[kind.currentIndex()] is not None
            use_defaults.setEnabled(available)
            use_defaults.setChecked(available)
            modes.setValue(97)
            gpu_modes.setCurrentIndex(gpu_modes.findData(97))
            protocol.setCurrentIndex(0)
            show_defaults()

        kind.changed.connect(change_model)
        use_defaults.toggled.connect(show_defaults)
        layout.addRow(tr("模型"), kind)
        layout.addRow(use_defaults)
        layout.addRow(tr("物理模式数"), modes)
        bind(modes, "modes")
        bind(layout.labelForField(modes), "物理模式数")
        layout.addRow(tr("GPU 模式数"), gpu_modes)
        bind(layout.labelForField(gpu_modes), "modes.gpu")
        layout.addRow(tr("演化"), protocol)
        bind(layout.labelForField(protocol), "new.protocol")
        layout.addRow(label(tr("仅在新建工程时选用，已有工程和文献预设保持不变。")))
        layout.addRow(button(tr("新建"), panel.accept))
        # Reserve the checked (bold) width before either model is selected.
        panel.ensurePolished()
        font = kind.font()
        font.setBold(True)
        metrics = QtGui.QFontMetrics(font)
        for choice in kind.buttons.values():
            choice.setMinimumWidth(metrics.horizontalAdvance(choice.text()) + 12)
        change_model()
        if panel.exec():
            try:
                if use_defaults.isChecked():
                    self.receive_project(defaults[kind.currentIndex()], title="新建工程")
                else:
                    count = gpu_modes.currentData() if backend == "cuda" else modes.value()
                    project, title = self.initial_project(kind.currentData(), count, protocol.currentData())
                    self.receive_project(project, title=title)
            except (ValueError, ArithmeticError) as error:
                self.statusBar().showMessage(tr("新建失败 · {0}", translate_error(str(error))), 8000)
        panel.deleteLater()

    def import_modes(self):
        from .mode_import import ModeImport

        path, _ = W.QFileDialog.getOpenFileName(self, tr("导入模式表 CSV…"),
                                               preferences.folder(self.preferences, "open"), "CSV (*.csv)")
        if not path:
            return
        dialog = ModeImport(self, Path(path))
        if dialog.exec() and dialog.project is not None and self.receive_project(dialog.project, path):
            preferences.remember_folder(self.preferences, "open", path)
        dialog.deleteLater()

    def open_dialog(self):
        path, _ = W.QFileDialog.getOpenFileName(self, tr("打开项目或单次结果"),
                                               preferences.folder(self.preferences, "open"),
                                               "pyCME (*.json *.h5 *.hdf5)")
        if path:
            if self.open_path(path):
                preferences.remember_folder(self.preferences, "open", path)


@dataclass(frozen=True, kw_only=True, eq=False)
class Draft:
    """One parameter system on one page, independent of its sibling and worker."""

    editor: dict
    title_path: str
    basic_lesson: str | None
    title: str | None
    saved: Project | None
    dirty: bool
    backend: str | None
    eta: str
    saved_eta: float | None
    eta_changed: bool
    project: Project
    result: Trajectory | None
    frame: int
    preview: Project | None
    changed: tuple[str, ...]
    pending: bool
    hold: HoldStatistics | Tail | Evolution | None
    error: str
    failure: tuple | None
    reading: bool
    panels: list
    views: list
    scroll: int

    @property
    def unsaved(self):
        return self.dirty or self.eta_changed

    def duplicate(self):
        # The editor makes fresh copies of all editable values on restore.
        result = self.result
        if result is not None:
            result.time.flags.writeable = result.amplitudes.flags.writeable = False
            result = replace(result, runtime=dict(result.runtime or {}))
        return replace(self, editor=self.editor.copy(), result=result)

    def save_as(self, path):
        value = self.eta.strip()
        saved = self.preview.with_analysis_eta(float(value) if value else None)
        saved.save(path)
        return replace(self, saved=saved, dirty=False, eta_changed=False,
                       saved_eta=saved.postprocess_eta, title=None, title_path=str(path))


class Window(DesktopHost):
    def __init__(self, path, *, config_path=None, language=None, queue=None, workspace=None):
        super().__init__()
        self.workspace = workspace
        if workspace:
            self.preferences = workspace.preferences
        else:
            self.init_settings(config_path, language)
        self.setWindowTitle("pyCME  |  微腔光频梳")
        self.setStyleSheet(STYLE)
        available = self.screen().availableGeometry()
        self.resize(min(1180, available.width() - 24), min(812, available.height() - 48))
        self.worker = Worker(self)
        self.case_panel = None
        self.hold_reader = None
        self.closing = False
        self.queue = workspace.queue if workspace else queue or RunQueue(self)
        canvas = W.QWidget()
        canvas.setObjectName("canvas")
        self.setCentralWidget(canvas)
        layout = W.QVBoxLayout(canvas)
        layout.setContentsMargins(9, 6, 9, 3)
        layout.setSpacing(4)
        self.drafts = {}
        self.exploring = False
        self.preview = None
        self.guide_job = None
        self.guide_closing = False
        menu = W.QMenu(self)
        self.presets, self.document_actions = examples_menu(
            menu, lambda name: self.open_path(EXAMPLES / name), self.load_example, self.open_study, workspace)
        body = self.splitter = W.QSplitter()
        body.setChildrenCollapsible(False)
        body.setHandleWidth(12)
        layout.addWidget(body, 1)
        pane = W.QWidget()
        left = W.QVBoxLayout(pane)
        left.setContentsMargins(0, 0, 0, 0)
        body.addWidget(pane)
        self.filename = DocumentTitle()
        left.addWidget(self.filename)
        self.system = Segments([(False, "工程参数"), (True, "归一化参数")], "systems")
        self.system.changed.connect(self.switch_system)
        left.addWidget(self.system)
        self.editor = Editor()
        self.eta_edit = self.editor.eta_edit
        self.eta_notice = self.editor.eta_notice
        self.eta_edit.textChanged.connect(self.update_eta)
        self.pending = label("输入已修改。色散预览采用当前输入，其余结果和导出保留上次运行。", "warning")
        self.pending.setWordWrap(True)
        bind(self.pending, "source")
        self.pending.hide()
        left.addWidget(self.pending)
        self.editor.edited.connect(self.mark_edited)
        self.editor.import_requested.connect(self.choose_curve)
        self.editor.export_requested.connect(self.export_curve)
        self.edits = self.editor.edits
        scroll = self.scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.editor)
        scroll.setMinimumWidth(308)
        left.addWidget(scroll, 1)
        self.run_button = button("运行仿真", self.start)
        self.run_button.setObjectName("primary")
        actions = W.QHBoxLayout()
        self.cancel_button = button("取消", self.stop)
        self.backend = backend_selector()
        self.backend.currentIndexChanged.connect(self.backend_changed)
        actions.addWidget(self.backend)
        actions.addWidget(self.run_button, 1)
        actions.addWidget(self.cancel_button)
        left.addLayout(actions)
        plots = W.QWidget()
        right = W.QVBoxLayout(plots)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(4)
        body.addWidget(plots)

        self.panels = []
        self.layouts = {}
        self.plot_protocol = None
        charts = W.QWidget()
        self.plot_rows = PlotRows(charts)
        self.plot_rows.setContentsMargins(0, 0, 0, 0)
        self.plot_rows.setSpacing(5)
        self.chart_scroll = W.QScrollArea()
        self.chart_scroll.setWidgetResizable(True)
        self.chart_scroll.setFrameShape(W.QFrame.NoFrame)
        self.chart_scroll.setWidget(charts)
        self.chart_scroll.setMinimumWidth(400)
        self.chart_scroll.setMinimumHeight(175)
        right.addWidget(self.chart_scroll, 1)
        self.active_spectrum = None
        footer = W.QHBoxLayout()
        self.sample_info = label("")
        self.sample_info.setWordWrap(True)
        footer.addWidget(self.sample_info, 1)
        self.add_plot = button("＋ 添加图区", self.add_panel)
        self.add_plot.setStyleSheet("padding: 2px 7px; font-size: 12px")
        footer.addWidget(self.add_plot)
        right.addLayout(footer)
        self.playback = PlaybackBar(self.present_frame)
        self.sweep_panel = SweepPanel(self.playback, self.save_dialog)
        right.insertWidget(0, self.sweep_panel, 1)
        right.setStretch(1, 3)
        self.sample_slider = self.playback.slider
        bind(self.sample_info, "frame")
        self.sample_slider.valueChanged.connect(self.select_sample)
        right.addWidget(self.playback)
        self.hold_text = label("")
        bind(self.hold_text, "hold")
        self.hold_text.setWordWrap(True)
        right.addWidget(self.hold_text)
        self.message = StatusLabel()
        self.message.setWordWrap(True)
        self.guide_info = label("", "muted")
        self.guide_info.setWordWrap(True)
        right.addWidget(self.guide_info)
        status = W.QHBoxLayout()
        status.addWidget(self.message, 1)
        self.guide_button = button("离线教程", self.open_guide)
        self.guide_button.setFocusPolicy(Qt.Qt.TabFocus)
        self.guide_button.setStyleSheet("padding: 3px 12px")
        status.addWidget(self.guide_button)
        layout.addLayout(status)
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().hide()
        self.statusBar().messageChanged.connect(lambda s: self.statusBar().setVisible(bool(s)))
        self.hints = workspace.hints if workspace else HoverHelp(self)
        main_menu(self, menu)
        if isinstance(path, Project):
            self.display_project(path, title=path.preset if path.preset in TITLES else None)
        else:
            self.load_project(path)
        body.setSizes([374, max(self.width()-405, 400)])
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 1)
        preferences.restore(self)
        self.editor.set_backend(self.backend.currentData())
        translate_widgets(self)
        for key, action in self.presets.items():
            action.setText(preset_title(key))

    def showEvent(self, event):
        super().showEvent(event)
        if not self.workspace:
            W.QApplication.instance().installEventFilter(self.hints)

    def hideEvent(self, event):
        self.hints.hide()
        if not self.workspace:
            W.QApplication.instance().removeEventFilter(self.hints)
        super().hideEvent(event)

    def set_language(self, language, *, remember=True):
        if self.workspace:
            self.workspace.set_language(language, remember=remember)
            return
        super().set_language(language, remember=remember)
        self.translate_page()

    def translate_page(self):
        from .analysis_ui import translate_analysis
        translate_widgets(self)
        translate_analysis(self)
        self.sweep_panel.translate()
        if self.case_panel is not None:
            self.case_panel.translate()
        for key, action in self.presets.items():
            action.setText(preset_title(key))
        self.editor.translate_controls()
        self.update_eta(redraw=False)
        self.change_units()
        if self.status == "running":
            self.update_guide(self.worker.project, self.changed)
        elif self.result is not None:
            self.update_guide(self.project, self.changed, self.result, self.sample_slider.value())
        else:
            self.update_guide(self.editor.base, changed_conditions(self.editor.base, self.editor.base))
        self.message.refresh()
        self.update_exploration()
        for child in (getattr(self, "study", None), getattr(self, "grid", None)):
            if child and child.isVisible():
                child.translate_results()

    @property
    def frequency(self):
        return self.active_spectrum.frequency if self.active_spectrum else None

    @property
    def scale(self):
        return self.active_spectrum.scale if self.active_spectrum else None

    def remember_panels(self):
        if self.plot_protocol is not None:
            self.layouts[self.plot_protocol] = [panel.choices() for panel in self.panels]

    def set_panels(self, layout):
        for panel in self.panels:
            self.plot_rows.removeWidget(panel)
            panel.hide()
            panel.deleteLater()
        self.panels.clear()
        self.active_spectrum = None
        for saved in layout:
            self.add_panel(saved["kind"], saved)

    def add_panel(self, kind=None, saved=None):
        if len(self.panels) >= 3:
            return
        if not kind:
            used = {panel.kind for panel in self.panels}
            kind = next(name for name in ("spectrum", "wave", "cavity") if name not in used)
        panel = PlotPanel(kind, saved)
        self.panels.append(panel)
        self.plot_rows.addWidget(panel, 1)
        panel.changed.connect(self.panel_changed)
        panel.activated.connect(self.focus_panel)
        panel.removed.connect(self.remove_panel)
        self.update_panel_actions()
        self.panel_changed(panel)

    def remove_panel(self, panel):
        if len(self.panels) <= 1:
            return
        self.panels.remove(panel)
        self.plot_rows.removeWidget(panel)
        panel.hide()
        panel.deleteLater()
        self.update_panel_actions()
        self.focus_panel(None)

    def update_panel_actions(self):
        self.add_plot.setEnabled(len(self.panels) < 3)
        self.add_plot.setVisible(len(self.panels) < 3)
        for panel in self.panels:
            panel.remove.setEnabled(len(self.panels) > 1)

    def focus_panel(self, panel):
        if panel in self.panels and panel.kind == "spectrum":
            self.active_spectrum = panel
        elif self.active_spectrum not in self.panels or self.active_spectrum.kind != "spectrum":
            self.active_spectrum = next((p for p in self.panels if p.kind == "spectrum"), None)
        for menu, box in ((self.frequency_menu, self.frequency), (self.scale_menu, self.scale)):
            visible = box is not None and not box.isHidden()
            menu.menuAction().setVisible(visible)
            menu.setEnabled(visible and box.isEnabled())

    def panel_changed(self, panel):
        project = self.project
        norm = self.normalized_view(project)
        panel.update_titles(project, norm)
        self.focus_panel(panel)
        index = self.sample_slider.value()
        if panel.kind in ("cavity", "port"):
            panel.draw_power(project, self.traces, norm, index)
        elif self.result is not None:
            self.draw(project, self.result.amplitudes[index], self.result.time[index], [panel])
        else:
            self.draw(project, project.initial, project.time_s[0], [panel])

    def draw(self, project, state, t, panels=None):
        model = project.model_at(t)
        norm = self.normalized_view(project)
        spec = pulse = None
        for panel in self.panels if panels is None else panels:
            if panel.kind == "spectrum":
                if spec is None:
                    spec = spectrum(model, state, detuning=project.detuning_at(t))
                panel.draw_spectrum(model, spec, norm)
            elif panel.kind == "wave":
                if pulse is None:
                    size = profile_size(model) if project.preset in DARK_PRESETS else None
                    if project.preset in DYNAMICS_PRESETS:
                        size = max(4096, len(model.mu))
                    pulse = pulse_metrics(model, state, size)
                panel.draw_wave(project, pulse, norm, time=t)
            elif panel.kind == "dispersion":
                self.preview_dispersion(panel)
            else:
                panel.mark_sample(self.sample_slider.value())

    def preview_dispersion(self, panel):
        matches = self.result is not None and self.preview is not None and (
            self.preview is self.project or self.preview.same_calculation(self.project))
        panel.draw_dispersion(self.preview, self.sample_slider.value() if matches else None,
                              self.editor.preset)

    def present_frame(self):
        for panel in self.panels:
            panel.plot.viewport().repaint()
        self.sample_info.repaint()

    def select_sample(self, index):
        result = self.result
        if result is None:
            return
        t = result.time[index]
        self.sweep_panel.mark(index)
        self.draw(self.project, result.amplitudes[index], t)
        if (self.project.preset in HERR_PRESETS or self.project.preset in DARK_PRESETS or
                self.project.preset in DYNAMICS_PRESETS) and result.status == "completed":
            self.update_guide(self.project, self.changed, result, index)
        if self.normalized_view(self.project):
            rate, _ = scales(self.project.model)
            self.sample_info.setText(f"{index+1} / {len(result.time)}  ·  T = {t*rate:.7g}  ·  "
                                     f"α = {self.project.detuning_at(t)/rate:.7g}")
            return
        self.sample_info.setText(f"{index+1} / {len(result.time)}    ·    "
                                 f"t = {t*1e6:.7g} μs    ·    "
                                 f"Δ₀/2π = {self.project.detuning_at(t)/(2*np.pi*1e6):.7g} MHz")

    def normalized_view(self, project):
        return project.normalized

    def change_units(self):
        if not hasattr(self, "result"):
            return
        self.draw_traces()
        if self.result is None:
            p = self.project
            self.draw(p, p.initial, p.time_s[0])
        else:
            self.select_sample(self.sample_slider.value())
            self.show_hold()

    def draw_traces(self):
        project = self.project
        norm = self.normalized_view(project)
        for panel in self.panels:
            panel.update_titles(project, norm)
            if panel.kind in ("cavity", "port"):
                panel.draw_power(project, self.traces, norm, self.sample_slider.value())
        self.focus_panel(None)

    def eta_value(self):
        text = self.eta_edit.text().strip()
        if not text:
            return None
        try:
            return analysis_eta(float(text))
        except (ValueError, OverflowError):
            raise ValueError(tr("请填写外耦合占比 η（0 < η ≤ 1）。")) from None

    def update_eta(self, *, redraw=True):
        try:
            eta = self.eta_value()
            self.eta_changed = eta != self.saved_eta
            self.eta_notice.setText(tr("分析条件 η 未保存。另存工程或导出结果即可保留。")
                                    if self.eta_changed else "")
        except ValueError as error:
            eta = None
            self.eta_changed = True
            self.eta_notice.setText(str(error))
        self.editor.cards["pump"].form.setRowVisible(self.eta_notice, bool(self.eta_notice.text()))
        if self.workspace:
            self.workspace.label_page(self)
        if self.traces and not self.project.physical:
            self.traces.set_eta(eta)
            dialog = getattr(self, "analysis_dialog", None)
            if dialog is not None and dialog.trajectory is self.result and dialog.project.postprocess_eta != eta:
                dialog.project = self.project.with_analysis_eta(eta)
                dialog.changed()
            if redraw:
                for panel in self.panels:
                    if panel.kind == "port":
                        panel.draw_power(self.project, self.traces, True, self.sample_slider.value())

        if redraw and (self.project.preset in CONVERSION or (self.project.preset or "").startswith("E11-")):
            self.update_exploration()
            if self.result is not None:
                self.update_guide(self.project, self.changed, self.result, self.sample_slider.value())

    def analysis_view(self, project):
        if project.physical:
            return project
        try:
            return project.with_analysis_eta(self.eta_value())
        except ValueError:
            return project.with_analysis_eta(None)

    def reset_plots(self):
        for panel in self.panels:
            panel.reset_zoom()

    def show_status(self, status, message, *values):
        self.status = status
        self.message.setObjectName("warning" if status == "failed" else "muted")
        self.message.style().polish(self.message)
        self.message.report(message, *values)
        busy = status in ("running", "queued")
        if hasattr(self, "backend_menu"):
            self.backend_menu.setEnabled(not busy)
        self.sample_info.setVisible(self.result is not None)
        self.playback.setEnabled(not busy)
        self.sweep_panel.setEnabled(not busy)
        self.hold_text.setVisible(self.result is not None and bool(self.hold_text.text()))
        self.cancel_button.setEnabled(busy)
        self.restore_action.setEnabled(not busy and self.editor.preset is not None)
        self.compare_action.setEnabled(not busy and self.editor.preset is not None)
        bind(self.curve_in, self.editor.file_button.property("helpTopic"))
        if not self.workspace:
            for item in (self.examples_button, self.new_action, self.open_action, self.import_action):
                item.setEnabled(not busy)
        for item in (self.backend, self.default_action, self.save_action, self.editor, self.system,
                     self.parameters_in, self.parameters_out, self.curve_in, self.curve_out):
            item.setEnabled(not busy)
        if self.editor.base.protocol is not None:
            for item in (self.default_action, self.system, self.curve_in, self.curve_out, self.parameters_out):
                item.setEnabled(False)
                bind(item, "cut.lock")
        else:
            bind(self.system, "systems")
            bind(self.default_action, "将当前参数设为新建工程默认值…")
            bind(self.curve_out, "导出色散 JSON…")
            bind(self.parameters_out, "导出参数 JSON…")
        self.update_run_actions()
        for item in (self.h5_action, self.csv_action):
            item.setEnabled(not busy and self.result is not None
                            and (self.case_panel is None or self.case_panel.isHidden()))
        if self.workspace:
            self.workspace.label_page(self)

    def update_run_actions(self):
        valid = self.backend.currentIndex() >= 0
        self.run_button.setEnabled(valid and self.status not in ("running", "queued"))
        self.update_grid_actions()
        if self.case_panel is not None and not self.case_panel.isHidden():
            self.case_panel.lock_document()
        if not valid:
            self.message.report("已保存的后端在此版本不可用，请重新选择。")

    def update_grid_actions(self):
        segmented = hasattr(self.editor, "base") and self.editor.base.protocol is not None
        reason = "cut.lock" if segmented else None
        if self.backend.currentData() is None:
            reason = "grid.backend"
        elif not self.workspace and not self.run_button.isEnabled():
            reason = "grid.busy"
        for action, topic in ((self.grid_action, "二维扫描"), (self.hold_action, "固定失谐续算…")):
            action.setEnabled(not reason)
            bind(action, reason or topic)
        if self.workspace:
            scan = self.workspace.research.get("grid")
            if scan and scan.busy:
                reason = "grid.busy"
            self.refresh_grid_action.setVisible(scan is not None)
            self.refresh_grid_action.setEnabled(scan is not None and not reason)
            bind(self.refresh_grid_action, reason or "用本页参数更新二维扫描…")

    def backend_changed(self):
        self.update_run_actions()
        self.editor.set_backend(self.backend.currentData())
        if self.backend.currentIndex() < 0:
            return
        if self.result is not None:
            self.pending.show()
        if self.status == "ready":
            self.message.report("下次运行使用 {0} · complex128", self.backend.currentText)

    def load_project(self, path):
        if Path(path).suffix.lower() in (".h5", ".hdf5"):
            project, result = load_result(path)
            self.display_project(project, path)
            self.worker.result = result
            self.changed = changed_conditions(project, project)
            if result.status == "completed" and (
                    (project.scan is not None and (project.scan.knots or result.time[-2] >= project.scan.stop_s))
                    or (project.scan is None and project.preset in FRONT_MEASUREMENTS)):
                self.read_hold(project, result)
            self.show_result()
        else:
            self.display_project(Project.load(path), path)

    def read_hold(self, project, result):
        reader = self.hold_reader = ArchivedHold(project, result, self)
        reader.finished.connect(self.restore_hold)
        reader.finished.connect(reader.deleteLater)
        reader.start()

    @Qt.Slot()
    def restore_hold(self):
        reader = self.sender()
        if reader is None or reader is not self.hold_reader:
            return
        self.hold_reader = None
        self.hold, self.hold_error = reader.hold, reader.error
        if isinstance(self.hold, Evolution):
            self.sweep_panel.display(self.hold)
            if self.sample_slider.value() == len(self.result.time)-1:
                self.sweep_panel.seek(self.hold.preferred)
        self.show_hold()
        self.hold_text.setVisible(bool(self.hold_text.text()))

    def cancel_hold_reader(self):
        if self.hold_reader is not None:
            self.hold_reader.requestInterruption()
            self.hold_reader.wait()
            self.hold_reader = None

    def mark_edited(self):
        self.dirty = True
        try:
            self.preview = self.editor.snapshot()
        except (ValueError, ArithmeticError, RecursionError):
            self.preview = None
        self.update_exploration()
        matches = self.preview is not None and self.preview.same_calculation(self.project)
        self.pending.setVisible(self.result is not None and not matches)
        for panel in self.panels:
            if panel.kind == "dispersion":
                self.preview_dispersion(panel)

    def update_exploration(self):
        preset = self.editor.preset
        self.exploring = preset is not None and (self.preview is None
            or (self.preview.normalized and self.preview.scan is not None)
            or not self.preview.same_calculation(preset)
            or (preset.preset in CONVERSION and self.analysis_view(self.preview).postprocess_eta != 1.))
        if self.project_title in TITLES:
            self.title_path = name = preset_title(self.project_title)
            if self.project_title in HERR_PRESETS:
                name = tr("E02 · 功率台阶 · {0}", self.editor.base.solver["method"])
        elif self.project_title:
            self.title_path = name = tr(self.project_title)
            if preset is not None and self.project_title == "工程转换 · 固定 X":
                name = preset.preset[:3] + " · " + name
        else:
            name = Path(self.title_path).name
        if self.exploring:
            name = tr("探索 · {0}", name)
        self.filename.show_name(name)
        self.filename.setToolTip(self.title_path)
        if self.workspace:
            self.workspace.label_page(self)

    def restore_preset(self, *, confirm=True):
        preset = self.editor.preset
        if preset is None:
            return
        if confirm:
            box = W.QMessageBox
            if box.question(self, tr("恢复文献预设"),
                            tr("替换本侧全部参数和初态？可在编辑菜单恢复载入的文件。"),
                            box.Yes | box.Cancel, box.Cancel) != box.Yes:
                return
        # Preserve the original document as the independent reset target.
        loaded = self.editor.loaded
        self.display_project(preset, title=preset.preset, keep_other=True)
        self.editor.loaded = loaded
        self.saved_project = loaded
        self.saved_eta = loaded.postprocess_eta
        self.update_eta(redraw=False)
        self.dirty = loaded.to_json(include_analysis=True) != preset.to_json(include_analysis=True)
        if self.workspace:
            self.workspace.label_page(self)

    def capture_state(self):
        self.remember_panels()
        failure = None
        if self.status == "failed" and self.message.source != self.result_summary:
            failure = self.message.source, self.message.values
        views = [panel.manual_ranges() for panel in self.panels]
        return Draft(editor=self.editor.capture(), title_path=self.title_path, title=self.project_title,
                     basic_lesson=self.basic_lesson,
                     saved=self.saved_project, dirty=self.dirty, backend=self.backend.currentData(),
                     eta=self.eta_edit.text(), saved_eta=self.saved_eta, eta_changed=self.eta_changed,
                     project=self.project, result=self.result, frame=self.sample_slider.value(),
                     preview=self.preview, changed=tuple(self.changed), pending=not self.pending.isHidden(),
                     hold=self.hold, error=self.hold_error, failure=failure,
                     reading=self.hold_reader is not None,
                     panels=self.layouts[self.plot_protocol], views=views,
                     scroll=self.scroll.verticalScrollBar().value())

    def restore_state(self, state):
        self.cancel_hold_reader()
        self.editor.restore(state.editor)
        self.project = self.worker.project = state.project
        self.result = self.worker.result = state.result
        self.hold, self.hold_error = state.hold, state.error
        if state.reading:
            self.read_hold(self.project, self.result)
        self.changed, self.preview = state.changed, state.preview
        self.saved_project, self.dirty = state.saved, state.dirty
        self.project_title, self.title_path = state.title, state.title_path
        self.basic_lesson = state.basic_lesson
        self.plot_protocol = self.editor.base.normalized
        with Qt.QSignalBlocker(self.system), Qt.QSignalBlocker(self.backend):
            self.system.select(self.plot_protocol)
            self.backend.setCurrentIndex(self.backend.findData(state.backend))
        self.editor.set_backend(self.backend.currentData())
        with Qt.QSignalBlocker(self.eta_edit):
            self.eta_edit.setText(state.eta)
        self.saved_eta = state.saved_eta
        self.traces = SlowTraces(self.project, self.result) if self.result is not None else None
        self.update_eta(redraw=False)
        self.playback.set_frames(len(self.result.time) if self.result is not None else 0, state.frame)
        self.sweep_panel.display(self.hold if isinstance(self.hold, Evolution) else None)
        self.set_panels(state.panels)
        for panel, ranges in zip(self.panels, state.views, strict=True):
            panel.restore_ranges(*ranges)
        self.hold_text.clear()
        if self.result is not None:
            self.select_sample(state.frame)
            self.update_guide(self.project, self.changed, self.result, state.frame)
            self.show_hold()
            self.show_status(self.result.status, self.result_summary)
        else:
            self.ready_summary(self.project)
        if state.failure is not None:
            message, values = state.failure
            self.show_status("failed", message, *values)
        self.pending.setVisible(state.pending)
        self.update_exploration()
        self.scroll.verticalScrollBar().setValue(state.scroll)

    def ask_conversion(self):
        box = W.QMessageBox(self)
        box.setWindowTitle(tr("归一化参数"))
        box.setText(tr("已有独立归一化参数。重新转换或使用默认值会替换该侧的输入和结果。"))
        box.setInformativeText(tr("转换只复制当前工程输入。失谐继续扫描，驱动 X 按起始泵频固定。"))
        keep = box.addButton(tr("继续使用已有参数"), W.QMessageBox.AcceptRole)
        convert = box.addButton(tr("从工程重新转换"), W.QMessageBox.ActionRole)
        default = box.addButton(tr("使用归一化默认值"), W.QMessageBox.ActionRole)
        box.addButton(tr("取消"), W.QMessageBox.RejectRole)
        box.setDefaultButton(keep)
        box.exec()
        box.deleteLater()
        return {keep: "keep", convert: "convert", default: "default"}.get(box.clickedButton(), "cancel")

    def switch_system(self, normalized, *, choice=None):
        active = self.editor.base.normalized
        with Qt.QSignalBlocker(self.system):
            self.system.select(active)
        if active == normalized or not self.system.isEnabled():
            return False
        self.playback.pause()
        old = self.drafts.get(normalized)
        first_conversion = normalized and not old and choice is None
        if not normalized:
            choice = "keep" if old else "default"
        elif choice is None:
            choice = self.ask_conversion() if old else "convert"
        if choice == "cancel":
            return False
        target = None
        try:
            if choice == "convert":
                target = from_device(self.editor.snapshot())
                label = "工程转换 · 固定 X"
            elif choice == "default":
                target = self.project_defaults(normalized)
                if target is None:
                    target = normalized_project()
                    if not normalized:
                        target = Project(target.model, target.perturbation, target.time_s,
                                         scan=target.scan, **target.solver)
                label = "归一化默认值" if normalized else "工程默认值"
            elif not old:
                return False
        except (ValueError, ArithmeticError, RecursionError) as error:
            self.message.report("转换失败 · {0}", partial(diagnostic, str(error), self.editor.base))
            if first_conversion:
                box = W.QMessageBox
                message = self.message.text() + "\n" + tr("保留工程草稿，改用归一化默认值？")
                if box.question(self, tr("归一化参数"), message, box.Yes | box.Cancel,
                                box.Cancel) == box.Yes:
                    return self.switch_system(True, choice="default")
            return False
        self.drafts[active] = self.capture_state()
        if old and (target is None or old.unsaved):
            self.restore_state(old)
            if target is not None and not self.confirm_active():
                self.restore_state(self.drafts.pop(active))
                return False
        self.drafts.pop(normalized, None)
        if target is not None:
            self.display_project(target, title=label, keep_other=True)
        return True

    def confirm_changes(self):
        self.playback.pause()
        if not self.confirm_active():
            return False
        other = not self.editor.base.normalized
        draft = self.drafts.get(other)
        if not draft or not draft.unsaved:
            return True
        # A worker may complete while a modal file picker is open. The hidden
        # draft must never take ownership of that worker or its result.
        project = draft.preview
        if (not draft.eta_changed and project is not None and draft.saved is not None
                and project.to_json() == draft.saved.to_json()):
            return True
        box = W.QMessageBox
        side = tr("归一化参数" if other else "工程参数")
        choice = box.question(self, tr("保存修改"), tr("另一套草稿“{0}”已修改，是否另存？", side),
                              box.Save | box.Discard | box.Cancel, box.Cancel)
        if choice != box.Save:
            return choice == box.Discard
        if project is None:
            self.message.report("请先切换到“{0}”修正输入。", side)
            return False
        path = self.export_destination("json")
        if not path:
            return False
        try:
            check_output_path(path)
            self.drafts[other] = draft.save_as(path)
        except (ArithmeticError, OSError, ValueError, RecursionError) as error:
            self.message.report("保存失败    {0}", partial(translate_error, str(error)))
            return False
        preferences.remember_folder(self.preferences, "export", path)
        return True

    def load_example(self, preset):
        if self.workspace:
            return self.workspace.add_document(example(preset), title=preset)
        if not self.confirm_changes():
            return
        self.display_project(example(preset), title=preset)

    def open_hold(self):
        if self.workspace:
            return self.workspace.open_grid(self, hold=True)
        self.open_grid()
        if getattr(self, "grid", None) and self.grid.isVisible():
            if self.grid.result is None and not self.grid.busy:
                self.grid.mode.setCurrentIndex(self.grid.mode.findData("scan"))
            self.grid.status.report("选择连续扫频，运行后在图上选择工作点，点击停扫续算。")

    def restore_layout(self):
        available = self.screen().availableGeometry()
        self.window().resize(min(1180, available.width() - 24), min(812, available.height() - 48))
        self.splitter.setSizes([374, 785])
        self.editor.restore_layout()
        self.set_panels(preferences.plot_layout(None, self.plot_protocol))

    def show_preferences(self):
        preferences.edit_preferences(self)

    def reset_preferences(self):
        box = W.QMessageBox
        if not self.preferences or box.question(
            self, tr("全局偏好"), tr("清除偏好与两套新建工程默认值？当前输入和已有文件不变。"),
            box.Yes | box.Cancel, box.Cancel
        ) != box.Yes:
            return
        self.preferences.clear()
        self.layouts.clear()
        self.preferences.sync()
        if self.preferences.status() != Qt.QSettings.NoError:
            self.statusBar().showMessage(tr("设置未能写入，请检查配置目录。"), 6000)
            return
        self.set_language(system_language(), remember=False)
        self.hover_action.setChecked(True)
        self.restore_layout()
        self.statusBar().showMessage(tr("已恢复默认设置。"), 5000)

    def remember_project(self):
        if self.preferences is None:
            raise ValueError(tr("缺少有效的用户配置目录。"))
        project = self.editor.snapshot()
        if project.protocol is not None:
            raise ValueError(tr("请将分段时序另存为完整工程。"))
        # A template retains the actual field but makes no literature claim.
        data = project.to_dict()
        data.pop("preset", None)
        import json
        template = Project.from_json(json.dumps(data)).with_analysis_eta(self.eta_value())
        self.preferences.setValue(preferences.template_key(project.normalized),
                                  template.to_json(include_analysis=True))
        self.preferences.sync()
        if self.preferences.status() != Qt.QSettings.NoError:
            raise OSError(tr("设置未能写入，请检查配置目录。"))

    def save_defaults(self):
        box = W.QMessageBox
        if box.question(self, tr("新建工程默认值"),
                        tr("保存当前参数、初态、采样及积分配置，替换相同建模方式的默认值？"),
                        box.Save | box.Cancel, box.Cancel) != box.Save:
            return
        try:
            self.remember_project()
            self.statusBar().showMessage(tr("已保存新建工程默认值。"), 5000)
        except (OSError, ValueError, ArithmeticError, RecursionError) as error:
            self.message.report("保存失败    {0}", partial(diagnostic, str(error), self.editor.base))

    def open_grid(self):
        if not self.grid_action.isEnabled():
            return
        if self.workspace:
            return self.workspace.open_grid(self)
        from .grid_ui import GridDialog

        previous = getattr(self, "grid", None)
        if previous is not None and previous.isVisible():
            previous.raise_()
            previous.activateWindow()
            self.message.report("已打开的扫描使用创建窗口时的参数。更新输入后请重新打开扫描窗口。")
            return
        try:
            project = self.editor.snapshot()
            self.grid = GridDialog(project, self.backend.currentData(), self)
        except (ValueError, ArithmeticError, RecursionError, OSError) as error:
            self.message.report("检查扫描输入 · {0}", partial(diagnostic, str(error), self.editor.base))
            return
        if previous is not None:
            previous.deleteLater()
        self.grid.show()

    def new_project(self, normalized, modes, sweep):
        project, title = self.initial_project(normalized, modes, sweep)
        self.display_project(project, title=title)

    def receive_project(self, project, path=None, *, title=None):
        if not self.confirm_changes():
            return False
        self.display_project(project, path, title=title)
        self.saved_project = None
        self.dirty = True
        return True

    def open_study(self, mode):
        if self.workspace:
            return self.workspace.open_study(mode)
        from .study_ui import StudyDialog

        if getattr(self, "study", None) is not None:
            if self.study.isVisible():
                self.study.raise_()
                return
            self.study.deleteLater()
        self.study = StudyDialog(self, mode)
        self.study.open()

    def guide_section(self):
        if self.case_panel is not None and not self.case_panel.isHidden():
            return self.case_panel.guide_section()
        preset = self.editor.base.preset
        if preset in TITLES:
            return "run-" + preset
        if self.basic_lesson in ("sweep-stability", "sweep-capture"):
            return "run-" + self.basic_lesson
        if self.editor.knots or isinstance(self.hold, Evolution):
            return "run-soliton_sweep"
        return "run-" + self.basic_lesson if self.basic_lesson else "welcome"

    def open_guide(self, checked=False, *, section=None, rebuild=False):
        if self.workspace:
            self.workspace.open_guide(section=section or self.guide_section(), rebuild=rebuild)
        else:
            super().open_guide(section=section, rebuild=rebuild)

    def compare_example(self):
        self.playback.pause()
        preset = self.editor.base.preset
        published, analytic, benchmark = references(preset)
        note = tr("前三栏对应原始预设。修改条件后需独立核对收敛。")
        dual = preset in DARK_PRESETS or preset in DYNAMICS_PRESETS or preset in ("E02-rk4-v1", "E03-ramp-v1")
        devices = "CPU / GPU" if dual else "CPU"
        benchmark = f"{devices} · complex128\n{benchmark}"
        if self.status == "failed":
            current = tr("本次运行失败，暂无可对照的结果。请查看主窗口的错误提示。")
            if self.result is not None and self.pending.isVisible():
                note = tr("参数检查失败，已有图表仍对应上次运行。")
        elif self.result is None:
            current = tr("尚未计算。")
        elif self.result.status != "completed":
            current = tr("运行已取消。未完成的轨迹不用于文献对照。")
        else:
            index = self.sample_slider.value()
            try:
                current = observation(self.analysis_view(self.project), self.result, index, include_tail=False)
                if isinstance(self.hold, Tail):
                    current += "\n" + tail_description(self.hold)
            except (ValueError, ArithmeticError) as error:
                current = tr("读数不适用 · {0}", translate_error(error))
            backend = self.result.runtime["backend"]
            current = f"{backend.upper()} · {self.result.runtime['dtype']}\n{current}"
            if self.changed:
                current = tr("探索 · 已改变 ") + changed_names(self.changed) + "\n" + current
            if self.pending.isVisible():
                try:
                    pending = changed_fields(self.editor.snapshot(), self.project)
                except (ValueError, ArithmeticError, RecursionError, OSError):
                    note = tr("当前输入未通过检查。读数仍对应上次运行。")
                else:
                    if self.backend.currentData() != backend:
                        pending.append(tr("计算后端"))
                    if pending:
                        note = tr("读数对应上次运行。面板已改动 ") + changed_names(pending) + tr("，尚未重算。")

        panel = W.QDialog(self)
        panel.setAttribute(Qt.Qt.WidgetAttribute.WA_DeleteOnClose)
        panel.setWindowTitle(tr("读数对照 · pyCME"))
        panel.resize(680, 380)
        layout = W.QGridLayout(panel)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        layout.addWidget(label(preset_title(preset) + "    ·    " + preset, "title"), 0, 0, 1, 2)
        sections = [("文献目标", published), ("解析预期", analytic),
                    ("本地基准", benchmark), ("本次输出", current)]
        for i, (heading, text) in enumerate(sections):
            card = W.QFrame()
            card.setObjectName("panel")
            box = W.QVBoxLayout(card)
            box.setContentsMargins(14, 10, 14, 12)
            box.addWidget(label(tr(heading), "group"))
            value = label(text)
            bind(value, heading)
            value.setWordWrap(True)
            value.setTextInteractionFlags(Qt.Qt.TextInteractionFlag.TextSelectableByMouse)
            box.addWidget(value)
            box.addStretch()
            layout.addWidget(card, 1+i//2, i%2)
        for column in (0, 1):
            layout.setColumnStretch(column, 1)
        footer = label(note)
        footer.setWordWrap(True)
        layout.addWidget(footer, 3, 0, 1, 2)
        actions = W.QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(tr("返回仿真"), panel.accept))
        layout.addLayout(actions, 4, 0, 1, 2)
        translate_widgets(panel)
        panel.open()

    def update_guide(self, project, changed, result=None, index=-1):
        self.guide_info.setVisible(project.preset in TITLES and (result is not None or project.preset in DARK_PRESETS))
        self.compare_action.setVisible(project.preset in TITLES)
        self.restore_action.setVisible(project.preset in TITLES)
        self.guide_button.setText(tr("离线教程") + (" · "+project.preset[:3] if project.preset in TITLES else ""))
        bind(self.guide_button, "离线教程")
        if result is None and len(internal_holds(project)) == 4 and not project.preset:
            self.guide_info.show()
            self.guide_info.setText(tr("按 F5 从当前初场连续扫频。计算后可在演化图上查找单孤子和消失后的末帧。"))
        if project.preset in TITLES:
            bind(self.guide_info, project.preset[:3])
            text = project.preset + " · "
            if changed:
                text += tr("探索 · 已改变 ") + changed_names(changed) + " · "
            try:
                text += reading(self.analysis_view(project), result, index)
            except (ValueError, ArithmeticError) as error:
                text += tr("本次读数不适用 · {0}", translate_error(error))
            self.guide_info.setText(text.replace("\n", "    "))

    def reset_result(self, project):
        from .analysis_ui import release_analysis
        release_analysis(self)
        self.playback.set_frames(0)
        self.sweep_panel.display(None)
        self.cancel_hold_reader()
        self.preview = project
        self.project = self.worker.project = project
        self.result = self.worker.result = None
        self.worker.hold, self.worker.error = None, ""
        self.hold, self.hold_error = None, ""
        self.traces = None
        self.hold_text.clear()
        self.reset_plots()
        self.pending.hide()

    def display_project(self, project, path=None, *, title=None, keep_other=False):
        if self.case_panel is not None:
            self.case_panel.leave()
            self.case_panel.deleteLater()
            self.case_panel = None
        if not keep_other:
            self.drafts.clear()
        self.reset_result(project)
        with Qt.QSignalBlocker(self.system):
            self.system.select(project.normalized)
        with Qt.QSignalBlocker(self.editor):
            self.editor.load(project)
        if self.plot_protocol != project.normalized:
            self.remember_panels()
            self.plot_protocol = project.normalized
            layout = self.layouts.get(self.plot_protocol)
            if layout is None:
                layout = preferences.plot_layout(self.preferences, self.plot_protocol)
            self.set_panels(layout)
        self.editor.set_backend(self.backend.currentData())
        self.saved_eta = project.postprocess_eta
        with Qt.QSignalBlocker(self.eta_edit):
            self.eta_edit.setText("" if self.saved_eta is None else str(self.saved_eta))
        self.update_eta(redraw=False)
        self.saved_project = project
        self.dirty = False
        self.change_units()
        self.project_title = title
        self.title_path = str(path or "pyCME")
        from .lesson_ui import BASIC
        self.basic_lesson = None
        if path and Path(path).stem in BASIC:
            key = Path(path).stem
            if Path(path).resolve() == (EXAMPLES / (key + ".json")).resolve():
                self.basic_lesson = key
        self.changed = changed_conditions(project, project)
        self.update_exploration()
        self.ready_summary(project)

    def ready_summary(self, project):
        self.update_guide(project, changed_conditions(project, project))
        self.show_status("ready",
            "显示初始复场    ·    {0} 个采样点    ·    {1} / {2} / complex128    {3}",
            project.time_s.size, self.backend.currentText, project.solver['nonlinear'],
            partial(translate_error, project.cost_notice))

    def start(self):
        self.playback.pause()
        if self.case_panel is not None and not self.case_panel.isHidden():
            return
        if self.queue.busy(self):
            return
        if self.backend.currentIndex() < 0:
            self.message.report("请明确选择可用的计算后端。")
            return
        try:
            backend = self.backend.currentData()
            project = self.editor.snapshot()
            spectrum(project.model_at(project.time_s[0]), project.initial,
                     detuning=project.detuning_at(project.time_s[0]))
            if backend == "cuda":
                from .cuda import validate
                validate(project)
        except (ValueError, ArithmeticError, RecursionError, OSError) as error:
            detail = self.editor.invalid_detail() if self.editor.summary.text() else partial(
                diagnostic, str(error), self.editor.base)
            self.show_status("failed", "请检查参数    {0}", detail)
            return
        self.submission = project, backend
        self.queue.submit(self, self.worker.progress)

    def queued(self, position):
        self.show_status("queued", "排队中 · 第 {0} 项", position)

    def withdrawn(self):
        if self.worker.case_job is not None:
            self.case_panel.settle(None, "")
        self.submission = None
        self.show_status("withdrawn", "已撤回，未启动计算。")
        if self.closing:
            self.close()

    def begin(self):
        if self.worker.case_job is not None:
            self.show_status("running", "正在运行案例研究…")
            return
        project, self.worker.backend = self.submission
        self.submission = None
        self.worker.project = project
        if self.result is None or (not self.workspace and not self.project.same_calculation(project)):
            self.reset_result(project)
            self.change_units()
        else:
            self.pending.show()
        self.show_status("running", "正在计算…   {0}   {1}", self.backend.currentText,
                         partial(translate_error, project.cost_notice))

    def stop(self):
        self.cancel_button.setEnabled(False)
        if self.worker.case_job is not None:
            self.case_panel.cancel.setEnabled(False)
        self.message.report("正在停止，等待当前计算返回…")
        self.queue.cancel(self)

    @Qt.Slot(int, int)
    def progress(self, done, total):
        if self.cancel_button.isEnabled():
            if self.worker.case_job is not None:
                self.message.report("案例研究    ·    进度 {0} / {1}", done, total)
                return
            self.message.report(
                "正在计算    ·    {0}    ·    已采样 {1} / {2}",
                self.backend.currentText, done, total)

    def task_failed(self, message):
        if self.worker.case_job is not None:
            self.case_panel.settle(None, message)
            return
        self.submission = None
        if self.result is not None:
            self.pending.show()
        self.show_status("failed", "运行失败    {0}", partial(diagnostic, message, self.worker.project))

    def finish(self):
        if self.worker.case_job is not None:
            self.case_panel.settle(self.worker.case_output, self.worker.case_error)
            self.worker.case_output = None
            if self.closing:
                self.close()
            return
        if self.worker.result is None and self.result is not None:
            self.task_failed(self.worker.error)
            if self.closing:
                self.close()
            return
        self.cancel_hold_reader()
        self.changed = changed_conditions(self.worker.project, self.editor.base)
        self.update_guide(self.worker.project, self.changed)
        self.pending.hide()
        self.hold_text.clear()
        self.traces = None
        if self.worker.result is None:
            error = self.worker.error
            self.reset_result(self.worker.project)
            self.worker.error = error
            self.change_units()
        self.show_result()
        if self.closing:
            self.close()

    def show_result(self):
        from .analysis_ui import release_analysis
        release_analysis(self)
        self.project = self.worker.project
        self.hold, self.hold_error = self.worker.hold, self.worker.error
        self.sweep_panel.display(None)
        self.reset_plots()
        self.result = self.worker.result
        if self.result is None:
            self.playback.set_frames(0)
            self.show_status("failed", "运行失败    {0}", partial(diagnostic, self.worker.error, self.project))
            return
        result = self.result
        try:
            data = self.hold if isinstance(self.hold, Evolution) else None
            frame = data.preferred if data else len(result.time)-1
            self.playback.set_frames(len(result.time), frame)
            self.sweep_panel.display(data)
            self.traces = SlowTraces(self.project, result)
            self.update_eta(redraw=False)
            self.draw_traces()
            self.select_sample(frame)
        except (ValueError, ArithmeticError) as error:
            self.show_status("failed", "绘图失败    {0}", partial(translate_error, str(error)))
            return
        if result.status == "completed":
            self.update_guide(self.project, self.changed, result, self.sample_slider.value())
        self.show_hold()
        self.show_status(result.status, self.result_summary)

    def result_summary(self):
        result = self.result
        text = {"completed": tr("计算完成"), "failed": tr("计算失败"), "cancelled": tr("已取消")}[result.status]
        if self.changed:
            source = tr("文献预设") if self.project.preset in TITLES else tr("载入项目")
            fields = ", ".join(tr(key) for key in self.changed)
            text += tr("（相对{0}变动 {1}，请重新核对收敛）", source, fields)
        return tr(
            "{0}    ·    {1} 个样本    ·    {2} 步    ·    {3} / complex128    {4}    {5}",
            text, len(result.time), result.steps, result.runtime['backend'].upper(), result.runtime['device'], diagnostic(result.message, self.project))

    def show_hold(self):
        hold = self.hold
        if self.hold_reader is not None:
            self.hold_text.setText(tr("正在从存档复场分析暗谷…") if self.project.scan is None
                                   else tr("正在从存档复场计算停扫统计…"))
        elif isinstance(hold, Evolution):
            self.hold_text.clear()
        elif isinstance(hold, Tail):
            self.hold_text.setText(tail_description(hold))
        elif hold is not None and self.normalized_view(self.project):
            intensity = self.traces.get("cavity", True).total
            self.hold_text.setText(tr(
                "停扫后 {0} 点 · 峰区 {1}–{2} · Σ|uμ|² 峰峰差 {3:.5g}",
                hold.samples, hold.count_range[0], hold.count_range[1], np.ptp(intensity[-hold.samples:])))
        elif hold is not None:
            width = tr("未定义") if hold.width_span_s is None else width_text(hold.width_span_s)
            self.hold_text.setText(
                tr(
                    "停扫后 {0} 点 · 峰区 {1}–{2} · 峰峰差  平均循环功率 {3:.4g} W  瞬时峰值 {4:.4g} W  半高宽 {5}",
                    hold.samples, *hold.count_range, hold.circulating_span(self.project.model),
                    hold.peak_span_w, width))
        elif self.hold_error:
            self.hold_text.setText(tr("统计失败    {0}", translate_error(self.hold_error)))
        else:
            self.hold_text.clear()

    def choose_curve(self):
        path, _ = W.QFileDialog.getOpenFileName(self, tr("导入色散 JSON…"),
                                               preferences.folder(self.preferences, "open"),
                                               "pyCME (*.dispersion.json *.json)")
        if path:
            self.import_curve(path)

    def import_curve(self, path, *, confirm=True):
        from .exchange_ui import preview

        try:
            curve = Dispersion.load(path, normalized=self.editor.base.normalized)
            bounds = preview(self, path, curve) if confirm else self.editor.bounds()
            if bounds is None:
                return False
            self.editor.use_curve(curve, path, bounds)
        except (ValueError, ArithmeticError, OSError, RecursionError) as error:
            self.message.report("读取失败    {0}", partial(diagnostic, str(error), self.editor.base))
            return False
        preferences.remember_folder(self.preferences, "open", path)
        self.message.report("已载入色散 · {0}", str(path))
        return True

    def export_curve(self):
        try:
            curve = dispersion_curve(self.editor.snapshot())
            if curve.active_window != (curve.mu[0], curve.mu[-1]):
                box = W.QMessageBox(self)
                box.setWindowTitle(tr("导出色散 JSON…"))
                box.setText(tr("保留整表，还是只写当前计算窗口？"))
                full = box.addButton(tr("完整色散表"), W.QMessageBox.AcceptRole)
                active = box.addButton(tr("当前窗口"), W.QMessageBox.ActionRole)
                box.addButton(tr("取消"), W.QMessageBox.RejectRole)
                box.setDefaultButton(full)
                box.exec()
                box.deleteLater()
                if box.clickedButton() == active:
                    return self.save_dialog("active")
                if box.clickedButton() != full:
                    return False
            return self.save_dialog("dispersion")
        except (ValueError, ArithmeticError, RecursionError) as error:
            self.message.report("保存失败    {0}", partial(diagnostic, str(error), self.editor.base))
            return False

    def import_parameters(self):
        path, _ = W.QFileDialog.getOpenFileName(self, tr("导入参数 JSON…"),
                                               preferences.folder(self.preferences, "open"),
                                               "pyCME (*.parameters.json *.json)")
        if not path:
            return False
        try:
            p = load_parameters(path, normalized=self.editor.base.normalized)
        except (ValueError, ArithmeticError, OSError, RecursionError) as error:
            self.message.report("读取失败    {0}", partial(translate_error, str(error)))
            return False
        if self.confirm_active():
            self.display_project(p, path, keep_other=True)
            preferences.remember_folder(self.preferences, "open", path)
            return True
        return False

    def open_path(self, path):
        if self.workspace:
            return self.workspace.open_path(path)
        if not self.confirm_changes():
            return
        try:
            self.load_project(path)
            return True
        except (ValueError, ArithmeticError, OSError, RecursionError) as error:
            self.message.report("读取失败    {0}", partial(translate_error, str(error)))

    def export_destination(self, kind):
        documents = preferences.folder(self.preferences, "export")
        ext = {"parameters": "parameters.json", "dispersion": "dispersion.json", "stages": "csv",
               "active": "dispersion.json"}.get(kind, kind)
        path, _ = W.QFileDialog.getSaveFileName(
            self, tr("保存到新文件"), documents, f"pyCME (*.{ext})",
            options=W.QFileDialog.Option.DontConfirmOverwrite)
        return path

    def save_dialog(self, kind):
        self.playback.pause()
        # A modal file picker has its own event loop. Freeze the data and
        # original frame before entering it, even if the slider moves later.
        snapshot = self.project, self.result, self.sample_slider.value()
        path = self.export_destination(kind)
        if not path:
            return False
        try:
            self.save_file(path, kind, snapshot=snapshot)
            preferences.remember_folder(self.preferences, "export", path)
            self.message.report("已保存    {0}", path)
            return True
        except (ValueError, ArithmeticError, OSError, RecursionError) as error:
            self.message.report("保存失败    {0}", partial(translate_error, str(error)))
            return False

    def save_file(self, path, kind, *, snapshot=None):
        check_output_path(path)
        if snapshot is None:
            snapshot = self.project, self.result, self.sample_slider.value()
        if kind in ("dispersion", "active"):
            dispersion_curve(self.editor.snapshot(), active_only=kind == "active").save(path)
            return
        if kind == "parameters":
            save_parameters(self.editor.snapshot().with_analysis_eta(self.eta_value()), path)
            return
        if kind == "json":
            project = self.editor.snapshot().with_analysis_eta(self.eta_value())
            project.save(path)
            self.saved_project = project
            self.dirty = False
            self.project_title = None
            self.title_path = str(path)
            self.update_exploration()
        elif kind == "h5":
            original, result, _ = snapshot
            if result is not self.result:
                raise ValueError(tr("结果已更换，请重新导出。"))
            project = original.with_analysis_eta(self.eta_value())
            save_result(path, project, result)
        elif kind == "stages":
            if snapshot[1] is not self.result or not isinstance(self.hold, Evolution):
                raise ValueError(tr("结果已更换，请重新导出。"))
            export_stages(path, self.hold)
            return
        elif kind == "csv":
            export_spectrum(path, *snapshot)
            return
        else:
            raise ValueError(f"unknown export type: {kind}")
        self.saved_eta = project.postprocess_eta
        self.update_eta(redraw=False)

    def confirm_active(self):
        if not self.eta_changed:
            if not self.dirty:
                return True
            try:
                if self.saved_project and self.editor.snapshot().to_json() == self.saved_project.to_json():
                    return True
            except (ValueError, ArithmeticError, RecursionError):
                pass
        box = W.QMessageBox
        prompt = (tr("分析条件 η 有未保存的修改。要先将当前输入和 η 另存为新工程吗？")
                  if self.eta_changed else tr("工程输入已修改。要先另存为新工程吗？"))
        choice = box.question(self, tr("保存修改"), prompt,
                              box.Save | box.Discard | box.Cancel, box.Cancel)
        if choice == box.Save:
            return self.save_dialog("json")
        return choice == box.Discard

    def closeEvent(self, event):
        from .analysis_ui import release_analysis
        if not self.closing and not self.confirm_changes():
            event.ignore()
            return
        release_analysis(self)
        self.cancel_hold_reader()
        self.dirty = False
        self.eta_changed = False
        self.stop_guide()
        if getattr(self, "grid", None) is not None and self.grid.busy:
            event.ignore()
            if not getattr(self, "waiting_grid", False):
                self.waiting_grid = True
                self.grid.finished.connect(self.close)
            if not self.grid.closing:
                self.grid.reject()
            return
        if getattr(self, "study", None) is not None and self.queue.busy(self.study):
            event.ignore()
            if not self.study.closing:
                self.study.finished.connect(self.close)
                self.study.reject()
            return
        if self.queue.busy(self):
            self.closing = True
            self.stop()
            event.ignore()
        elif self.guide_job is not None:
            event.ignore()
        else:
            preferences.persist(self)
            event.accept()


def launch(path=None, *, language=None, config_path=None):
    from .workspace import Workspace

    app = W.QApplication.instance() or W.QApplication(sys.argv)
    app.setApplicationName("pyCME")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QtGui.QIcon(str(Path(__file__).with_name("icon.svg"))))
    win = Workspace(path, config_path=config_path or default_config(), language=language)
    win.show()
    return app.exec()
