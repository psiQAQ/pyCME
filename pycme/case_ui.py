"""Local experiments share the owning document's queue slot and preserve its draft."""
from functools import partial
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from . import case_study, messages, shift
from .analysis_ui import _chart, _spin, reading, release_analysis
from .case_protocols import STUDIES
from .case_readings import PRESETS, REFINEMENTS, references, refined_example
from .cuda_plan import RADICES
from .hints import bind
from .localization import translate_widgets
from .messages import tr, translate_error
from .normalized import scales
from .playback import PlaybackBar
from .plots import FieldPlots, scrollable_plots
from .solve import Trajectory

STATES = {"single": "单峰候选", "multiple": "多峰候选", "cw": "连续波候选",
          "oscillating": "振荡候选", "unsettled": "尚未稳定", "undetermined": "未定",
          "completed": "已完成", "pending": "待计算", "failed": "失败", "cancelled": "已取消"}
LAYERS = {"external": "外转换效率", "internal": "腔内非泵份额", "residual_pump": "剩余泵透射",
          "peak_to_mean": "峰均比", "state": "状态候选"}


def _number(value, low=-1000., high=1000.):
    control = W.QDoubleSpinBox()
    control.setDecimals(6)
    control.setRange(low, high)
    control.setSingleStep(.05)
    control.setValue(value)
    control.setKeyboardTracking(False)
    return control


def _button(text, callback):
    button = W.QPushButton(text)
    button.clicked.connect(callback)
    return button


def _label():
    label = W.QLabel()
    label.setWordWrap(True)
    label.setTextFormat(Qt.Qt.PlainText)
    label.setTextInteractionFlags(Qt.Qt.TextSelectableByMouse)
    return label


def _open(path, *, cancelled, progress):
    return case_study.load_case_study(path)


def open_study(page):
    if page.editor.base.preset not in PRESETS or page.queue.busy(page):
        return None
    if page.case_panel is None:
        page.case_panel = CasePanel(page)
        page.centralWidget().layout().insertWidget(0, page.case_panel, 1)
    panel = page.case_panel
    if panel.isHidden():
        release_analysis(page)
        page.playback.pause()
        page.splitter.hide()
        panel.show()
        panel.lock_document()
        panel.translate()
    return panel


