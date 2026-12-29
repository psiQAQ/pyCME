"""Interactive detuning and drive scans, separate from the E04 literature protocol."""

import json
from functools import partial
from math import ceil
import time

import numpy as np
from PySide6 import QtCore as Qt, QtWidgets as W
import pyqtgraph as pg

from .localization import StatusLabel, translate_widgets
from .menus import research_menu
from .messages import tr, translate_error
from . import grid, preferences
from .desktop import STYLE, diagnostic, backend_selector, button, check_output_path, label
from .normalized import scales
from .hints import bind, plot_topics
from .plots import FieldPlots, scrollable_plots
from .plot_axes import PlotWidget
from .playback import PlaybackBar
from .project import Project
from .run_queue import RunQueue
from .research import LABELS
from .study_ui import chart, COLORS, STATUS
from .units import hertz


MODES = {
    "independent": "独立起算",
    "branch": "共用制备态",
    "scan": "连续扫频",
    "dwell": "点间继承",
}
DIRECTIONS = {"forward": "正向", "reverse": "反向", "roundtrip": "往返"}
UNITS = {"engineering": "工程量 · MHz / mW", "normalized": "归一化 · α / X"}
STORAGE = {"fields": "每点复场与统计", "light": "轻量 · 只存统计", "full": "完整轨迹与统计"}
METRICS = {
    "peaks": ("半高峰区数", 1),
    "side_fraction": ("边带占比", 1),
    "contrast": ("峰均比", 1),
    "comb_fraction": ("整倍模占比", 1),
    "bandwidth_modes": ("RMS 带宽 / 模", 1),
    "span": ("能量相对波动", 1),
    "periodicity": ("周期分量", 1),
    "tail_samples": ("尾窗帧数", 1),
    "energy_j": ("腔内能量 / pJ", 1e12),
    "peak_w": ("等效峰值 / W", 1),
    "width_s": ("半高宽 / fs", 1e15),
    "bandwidth_hz": ("RMS 带宽 / THz", 1e-12),
    "energy_u": ("归一化 Σ|uμ|²", 1),
    "peak_u": ("归一化峰值", 1),
    "width_rad": ("角度半高宽 / rad", 1),
}


def picker(options):
    widget = W.QComboBox()
    for value, caption in options.items():
        widget.addItem(caption, value)
    return widget


def count(value, maximum, minimum=1):
    box = W.QSpinBox()
    box.setRange(minimum, maximum)
    box.setValue(value)
    box.setKeyboardTracking(False)
    return box


def slow_scale(project):
    """Display physical time in µs, or normalized slow time T without a calibration."""
    if project.physical:
        return 1e6, "µs"
    return scales(project.model)[0], "T"


def read_number(edit, name):
    try:
        value = float(edit.text())
        if np.isfinite(value):
            return value
    except ValueError:
        pass
    raise ValueError(tr("{0}须为有限数值", name))


def estimates(info):
    steps = tr("自适应步长") if info.steps is None else tr("约 {0} 步", info.steps)
    device = tr("  ·  数组显存 {0:.3g} MiB", info.device_bytes / 2 ** 20) if info.device_bytes else ""
    return (tr(
        "{0} 点  ·  {1}  ·  预计工作内存 {2:.3g} MiB{3}  ·  输出 {4:.3g} MiB",
        info.points, steps, info.working_bytes / 2 ** 20, device, info.output_bytes / 2 ** 20))


def duration_text(seconds):
    if seconds < 60:
        return tr("{0:.3g} 秒", seconds)
    return tr("{0:.2f} 分钟", seconds / 60)


def coordinate_labels(plot, engineering):
    plot_topics(plot, "detuning" if engineering else "norm.detuning",
                "power" if engineering else "norm.power", "工作点分布")
    plot.setLabel("bottom", tr("泵浦失谐 / MHz") if engineering else tr("归一化失谐 α"))
    plot.setLabel("left", tr("入射功率 / mW") if engineering else tr("归一化驱动强度 X"))


class GridWorker(Qt.QThread):
    progress = Qt.Signal(int, int)

    def run(self):
        self.result = None
        self.error = ""
        started = time.monotonic()
        last = 0.

        def report(done, total):
            nonlocal last
            now = time.monotonic()
            if done == total or now - last >= .1:
                last = now
                self.progress.emit(done, total)

        try:
            if self.task in (grid.save_grid, grid.load_grid):
                self.result = self.task(*self.args)
            else:
                self.result = self.task(*self.args, **self.options, progress=report,
                                        cancelled=self.isInterruptionRequested)
        except Exception as error:
            self.error = str(error) or type(error).__name__
        finally:
            self.elapsed = time.monotonic() - started
            self.args = self.options = None


class GridView(pg.ViewBox):
    area_selected = Qt.Signal(Qt.QRectF)

    def mouseDragEvent(self, event, axis=None):
        if axis is not None or event.button() != Qt.Qt.MouseButton.LeftButton:
            return super().mouseDragEvent(event, axis=axis)
        event.accept()
        if event.isFinish():
            self.rbScaleBox.hide()
            start = self.mapSceneToView(event.buttonDownScenePos())
            stop = self.mapSceneToView(event.scenePos())
            self.area_selected.emit(Qt.QRectF(start, stop).normalized())
        else:
            self.updateScaleBox(event.buttonDownPos(), event.pos())


