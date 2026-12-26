"""A local Qt client for a single CPU or CUDA simulation."""

from functools import partial
from pathlib import Path
import sys
import time

import numpy as np
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W
import pyqtgraph as pg

from . import preferences, messages
from .menus import main_menu
from .localization import StatusLabel, default_config, install_language, system_language, translate_widgets
from .messages import tr, translate_error
from . import Project, run_project, spectrum
from .archive import export_spectrum, load_result, save_result
from .editor import Editor
from .normalized import normalized_project, scales
from .literature import HERR_PRESETS, TITLES, example, observation, preset_title, reading, references
from .observables import cavity_energy, hold_statistics, pulse_metrics
from .version import __version__


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def guide_build_reason(path):
    """Use file times only for local previews. Portable builds ship a verified book."""
    if not path.is_file():
        return tr("尚未生成离线教材。")
    output_time = path.stat().st_mtime_ns
    tools = path.parents[3] / "tools" / "guide"
    for source in path.parents[1].rglob("*"):
        if (source.suffix in {".md", ".json", ".css", ".in", ".js", ".svg", ".txt"}
                and source.stat().st_mtime_ns > output_time):
            return tr("教材内容已更新。")
    for source in tools.glob("*"):
        if source.suffix in {".mjs", ".json"} and source.stat().st_mtime_ns > output_time:
            return tr("教材构建工具已更新。")
    return ""


def diagnostic(error, project):
    text = str(error)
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


def width_text(seconds):
    if 0 < seconds < 1e-12:
        return f"{seconds*1e15:.5g} fs"
    return f"{seconds*1e12:.5g} ps"


def check_output_path(path):
    if getattr(sys, "frozen", False):
        if Path(path).resolve().is_relative_to(Path(sys.executable).resolve().parent):
            raise ValueError(tr("请将项目和结果保存到程序目录以外，以免清理便携版时丢失。"))


def changed_conditions(project, base):
    """Use versioned presets only when their original protocol is known."""
    if project.preset in TITLES:
        base = example(project.preset)
    return changed_fields(project, base)