class CasePanel(W.QSplitter):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.preset = page.editor.base.preset
        self.group = self.preset[:3]
        self.report = self.trajectory = self.project = None
        self.busy = False
        self.hide()
        self.setChildrenCollapsible(False)
        sidebar = W.QScrollArea()
        sidebar.setWidgetResizable(True)
        sidebar.setMinimumWidth(270)
        sidebar.setFrameShape(W.QFrame.NoFrame)
        self.addWidget(sidebar)
        controls = W.QWidget()
        sidebar.setWidget(controls)
        column = W.QVBoxLayout(controls)
        column.setContentsMargins(2, 2, 8, 2)
        self.back = _button("返回单次实验", self.leave)
        column.addWidget(self.back)
        self.settings = W.QGroupBox("案例研究")
        self.form = W.QFormLayout(self.settings)
        self.form.setRowWrapPolicy(W.QFormLayout.WrapLongRows)
        column.addWidget(self.settings)
        self.study, self.mode = W.QComboBox(), W.QComboBox()
        self.study.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for key, (group, name, _) in STUDIES.items():
            if group == self.group:
                self.study.addItem(name, key)
        key = self.preset.split("-")[1]
        preferred = {"a": "map-a", "b": "map-b", "train": "branch"}.get(key, key)
        if self.group == "E12" and key not in ("plus", "minus", "zero"):
            preferred = "herr"
        self.study.setCurrentIndex(max(0, self.study.findData(preferred)))
        self.study.setMinimumContentsLength(21)
        self.mode.addItem("快速教学", "teaching")
        self.mode.addItem("科研复现", "research")
        from .desktop import backend_selector
        self.backend = backend_selector()
        self.backend.setCurrentIndex(self.backend.findData(page.backend.currentData()))
        self.workers = W.QComboBox()
        for i in (1, 2, 4):
            self.workers.addItem(str(i), i)
        self.seed, self.pairs = _spin(0, 2147483000, 42), _spin(1, 512, 3)
        self.grid = _spin(3, 31, 3)
        self.grid.setSingleStep(2)
        self.delta_span = _number(.2, .000001)
        self.power_span = _number(10, .000001, 99.999999)
        self.full = W.QCheckBox("保留全部轨迹 HDF5")
        self.longer = W.QCheckBox("延长演化")
        self.budget = _label()
        self.form.addRow(self.study)
        for caption, control in (("运行模式", self.mode), ("计算后端", self.backend),
                                 ("CPU 进程", self.workers), ("起始种子", self.seed), ("配对数量", self.pairs),
                                 ("每轴点数", self.grid), ("Δc ±", self.delta_span), ("X ± (%)", self.power_span)):
            self.form.addRow(caption, control)
        for control in (self.longer, self.full, self.budget):
            self.form.addRow(control)
        self.run = _button("新建并运行…", self.choose_run)
        self.run.setObjectName("primary")
        self.cancel = _button("取消", page.stop)
        self.cancel.setEnabled(False)
        self.open_button = _button("重开目录…", self.choose_open)
        self.resume = _button("继续未完成项", self.resume_study)
        self.resume.setEnabled(False)
        self.export = _button("导出研究 CSV", self.save_table)
        self.export.setEnabled(False)
        for a, b in ((self.run, self.cancel), (self.open_button, self.resume)):
            row = W.QHBoxLayout()
            row.addWidget(a, 1)
            row.addWidget(b)
            column.addLayout(row)
        column.addWidget(self.export)
        self.folder = _label()
        column.addWidget(self.folder)
        if self.preset in REFINEMENTS:
            self.refinement = _label()
            self.refine_button = _button("新建预设细化复核工程", self.create_refinement)
            column.addWidget(self.refinement)
            column.addWidget(self.refine_button)
            bind(self.refine_button, "analysis.refine")
        if self.group == "E11":
            self.shift_editor(column)
        self.context = _label()
        column.addWidget(self.context)
        column.addStretch()
        self.views = W.QTabWidget()
        self.addWidget(self.views)
        self.setStretchFactor(1, 1)
        self.setSizes([325, 740])
        self.build_views()
        self.mode.currentIndexChanged.connect(self.defaults)
        self.study.currentIndexChanged.connect(self.estimate)
        self.backend.currentIndexChanged.connect(self.estimate)
        self.workers.currentIndexChanged.connect(self.estimate)
        for prop in (self.seed, self.pairs, self.grid, self.delta_span, self.power_span):
            prop.valueChanged.connect(self.estimate)
        self.longer.toggled.connect(self.estimate)
        self.full.toggled.connect(self.estimate)
        for item in (self.study, self.mode, self.longer, self.full, self.budget, self.run, self.resume):
            bind(item, self.group)
        self.estimate()
        self.translate()

    def build_views(self):
        page = W.QWidget()
        layout = W.QVBoxLayout(page)
        layout.setContentsMargins(4, 4, 4, 4)
        buttons = W.QHBoxLayout()
        self.layer = W.QComboBox()
        for key, title in LAYERS.items():
            self.layer.addItem(title, key)
        self.layer.setSizeAdjustPolicy(W.QComboBox.AdjustToContents)
        self.layer.currentIndexChanged.connect(self.plot_points)
        self.layer.hide()
        buttons.addWidget(self.layer)
        self.summary = _label()
        buttons.addWidget(self.summary, 1)
        self.replay = _button("查看完整轨迹", lambda: self.repeat(False))
        self.extend = _button("加倍时长复算", lambda: self.repeat(True))
        self.extend.setVisible(self.group == "E11")
        for button in (self.replay, self.extend):
            buttons.addWidget(button)
            button.setEnabled(False)
        layout.addLayout(buttons)
        review = W.QSplitter(Qt.Qt.Vertical)
        self.chart = _chart()
        review.addWidget(self.chart)
        self.table = W.QTableWidget()
        self.table.setWordWrap(False)
        self.table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(W.QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.currentCellChanged.connect(self.select)
        self.table.cellDoubleClicked.connect(lambda: self.repeat(False))
        review.addWidget(self.table)
        review.setSizes([265, 220])
        layout.addWidget(review, 1)
        self.legend = _label()
        self.legend.setTextFormat(Qt.Qt.RichText)
        layout.addWidget(self.legend)
        self.views.addTab(page, "对照与扫描")
        self.statistics = W.QPlainTextEdit()
        self.statistics.setReadOnly(True)
        self.views.addTab(self.statistics, "配对统计")
        self.views.setTabVisible(1, False)
        frame = W.QWidget()
        layout = W.QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        self.fields = FieldPlots()
        layout.addWidget(scrollable_plots(self.fields), 1)
        self.playback = PlaybackBar(self.fields.present)
        self.playback.slider.valueChanged.connect(self.draw_field)
        layout.addWidget(self.playback)
        self.readout = _label()
        layout.addWidget(self.readout)
        self.views.addTab(frame, "光谱与波形")
        self.views.setTabEnabled(2, False)
        self.analyze = _button("分析所选轨迹", self.inspect)
        self.analyze.setEnabled(False)
        self.views.setCornerWidget(self.analyze)
        if self.group == "E11":
            self.dispersion = _chart()
            self.views.addTab(self.dispersion, "裸腔与有效色散")
            self.show_shift()

    def shift_editor(self, column):
        self.drive = W.QGroupBox("单点探索 · η = 1")
        form = W.QFormLayout(self.drive)
        self.reference = W.QComboBox()
        self.reference.addItems(["A", "B"])
        self.reference.setCurrentIndex(int(self.preset != "E11-a-v1"))
        params = shift.controls(shift.example(self.preset))
        self.delta = _number(params.delta)
        self.drive_x = _number(params.x, .000001)
        self.s = _number(params.s)
        self.delta_p = _label()
        self.create_button = _button("新标签页打开此工作点", self.create_project)
        self.create_button.setVisible(self.page.workspace is not None)
        for name, widget in (("初场", self.reference), ("Δc", self.delta), ("s", self.s),
                             ("X", self.drive_x), ("Δp", self.delta_p)):
            form.addRow(name, widget)
            bind(widget, "E11")
        form.addRow(self.create_button)
        self.reference.currentIndexChanged.connect(self.reset_shift)
        for control in (self.delta, self.s, self.drive_x):
            control.valueChanged.connect(self.show_shift)
        column.addWidget(self.drive)

    def reset_shift(self):
        for control, value in zip((self.delta, self.drive_x, self.s), shift.POINTS[self.reference.currentText()]):
            control.setValue(value)

    def point(self):
        return shift.helgason(self.reference.currentText(), delta=self.delta.value(),
                              x=self.drive_x.value(), s=self.s.value())

    def show_shift(self):
        self.delta_p.setText(f"{self.delta.value()+self.s.value():.9g}")
        self.dispersion.clear()
        try:
            project = self.point()
            controls = shift.controls(project)
        except (ValueError, ArithmeticError) as error:
            self.create_button.setEnabled(False)
            self.delta_p.setText(translate_error(str(error)))
            return
        self.create_button.setEnabled(True)
        self.dispersion.plot(project.model.mu, controls.bare, pen=pg.mkPen("#087970", width=2))
        self.dispersion.plot(project.model.mu, controls.effective, pen=pg.mkPen("#ad5113", width=2))
        self.dispersion.setLabel("bottom", "μ")
        self.dispersion.setLabel("left", "qμ")
        self.dispersion.setTitle(tr("裸腔 · 有效色散"), color="#344f65")
        self.dispersion.setXRange(-32, 32)
        self.dispersion.getViewBox().setAutoVisible(y=True)

    def create_project(self):
        try:
            self.new_document(self.point())
        except (ValueError, ArithmeticError) as error:
            self.page.message.report("请检查参数    {0}", partial(translate_error, str(error)))

    def create_refinement(self):
        self.new_document(refined_example(self.preset), title=self.preset)

    def new_document(self, project, title=None):
        target = self.page.workspace.receive_project(project, title=title)
        if target:
            target.backend.setCurrentIndex(target.backend.findData(self.backend.currentData()))

    def options(self):
        name = self.study.currentData()
        options = dict(mode=self.mode.currentData(), extended=self.longer.isChecked())
        if name == "selection":
            options.update(seed_start=self.seed.value(), pairs=self.pairs.value())
        elif name.startswith("map-"):
            options.update(grid_size=self.grid.value(), delta_span=self.delta_span.value(),
                           power_span=self.power_span.value()/100)
        return options

    def defaults(self):
        self.pairs.setValue(64 if self.mode.currentData() == "research" else 3)
        self.grid.setValue(9 if self.mode.currentData() == "research" else 3)
        self.estimate()

    def processes(self):
        return self.workers.currentData() if self.backend.currentData() == "cpu" else 1

    def estimate(self):
        name = self.study.currentData()
        if self.preset in REFINEMENTS:
            n, step = REFINEMENTS[self.preset]
            label = tr("原预设 {0} · {1} 模 · h = {2}", self.preset, n, f"{step:.9g}")
            if n not in RADICES:
                label += tr(" · 仅限 CPU")
            self.refinement.setText(label)
            backend = self.backend.currentData()
            self.refine_button.setEnabled(not self.busy and
                                          (backend == "cpu" or (backend == "cuda" and n in RADICES)))
        self.form.setRowVisible(self.workers, self.backend.currentData() == "cpu")
        for control in (self.pairs, self.seed):
            self.form.setRowVisible(control, name == "selection")
        for control in (self.grid, self.delta_span, self.power_span):
            self.form.setRowVisible(control, name.startswith("map-"))
        try:
            points = case_study.experiments(name, **self.options())
            target = points[0].preset
            notes = references(target, study=name, refinement=target == self.preset)
            self.context.setText("\n\n".join(notes))
            ram, disk, device = case_study.study_budget(
                points, full=self.full.isChecked(), workers=self.processes(),
                backend=self.backend.currentData() or "cpu")
            if device:
                text = tr("{0} 条轨迹 · 批次内存约 {1:.0f} MiB · 显存缓冲约 {2:.1f} MiB · 存档约 {3:.1f} MiB",
                          len(points), ram/2**20, device/2**20, disk/2**20)
            else:
                text = tr("{0} 条轨迹 · 内存约 {1:.0f} MiB · 存档约 {2:.1f} MiB",
                          len(points), ram/2**20, disk/2**20)
            if ram > 2**30:
                raise ValueError("study exceeds 1 GiB working budget. Use fewer CPU processes.")
        except (ValueError, ArithmeticError, MemoryError) as error:
            self.budget.setText(translate_error(str(error)))
            self.run.setEnabled(False)
            return
        self.budget.setText(text)
        self.run.setEnabled(not self.busy and self.backend.currentData() is not None)

    def lock_document(self):
        for widget in (self.page.run_button, self.page.save_action, self.page.h5_action,
                       self.page.csv_action, self.page.curve_in, self.page.curve_out,
                       self.page.parameters_in, self.page.parameters_out, self.page.restore_action,
                       self.page.compare_action, self.page.default_action, self.page.hold_action):
            widget.setEnabled(False)
        if hasattr(self.page, "backend_menu"):
            self.page.backend_menu.setEnabled(False)

    def leave(self):
        if self.busy:
            return
        release_analysis(self.page)
        self.playback.pause()
        self.hide()
        self.page.splitter.show()
        if self.page.result is None:
            self.page.show_status("ready", "已返回单次实验。")
        else:
            self.page.show_status(self.page.result.status, self.page.result_summary)

    def choose_run(self):
        path = W.QFileDialog.getExistingDirectory(self, tr("选择新的空目录"))
        if path:
            self.submit_study(path)

    def choose_open(self):
        path = W.QFileDialog.getExistingDirectory(self, tr("重开目录…"))
        if path:
            self.read_folder(path)

    def read_folder(self, path):
        self.submit(partial(_open, path))

    def submit_study(self, path):
        if self.run.isEnabled():
            self.submit(partial(case_study.run_case_study, self.study.currentData(),
                                backend=self.backend.currentData(), workers=self.processes(),
                                folder=path, full=self.full.isChecked(), **self.options()))

    def resume_study(self):
        report = self.report
        self.submit(partial(case_study.run_case_study, report.name, backend=report.backend,
                            workers=self.processes() if report.backend == "cpu" else 1,
                            folder=report.folder, resume=True, full=report.manifest["full"],
                            **report.manifest["options"]))

    def repeat(self, extend):
        if self.replay.isEnabled():
            self.submit(partial(self.report.replay, self.table.currentRow(), extend=extend))

    def submit(self, job):
        page = self.page
        if page.queue.busy(page):
            return
        self.playback.pause()
        release_analysis(page)
        self.busy = True
        self.set_controls()
        page.worker.case_job = job
        page.queue.submit(page, page.worker.progress)

    def set_controls(self):
        for widget in (self.settings, self.back, self.open_button, self.table, self.chart):
            widget.setEnabled(not self.busy)
        if self.group == "E11":
            self.drive.setEnabled(not self.busy)
        self.cancel.setEnabled(self.busy)
        self.resume.setEnabled(not self.busy and self.report is not None
                               and self.report.status == "cancelled")
        self.export.setEnabled(not self.busy and self.report is not None)
        i = self.table.currentRow()
        complete = (not self.busy and self.report is not None and i >= 0
                    and self.report.rows[i]["status"] == "completed")
        self.replay.setEnabled(complete)
        self.extend.setEnabled(complete and self.group == "E11")
        self.analyze.setEnabled(not self.busy and self.trajectory is not None)
        self.estimate()

    def settle(self, output, error):
        self.page.worker.case_job = None
        self.busy = False
        try:
            if error:
                raise ValueError(error)
            if output is None:
                return
            if isinstance(output, case_study.CaseStudy):
                if STUDIES[output.name][0] != self.group:
                    raise ValueError("open this study in its corresponding example")
                self.clear_field()
                self.report = output
                self.restore()
                self.populate(0)
                self.views.setCurrentIndex(0)
            else:
                p, result = output
                if result.status == "completed":
                    self.set_field(p, result)
                    self.views.setCurrentIndex(2)
                if result.status == "failed":
                    raise ValueError(result.message)
            state = output.status if self.report is output else output[1].status
            self.page.show_status(state, "案例研究 · {0}", lambda: tr(STATES[state]))
        except (ValueError, OSError, ArithmeticError) as problem:
            self.page.show_status("failed", "运行失败    {0}", partial(translate_error, str(problem)))
        finally:
            self.set_controls()

    def guide_section(self):
        from .lesson_ui import study_key

        focus = W.QApplication.focusWidget()
        reading = focus is self.views or (focus is not None and self.views.isAncestorOf(focus))
        name = self.report.name if reading and self.report is not None else self.study.currentData()
        return "run-" + study_key(name)

    def restore(self):
        report = self.report
        saved = report.manifest
        opts = saved["options"]
        self.study.setCurrentIndex(self.study.findData(report.name))
        self.mode.setCurrentIndex(self.mode.findData(opts["mode"]))
        self.seed.setValue(opts["seed_start"])
        self.pairs.setValue(opts["pairs"] or (64 if opts["mode"] == "research" else 3))
        self.grid.setValue(opts["grid_size"] or (9 if opts["mode"] == "research" else 3))
        self.delta_span.setValue(opts["delta_span"])
        self.power_span.setValue(100*opts["power_span"])
        self.longer.setChecked(opts["extended"])
        self.full.setChecked(saved["full"])
        self.backend.setCurrentIndex(self.backend.findData(report.backend))
        self.folder.setText(str(report.folder))

    def save_table(self):
        path, _ = W.QFileDialog.getSaveFileName(self, tr("导出研究 CSV"), self.report.name+".csv",
                                               "CSV (*.csv)", options=W.QFileDialog.DontConfirmOverwrite)
        if not path:
            return
        try:
            dest = Path(path)
            self.report.export_csv(dest if dest.suffix else dest.with_suffix(".csv"))
            self.page.message.report("已保存    {0}", dest.name)
        except (OSError, ValueError) as error:
            self.page.message.report("导出失败    {0}", partial(translate_error, str(error)))

    def clear_field(self):
        release_analysis(self.page)
        self.trajectory = self.project = None
        self.playback.set_frames(0)
        self.fields.clear()
        self.readout.clear()
        self.views.setTabEnabled(2, False)

    def set_field(self, project, result):
        release_analysis(self.page)
        self.project, self.trajectory = project, result
        self.playback.set_frames(len(result.time), len(result.time)-1)
        self.draw_field(len(result.time)-1)
        self.views.setTabEnabled(2, True)

    def draw_field(self, i):
        if self.trajectory is None:
            return
        p, r = self.project, self.trajectory
        t = r.time[i]
        self.fields.draw(p, r.amplitudes[i], t, True)
        title = tr("末帧") if r.status == "snapshot" else tr("轨迹")
        self.readout.setText(f"{p.preset}  ·  {title}  ·  T = {t*scales(p.model)[0]:.7g}")

    def inspect(self):
        self.page.analysis_menu.aboutToShow.emit()
        action = {"E09": "time", "E10": "space", "E11": "power", "E12": "spectrum"}[self.group]
        probes = (self.report is not None and self.report.name == "alternating"
                  and self.page.analysis_actions["time"].isEnabled())
        if probes:
            action = "time"
        if action == "time" and not self.page.analysis_actions[action].isEnabled():
            action = "spectrum"
        self.page.analysis_actions[action].trigger()
        if probes:
            dialog = self.page.analysis_dialog
            if dialog.report is None or "even" in dialog.report.traces:
                dialog.series.setCurrentIndex(3)

    def select(self, index, column, previous, old_column):
        if self.report is None or index == previous:
            return
        self.clear_field()
        if index in self.report.fields:
            p = self.report.project(index)
            r = Trajectory(p.time_s[-1:], self.report.fields[index][None, :], "snapshot")
            self.set_field(p, r)
        self.mark_point(index)
        self.set_controls()

    def translate(self):
        translate_widgets(self)
        for i in range(self.study.count()):
            self.study.setItemText(i, STUDIES[self.study.itemData(i)][2 if messages.language == "en" else 1])
        self.estimate()
        if self.group == "E11":
            self.show_shift()
        if self.report is not None:
            self.populate(self.table.currentRow(), preserve=True)
            self.draw_field(self.playback.slider.value())
        else:
            self.summary.setText(tr("新建研究或重开目录。各实验使用独立文献协议。"))
            self.legend.setText(tr("选择空目录保存进度。默认保留复算条件与读数，局部扫描另存末帧。"))

    def populate(self, selected, preserve=False):
        report = self.report
        labels, rows = table_data(report)
        with Qt.QSignalBlocker(self.table):
            self.table.clearContents()
            self.table.setColumnCount(len(labels))
            self.table.setHorizontalHeaderLabels([tr(label) for label in labels])
            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                for j, value in enumerate(row):
                    value = str(value)
                    item = W.QTableWidgetItem(value)
                    item.setToolTip(value)
                    self.table.setItem(i, j, item)
            self.table.resizeColumnsToContents()
            # Native Windows selection insets can otherwise hide even a two-digit Δ.
            padding = self.table.fontMetrics().horizontalAdvance("00")
            for column in range(len(labels)):
                self.table.setColumnWidth(column, self.table.columnWidth(column) + padding)
            self.table.selectRow(selected)
        if not preserve:
            self.select(selected, 0, -1, 0)
        done = sum(row["status"] == "completed" for row in report.rows)
        caption = STUDIES[report.name][2 if messages.language == "en" else 1]
        self.summary.setText(f"{caption}  ·  {report.backend.upper()}  ·  {done}/{len(rows)}")
        self.views.setTabVisible(1, report.name == "selection")
        if report.name == "selection":
            self.statistics.setPlainText(statistics_text(report.statistics))
        self.layer.setVisible(report.name.startswith("map-"))
        self.plot_points()

    def plot_points(self):
        report = self.report
        if report is None:
            return
        self.chart.clear()
        if report.name.startswith("map-"):
            self.legend.setText(draw_map(self.chart, report, self.layer.currentData(), self.table.selectRow))
            self.mark_point(self.table.currentRow())
        else:
            self.legend.setText(draw_series(self.chart, report, self.pick))
        self.chart.enableAutoRange()

    def mark_point(self, index):
        if index < 0 or not self.report.name.startswith("map-"):
            return
        for item in self.chart.getPlotItem().items:
            if isinstance(item, MapImage):
                item.mark(index)

    def pick(self, plot, points):
        if points and not self.busy:
            self.table.selectRow(points[0].data())
            self.table.scrollToItem(self.table.currentItem())


def table_data(report):
    name = report.name
    group = STUDIES[name][0]
    headers = ["预设", "路径", "状态候选"]
    columns = {
        "E09": ["Δ", "X", "周期 / T", "频率 / (1/T)", "频率分辨率 / (1/T)", "镜像相差 / rad", "周期判据"],
        "E10": ["Δ", "F", "环上周期数", "最强模对", "峰数", "谐波功率比", "格点外份额", "周期"],
        "E11": ["Δc", "s", "Δp", "X", "外转换效率", "腔内非泵份额", "剩余泵透射",
                "峰均比", "1 − ηext − Tpump", "储能变化项", "端口收支残差"],
        "E12": ["Δ", "D₂/κ", "D₃/D₂", "取样时刻 / T", "峰均比", "半高全宽 / rad", "左翼", "右翼",
                "角漂移速度 / (rad/T)", "v_z / (1/T)", "全谱一阶矩",
                "负向起伏 σ(I)/峰值 · 0.3–1.2 rad", "正向起伏 σ(I)/峰值 · 0.3–1.2 rad"],
    }[group]
    if name.startswith("lucas"):
        columns.insert(3, "呼吸频率 / kHz")
    elif name == "bao":
        columns[5:6] = ["镜像相差 / rad", "同侧外带减内带 / rad"]
    if name == "alternating":
        columns = ["累计 T", "F", "初始 +4 振幅", "偶组极差", "奇组极差", "全腔极差",
                   "局部周期", "奇偶相位差 / rad", "奇偶相关系数", "峰值与非泵周期"]
    if name == "selection":
        headers.insert(0, "种子")
        for k in (8, 9, 10):
            columns.extend([tr("增益 ±{0}", k), tr("拟合 ±{0}", k)])
    rows = []
    for pt, row in zip(report.points, report.rows):
        path = tr("相邻点继承" if pt.path == "continuation" else "独立制备")
        state = row.get("state", row["status"])
        labels = [pt.preset, path, tr(STATES.get(state, state))]
        if name == "selection":
            labels.insert(0, str(pt.values["seed"]))
        m = row.get("metrics")
        if not m:
            rows.append(labels+[row.get("message", "")])
            continue
        def read(key):
            return reading(m.get(key), key=key)
        if name == "alternating":
            probes = m["probes"]
            vals = [reading(pt.values[k]) for k in ("elapsed", "f", "kick")]
            vals.extend(reading(v, key="probe_span") for v in
                        (probes["even_span"], probes["odd_span"], m["total_span"]))
            vals.extend(reading(probes[k]) for k in ("period", "phase_rad", "correlation"))
            vals.append(read("period"))
        elif group == "E09":
            vals = [read(key) for key in ("alpha", "x", "period", "frequency", "resolution", "phase_rad", "reason")]
            if name.startswith("lucas"):
                vals.insert(3, reading(m["frequency_hz"]/1000 if m.get("frequency_hz") else None))
            elif name == "bao":
                vals.insert(6, read("wing_phase_rad"))
        elif group == "E10":
            p = m["pattern"]
            vals = [read("alpha"), reading(np.sqrt(m["x"])), read("pattern_order"),
                    *[reading(p[key]) for key in ("strongest_pair", "peak_count", "harmonic_ratio", "off_lattice")],
                    read("period")]
            if name == "selection":
                vals.extend(read(f"{key}_{k}") for k in (8, 9, 10) for key in ("gain", "growth"))
        elif group == "E11":
            vals = [read(key) for key in ("delta", "s", "delta_p", "x", "external", "internal",
                                           "residual_pump", "peak_to_mean", "balance", "storage", "port_residual")]
        else:
            vals = [read(key) for key in ("alpha", "b", "r", "frame_time", "peak_to_mean", "fwhm_rad")]
            vals.extend(reading(m["spectrum"][side]["mu"]) for side in ("left", "right"))
            vals.extend([read("speed"), read("speed_z"), reading(m["spectrum"]["moment"])])
            vals.extend([read("ripple_negative"), read("ripple_positive")])
        rows.append(labels+vals)
    return headers+columns, rows


def statistics_text(stats):
    def label(value):
        return tr(STATES.get(value, value))

    n = stats["n"]
    lines = [tr("共 {0} 对 · 未完成 {1} 条，含失败 {2} 条",
                n, stats["unfinished"], stats["failed"]), ""]
    for name, title in (("before", "未预制"), ("after", "预制 ±8")):
        lines.append(f"{tr(title)}   ·   Wilson 95%")
        for key, row in stats["classes"][name].items():
            lo, hi = row["interval"]
            lines.append(f"  {label(key)}   {row['count']}/{n}   {row['rate']:.2%}   [{lo:.2%}, {hi:.2%}]")
        lines.append("")
    lines.append(tr("配对转移 · 未预制 → 预制 ±8"))
    for before, entries in stats["transitions"].items():
        for after, count in entries.items():
            lines.append(f"  {label(before)}  →  {label(after)}     {count}/{n}")
    lo, hi = stats["interval"]
    lines.extend(["", tr("八周期份额变化 · 95% 区间 / 百分点"),
                  f"  {stats['difference']*100:+.2f}  [{lo*100:+.2f}, {hi*100:+.2f}]",
                  f"  {stats['method']}", "", tr("统计保留未定与未完成项。此分布仅适用于指定的初态制备。")])
    return "\n".join(lines)


class MapImage(pg.ImageItem):
    """Cells are centered on the scanned values, even on rectangular axes."""

    def __init__(self, report, image, select):
        super().__init__(image, axisOrder="row-major", autoLevels=False)
        self.select_row = select
        self.edge = image.shape[0]
        a, b = report.points[0].values, report.points[-1].values
        dx = (b["delta"]-a["delta"])/(self.edge-1)
        dy = (b["x"]-a["x"])/(self.edge-1)
        self.setRect(Qt.QRectF(a["delta"]-.5*dx, a["x"]-.5*dy, self.edge*dx, self.edge*dy))
        self.cell_marker = W.QGraphicsRectItem(self)
        self.cell_marker.setPen(pg.mkPen("#81334d", width=2.5))
        self.cell_marker.hide()

    def mark(self, index):
        row, column = divmod(index, self.edge)
        self.cell_marker.setRect(column, row, 1., 1.)
        self.cell_marker.show()

    def mouseClickEvent(self, event):
        if event.button() == Qt.Qt.LeftButton:
            column = min(self.edge-1, max(0, int(event.pos().x())))
            row = min(self.edge-1, max(0, int(event.pos().y())))
            self.select_row(row*self.edge+column)
            event.accept()


def draw_map(chart, report, key, pick):
    palette = ("#087970", "#377ab2", "#9d9ea3", "#8d508a", "#da8029", "#8c7054")
    marks = []
    for i, (pt, row) in enumerate(zip(report.points, report.rows)):
        if row["status"] != "completed":
            continue
        value = row.get("state") if key == "state" else row["metrics"].get(key)
        if value is not None:
            marks.append((i, pt.values["delta"], pt.values["x"], value))
    if not marks:
        return tr("未分辨")
    if key == "state":
        colors = dict(zip(STATES, palette))
    else:
        colors = {}
        lo, hi = min(v for _, _, _, v in marks), max(v for _, _, _, v in marks)
        legend = tr("蓝 → 黄   {0} 至 {1}", reading(lo, key=key), reading(hi, key=key))
    edge = int(np.sqrt(len(report.points)))
    image = np.full((edge, edge, 3), 242, dtype=np.uint8)
    for i, d, x, value in marks:
        if key == "state":
            color = colors[value]
        else:
            t = .5 if lo == hi else (value-lo)/(hi-lo)
            color = tuple(round(a+t*(b-a)) for a, b in zip((16, 94, 133), (249, 195, 80)))
        image[divmod(i, edge)] = pg.mkColor(color).getRgb()[:3]
    chart.addItem(MapImage(report, image, pick))
    chart.setLabel("bottom", "Δc")
    chart.setLabel("left", "X")
    if key == "state":
        legend = "   ".join(f'<span style="color:{color}">■ {tr(STATES[k])}</span>'
                            for k, color in colors.items())
    return legend


def draw_probes(chart, report, pick):
    chart.setLabel("bottom", tr("累计 T"))
    chart.setLabel("left", tr("相对极差 / %"))
    colors = iter(("#006d77", "#bc5a17", "#56667a", "#805199"))
    entries, points = [], []
    for i, (point, row) in enumerate(zip(report.points, report.rows, strict=True)):
        v = point.values
        if point.parent is None:
            color = next(colors)
            label = f"F = {v['f']:.2f}"
            if not v["kick"]:
                label += " "+tr("无微扰")
            entries.append(f'<b style="color:{color}">{label}</b>')
        metrics = row.get("metrics")
        if metrics is None:
            continue
        for symbol, span in (("o", metrics["probes"]["even_span"]), ("t", metrics["total_span"])):
            if span is not None:
                points.append(dict(pos=(v["elapsed"], span*100), data=i, symbol=symbol, brush=color))
    dots = pg.ScatterPlotItem(size=10, pen=None)
    dots.addPoints(points)
    dots.sigClicked.connect(pick)
    chart.addItem(dots)
    return " · ".join(entries)+"<br>"+tr("圆点为偶数组，三角为全腔。极差除以各自均值，取每段后半程。")


def draw_series(chart, report, pick):
    name = report.name
    if name == "alternating":
        return draw_probes(chart, report, pick)
    x_label, y_label = {
        "selection": ("种子", "环上周期数"), "branch": ("Δ", "谐波功率比"),
        "instability": ("F", "非泵相对极差"), "radiation": ("D₃ / D₂", "角漂移速度 / (rad/T)"),
        "detuning": ("Δ", "v_z / (1/T)"), "herr": ("编号", "半高全宽 / rad"),
        "shift": ("s", "外转换效率 / %"), "bao": ("模式数", "功率振荡相差 / rad"),
    }.get(name, ("Δ", "呼吸频率 / kHz" if name.startswith("lucas") else "频率 / (1/T)"))
    chart.setLabel("bottom", tr(x_label))
    chart.setLabel("left", tr(y_label))
    data = [[], []]
    for i, (pt, row) in enumerate(zip(report.points, report.rows)):
        m = row.get("metrics")
        if m is None:
            continue
        group = int(pt.path == "continuation")
        x, y = m["alpha"], m["frequency"]
        if name.startswith("lucas"):
            y = m["frequency_hz"]/1000 if m.get("frequency_hz") else None
        elif name == "selection":
            group = i % 2
            x, y = pt.values["seed"], m["pattern_order"]
        elif name == "branch":
            y = m["pattern"]["harmonic_ratio"]
        elif name == "instability":
            x, y = pt.values["f"], m["comb_span"]
        elif name == "radiation":
            x, y = m["r"], m["speed"]
        elif name == "detuning":
            y = m["speed_z"]
            if m["prediction"] is not None:
                data[1].append(dict(pos=(x, m["prediction"]["speed_z"]), data=i))
        elif name == "herr":
            x, y = i+1, m["fwhm_rad"]
        elif name == "shift":
            x, y = pt.values["s"], m["external"]*100 if m.get("external") is not None else None
        elif name == "bao":
            x, y = m["modes"], m["phase_rad"]
            if m.get("wing_phase_rad") is not None:
                data[1].append(dict(pos=(x, m["wing_phase_rad"]), data=i))
        if y is not None:
            data[group].append(dict(pos=(x, y), data=i))
    for points, color, symbol in zip(data, ("#006d77", "#bc5a17"), ("o", "t")):
        dots = pg.ScatterPlotItem(size=10, pen=None, brush=color, symbol=symbol)
        dots.addPoints(points)
        dots.sigClicked.connect(pick)
        chart.addItem(dots)
    if name == "selection":
        return tr("圆点为未预制，三角为预制 ±8。未定点保留在下表。")
    if name == "bao":
        return tr("圆点为镜像带，三角为同侧外带减内带。")
    if name == "detuning":
        return tr("圆点为实算漂移，三角为解析近似。")
    return tr("圆点为独立制备，三角为相邻点继承。单击选点，双击表格复算。")