class GridDialog(W.QDialog):
    def __init__(self, project, backend="cpu", parent=None, *, workspace=None, origin=""):
        super().__init__(parent)
        self.workspace = workspace
        self.preferences = getattr(parent, "preferences", None)
        self.setWindowTitle("pyCME  |  失谐与驱动二维扫描")
        self.setObjectName("canvas")
        self.setStyleSheet(STYLE)
        screen = self.screen().availableGeometry()
        self.resize(min(1240, screen.width() - 24), min(820, screen.height() - 48))
        self.project = project
        self.physical = project.physical
        self.normalized = project.normalized
        self.scale, self.time_unit = slow_scale(project)
        self.step_scale = 1e12 if self.physical else self.scale
        self.worker = GridWorker(self)
        self.queue = getattr(parent, "queue", None) or RunQueue(self)
        self.io_queue = RunQueue(self)
        if workspace:
            self.io_queue.changed.connect(workspace.update_tabs)
        self.finished.connect(self.release)
        self.busy = self.closing = False
        self.result = None
        self.maps = {}
        self.unsaved = set()
        self.selected = []
        self.last_run = self.last_hold = None

        root = W.QHBoxLayout(self)
        self.inputs = W.QWidget()
        self.inputs.setObjectName("editor")
        self.settings = W.QVBoxLayout(self.inputs)
        self.settings.setSpacing(8)
        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.inputs)
        scroll.setMinimumWidth(330)
        scroll.setMaximumWidth(370)
        root.addWidget(scroll)
        self.content = W.QVBoxLayout()
        root.addLayout(self.content, 1)

        if workspace:
            self.origin_info = origin
            self.origin = label(self.origin_text(), "title")
            self.origin.setWordWrap(True)
            self.settings.addWidget(self.origin)
        self.settings.addWidget(label("演化路径", "title"))
        self.mode = picker(MODES)
        self.direction = picker(DIRECTIONS)
        self.units = picker(UNITS)
        self.units.setCurrentIndex(int(self.normalized or not self.physical))
        self.mode_hint = label("")
        self.mode_hint.setWordWrap(True)
        form = self.form()
        form.addRow("演化方式", self.mode)
        form.addRow("失谐方向", self.direction)
        form.addRow("计算网格", self.units)
        self.settings.addWidget(self.mode_hint)
        self.setup_axes()

        solver = project.solver
        self.solver_caption = label("", "group")
        self.settings.addWidget(self.solver_caption)
        self.times = self.form()
        length = (project.time_s[-1] - project.time_s[0]) * self.scale
        self.duration = W.QLineEdit(str(float(length)))
        self.pre = W.QLineEdit(str(float(length)))
        self.samples = count(len(project.time_s), 262144, 2)
        self.step = W.QLineEdit()
        self.tail = count(25, 100)
        self.tail.setSuffix(" %")
        self.times.addRow(f"制备时长 / {self.time_unit}", self.pre)
        self.duration_label = label("")
        self.times.addRow(self.duration_label, self.duration)
        self.times.addRow("输出采样数", self.samples)
        self.times.addRow("末段占比", self.tail)
        if solver["method"] == "RK4":
            self.step.setText(str(float(solver["step"] * self.step_scale)))
            self.times.addRow("步长 / ps" if self.physical else "步长 ΔT", self.step)
        else:
            atol = solver["atol"] if self.physical else solver["atol"] * scales(project.model)[1]
            self.times.addRow("相对 / 绝对容差", label(f"{solver['rtol']:g} / {atol:g}"))

        self.settings.addWidget(label("计算与存档", "group"))
        self.compute = self.form()
        self.backend = backend_selector()
        self.backend.setCurrentIndex(self.backend.findData(backend))
        self.workers = count(1, 20)
        self.batch = count(64, 128)
        self.storage = picker(STORAGE)
        self.compute.addRow("计算后端", self.backend)
        if self.backend.count() == 1:
            self.backend.setEnabled(False)
            self.backend.setVisible(True)
        self.compute.addRow("CPU 并行数", self.workers)
        self.compute.addRow("GPU 组宽", self.batch)
        self.compute.addRow("保存内容", self.storage)
        self.settings.addStretch()

        self.toolbar = W.QHBoxLayout()
        self.run_button = button("运行扫描", self.start)
        self.run_button.setObjectName("primary")
        self.stop_button = button("取消", self.stop)
        self.stop_button.setEnabled(False)
        self.open_button = button("打开结果", self.open_file)
        self.save_button = button("另存结果", self.save_file)
        self.save_button.setEnabled(False)
        self.toolbar.addWidget(self.run_button)
        self.toolbar.addWidget(self.stop_button)
        self.toolbar.addWidget(self.open_button)
        self.toolbar.addWidget(self.save_button)
        self.status = StatusLabel("按左侧条件新建扫描。原项目的器件和初场保持不变。")
        self.status.setWordWrap(True)
        if not workspace:
            self.toolbar.addWidget(self.status, 1)
        self.content.addLayout(self.toolbar)
        self.estimate = label("")
        self.estimate.setWordWrap(True)
        self.estimate.setMinimumHeight(40)
        self.content.addWidget(self.estimate)
        self.setup_map()
        self.setup_review()
        self.setup_hold()
        self.views.currentChanged.connect(self.view_changed)
        self.setup_help()
        if workspace:
            footer = W.QHBoxLayout()
            self.guide_button = button("离线教程", lambda: workspace.open_guide(section="grid"))
            footer.addWidget(self.status, 1)
            footer.addWidget(self.guide_button)
            self.content.addLayout(footer)
        for item in self.findChildren(W.QPushButton):
            item.setAutoDefault(False)
        self.mode.currentIndexChanged.connect(self.profile)
        self.backend.currentIndexChanged.connect(self.profile)
        self.units.currentIndexChanged.connect(self.change_units)
        for box in (self.columns, self.rows, self.samples, self.tail, self.workers, self.batch):
            box.valueChanged.connect(self.preview)
        for edit in (*self.bounds, self.duration, self.step, self.pre):
            edit.textChanged.connect(self.preview)
        for box in (self.direction, self.storage):
            box.currentIndexChanged.connect(self.preview)
        research_menu(self, scan=True)
        translate_widgets(self)
        self.translate_results()

    def setup_help(self):
        for control, topic in (
            (self.pre, "prepare"), (self.duration, "duration"), (self.samples, "samples"),
            (self.tail, "末段占比"), (self.step, "step" if self.physical else "norm.step"),
            (self.workers, "CPU 并行数"), (self.batch, "GPU 组宽"), (self.estimate, "estimate"),
            (self.hold_duration, "hold.duration"), (self.hold_samples, "samples"),
            (self.hold_tail, "末段占比"), (self.hold_estimate, "estimate"),
            (self.point_number, "point"), (self.select_all_button, "allPoints"),
            (self.slider, "gridFrame"), (self.frame, "gridFrame"), (self.selection, "point"),
            (self.hold_unit, "hold.duration"), (self.readout, "全部观测量"),
            (self.review_button, "记录人工复核"),
            (self.columns, "点数"), (self.rows, "点数"), (self.solver_caption, "物理模式数"),
        ):
            bind(control, topic)
        self.metrics.setProperty("helpHeaders", ["全部观测量", "全部观测量"])
        bind(self.display_units, "axis.label")
        bind(self.source, "hold.result")
        bind(self.dataset, "dataset")
        self.legend.setProperty("helpLegend", True)
        for control in (self.duration, self.samples, self.tail, self.pre, self.step):
            caption = self.times.labelForField(control)
            if caption is not None:
                bind(caption, control.property("helpTopic"))

    def origin_text(self):
        from .literature import TITLES, preset_title
        number, key, filename, modified = self.origin_info
        title = preset_title(key) if key in TITLES else tr(key) if key else filename
        if modified:
            title = tr("探索 · {0}", title)
        return f"{number}  {title}"

    def translate_results(self):
        from .analysis_ui import translate_analysis
        translate_analysis(self)
        if self.workspace:
            self.origin.setText(self.origin_text())
        solver = self.project.solver
        self.solver_caption.setText(tr("{0} 模  ·  {1}  ·  {2}", self.project.model.mu.size,
                                       solver["method"], solver["nonlinear"]))
        self.times.labelForField(self.pre).setText(tr("制备时长 / {0}", self.time_unit))
        self.axis_captions()
        self.profile()
        if self.result is None:
            return
        with Qt.QSignalBlocker(self.dataset):
            for i in range(self.dataset.count()):
                kind = self.dataset.itemData(i)
                caption = "停扫续算" if kind == "hold" else MODES[self.maps[kind].spec.mode]
                self.dataset.setItemText(i, tr(caption))
        self.describe_result()
        self.status.refresh()
        if self.result.spec.mode == "scan":
            self.hold_unit.setText(tr("停扫时长 / ") + slow_scale(self.result.project)[1])
        for box, captions in ((self.display_units, UNITS), (self.display_direction, DIRECTIONS),
                              (self.layer, {**{k: v[0] for k, v in METRICS.items()},
                                            "label": "人工复核", "candidate": "自动候选"})):
            with Qt.QSignalBlocker(box):
                for i in range(box.count()):
                    box.setItemText(i, tr(captions[box.itemData(i)]))
        manual, sample = self.manual.currentIndex(), self.slider.value()
        self.redraw(preserve_selection=True)
        self.manual.setCurrentIndex(manual)
        self.slider.setValue(sample)

    def setup_map(self):
        self.proposal = chart("扫描预览", "", "")
        for side in ("bottom", "left"):
            self.proposal.getAxis(side).enableAutoSIPrefix(False)
        self.content.addWidget(self.proposal, 1)
        self.panel = W.QFrame()
        self.panel.setObjectName("panel")
        self.content.addWidget(self.panel, 1)
        self.results = W.QVBoxLayout(self.panel)
        self.results.setContentsMargins(7, 5, 7, 5)
        self.results.setSpacing(4)
        self.source = label("")
        self.source.setWordWrap(True)
        self.results.addWidget(self.source)
        self.filters = W.QHBoxLayout()
        self.results.addLayout(self.filters)
        self.dataset = W.QComboBox()
        self.dataset.setAccessibleName("扫描与停扫结果")
        self.dataset.currentIndexChanged.connect(self.display)
        self.filters.addWidget(self.dataset)
        self.display_units = W.QComboBox()
        self.display_units.setAccessibleName("显示坐标")
        self.display_direction = W.QComboBox()
        self.display_direction.setAccessibleName("显示方向")
        self.layer = W.QComboBox()
        self.layer.setAccessibleName("图层")
        for box in (self.display_units, self.display_direction, self.layer):
            self.filters.addWidget(box, 1)
            box.currentIndexChanged.connect(self.redraw)
        view = GridView()
        view.area_selected.connect(self.select_area)
        self.overview = PlotWidget(viewBox=view, background="w")
        self.overview.setTitle("运行后按实际坐标显示工作点", color="#28455c", size="10pt")
        self.overview.showGrid(x=True, y=True, alpha=.14)
        self.overview.setMinimumSize(280, 145)
        for side in ("left", "bottom"):
            axis = self.overview.getAxis(side)
            axis.enableAutoSIPrefix(False)
            axis.setPen("#738998")
            axis.setTextPen("#415c6b")
        self.views = W.QTabWidget()
        self.results.addWidget(self.views, 1)
        self.views.addTab(self.overview, "工作点分布")
        self.setup_fields()
        self.legend = label("")
        self.legend.setWordWrap(True)
        bar = W.QHBoxLayout()
        bar.addWidget(self.legend, 1)
        self.replay_button = button("按存档复算", self.replay)
        self.replay_button.hide()
        bar.addWidget(self.replay_button)
        self.select_all_button = button("全选", self.select_all)
        bar.addWidget(self.select_all_button)
        self.results.addLayout(bar)
        self.panel.hide()

    def setup_fields(self):
        fields = W.QWidget()
        layout = W.QVBoxLayout(fields)
        layout.setContentsMargins(0, 3, 0, 0)
        self.field_point = self.field_project = None
        self.fields = FieldPlots()
        layout.addWidget(scrollable_plots(self.fields), 1)
        self.playback = PlaybackBar(self.present_frame)
        self.slider = self.playback.slider
        self.slider.setAccessibleName("留存轨迹采样帧")
        self.slider.valueChanged.connect(self.draw_field)
        self.frame = label("")
        self.frame.setWordWrap(True)
        layout.addWidget(self.playback)
        layout.addWidget(self.frame)
        self.views.addTab(fields, "光谱与波形")
        self.metrics = W.QTableWidget(0, 2)
        self.metrics.setHorizontalHeaderLabels(["选中点的观测量", "读数"])
        self.metrics.horizontalHeader().setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch)
        self.metrics.verticalHeader().hide()
        self.metrics.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.views.addTab(self.metrics, "全部观测量")

    def present_frame(self):
        self.fields.present()
        self.frame.repaint()

    def view_changed(self, index):
        self.legend.setVisible(index == 0)
        self.select_all_button.setVisible(index == 0)

    def setup_review(self):
        controls = W.QHBoxLayout()
        self.results.addLayout(controls)
        self.point_number = count(1, 65536)
        self.point_number.setPrefix("编号 ")
        self.point_number.valueChanged.connect(self.select_number)
        self.selection = label("")
        self.manual = picker({"": "未标注", **{tag: tag for tag in LABELS}})
        self.manual.setAccessibleName("人工状态")
        self.review_button = button("记录人工复核", self.review_point)
        controls.addWidget(self.point_number)
        controls.addWidget(self.selection, 1)
        controls.addWidget(self.manual)
        controls.addWidget(self.review_button)
        self.readout = label("")
        self.readout.setWordWrap(True)
        self.readout.setTextInteractionFlags(Qt.Qt.TextInteractionFlag.TextSelectableByMouse)
        self.results.addWidget(self.readout)

    def setup_hold(self):
        self.hold_panel = W.QWidget()
        self.settings.insertWidget(self.settings.count()-1, self.hold_panel)
        layout = W.QGridLayout(self.hold_panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.hold_estimate = label("")
        self.hold_estimate.setWordWrap(True)
        self.hold_duration = W.QLineEdit()
        self.hold_unit = label("")
        self.hold_samples = count(401, 262144, 2)
        self.hold_tail = count(25, 100)
        self.hold_tail.setSuffix(" %")
        self.hold_button = button("停扫续算", self.hold)
        layout.addWidget(label("停扫续算", "group"), 0, 0, 1, 2)
        for row, (title, edit) in enumerate(((self.hold_unit, self.hold_duration),
                                             (label("采样"), self.hold_samples),
                                             (label("尾窗"), self.hold_tail)), 1):
            layout.addWidget(title, row, 0)
            layout.addWidget(edit, row, 1)
        layout.addWidget(self.hold_estimate, 4, 0, 1, 2)
        layout.addWidget(self.hold_button, 5, 0, 1, 2)
        self.hold_duration.textChanged.connect(self.preview_hold)
        self.hold_samples.valueChanged.connect(self.preview_hold)
        self.hold_tail.valueChanged.connect(self.preview_hold)
        self.hold_panel.hide()

    def form(self):
        layout = W.QFormLayout()
        layout.setFieldGrowthPolicy(W.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.settings.addLayout(layout)
        return layout

    def setup_axes(self):
        axes = W.QGridLayout()
        self.settings.addLayout(axes)
        for col, title in enumerate(("下限", "上限", "点数")):
            axes.addWidget(label(title), 0, col)
        self.detuning_label = label("")
        self.power_label = label("")
        self.columns, self.rows = count(5, 4096), count(3, 4096)
        self.bounds = [W.QLineEdit() for _ in range(4)]
        self.detuning_min, self.detuning_max, self.power_min, self.power_max = self.bounds
        for row, (name, low, high, size) in enumerate((
            (self.detuning_label, self.detuning_min, self.detuning_max, self.columns),
            (self.power_label, self.power_min, self.power_max, self.rows),
        ), 1):
            axes.addWidget(name, 2*row-1, 0, 1, 3)
            for col, widget in enumerate((low, high, size)):
                axes.addWidget(widget, 2*row, col)
        axes.setColumnStretch(0, 1)
        axes.setColumnStretch(1, 1)
        model = self.project.model
        d, power, alpha, x = grid.coordinates(model)
        kappa = model.kappa[model.pump_index]
        width = hertz(kappa)/2e6
        if alpha is None or x is None or model.kappa_ex[model.pump_index] <= 0:
            self.units.model().item(1).setEnabled(False)
            self.units.setToolTip("归一化计算需要正的泵浦模线宽、外耦合率和非线性系数。")
        if self.project.scan is not None:
            end = self.project.scan.end_rad_s
            start_mhz, end_mhz = sorted((d, hertz(end)/1e6))
            start_alpha, end_alpha = sorted((alpha, 2*end/kappa)) if alpha is not None else (0, 0)
        else:
            start_mhz, end_mhz = d-width, d+width
            start_alpha, end_alpha = (alpha-1, alpha+1) if alpha is not None else (0, 0)
        if start_mhz == end_mhz:
            self.columns.setValue(1)
        if power == 0:
            self.rows.setValue(1)
        self.limits = {
            "engineering": [start_mhz, end_mhz, .8*power, 1.2*power],
            "normalized": [start_alpha, end_alpha, .8*(x or 0), 1.2*(x or 0)],
        }
        # Suggested bounds are editable. Use exactly the values visible in the form.
        for units, bounds in self.limits.items():
            proposed = [f"{value:.6g}" for value in bounds]
            if bounds[0] != bounds[1] and proposed[0] == proposed[1]:
                proposed[:2] = [str(value) for value in bounds[:2]]
            self.limits[units] = proposed
        self.axis_units = None
        self.change_units()

    def axis_captions(self):
        engineering = self.axis_units == "engineering"
        for control in (self.detuning_label, self.detuning_min, self.detuning_max):
            bind(control, "detuning" if engineering else "norm.detuning")
        for control in (self.power_label, self.power_min, self.power_max):
            bind(control, "power" if engineering else "norm.power")
        self.detuning_label.setText(tr("失谐 MHz") if engineering else tr("失谐 α"))
        self.power_label.setText(tr("功率 mW") if engineering else tr("强度 X"))

    def change_units(self):
        if self.axis_units:
            self.limits[self.axis_units] = [edit.text() for edit in self.bounds]
        self.axis_units = self.units.currentData()
        self.axis_captions()
        for edit, value in zip(self.bounds, self.limits[self.axis_units], strict=True):
            with Qt.QSignalBlocker(edit):
                edit.setText(value)
                edit.setCursorPosition(0)
        if hasattr(self, "run_button"):
            self.preview()

    def profile(self):
        mode = self.mode.currentData()
        scan = mode == "scan"
        self.direction.setEnabled(mode in ("scan", "dwell"))
        if mode in ("independent", "branch"):
            self.direction.setCurrentIndex(0)
        self.units.setEnabled(self.physical and not scan)
        if scan:
            self.units.setCurrentIndex(int(self.normalized or not self.physical))
        self.times.setRowVisible(self.pre, mode == "branch")
        self.duration_label.setText((tr("每行每程") if scan else tr("每点时长")) + " / " + self.time_unit)
        self.tail.setEnabled(not scan)
        fixed = tr("固定归一化强度 X") if self.normalized else tr("固定入射功率 P")
        self.mode_hint.setText({
            "independent": tr("每点从当前项目的同一初场独立演化。"),
            "branch": tr("按项目参数制备一次，再从同一复场分别跳到各点。"),
            "scan": tr("每行{0}，连续改变失谐。动态样本须停扫续算后再判断稳定性。", fixed),
            "dwell": tr("每行独立起算。每点保持指定时长，下一点继承前一点的末态。"),
        }[mode])
        gpu = self.backend.currentData() == "cuda"
        self.compute.setRowVisible(self.workers, not gpu)
        self.compute.setRowVisible(self.batch, gpu)
        self.preview()

    def request(self):
        def axis(low, high, size, name):
            start = read_number(low, name + tr("下限"))
            if size.value() == 1:
                return (start,)
            stop = read_number(high, name + tr("上限"))
            if start >= stop:
                raise ValueError(name + tr("上限须大于下限，反向扫描请调整方向。"))
            return np.linspace(start, stop, size.value())

        mode = self.mode.currentData()
        gpu = self.backend.currentData() == "cuda"
        spec = grid.GridSpec(
            axis(self.detuning_min, self.detuning_max, self.columns, tr("失谐")),
            axis(self.power_min, self.power_max, self.rows, tr("驱动")),
            units=self.units.currentData(), mode=mode,
            direction=self.direction.currentData() if mode in ("scan", "dwell") else "forward",
            duration_s=read_number(self.duration, tr("时长")) / self.scale,
            pre_s=read_number(self.pre, tr("制备时长")) / self.scale if mode == "branch" else 0.,
            samples=self.samples.value(), tail=self.tail.value()/100,
            storage=self.storage.currentData(), backend=self.backend.currentData(),
            workers=1 if gpu else self.workers.value(), batch=self.batch.value() if gpu else 1,
        )
        project = self.project
        if project.solver["method"] == "RK4":
            step = read_number(self.step, tr("步长"))
            if step != project.solver["step"] * self.step_scale:
                data = project.to_dict()
                data["solver"]["step"] = step / self.step_scale
                project = Project.from_json(json.dumps(data))
        return project, spec

    def preview(self):
        self.detuning_max.setEnabled(self.columns.value() > 1)
        self.power_max.setEnabled(self.rows.value() > 1)
        try:
            project, spec = self.request()
            info = grid.estimate_grid(project, spec)
            text = estimates(info)
            if spec.mode != "scan":
                tail = 1 + ceil(spec.tail * (spec.samples-1))
                text += tr("  ·  尾窗 {0} 帧", tail)
                if tail < 100:
                    text += tr("，不足 100 帧，候选未定")
            if spec.storage == "light":
                text += tr("  ·  重开后无复场，无法直接续算")
            key = (spec, project.solver.get("step"))
            text += self.timing(key, self.last_run)
        except (ValueError, ArithmeticError, RuntimeError, MemoryError) as error:
            self.estimate.setText(tr("请检查扫描条件  ·  {0}", diagnostic(error, self.project)))
            self.run_button.setEnabled(False)
            self.proposal.clear()
            self.proposal.setTitle(tr("请先修正扫描条件"), color="#a34b28", size="10pt")
            return
        if self.result is None:
            cols, rows = len(spec.detunings), len(spec.powers)
            coordinate_labels(self.proposal, spec.units == "engineering")
            title = tr("扫描预览  ·  {0} × {1} 个坐标", cols, rows)
            if spec.mode in ("scan", "dwell"):
                title += "  ·  " + tr(DIRECTIONS[spec.direction])
            self.proposal.setTitle(title, color="#28455c", size="10pt")
            self.proposal.plot(np.tile(spec.detunings, rows), np.repeat(spec.powers, cols),
                               clear=True, pen=None, symbol="o", symbolBrush="#087970",
                               symbolPen=None, symbolSize=11 if rows*cols < 300 else 5)
            self.proposal.autoRange()
        self.estimate.setText(text)
        self.run_button.setEnabled(not self.busy)

    @staticmethod
    def timing(key, last):
        if last is None or last[0] != key:
            return tr("  ·  耗时未测")
        return tr("  ·  预计 {0}（相同条件上次实测）", duration_text(last[1]))

    def start(self):
        self.launch(grid.run_grid, *self.request())

    def open_file(self):
        self.playback.pause()
        path, _ = W.QFileDialog.getOpenFileName(self, tr("打开二维扫描或停扫结果"),
                                               preferences.folder(self.preferences, "open"), "HDF5 (*.h5 *.hdf5)")
        if path:
            preferences.remember_folder(self.preferences, "open", path)
            self.open_path(path)

    def open_path(self, path):
        self.launch(grid.load_grid, path)

    def save_file(self):
        self.playback.pause()
        destination = Qt.QDir(preferences.folder(self.preferences, "export")).filePath(self.result.kind+".h5")
        path, _ = W.QFileDialog.getSaveFileName(self, tr("另存当前结果"), destination,
                                                "HDF5 (*.h5 *.hdf5)")
        if path:
            preferences.remember_folder(self.preferences, "export", path)
            self.save_path(path)

    def save_path(self, path):
        try:
            check_output_path(path)
        except (ValueError, OSError) as error:
            self.status.report(partial(translate_error, str(error)))
            return
        self.launch(grid.save_grid, path, self.result)

    def hold_options(self):
        scale, _ = slow_scale(self.result.project)
        return dict(duration_s=read_number(self.hold_duration, tr("停扫时长")) / scale,
                    samples=self.hold_samples.value(), tail=self.hold_tail.value()/100)

    def preview_hold(self):
        if self.result is None or self.result.spec.mode != "scan":
            return
        try:
            if not self.selected:
                raise ValueError(tr("请先在图上选中要保持的工作点。"))
            if any(self.result.points[i].field is None for i in self.selected):
                raise ValueError(tr("选区内缺少复场。请选择完成的点，轻量存档须先重算。"))
            info = grid.estimate_hold(self.result, self.selected, **self.hold_options())
        except (ValueError, ArithmeticError, RuntimeError, MemoryError) as error:
            self.hold_button.setEnabled(False)
            self.hold_estimate.setText(diagnostic(error, self.result.project))
            return
        self.hold_button.setEnabled(True)
        key = (tuple(self.selected), self.hold_options())
        self.hold_estimate.setText(tr("续算  ·  ") + estimates(info) + self.timing(key, self.last_hold))

    def hold(self):
        self.launch(grid.hold_points, self.result, tuple(self.selected), **self.hold_options())

    def replay(self):
        self.launch(grid.replay_grid, self.result)

    def launch(self, task, *args, **options):
        self.playback.pause()
        if self.busy:
            return
        replacing = (task in (grid.load_grid, grid.run_grid, grid.replay_grid) and self.unsaved
                     or task is grid.hold_points and "hold" in self.unsaved)
        if self.workspace and replacing:
            box = W.QMessageBox
            if box.question(self, tr("二维扫描"), tr("继续会替换尚未保存的结果和复核记录。继续吗？"),
                            box.Yes | box.Cancel, box.Cancel) != box.Yes:
                return
        self.worker.task = task
        self.worker.args = args
        self.worker.options = options
        self.busy = True
        self.inputs.setEnabled(False)
        self.lock_commands(True)
        self.run_button.setEnabled(False)
        self.open_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.action = {grid.run_grid: "扫描", grid.hold_points: "停扫续算",
                       grid.save_grid: "保存", grid.load_grid: "打开", grid.replay_grid: "复算"}[task]
        if task is grid.run_grid:
            project, spec = args
            self.timing_key = (spec, project.solver.get("step"))
        elif task is grid.hold_points:
            self.timing_key = (args[1], options)
        target = self.io_queue if task in (grid.save_grid, grid.load_grid) else self.queue
        target.submit(self, self.worker.progress)

    def queued(self, position):
        self.stop_button.setEnabled(True)
        self.status.report("排队中 · 第 {0} 项", position)

    def lock_commands(self, locked):
        # Browsing points and frames must not retarget a submitted hold.
        for control in (self.dataset, self.hold_panel, self.replay_button):
            control.setEnabled(not locked)
        review = (not locked and len(self.selected) == 1 and self.result is not None
                  and self.result.points[self.selected[0]].status == "completed")
        self.manual.setEnabled(review)
        self.review_button.setEnabled(review)

    def withdrawn(self):
        self.last_status = "withdrawn"
        self.worker.args = self.worker.options = None
        self.busy = False
        self.inputs.setEnabled(True)
        self.open_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.panel.setEnabled(self.result is not None)
        self.lock_commands(False)
        self.save_button.setEnabled(self.result is not None)
        self.preview()
        self.status.report("已撤回，未启动计算。")
        if self.closing:
            super().reject()

    def begin(self):
        self.stop_button.setEnabled(self.worker.task not in (grid.save_grid, grid.load_grid))
        self.started = time.monotonic()
        self.status.report("正在{0}…", partial(tr, self.action))

    def progress(self, done, total):
        if self.stop_button.isEnabled():
            remaining = None
            if 0 < done < total:
                remaining = (time.monotonic()-self.started) * (total-done)/done
            self.status.report(partial(self.progress_text, done, total, remaining))

    def progress_text(self, done, total, remaining):
        text = tr("正在{0}  ·  {1}/{2} 点", tr(self.action), done, total)
        if remaining is not None:
            text += tr("  ·  按当前进度剩余约 {0}", duration_text(remaining))
        return text

    def stop(self):
        self.stop_button.setEnabled(False)
        self.status.report("正在停止，等待当前计算返回…")
        self.queue.cancel(self)

    def reject(self):
        if self.workspace:
            self.workspace.close_page(self)
            return
        if self.busy:
            self.closing = True
            if self.stop_button.isEnabled():
                self.stop()
            else:
                self.status.report("等待当前操作结束后关闭…")
            return
        super().reject()

    def release(self):
        self.result = self.worker.result = None
        self.maps.clear()
        self.unsaved.clear()
        self.clear_fields()
        for plot in (self.proposal, self.overview):
            plot.clear()

    def task_failed(self, message):
        self.withdrawn()
        self.last_status = "failed"
        self.status.report("操作失败  ·  {0}", partial(translate_error, message))

    def finish(self):
        self.last_status = "failed" if self.worker.error else "completed"
        self.busy = False
        self.inputs.setEnabled(True)
        self.open_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        if self.closing:
            self.worker.result = None
            super().reject()
            return
        if self.worker.error:
            project = self.result.project if self.worker.task in (grid.hold_points, grid.replay_grid) else self.project
            self.status.report("操作失败  ·  {0}", partial(diagnostic, self.worker.error, project))
        elif self.worker.task is grid.save_grid:
            self.status.report("已保存  ·  {0}及人工复核", self.dataset.currentText)
            self.unsaved.discard(self.result.kind)
            self.describe_result()
        else:
            result = self.worker.result
            self.last_status = result.status
            self.worker.result = None
            if result.kind == "grid" or self.worker.task is grid.load_grid:
                self.maps.clear()
                self.unsaved.clear()
                self.last_hold = None
            if self.worker.task is not grid.load_grid:
                self.unsaved.add(result.kind)
            if result.status == "completed":
                if self.worker.task is grid.run_grid:
                    self.last_run = (self.timing_key, self.worker.elapsed)
                elif self.worker.task is grid.hold_points:
                    self.last_hold = (self.timing_key, self.worker.elapsed)
            self.maps[result.kind] = result
            with Qt.QSignalBlocker(self.dataset):
                self.dataset.clear()
                for kind, item in self.maps.items():
                    title = tr("停扫续算") if kind == "hold" else tr(MODES[item.spec.mode])
                    self.dataset.addItem(title, kind)
                self.dataset.setCurrentIndex(self.dataset.findData(result.kind))
            if result.spec.mode == "scan":
                scale, unit = slow_scale(result.project)
                with Qt.QSignalBlocker(self.hold_duration):
                    self.hold_duration.setText(str(float(result.spec.duration_s*scale)))
                self.hold_unit.setText(tr("停扫时长 / ") + unit)
            self.display()
            if self.worker.task is grid.replay_grid:
                self.status.report(partial(self.result_caption, result.differences))
        self.preview()
        self.panel.setEnabled(self.result is not None)
        self.lock_commands(False)
        self.save_button.setEnabled(self.result is not None)

    def describe_result(self):
        # The editor is for new scans. An opened archive may use a different project.
        result = self.result
        spec = result.spec
        scale, unit = slow_scale(result.project)
        per = tr("每程") if spec.mode == "scan" else tr("每点")
        self.source.setText(
            tr(
                "{0}  ·  {1} 模 {2}  ·  {3} {4:.7g} {5}，采样 {6} 帧  ·  {7}",
                self.dataset.currentText(), len(result.project.initial), result.project.solver['method'], per, spec.duration_s * scale, unit, spec.samples, tr(STORAGE[spec.storage]))
            + (tr("  ·  未保存，替换或关闭前请另存") if result.kind in self.unsaved else ""))
        for i in range(self.dataset.count()):
            pending = self.dataset.itemData(i) in self.unsaved
            self.dataset.setItemData(i, tr("未保存") if pending else tr("已保存"), Qt.Qt.ItemDataRole.ToolTipRole)

    def result_caption(self, differences=None):
        result, spec = self.result, self.result.spec
        completed = sum(p.status == "completed" for p in result.points)
        text = tr(
            "{0}  ·  {1}/{2} 点  ·  {3}  ·  {4}",
            tr(STATUS[result.status]), completed, len(result.points), spec.backend.upper(), self.dataset.currentText())
        if differences is not None:
            text += tr("  ·  复算差异 {0} 点", len(differences))
            if differences:
                text += tr("，首处编号 {0}", differences[0] + 1)
        return text

    def display(self):
        self.clear_fields()
        result = self.result = self.maps[self.dataset.currentData()]
        self.proposal.hide()
        self.panel.show()
        self.describe_result()
        spec = result.spec
        self.selected = []
        self.status.report(self.result_caption)
        self.hold_panel.setVisible(spec.mode == "scan")
        self.replay_button.setVisible(spec.storage == "light" and any(
            p.field is None for p in result.points))
        with Qt.QSignalBlocker(self.point_number):
            self.point_number.setMaximum(len(result.points))
        with (Qt.QSignalBlocker(self.display_units), Qt.QSignalBlocker(self.display_direction),
              Qt.QSignalBlocker(self.layer)):
            self.display_units.clear()
            self.display_direction.clear()
            self.layer.clear()
            for key, caption in UNITS.items():
                if key == "engineering" and result.project.physical or (
                    key == "normalized" and all(p.alpha is not None and p.x is not None for p in result.points)
                ):
                    self.display_units.addItem(tr(caption), key)
            self.display_units.setCurrentIndex(self.display_units.findData(spec.units))
            directions = dict.fromkeys(p.direction for p in result.points)
            for direction in directions:
                self.display_direction.addItem(tr(DIRECTIONS[direction]), direction)
            for box in (self.dataset, self.display_units, self.display_direction):
                box.setVisible(box.count() > 1)
            for key, (caption, _) in METRICS.items():
                if key == "peaks" or any(p.metrics.get(key) is not None for p in result.points):
                    self.layer.addItem(tr(caption), key)
            if spec.mode != "scan":
                self.layer.addItem(tr("自动候选"), "candidate")
                self.layer.addItem(tr("人工复核"), "label")
        self.redraw()

    def redraw(self, *, preserve_selection=False):
        points = self.result.points
        direction = self.display_direction.currentData()
        self.visible_indices = [i for i, point in enumerate(points) if point.direction == direction]
        visible = [points[i] for i in self.visible_indices]
        engineering = self.display_units.currentData() == "engineering"
        coordinate_labels(self.overview, engineering)
        self.overview.setTitle(tr("点击单点或拖动框选"), color="#28455c", size="10pt")
        xy = [(p.detuning_mhz, p.power_mw) if engineering else (p.alpha, p.x) for p in visible]
        metric = self.layer.currentData()
        topics = ["human" if self.layer.itemData(i) == "label" else self.layer.itemData(i)
                  for i in range(self.layer.count())]
        self.layer.setProperty("helpOptions", topics)
        bind(self.legend, "human" if metric == "label" else metric)
        category = metric in ("candidate", "label")
        if category:
            values = [getattr(p, metric) or None for p in visible]
            self.legend.setText(tr("灰 ?  ·  蓝 CW  ·  绿 SMI  ·  橙 UMI  ·  红 UCS  ·  紫 SCS"))
        else:
            scale = METRICS[metric][1]
            values = [p.metrics.get(metric) for p in visible]
            present = [v for v in values if v is not None]
            lo, hi = (min(present), max(present)) if present else (0, 0)
            self.legend.setText(tr("浅 → 深  ·  {0:.5g} 至 {1:.5g}     × 缺值", lo * scale, hi * scale)
                                if present else tr("本程没有可显示的数值"))
        spots = []
        for index, position, value in zip(self.visible_indices, xy, values, strict=True):
            if value is None:
                color = "#a4acb2"
            elif category:
                color = COLORS[LABELS.index(value)]
            else:
                f = (value-lo)/(hi-lo) if hi > lo else .5
                color = (int(195-190*f), int(230-144*f), int(224-144*f))
            spots.append(dict(pos=position, data=index, brush=color,
                              symbol="x" if value is None else "s"))
        self.overview.clear()
        self.scatter = pg.ScatterPlotItem(size=15 if len(spots) < 300 else 6, pen=None)
        self.scatter.addPoints(spots)
        self.scatter.sigClicked.connect(self.point_clicked)
        self.overview.addItem(self.scatter)
        self.markers = pg.ScatterPlotItem(size=21, pen=pg.mkPen("#162a4a", width=2), brush=None)
        self.overview.addItem(self.markers, ignoreBounds=True)
        self.overview.autoRange()
        if not preserve_selection and (not self.selected or (
                self.selected[0] not in self.visible_indices and len(self.selected) != len(points))):
            self.selected = self.visible_indices[:1]
        self.select(self.selected)

    def point_clicked(self, item, points, event):
        self.select([points[0].data()])

    def select_area(self, area):
        x, y = self.scatter.getData()
        inside = (area.left() <= x) & (x <= area.right()) & (area.top() <= y) & (y <= area.bottom())
        self.select([self.visible_indices[i] for i in np.flatnonzero(inside)])

    def select_all(self):
        self.select(list(range(len(self.result.points))))

    def select_number(self, number):
        index = number - 1
        direction = self.result.points[index].direction
        self.display_direction.setCurrentIndex(self.display_direction.findData(direction))
        self.select([index])

    def select(self, indices):
        self.selected = indices
        chosen = set(indices)
        x, y = self.scatter.getData()
        visible = [i for i, index in enumerate(self.visible_indices) if index in chosen]
        self.markers.setData(x=x[visible], y=y[visible])
        self.preview_hold()
        self.selection.setText(tr("已选 {0} 点", len(indices)))
        dynamic = self.result.spec.mode == "scan"
        self.manual.setVisible(not dynamic)
        self.review_button.setVisible(not dynamic)
        review = not self.busy and len(indices) == 1 and self.result.points[indices[0]].status == "completed"
        self.manual.setEnabled(review)
        self.review_button.setEnabled(review)
        if not visible:
            self.clear_fields()
            self.readout.setText(tr("选区没有工作点。请点选图中的点或输入编号。"))
            self.metrics.setRowCount(0)
            self.views.setTabEnabled(1, False)
            self.views.setTabEnabled(2, False)
            return
        self.current = self.visible_indices[visible[0]]
        point = self.result.points[self.current]
        with Qt.QSignalBlocker(self.point_number):
            self.point_number.setValue(self.current + 1)
        if point is not self.field_point:
            self.manual.setCurrentIndex(self.manual.findData(point.label))
        coords = []
        if point.detuning_mhz is not None:
            coords.append(f"{point.detuning_mhz:.7g} MHz，{point.power_mw:.7g} mW")
        if point.alpha is not None and point.x is not None:
            coords.append(f"α = {point.alpha:.7g}，X = {point.x:.7g}")
        scale, unit = slow_scale(self.result.project)
        coords.append(f"{tr(DIRECTIONS[point.direction])} {point.time_s*scale:.6g} {unit}")
        if point.source_index is not None:
            coords.append(tr("源编号 {0}", point.source_index + 1))
        metric = self.layer.currentData()
        description = [tr(STATUS[point.status])]
        if point.message:
            description.append(diagnostic(point.message, self.result.project))
        if metric in METRICS:
            title, multiplier = METRICS[metric]
            value = point.metrics.get(metric)
            description.append(f"{tr(title)}  {value*multiplier:.6g}" if value is not None else f"{tr(title)}  —")
        if dynamic:
            description.append(tr("动态样本，不判稳态"))
        else:
            description.append(tr("自动候选 {0}，人工 {1}", point.candidate or '—', point.label or tr('未标注')))
        self.readout.setText("  ·  ".join(coords) + "\n" + "  ·  ".join(description))
        self.inspect_point(point)

    def clear_fields(self):
        from .analysis_ui import release_analysis
        release_analysis(self)
        self.field_point = self.field_project = None
        self.playback.set_frames(0)
        self.fields.clear()
        self.frame.clear()

    def inspect_point(self, point):
        self.metrics.setProperty("helpMetrics", [key for key in METRICS if point.metrics.get(key) is not None])
        rows = [(title, point.metrics[key]*scale) for key, (title, scale) in METRICS.items()
                if point.metrics.get(key) is not None]
        self.metrics.setRowCount(len(rows))
        for row, (name, value) in enumerate(rows):
            self.metrics.setItem(row, 0, W.QTableWidgetItem(tr(name)))
            self.metrics.setItem(row, 1, W.QTableWidgetItem(f"{value:.10g}"))
        self.views.setTabEnabled(2, bool(rows))
        self.views.setTabEnabled(1, point.field is not None)
        if point.field is None:
            self.clear_fields()
            return
        if point is not self.field_point:
            self.clear_fields()
            self.field_point = point
            self.field_project, sample, self.field_detuning = grid.field_context(self.result, point)
            count = len(point.trajectory.time) if point.trajectory is not None else 1
            self.playback.set_frames(count, sample)
        self.draw_field(self.slider.value())

    def draw_field(self, sample):
        point = self.field_point
        if point is None:
            return
        run = point.trajectory
        state = point.field if run is None else run.amplitudes[sample]
        # A lone field has a grid timestamp, not a time on the source project's scan.
        t = None if run is None else run.time[sample]
        normalized = self.display_units.currentData() == "normalized"
        pulse = self.fields.draw(self.field_project, state, t, normalized, detuning=self.field_detuning)
        if run is None:
            text = tr("仅保留工作点复场")
        else:
            scale = scales(self.field_project.model)[0] if normalized else 1e6
            text = (tr(
                "本段第 {0}/{1} 帧  ·  {2:.7g} {3}",
                sample + 1, len(run.time), run.time[sample] * scale, 'T' if normalized else 'µs'))
        self.frame.setText(text + tr("  ·  本帧半高峰区 {0}  ·  下方为工作点读数", pulse.count))

    def review_point(self):
        point = self.result.points[self.current]
        point.label = self.manual.currentData()
        self.unsaved.add(self.result.kind)
        self.describe_result()
        self.redraw()
        self.status.report("编号 {0} 已记录  ·  未保存，请另存结果", self.current + 1)
        if self.workspace:
            self.workspace.label_page(self)