def changed_fields(project, base):
    a, b = project.to_dict(), base.to_dict()
    changed = []
    for section in ("model_si", "solver", "scan"):
        left, right = a.get(section, {}), b.get(section, {})
        for key in sorted(left.keys() | right.keys()):
            if left.get(key) != right.get(key):
                changed.append(key)
    if a["time_s"] != b["time_s"]:
        changed.append("time_s")
    if a["initial"] != b["initial"]:
        changed.append("初态或微扰")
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
QScrollArea {border: none; background: white}
QToolTip {background: white; color: #16364a}
"""


def label(text, role="muted"):
    item = W.QLabel(text)
    item.setTextFormat(Qt.Qt.TextFormat.PlainText)
    item.setObjectName(role)
    return item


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
        picker.setToolTip("双精度 RK4，支持居中模式窗和 FFT。DOP853 与直接求和请选择 CPU。")
        if frozen:
            picker.setCurrentIndex(1)
    else:
        picker.hide()
    return picker


class Worker(Qt.QThread):
    backend = "cpu"
    progress = Qt.Signal(int, int)

    def run(self):
        self.result = None
        self.hold = None
        self.error = ""
        last_update = -float("inf")

        def report(done, total):
            nonlocal last_update
            now = time.monotonic()
            if now - last_update >= 0.1:
                last_update = now
                self.progress.emit(done, total)

        try:
            self.result = run_project(self.project, backend=self.backend,
                                      cancelled=self.isInterruptionRequested, progress=report)
            if self.result.status == "completed" and self.project.scan is not None:
                self.hold = hold_statistics(self.project, self.result,
                                            cancelled=self.isInterruptionRequested)
        except Exception as error:
            self.error = str(error) or type(error).__name__


class Window(W.QMainWindow):
    def __init__(self, path, *, config_path=None, language=None):
        super().__init__()
        self.preferences = Qt.QSettings(str(config_path), Qt.QSettings.IniFormat) if config_path else None
        preferred = self.preferences.value("language") if self.preferences else "zh-CN"
        if preferred not in ("en", "zh-CN"):
            preferred = system_language()
        install_language(language or preferred)
        self.setWindowTitle("pyCME  |  微腔光频梳")
        self.setStyleSheet(STYLE)
        available = self.screen().availableGeometry()
        self.resize(min(1180, available.width() - 24), min(812, available.height() - 48))
        self.worker = Worker(self)
        self.closing = False
        self.worker.progress.connect(self.progress)
        self.worker.finished.connect(self.finish)
        canvas = W.QWidget()
        canvas.setObjectName("canvas")
        self.setCentralWidget(canvas)
        layout = W.QVBoxLayout(canvas)
        layout.setContentsMargins(20, 12, 20, 14)
        layout.setSpacing(12)

        header = W.QHBoxLayout()
        header.setSpacing(12)
        header.addWidget(label("pyCME", "brand"))
        self.filename = label("")
        header.addWidget(self.filename, 1)
        self.grid_button = button("二维扫描", self.open_grid)
        header.addWidget(self.grid_button)
        menu = W.QMenu(self)
        for name, source in (("七模短时验证", "seven_modes.json"), ("固定功率扫频", "fixed_power.json")):
            action = menu.addAction(name)
            action.triggered.connect(lambda checked=False, file=source: self.open_path(EXAMPLES / file))
        menu.addSeparator()
        menu.addAction("共用基础与离线教程", lambda: self.open_guide(section="model"))
        self.guide_job = None
        self.guide_closing = False
        if not getattr(sys, "frozen", False):
            menu.addAction("构建并打开离线教程", lambda: self.open_guide(section="model", rebuild=True))
        self.presets = {}
        for key, title in TITLES.items():
            action = menu.addAction(title)
            self.presets[key] = action
            action.triggered.connect(lambda checked=False, preset=key: self.load_example(preset))
        menu.addSeparator()
        menu.addAction("E03   多种子统计…", lambda: self.open_study(0))
        menu.addAction("E04   工作区间与复核…", lambda: self.open_study(2))
        help_button = button("离线教程", lambda: self.open_guide(section="model"))
        header.addWidget(help_button)
        layout.addLayout(header)

        body = self.splitter = W.QSplitter()
        body.setChildrenCollapsible(False)
        body.setHandleWidth(12)
        layout.addWidget(body, 1)
        pane = W.QWidget()
        left = W.QVBoxLayout(pane)
        left.setContentsMargins(0, 0, 0, 0)
        body.addWidget(pane)
        self.editor = Editor()
        self.editor.physical_view = preferences.index(self.preferences, "layout", 3)
        self.pending = label("输入已编辑。图表和结果导出仍对应上次运行。", "warning")
        self.pending.setWordWrap(True)
        self.pending.hide()
        left.addWidget(self.pending)
        self.editor.edited.connect(self.mark_edited)
        for lock in self.editor.locks.values():
            lock.toggled.connect(self.mark_edited)
        self.editor.reference_button.clicked.connect(self.reference_dialog)
        self.editor.view_changed.connect(self.change_units)
        self.guide = W.QWidget()
        guide_layout = W.QVBoxLayout(self.guide)
        guide_layout.setContentsMargins(0, 0, 0, 0)
        self.guide_info = label("", "group")
        self.guide_info.setWordWrap(True)
        guide_layout.addWidget(self.guide_info)
        controls = W.QHBoxLayout()
        self.guide_button = button("推导与操作", self.open_guide)
        self.compare_button = button("读数对照", self.compare_example)
        self.restore_button = button("恢复文献预设", lambda: self.load_example(self.editor.base.preset))
        self.guide.setStyleSheet("QPushButton {padding: 6px 7px; font-size: 12px}")
        controls.addWidget(self.guide_button)
        controls.addWidget(self.compare_button)
        controls.addWidget(self.restore_button)
        guide_layout.addLayout(controls)
        left.addWidget(self.guide)
        self.editor.setObjectName("editor")
        self.edits = self.editor.edits
        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.editor)
        scroll.setMinimumWidth(332)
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
        right.setSpacing(12)
        body.addWidget(plots)
        body.setSizes([505, max(self.width()-557, 400)])

        self.details = label("")
        self.scale = W.QComboBox()
        self.scale.setAccessibleName("光谱纵轴")
        self.scale.addItems(["光子数", "dB · 参考 1 光子"])
        self.scale.currentIndexChanged.connect(self.refresh_spectrum)
        self.frequency = W.QComboBox()
        self.frequency.setAccessibleName("光谱横轴")
        self.frequency.addItems(["模号 μ", "冷腔 THz", "参考 THz", "相对 GHz"])
        self.frequency.setToolTip("参考频率为泵浦频率加 μ 倍 FSR，相对频率以泵浦为零点。")
        self.frequency.currentIndexChanged.connect(self.refresh_spectrum)
        axes = W.QWidget()
        axis_layout = W.QHBoxLayout(axes)
        axis_layout.setContentsMargins(0, 0, 0, 0)
        axis_layout.addWidget(self.frequency)
        axis_layout.addWidget(self.scale)
        self.modes_plot = self.chart(right, "腔内频谱", "模式编号 μ", "光子数", self.details, axes)
        self.stems = self.modes_plot.plot(pen=pg.mkPen("#10857d", width=2), connect="pairs")
        self.modes_curve = self.modes_plot.plot(pen=None, symbol="o", symbolSize=8,
                                                symbolBrush="#10857d", symbolPen="w")
        self.sampling = label("")
        self.pulse_plot = self.chart(right, "快时间波形", "快时间 τ", "包络强度 |A|²", self.sampling)
        self.pulse_plot.setLabel("bottom", "快时间 τ / ps", color="#395671")
        self.pulse_curve = self.pulse_plot.plot(pen=pg.mkPen("#305bb2", width=2),
                                                fillLevel=0, antialias=True,
                                                brush=(64, 111, 203, 24))
        self.sample_info = label("")
        self.energy_plot = self.chart(right, "腔内能量", "慢时间 t", "能量", self.sample_info)
        self.energy_plot.setLabel("left", "能量 / pJ", color="#395671")
        self.energy_plot.setLabel("bottom", "慢时间 t / μs", color="#395671")
        self.energy_curve = self.energy_plot.plot(pen=pg.mkPen("#906229", width=2), antialias=True)
        self.cursor = pg.InfiniteLine(angle=90, pen=pg.mkPen("#233850", width=1.5))
        self.energy_plot.addItem(self.cursor, ignoreBounds=True)
        self.sample_slider = W.QSlider(Qt.Qt.Orientation.Horizontal)
        self.sample_slider.setAccessibleName("选择慢时间样本")
        self.sample_slider.valueChanged.connect(self.select_sample)
        right.addWidget(self.sample_slider)
        self.hold_text = label("")
        self.hold_text.setWordWrap(True)
        right.addWidget(self.hold_text)
        self.timeline = self.energy_plot.parentWidget()
        self.message = StatusLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        main_menu(self, menu)
        self.load_project(path)
        preferences.restore(self)
        translate_widgets(self)
        for key, action in self.presets.items():
            action.setText(preset_title(key))

    def set_language(self, language, *, remember=True):
        install_language(language)
        if self.preferences and remember:
            self.preferences.setValue("language", language)
            self.preferences.sync()
        translate_widgets(self)
        for key, action in self.presets.items():
            action.setText(preset_title(key))
        self.editor.translate_controls()
        self.change_units()
        if self.project_title in TITLES:
            self.display_title(preset_title(self.project_title))
        elif self.project_title:
            self.display_title(tr(self.project_title))
        if self.status == "running":
            self.update_guide(self.worker.project, self.changed)
        elif self.result is not None:
            self.update_guide(self.project, self.changed, self.result, self.sample_slider.value())
        else:
            self.update_guide(self.editor.base, changed_conditions(self.editor.base, self.editor.base))
        self.message.refresh()
        for child in (getattr(self, "study", None), getattr(self, "grid", None)):
            if child and child.isVisible():
                child.translate_results()

    @staticmethod
    def chart(parent, title, x, y, info, control=None):
        panel = W.QFrame()
        panel.setObjectName("panel")
        layout = W.QVBoxLayout(panel)
        layout.setContentsMargins(14, 8, 14, 6)
        row = W.QHBoxLayout()
        heading = label(title, "title")
        row.addWidget(heading)
        if control is not None:
            row.addSpacing(8)
            row.addWidget(control)
        row.addStretch()
        info.setWordWrap(True)
        if control is None:
            row.addWidget(info, 1)
        layout.addLayout(row)
        if control is not None:
            layout.addWidget(info)
        plot = pg.PlotWidget(background="w")
        reset = button("复位", lambda: plot.enableAutoRange())
        reset.setObjectName("resetZoom")
        row.addWidget(reset)
        plot.heading = heading
        plot.setMinimumSize(320, 110)
        plot.setMenuEnabled(False)
        plot.hideButtons()
        plot.showGrid(x=False, y=True, alpha=0.16)
        for axis in ("left", "bottom"):
            plot.getAxis(axis).enableAutoSIPrefix(False)
            plot.getAxis(axis).setTextPen("#456078")
            plot.getAxis(axis).setPen("#cbd7df")
        plot.setLabel("bottom", x, color="#395671")
        plot.setLabel("left", y, color="#395671")
        layout.addWidget(plot)
        parent.addWidget(panel, 1)
        return plot

    def draw(self, project, state, t):
        model = project.model
        spec = spectrum(model, state, detuning=project.detuning_at(t))
        pulse = pulse_metrics(model, state)
        norm = self.normalized_view(project)
        self.field_factor = scales(model)[1]**2 if norm else 1.
        self.display_mu, self.display_spectrum = model.mu, spec
        self.display_d1 = model.d1
        self.frequency.setEnabled(project.physical and not norm)
        self.scale.setItemText(0, "|uμ|²" if norm else tr("光子数"))
        self.scale.setItemText(1, tr("dB · 参考 |uμ|² = 1") if norm else tr("dB · 参考 1 光子"))
        self.refresh_spectrum()
        self.pulse_plot.setLabel("bottom", tr("方位角 θ / rad") if norm else tr("快时间 τ / ps"))
        self.pulse_plot.setLabel("left", "|u(θ)|²" if norm else tr("包络强度 |A|²"))
        self.pulse_curve.setData(pulse.time_s*(model.d1 if norm else 1e12),
                                 pulse.intensity*self.field_factor)
        if getattr(self, "pulse_normalized", None) != norm:
            self.pulse_plot.enableAutoRange()
            self.pulse_normalized = norm
        if norm:
            self.details.setText(tr(
                "{0} 模 · Σ|uμ|² = {1:.6g}",
                model.mu.size, spec.photons.sum() * self.field_factor))
            width = "—" if pulse.fwhm_s is None else f"{model.d1*pulse.fwhm_s:.5g} rad"
            self.sampling.setText(tr(
                "半高峰区 {0}  ·  宽度 {1}  ·  峰值 {2:.6g}",
                pulse.count, width, pulse.intensity.max() * self.field_factor))
            return
        self.details.setText(tr("{0} 个模式    ·    总光子数 {1:.6g}", model.mu.size, spec.photons.sum()))
        width = "—" if pulse.fwhm_s is None else width_text(pulse.fwhm_s)
        self.sampling.setText(tr(
            "半高峰区 {0}    ·    主峰宽度 {1}    ·    等效峰值 ≈ {2:.5g} W",
            pulse.count, width, pulse.peak_w))

    def refresh_spectrum(self):
        mu = self.display_mu
        index = self.frequency.currentIndex() if self.frequency.isEnabled() else 0
        if index == 1:
            mu = self.display_spectrum.cold_omega/(2*np.pi*1e12)
        elif index == 2:
            mu = self.display_spectrum.reference_omega/(2*np.pi*1e12)
        elif index == 3:
            mu = self.display_mu*(self.display_d1/(2*np.pi*1e9))
        names = (tr("模式编号 μ"), tr("冷腔频率 / THz"), tr("参考频率 / THz"), tr("相对参考频率 / GHz"))
        self.modes_plot.setLabel("bottom", names[index])
        values = self.display_spectrum.photons*self.field_factor
        floor = 0.
        axis = self.scale.itemText(0)
        if self.scale.currentIndex() == 1:
            db = self.display_spectrum.db + 10*np.log10(self.field_factor)
            mu, values = mu[~db.mask], db.compressed()
            # The selector above the plot states the one-photon reference.
            axis = "dB"
            if values.size:
                floor = np.min(values) - 3
        self.modes_plot.setLabel("left", axis, color="#395671")
        self.modes_curve.setData(mu, values, symbolSize=5 if len(mu) > 40 else 8)
        stems = np.column_stack((np.full_like(values, floor), values))
        self.stems.setData(np.repeat(mu, 2), stems.ravel())
        units = index, self.scale.currentIndex(), self.frequency.isEnabled()
        if getattr(self, "spectrum_units", None) != units:
            self.modes_plot.enableAutoRange()
            self.spectrum_units = units

    def select_sample(self, index):
        result = self.result
        if result is None:
            return
        t = result.time[index]
        self.draw(self.project, result.amplitudes[index], t)
        if self.project.preset in HERR_PRESETS and result.status == "completed":
            self.update_guide(self.project, self.changed, result, index)
        if self.normalized_view(self.project):
            rate, _ = scales(self.project.model)
            self.cursor.setValue(t*rate)
            self.sample_info.setText(f"{index+1} / {len(result.time)}  ·  T = {t*rate:.7g}  ·  "
                                     f"α = {self.project.detuning_at(t)/rate:.7g}")
            return
        self.cursor.setValue(t*1e6)
        self.sample_info.setText(f"{index+1} / {len(result.time)}    ·    "
                                 f"t = {t*1e6:.7g} μs    ·    "
                                 f"Δ₀/2π = {self.project.detuning_at(t)/(2*np.pi*1e6):.7g} MHz")

    def normalized_view(self, project):
        m = project.model
        return not project.physical or (self.editor.view.currentIndex() == 2
                                        and m.g0 > 0 and m.kappa[m.pump_index] > 0)

    def change_units(self):
        if not hasattr(self, "result"):
            return
        if self.result is None:
            p = self.editor.base
            self.draw(p, p.initial, p.time_s[0])
        else:
            self.draw_energy()
            self.select_sample(self.sample_slider.value())
            self.show_hold()

    def draw_energy(self):
        m, r = self.project.model, self.result
        norm = self.normalized_view(self.project)
        self.energy_plot.heading.setText(tr("归一化平均强度") if norm else tr("腔内能量"))
        self.energy_plot.setLabel("left", "Σ|uμ|²" if norm else tr("能量 / pJ"))
        self.energy_plot.setLabel("bottom", tr("慢时间 T") if norm else tr("慢时间 t / μs"))
        if norm:
            rate, factor = scales(m)
            self.energy_curve.setData(r.time*rate, np.sum(abs(r.amplitudes)**2, axis=1)*factor**2)
        else:
            self.energy_curve.setData(r.time*1e6, cavity_energy(m, r.amplitudes)*1e12)
        if getattr(self, "energy_normalized", None) != norm:
            self.energy_plot.enableAutoRange()
            self.energy_normalized = norm

    def reset_plots(self):
        for plot in self.modes_plot, self.pulse_plot, self.energy_plot:
            plot.enableAutoRange()

    def show_status(self, status, message, *values):
        self.status = status
        self.message.setObjectName("warning" if status == "failed" else "muted")
        self.message.style().polish(self.message)
        self.message.report(message, *values)
        busy = status == "running"
        self.timeline.setVisible(self.result is not None)
        self.sample_slider.setVisible(self.result is not None)
        self.hold_text.setVisible(self.result is not None and bool(self.hold_text.text()))
        self.cancel_button.setEnabled(busy)
        self.restore_button.setEnabled(not busy)
        self.compare_button.setEnabled(not busy)
        for item in (self.backend, self.examples_button,
                     self.new_action, self.open_action, self.import_action,
                     self.default_action, self.save_action, self.editor):
            item.setEnabled(not busy)
        self.update_run_actions()
        for item in (self.h5_action, self.csv_action):
            item.setEnabled(not busy and self.result is not None)

    def update_run_actions(self):
        valid = self.backend.currentIndex() >= 0
        for command in (self.run_button, self.grid_button, self.hold_action):
            command.setEnabled(valid and self.status != "running")
        if not valid:
            self.message.report("已保存的后端在此版本不可用，请重新选择。")

    def backend_changed(self):
        self.update_run_actions()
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
            self.worker.project, self.worker.result = project, result
            self.worker.hold, self.worker.error = None, ""
            self.changed = changed_conditions(project, project)
            self.show_result()
        else:
            self.display_project(Project.load(path), path)

    def mark_edited(self):
        self.dirty = True
        if getattr(self, "result", None) is not None:
            self.pending.show()

    def load_example(self, preset):
        if not self.confirm_changes():
            return
        self.display_project(example(preset), preset_title(preset))
        self.project_title = preset

    def open_hold(self):
        self.open_grid()
        if getattr(self, "grid", None) and self.grid.isVisible():
            if self.grid.result is None and not self.grid.busy:
                self.grid.mode.setCurrentIndex(self.grid.mode.findData("scan"))
            self.grid.status.report("选择连续扫频，运行后在图上选择工作点，点击停扫续算。")

    def restore_layout(self):
        available = self.screen().availableGeometry()
        self.resize(min(1180, available.width() - 24), min(812, available.height() - 48))
        self.splitter.setSizes([505, 615])
        self.editor.physical_view = 0
        self.editor.view.setCurrentIndex(0 if self.editor.base.physical else 2)
        self.frequency.setCurrentIndex(0)
        self.scale.setCurrentIndex(0)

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
        self.preferences.sync()
        if self.preferences.status() != Qt.QSettings.NoError:
            self.statusBar().showMessage(tr("设置未能写入，请检查配置目录。"), 6000)
            return
        self.set_language(system_language(), remember=False)
        self.restore_layout()
        self.statusBar().showMessage(tr("已恢复默认设置。"), 5000)

    def remember_project(self):
        if self.preferences is None:
            raise ValueError(tr("缺少有效的用户配置目录。"))
        project = self.editor.snapshot()
        # A template retains the actual field but makes no literature claim.
        data = project.to_dict()
        data.pop("preset", None)
        import json
        template = Project.from_json(json.dumps(data))
        self.preferences.setValue(preferences.template_key(project.normalized), template.to_json())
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

    def project_defaults(self, normalized):
        try:
            return preferences.load_template(self.preferences, normalized)
        except (ValueError, TypeError, ArithmeticError, RecursionError):
            self.statusBar().showMessage(tr("该默认工程已损坏，请重新保存。"), 6000)
            return None

    def open_grid(self):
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
        # Start within the linear RK4 limit of the default dispersion window.
        step = .005
        while step*.12*(modes//2)**2 > 2.5:
            step /= 2
        p = normalized_project(modes=modes, end_alpha=3.1 if sweep else None, step=step)
        if not normalized:
            p = Project(p.model, p.perturbation, p.time_s, scan=p.scan, **p.solver)
        self.display_project(p, title="新建归一化工程" if normalized else "新建器件工程")

    def create_dialog(self):
        panel = W.QDialog(self)
        panel.setWindowTitle(tr("新建工程"))
        layout = W.QFormLayout(panel)
        kind = W.QComboBox()
        kind.addItems([tr("实际器件 · 固定输入功率"), tr("独立归一化 · 固定 X")])
        modes = W.QSpinBox()
        modes.setRange(1, 32768)
        modes.setSingleStep(2)
        modes.setValue(97)
        protocol = W.QComboBox()
        protocol.addItems([tr("线性扫频与停扫"), tr("固定工作点")])
        use_defaults = W.QCheckBox(tr("使用已保存的默认参数"))
        defaults = [self.project_defaults(False), self.project_defaults(True)]

        def show_defaults():
            template = defaults[kind.currentIndex()]
            active = template is not None and use_defaults.isChecked()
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
            protocol.setCurrentIndex(0)
            show_defaults()

        kind.currentIndexChanged.connect(change_model)
        use_defaults.toggled.connect(show_defaults)
        change_model()
        layout.addRow(tr("模型"), kind)
        layout.addRow(use_defaults)
        layout.addRow(tr("物理模式数"), modes)
        layout.addRow(tr("演化"), protocol)
        layout.addRow(label(tr("仅在新建工程时选用，已有工程和文献预设保持不变。")))
        layout.addRow(button(tr("新建"), panel.accept))
        if panel.exec() and self.confirm_changes():
            try:
                if use_defaults.isChecked():
                    self.display_project(defaults[kind.currentIndex()], title="新建工程")
                else:
                    self.new_project(kind.currentIndex() == 1, modes.value(), protocol.currentIndex() == 0)
                self.saved_project = None
                self.dirty = True
            except (ValueError, ArithmeticError) as error:
                self.message.report("新建失败 · {0}", partial(translate_error, str(error)))

    def apply_reference(self, omega0, d1, g0, kappa0, kappa_ex):
        from .device import calibrate
        from .units import engineering_input

        names = ("omega0", "d1", "g0", "kappa0", "kappa_ex")
        inputs = zip(names, (omega0, d1, g0, kappa0, kappa_ex), strict=True)
        p = calibrate(self.editor.snapshot(), **{k: engineering_input(k, v) for k, v in inputs})
        self.display_project(p, title="已标定归一化工程")

    def reference_dialog(self):
        from .editor import FIELDS

        panel = W.QDialog(self)
        panel.setWindowTitle(tr("填写器件参考尺度"))
        layout = W.QFormLayout(panel)
        layout.addRow(label(tr("保留归一化初态与固定 X 协议，按参考器件创建工程。")))
        fields = []
        for key in ("omega0", "d1", "g0", "kappa0", "kappa_ex"):
            field = W.QLineEdit()
            fields.append(field)
            layout.addRow(tr(FIELDS[key]), field)
        message = label("", "warning")
        message.setWordWrap(True)
        layout.addRow(message)

        def submit():
            try:
                self.apply_reference(*(float(field.text()) for field in fields))
            except (ValueError, ArithmeticError) as error:
                message.setText(tr("请检查参考尺度 · {0}", translate_error(error)))
            else:
                self.saved_project = None
                self.dirty = True
                panel.accept()

        layout.addRow(button(tr("按此尺度换算"), submit))
        panel.exec()

    def open_study(self, mode):
        from .study_ui import StudyDialog

        if getattr(self, "study", None) is not None:
            if self.study.isVisible():
                self.study.raise_()
                return
            self.study.deleteLater()
        self.study = StudyDialog(self, mode)
        self.study.open()

    def confirm_guide_build(self, reason):
        dialog = W.QMessageBox(self)
        dialog.setWindowTitle(tr("离线教程"))
        dialog.setText(reason)
        dialog.setInformativeText(tr("使用本机 Node.js 和已安装的教材构建工具。不会自动下载依赖。"))
        build = dialog.addButton(tr("构建并打开"), W.QMessageBox.AcceptRole)
        dialog.addButton(tr("取消"), W.QMessageBox.RejectRole)
        dialog.exec()
        return dialog.clickedButton() == build

    def open_guide(self, checked=False, *, section=None, rebuild=False):
        folder = EXAMPLES / "guide"
        fragment = section or (self.editor.base.preset[:3] if self.editor.base.preset else "model")

        def book_path():
            return folder / ("en" if messages.language == "en" else "zh") / "index.html"

        def show_book():
            path = book_path()
            url = Qt.QUrl.fromLocalFile(str(path))
            url.setFragment(fragment)
            if not path.is_file() or not QtGui.QDesktopServices.openUrl(url):
                self.statusBar().showMessage(tr("请检查离线教程和系统浏览器    {0}", path))

        if getattr(sys, "frozen", False):
            show_book()
            return
        if self.guide_job is not None:
            self.statusBar().showMessage(tr("正在构建离线教材，请稍候。"))
            return
        if not rebuild:
            reason = guide_build_reason(book_path())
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
            if code or status != Qt.QProcess.NormalExit or not book_path().is_file():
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

    def compare_example(self):
        preset = self.editor.base.preset
        published, analytic, benchmark = references(preset)
        note = tr("前三栏对应原始预设。修改条件后需独立核对收敛。")
        benchmark = "CPU · complex128\n" + benchmark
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
                current = observation(self.project, self.result, index)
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
        sections = [(tr("文献目标"), published), (tr("解析预期"), analytic),
                    (tr("本地基准"), benchmark), (tr("本次输出"), current)]
        for i, (heading, text) in enumerate(sections):
            card = W.QFrame()
            card.setObjectName("panel")
            box = W.QVBoxLayout(card)
            box.setContentsMargins(14, 10, 14, 12)
            box.addWidget(label(heading, "group"))
            value = label(text)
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
        actions.addWidget(button("推导与操作", self.open_guide))
        actions.addWidget(button(tr("返回仿真"), panel.accept))
        layout.addLayout(actions, 4, 0, 1, 2)
        translate_widgets(panel)
        panel.open()

    def update_guide(self, project, changed, result=None, index=-1):
        self.case_action.setEnabled(project.preset in TITLES)
        self.guide.setVisible(project.preset in TITLES)
        if project.preset in TITLES:
            text = f"{project.preset}  ·  "
            if changed:
                text += tr("探索 · 已改变 ") + changed_names(changed) + "\n"
            try:
                text += reading(project, result, index)
            except (ValueError, ArithmeticError) as error:
                text += tr("本次读数不适用 · {0}", translate_error(error))
            self.guide_info.setText(text)

    def display_project(self, project, path=None, *, title=None):
        self.result = None
        self.reset_plots()
        self.editor.load(project)
        self.saved_project = project
        self.dirty = False
        self.draw(project, project.initial, project.time_s[0])
        self.pending.hide()
        self.project_title = title
        self.display_title(tr(title) if title else path)
        self.ready_summary(project)

    def display_title(self, path):
        self.filename.setText(self.fontMetrics().elidedText(
            Path(path).name, Qt.Qt.TextElideMode.ElideMiddle, 245))
        self.filename.setToolTip(str(path))

    def ready_summary(self, project):
        self.update_guide(project, changed_conditions(project, project))
        self.show_status("ready",
            "显示初始复场    ·    {0} 个采样点    ·    {1} / {2} / complex128    {3}",
            project.time_s.size, self.backend.currentText, project.solver['nonlinear'],
            partial(translate_error, project.cost_notice))

    def start(self):
        if self.backend.currentIndex() < 0:
            self.message.report("请明确选择可用的计算后端。")
            return
        try:
            self.worker.backend = self.backend.currentData()
            self.worker.project = self.editor.snapshot()
            self.changed = changed_conditions(self.worker.project, self.editor.base)
            self.update_guide(self.worker.project, self.changed)
        except (ValueError, ArithmeticError, RecursionError, OSError) as error:
            detail = self.editor.invalid_detail() if self.editor.invalid else partial(
                diagnostic, str(error), self.editor.base)
            self.show_status("failed", "请检查参数    {0}", detail)
            return
        self.result = None
        self.pending.hide()
        self.hold_text.clear()
        self.show_status("running", "正在计算…   {0}   {1}", self.backend.currentText,
                         partial(translate_error, self.worker.project.cost_notice))
        self.worker.start()

    def stop(self):
        self.cancel_button.setEnabled(False)
        self.message.report("正在停止，等待当前计算返回…")
        self.worker.requestInterruption()

    @Qt.Slot(int, int)
    def progress(self, done, total):
        if self.cancel_button.isEnabled():
            self.message.report(
                "正在计算    ·    {0}    ·    已采样 {1} / {2}",
                self.backend.currentText, done, total)

    def finish(self):
        self.worker.wait()
        self.show_result()
        if self.closing:
            self.close()

    def show_result(self):
        self.project = self.worker.project
        self.reset_plots()
        self.result = self.worker.result
        if self.result is None:
            self.show_status("failed", "运行失败    {0}", partial(diagnostic, self.worker.error, self.project))
            return
        result = self.result
        try:
            self.draw_energy()
            with Qt.QSignalBlocker(self.sample_slider):
                self.sample_slider.setRange(0, len(result.time)-1)
                self.sample_slider.setValue(len(result.time)-1)
            self.select_sample(len(result.time)-1)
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
        hold = self.worker.hold
        if hold is not None and self.normalized_view(self.project):
            energy = self.energy_curve.getData()[1]
            self.hold_text.setText(tr(
                "停扫后 {0} 点 · 峰区 {1}–{2} · Σ|uμ|² 峰峰差 {3:.5g}",
                hold.samples, hold.count_range[0], hold.count_range[1], np.ptp(energy[-hold.samples:])))
        elif hold is not None:
            width = tr("未定义") if hold.width_span_s is None else width_text(hold.width_span_s)
            self.hold_text.setText(
                tr(
                    "停扫后 {0} 点   ·   峰区 {1}–{2}   ·   峰峰差    能量 {3:.4g} pJ    等效峰值 {4:.4g} W    半高宽 {5}",
                    hold.samples, hold.count_range[0], hold.count_range[1], hold.energy_span_j * 1000000000000.0, hold.peak_span_w, width))
        elif self.worker.error:
            self.hold_text.setText(tr("统计失败    {0}", translate_error(self.worker.error)))

    def import_modes(self):
        from .mode_import import ModeImport

        path, _ = W.QFileDialog.getOpenFileName(self, tr("导入模式表 CSV…"),
                                               preferences.folder(self.preferences, "open"), "CSV (*.csv)")
        if not path:
            return
        dialog = ModeImport(self, Path(path))
        if dialog.exec() and dialog.project is not None and self.confirm_changes():
            self.display_project(dialog.project, path)
            self.saved_project = None
            self.dirty = True
            preferences.remember_folder(self.preferences, "open", path)

    def open_dialog(self):
        path, _ = W.QFileDialog.getOpenFileName(self, tr("打开项目或单次结果"),
                                               preferences.folder(self.preferences, "open"),
                                               "pyCME (*.json *.h5 *.hdf5)")
        if path:
            if self.open_path(path):
                preferences.remember_folder(self.preferences, "open", path)

    def open_path(self, path):
        if not self.confirm_changes():
            return
        try:
            self.load_project(path)
            return True
        except (ValueError, ArithmeticError, OSError, RecursionError) as error:
            self.message.report("读取失败    {0}", partial(translate_error, str(error)))

    def save_dialog(self, kind):
        documents = preferences.folder(self.preferences, "export")
        path, _ = W.QFileDialog.getSaveFileName(
            self, tr("保存到新文件"), documents, f"{kind.upper()} (*.{kind})",
            options=W.QFileDialog.Option.DontConfirmOverwrite)
        if not path:
            return False
        try:
            self.save_file(path, kind)
            preferences.remember_folder(self.preferences, "export", path)
            self.message.report("已保存    {0}", path)
            return True
        except (ValueError, ArithmeticError, OSError, RecursionError) as error:
            self.message.report("保存失败    {0}", partial(translate_error, str(error)))
            return False

    def save_file(self, path, kind):
        check_output_path(path)
        if kind == "json":
            project = self.editor.snapshot()
            project.save(path)
            self.saved_project = project
            self.dirty = False
            self.project_title = None
            self.display_title(path)
        elif kind == "h5":
            save_result(path, self.project, self.result)
        elif kind == "csv":
            export_spectrum(path, self.project, self.result, self.sample_slider.value())

    def confirm_changes(self):
        if not self.dirty:
            return True
        try:
            if self.saved_project and self.editor.snapshot().to_json() == self.saved_project.to_json():
                return True
        except (ValueError, ArithmeticError, RecursionError):
            pass
        box = W.QMessageBox
        choice = box.question(self, tr("保存修改"), tr("工程输入已修改。要先另存为新工程吗？"),
                              box.Save | box.Discard | box.Cancel, box.Cancel)
        if choice == box.Save:
            return self.save_dialog("json")
        return choice == box.Discard

    def closeEvent(self, event):
        if not self.confirm_changes():
            event.ignore()
            return
        self.dirty = False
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
        if getattr(self, "grid", None) is not None and self.grid.busy:
            event.ignore()
            if not getattr(self, "waiting_grid", False):
                self.waiting_grid = True
                self.grid.finished.connect(self.close)
            if not self.grid.closing:
                self.grid.reject()
            return
        if getattr(self, "study", None) is not None and self.study.worker.isRunning():
            event.ignore()
            if not self.study.closing:
                self.study.finished.connect(self.close)
                self.study.reject()
            return
        if self.status == "running":
            self.closing = True
            self.stop()
            event.ignore()
        elif self.guide_job is not None:
            event.ignore()
        else:
            preferences.persist(self)
            event.accept()


def launch(path=None, *, language=None):
    app = W.QApplication.instance() or W.QApplication(sys.argv)
    app.setApplicationName("pyCME")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QtGui.QIcon(str(Path(__file__).with_name("icon.svg"))))
    example = EXAMPLES / "seven_modes.json"
    win = Window(path or example, config_path=default_config(), language=language)
    win.show()
    return app.exec()
