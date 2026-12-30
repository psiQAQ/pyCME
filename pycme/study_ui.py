"""Desktop task queue, linked charts and independent review for E03 and E04."""

from collections import Counter
from dataclasses import replace
from functools import partial
from math import ceil
import os
from pathlib import Path
import time

import numpy as np
from PySide6 import QtCore as Qt, QtWidgets as W
import pyqtgraph as pg

from .localization import StatusLabel, translate_widgets
from .hints import bind, plot_topics
from . import preferences
from .menus import research_menu
from .messages import tr, translate_error
from .cuda_replay import CudaBatch, GROUP_SIZE, export_tasks, open_seed_batch
from .desktop import backend_selector, button, check_output_path, label
from .ensemble import read_record
from .playback import PlaybackBar
from .plot_axes import RightAxis
from .plots import FieldChart, FieldPlots, scrollable_plots
from .output import new_file
from .replay import SeedBatch
from .run_queue import RunQueue
from .research import FIGURE_COUNTS, LABELS
from .study import Study, audit, export_chart_data, grid, representatives, review, summarize


STATUS = {"completed": "完成", "failed": "失败", "cancelled": "已取消", "damaged": "损坏",
          "running": "计算中", "interrupted": "中断", "not_run": "未开始"}
LAYERS = {"半高峰区": "peaks", "峰值 / W": "peak_w", "半高宽 / ps": "width_s",
          "RMS 带宽 / THz": "bandwidth_hz", "能量 / pJ": "energy_j",
          "能量相对波动": "span", "周期分量": "periodicity", "候选状态": "candidate",
          "人工复核": "human"}
COLORS = ("#a4acb2", "#486a9f", "#288e85", "#c97736", "#aa516b", "#675caa")


class StudyWorker(Qt.QThread):
    backend = 'cpu'
    manifest = None
    spatial = None
    update = Qt.Signal(str)

    def notify(self, caption):
        self.progress_caption = caption
        self.update.emit(caption())

    def run(self):
        self.error = ""
        self.report = None
        self.loaded_manifest = None
        self.stopped = False
        self.changed = []
        last = -1.
        job = self.batch.study if self.batch is not None else self.job
        gpu = isinstance(self.batch, CudaBatch) if self.batch is not None else self.backend == "cuda"
        width = GROUP_SIZE if gpu else (job.workers if job else 1)
        groups = ceil(job.tasks/width) if job else 0
        started = end_estimate = previous_group = None
        successful = True

        def completed(i, status):
            nonlocal end_estimate, successful
            successful = successful and status == "completed"
            if not successful:
                end_estimate = None
            elif self.task is None and started is not None and (i+1) % width == 0:
                # Solvers return the entire group together. Exclude the shared preparation.
                done = (i+1) // width
                end_estimate = started + (time.monotonic()-started)*groups/done

        def progress(i, n, total):
            nonlocal last, started, previous_group
            now = time.monotonic()
            group = i // width + 1
            if previous_group == group and now-last <= .15:
                return
            previous_group, last = group, now
            if i < 0:
                stage = partial(tr, "制备")
            elif self.task is not None:
                stage = partial(tr, "单条复算 · 编号 {0}", i + 1)
            else:
                if started is None:
                    started = now
                stage = partial(tr, "第 {0}/{1} 组 · 编号 {2}", group, groups, i + 1)
            last_index = min(i + width, job.tasks) if gpu and i >= 0 and self.task is None else None
            minutes = 0
            if end_estimate is not None and not self.isInterruptionRequested():
                minutes = ceil((end_estimate-now)/60)

            def caption():
                title = stage()
                if last_index is not None:
                    title = f"CUDA · {title}–{last_index}"
                message = tr("{0} · {1}/{2} 帧", title, n, total)
                if minutes > 0:
                    message += tr(" · 预计剩余 {0} 分钟", minutes)
                return message

            self.notify(caption)

        try:
            options = dict(cancelled=self.isInterruptionRequested, progress=progress, completed=completed)
            if self.job and self.path.exists():
                raise FileExistsError(tr("目标已存在，请另选新目录。"))
            if self.manifest is not None and self.manifest != manifest_snapshot(self.path):
                raise ValueError(tr("排队期间批次清单已更改，请重新打开。"))
            if self.job and self.seed_only:
                batch_type = CudaBatch if gpu else SeedBatch
                self.batch = batch_type.create(self.path, self.job)
            if self.batch is not None:
                self.batch.run(self.task, **options)
            elif self.job:
                if gpu:
                    raise ValueError(tr("CUDA 批次仅支持种子与环境清单"))
                self.job.run(self.path, **options)
            elif (self.path/"seeds.json").is_file():
                self.batch = open_seed_batch(self.path)
                if self.spatial is not None and bool(self.batch.study.targets) != self.spatial:
                    self.batch = None
                    raise ValueError(tr("批次与本页不符，请在对应的 E03 或 E04 页重开。"))
            self.stopped = self.isInterruptionRequested()
            if self.batch is not None:
                self.changed = self.batch.differences()
                self.report = self.batch.report(recommend=self.suggest)
            elif not self.stopped:
                self.notify(partial(tr, "正在逐条核对输入、峰数与复场…"))
                self.report = summarize(self.path, recommend=self.suggest,
                                        cancelled=self.isInterruptionRequested)
                self.loaded_manifest = manifest_snapshot(self.path)
                if self.manifest is not None and self.manifest != self.loaded_manifest:
                    self.report = None
                    raise ValueError(tr("批次输入已更改，请重新打开"))
                if self.spatial is not None and self.report.spatial != self.spatial:
                    self.report = None
                    raise ValueError(tr("批次与本页不符，请在对应的 E03 或 E04 页重开。"))
        except InterruptedError:
            self.stopped = True
        except Exception as error:
            self.error = str(error) or type(error).__name__
            if self.batch is not None:
                try:
                    self.changed = self.batch.differences()
                except (RuntimeError, OSError, ValueError, MemoryError):
                    self.changed = [tr("运行环境不可用")]
                self.report = self.batch.report(recommend=self.suggest)


def manifest_snapshot(folder):
    path = folder/"seeds.json"
    if not path.is_file():
        path = folder/"batch.json"
    with path.open("rb") as stream:
        raw = stream.read(1024**2 + 1)
    if len(raw) > 1024**2:
        raise ValueError("invalid batch metadata size")
    if path.name == "seeds.json":
        return path.name, raw
    # Include the ordered input files, not just batch size and storage policy.
    # The worker binds review files to the full input bytes after dispatch.
    records = {}
    with os.scandir(folder) as entries:
        for entry in entries:
            name = entry.name
            if name == "preparation.h5" or (name[:6].isdigit() and name[6:] in (".json", ".h5")):
                stat = entry.stat()
                records[name] = stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns
    return path.name, raw, records


def chart(title, x, y):
    plot = FieldChart(background="w")
    plot.setTitle(title, color="#28455c", size="10pt")
    for side in ("left", "bottom"):
        axis = plot.getAxis(side)
        axis.setPen("#738998")
        axis.setTextPen("#415c6b")
    plot.setLabel("bottom", x)
    plot.setLabel("left", y)
    plot.setMinimumSize(180, 95)
    plot.showGrid(x=True, y=True, alpha=.14)
    return plot


def number(low, high, value, integer=False):
    box = W.QSpinBox() if integer else W.QDoubleSpinBox()
    if not integer:
        box.setDecimals(4)
    box.setRange(low, high)
    box.setValue(value)
    return box


class StudyDialog(W.QDialog):
    def __init__(self, parent, mode=0, *, workspace=None):
        super().__init__(parent)
        self.workspace = workspace
        self.preferences = getattr(parent, "preferences", None)
        self.setWindowTitle("pyCME  |  多种子与工作区间")
        self.resize(1140, 780)
        self.worker = StudyWorker(self)
        self.queue = getattr(parent, "queue", None) or RunQueue(self)
        self.finished.connect(self.release_results)
        self.closing = False
        self.report = self.path = self.record = self.batch = None
        self.loaded_manifest = None
        root = W.QVBoxLayout(self)
        self.mode = W.QComboBox()
        if workspace:
            self.worker.spatial = mode >= 2
        modes = ("E03  快速教学", "E03  科研规模", "E04  四个代表点", "E04  二维扫描")
        for key, title in enumerate(modes):
            if not workspace or (key >= 2) == self.worker.spatial:
                self.mode.addItem(title, key)
        self.seed = number(0, 2**31-1, 42, True)
        self.count = number(1, 1000, 2, True)
        self.keep = W.QLineEdit()
        self.keep.setPlaceholderText("如 2,4")
        self.keep.setMaximumWidth(95)
        self.storage = W.QComboBox()
        self.storage.addItems(["仅种子与环境", "分层保存", "全部完整"])
        self.keep_label = label("额外全存编号")
        self.suggest = W.QCheckBox("显示候选与论文标签")
        self.help = button("离线教程", self.open_guide)
        top = W.QHBoxLayout()
        for item in (self.mode, label("起始种子"), self.seed, label("样本"), self.count,
                     self.storage, self.keep_label, self.keep, self.suggest):
            top.addWidget(item)
        top.addStretch()
        if not workspace:
            top.addWidget(self.help)
        root.addLayout(top)

        self.axes = W.QWidget()
        axis = W.QHBoxLayout(self.axes)
        axis.setContentsMargins(0, 0, 0, 0)
        self.bounds = []
        for title, high in (("失谐 Δ", 6.21), ("驱动强度 X", 10.5)):
            low_box = number(0, 100, 0)
            high_box = number(0, 100, high)
            count = number(2, 51, 3, True)
            for control in (low_box, high_box):
                bind(control, "delta" if not self.bounds else "norm.power")
            bind(count, "点数")
            for item in (label(title), low_box, label("至"), high_box, label("点数"), count):
                axis.addWidget(item)
            axis.addStretch()
            self.bounds.extend([low_box, high_box, count])
        root.addWidget(self.axes)
        self.estimate = label("")
        self.estimate.setWordWrap(True)
        root.addWidget(self.estimate)
        actions = W.QHBoxLayout()
        self.run_button = button("新建批次并运行", self.choose)
        self.run_button.setObjectName("primary")
        self.stop_button = button("取消", self.stop)
        self.stop_button.setEnabled(False)
        self.open_button = button("重开批次", self.browse)
        self.export_button = W.QPushButton("导出")
        menu = W.QMenu(self.export_button)
        menu.addAction("逐条 CSV", self.export_csv)
        menu.addAction("批次图表与统计", self.save_chart)
        self.copy_counts = menu.addAction("复制峰区频数", self.copy_distribution)
        self.copy_counts.setVisible(False)
        self.export_button.setMenu(menu)
        self.export_button.setEnabled(False)
        self.backend = backend_selector()
        if hasattr(parent, "backend"):
            self.backend.setCurrentIndex(parent.backend.currentIndex())
        actions.addWidget(self.backend)
        self.workers = W.QComboBox()
        self.workers.addItems(["1", "2", "4"])
        bind(self.workers, "CPU 并行数")
        actions.addWidget(label("CPU 进程"))
        actions.addWidget(self.workers)
        self.status = StatusLabel("选择新目录保存。已有记录原样保留。", width=440)
        self.status.setWordWrap(True)
        for item in (self.run_button, self.stop_button, self.open_button, self.export_button):
            actions.addWidget(item)
        if not workspace:
            actions.addWidget(self.status, 1)
        else:
            actions.addStretch()
        root.addLayout(actions)
        self.replay_bar = W.QWidget()
        replay = W.QHBoxLayout(self.replay_bar)
        replay.setContentsMargins(0, 0, 0, 0)
        self.replay_one = button("复算选中", lambda: self.repeat(self.table.currentRow()))
        self.replay_all = button("整批复算", lambda: self.repeat(None))
        self.replay_info = label("")
        self.replay_info.setWordWrap(True)
        replay.addWidget(self.replay_one)
        replay.addWidget(self.replay_all)
        replay.addWidget(self.replay_info, 1)
        self.replay_bar.hide()
        root.addWidget(self.replay_bar)
        self.summary = label("按末帧半高峰区统计。判读工作点时请先记录自己的判断，再查看候选。", "group")
        bind(self.summary, "peaks")
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)
        content = W.QHBoxLayout()
        left = W.QVBoxLayout()
        self.layer = W.QComboBox()
        self.legend = label("")
        self.legend.setWordWrap(True)
        layers = W.QHBoxLayout()
        layers.addWidget(self.layer)
        layers.addStretch()
        self.link_axes = W.QCheckBox("同刻度")
        self.link_axes.setChecked(True)
        self.link_axes.clicked.connect(self.redraw)
        layers.addWidget(self.link_axes)
        self.link_axes.hide()
        self.reset_overview = button("复位", self.reset_chart)
        self.reset_overview.hide()
        layers.addWidget(self.reset_overview)
        left.addLayout(layers)
        left.addWidget(self.legend)
        self.overview = chart("批次概览", "峰区数", "比率")
        self.comparison = RightAxis(self.overview)
        left.addWidget(self.overview, 3)
        self.table = W.QTableWidget()
        self.table.setStyleSheet("QTableWidget::item { padding: 0 2px }"
                                 "QTableWidget::item:selected { background: #08675f; color: white }"
                                 "QHeaderView::section { padding: 3px; background: #edf3f6; border: none }")
        self.table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.setMinimumWidth(320)
        left.addWidget(self.table, 2)
        self.review_panel = W.QWidget()
        opinion = W.QHBoxLayout(self.review_panel)
        opinion.setContentsMargins(0, 0, 0, 0)
        self.manual = W.QComboBox()
        self.manual.addItems(LABELS)
        self.review_button = button("保存人工复核", self.save_review)
        opinion.addWidget(label("独立标注"))
        opinion.addWidget(self.manual)
        opinion.addWidget(self.review_button)
        opinion.addStretch()
        self.review_panel.hide()
        left.addWidget(self.review_panel)
        content.addLayout(left, 5)

        right = W.QVBoxLayout()
        self.empty = W.QFrame()
        self.empty.setObjectName("panel")
        intro = W.QVBoxLayout(self.empty)
        intro.setContentsMargins(24, 22, 24, 22)
        self.empty_title = label("从新计算或已有批次开始", "title")
        self.empty_title.setWordWrap(True)
        self.empty_detail = label("新建批次时，上方选项决定参数和保存方式。\n\n"
                                  "重开目录时，按原输入读取，不会自动计算。")
        self.empty_detail.setWordWrap(True)
        intro.addWidget(self.empty_title)
        intro.addSpacing(10)
        intro.addWidget(self.empty_detail)
        intro.addStretch()
        right.addWidget(self.empty, 1)
        self.energy = chart("全程能量", "慢时间 / µs", "pJ")
        self.energy.setMinimumHeight(144)
        self.energy.getAxis("left").enableAutoSIPrefix(False)
        self.energy.getAxis("bottom").enableAutoSIPrefix(False)
        self.marker = None
        self.fields = FieldPlots()
        plot_topics(self.energy, "study.time", "energy_j", "energy_j")
        charts = W.QWidget()
        plots = W.QVBoxLayout(charts)
        plots.setContentsMargins(0, 0, 0, 0)
        plots.addWidget(self.energy, 1)
        plots.addWidget(self.fields, 3)
        self.trajectory = scrollable_plots(charts)
        right.addWidget(self.trajectory, 1)
        self.playback = PlaybackBar(self.present_frame)
        self.slider = self.playback.slider
        self.frame = label("点选左侧任务，拖动此处查看留存帧。")
        for control, topic in ((self.seed, "seed"), (self.count, "样本"), (self.keep, "额外全存编号"),
                               (self.estimate, "study.estimate"), (self.slider, "gridFrame"),
                               (self.frame, "gridFrame"), (self.manual, "human"),
                               (self.review_button, "保存人工复核")):
            bind(control, topic)
        self.table.setProperty("helpHeaders", ["task", "seed", "jobStatus", "peaks", "retained",
                                               "delta", "norm.power", "candidate", "paper", "human"])
        self.frame.setWordWrap(True)
        right.addWidget(self.playback)
        right.addWidget(self.frame)
        self.overview.hide()
        self.layer.hide()
        self.legend.hide()
        content.addLayout(right, 6)
        root.addLayout(content, 1)
        # Showing an unparented placeholder would create a top-level window
        # and steal keyboard focus from the workspace.
        self.show_trajectory(False)
        if workspace:
            self.guide_button = self.help
            footer = W.QHBoxLayout()
            footer.addWidget(self.status, 1)
            footer.addWidget(self.help)
            root.addLayout(footer)

        self.mode.currentIndexChanged.connect(self.profile)
        for box in (self.seed, self.count, *self.bounds):
            box.valueChanged.connect(self.preview)
        self.keep.textChanged.connect(self.preview)
        self.storage.currentIndexChanged.connect(self.preview)
        self.workers.currentIndexChanged.connect(self.preview)
        self.backend.currentIndexChanged.connect(self.preview)
        self.suggest.toggled.connect(self.refresh_suggestions)
        self.table.currentCellChanged.connect(self.select_row)
        self.slider.valueChanged.connect(self.show_frame)
        self.layer.currentIndexChanged.connect(self.redraw)
        self.mode.setCurrentIndex(self.mode.findData(mode))
        self.profile()
        research_menu(self, scan=False)
        translate_widgets(self)

    def translate_results(self):
        from .analysis_ui import translate_analysis
        translate_analysis(self)
        self.preview()
        if self.report is None or self.queue.busy(self):
            return
        if self.batch is not None:
            self.replay_caption()
        self.display(self.table.currentRow(), translating=True)

    def profile(self):
        mode = self.mode.currentData()
        self.suggest.setVisible(self.report.spatial if self.report else mode >= 2)
        self.axes.setVisible(mode == 3)
        self.count.setValue([2, 1000, 4, 9][mode])
        self.seed.setValue(10000 if mode == 1 else 42)
        self.preview()

    def settings(self):
        keep = () if self.storage.currentIndex() != 1 else tuple(
            int(v)-1 for v in self.keep.text().replace("，", ",").split(",") if v.strip())
        options = dict(seed=self.seed.value(), full=self.storage.currentIndex() == 2, keep=keep,
                       workers=1 if self.backend.currentData() == "cuda" else int(self.workers.currentText()))
        if self.mode.currentData() == 2:
            return representatives(**options)
        if self.mode.currentData() == 3:
            return grid(*(b.value() for b in self.bounds), **options)
        return Study(count=self.count.value(), **options)

    def preview(self):
        if self.queue.busy(self):
            return
        if self.backend.currentIndex() < 0:
            self.backend.show()
            self.estimate.setText(tr("请明确选择可用的计算后端。"))
            self.run_button.setEnabled(False)
            return
        gpu = self.backend.currentData() == "cuda"
        self.workers.setEnabled(not gpu)
        self.storage.setEnabled(not gpu)
        if gpu:
            self.storage.setCurrentIndex(0)
            self.workers.setCurrentIndex(0)
        self.count.setEnabled(self.mode.currentData() < 2)
        layered = self.storage.currentIndex() == 1
        self.keep.setEnabled(layered)
        self.keep.setVisible(layered)
        self.keep_label.setVisible(layered)
        try:
            job = self.settings()
            if job.targets:
                self.count.blockSignals(True)
                self.count.setMaximum(51*51)
                self.count.setValue(job.tasks)
                self.count.blockSignals(False)
            else:
                self.count.setMaximum(1000)
            seed_only = self.storage.currentIndex() == 0
            width = GROUP_SIZE if gpu else job.workers
            batch_type = CudaBatch if gpu else SeedBatch
            ram, disk = batch_type.estimate(job) if seed_only else job.estimate()
            if ram > 1024**3:
                raise ValueError(tr("批次超过 1 GiB 估算上限，请减少进程数或拆分网格"))
            retained = job.retained
            names = tr("全部") if job.full else (", ".join(str(i+1) for i in retained) or tr("无"))
            if len(names) > 50:
                names = tr("{0} 条，含所选编号", len(retained))
            notes = (tr("先制备 200 ns，每点独立保持 1.8 µs。")
                     if job.targets else tr("180 mW，Δ 终点 12.42。单条约数分钟，分布仅作描述。"))
            if seed_only:
                storage = tr("清单预算 {0:.1f} KiB", disk / 1024)
                notes += tr(" 只保存复算输入，关闭后需重算。")
            else:
                storage = tr("磁盘预算 {0:.1f} MiB  ·  全存编号 {1}", disk / 2 ** 20, names)
                if not job.full:
                    notes += tr(" 其余保留末段复场、全程能量和峰数。")
            if gpu:
                notes += tr(" CUDA 每组最多 {0} 条，仅支持种子记录。", width)
            self.estimate.setText(
                tr(
                    "新建预览　{0} 条，{1} 组  ·  513 模，RK4 2.5 ps  ·  内存估算 {2:.0f} MiB  ·  {3}\n{4} 步长敏感，科研结论待验证。",
                    job.tasks, ceil(job.tasks / width), ram / 2 ** 20, storage, notes))
            self.run_button.setEnabled(True)
        except (ValueError, ArithmeticError) as error:
            self.estimate.setText(tr("检查轴范围和任务编号（从 1 起）  ·  {0}", translate_error(error)))
            self.run_button.setEnabled(False)

    def guide_section(self):
        spatial = self.report.spatial if self.report else self.mode.currentData() >= 2
        return "run-E04-study" if spatial else "run-E03-study"

    def open_guide(self):
        (self.workspace or self.parent()).open_guide(section=self.guide_section())

    def progress(self, _caption):
        if not self.closing:
            self.status.report(self.worker.progress_caption)

    def choose(self):
        self.playback.pause()
        path, _ = W.QFileDialog.getSaveFileName(self, tr("输入新批次文件夹名称"),
                                               preferences.folder(self.preferences, "export"))
        if path:
            preferences.remember_folder(self.preferences, "export", path)
            self.start(Path(path))

    def browse(self):
        self.playback.pause()
        folder = W.QFileDialog.getExistingDirectory(self, tr("选择含 seeds.json 或 batch.json 的目录"),
                                                    preferences.folder(self.preferences, "open"))
        if folder:
            preferences.remember_folder(self.preferences, "open", folder)
            self.reopen(Path(folder))

    def start(self, path):
        try:
            check_output_path(path)
            self.launch(Path(path), self.settings())
        except (ValueError, OSError) as error:
            self.status.report(partial(translate_error, str(error)))

    def reopen(self, path):
        self.launch(Path(path), None)

    def repeat(self, index):
        self.launch(self.path, None, batch=self.batch, task=index)

    def refresh_suggestions(self):
        if self.report and self.report.spatial:
            if self.batch is None:
                self.reopen(self.path)
            else:
                self.report = self.batch.report(recommend=self.suggest.isChecked())
                self.display(self.table.currentRow())

    def busy(self, active):
        if active:
            self.playback.pause()
        self.playback.setEnabled(not active)
        for item in (self.mode, self.axes, self.seed, self.count, self.keep, self.storage, self.workers, self.backend,
                     self.open_button, self.run_button, self.suggest, self.review_panel,
                     self.table, self.replay_bar, self.layer):
            item.setEnabled(not active)
        self.stop_button.setEnabled(active)
        self.export_button.setEnabled(not active and self.report is not None and
                                      (self.batch is None or any(r.samples for r in self.report.rows)))
        if not active:
            self.preview()

    def launch(self, folder, job, *, batch=None, task=None):
        if self.queue.busy(self):
            return
        try:
            self.worker.manifest = manifest_snapshot(folder) if job is None and batch is None else None
        except (OSError, ValueError) as error:
            self.status.report("操作失败 · {0}", partial(translate_error, str(error)))
            return
        self.worker.backend = self.backend.currentData()
        self.worker.path, self.worker.job = folder, job
        self.worker.batch, self.worker.task = batch, task
        self.worker.seed_only = self.storage.currentIndex() == 0
        self.worker.suggest = self.suggest.isChecked()
        self.busy(True)
        self.queue.submit(self, self.worker.update)

    def queued(self, position):
        self.status.report("排队中 · 第 {0} 项", position)

    def withdrawn(self):
        self.last_status = "withdrawn"
        self.worker.batch = self.batch
        self.worker.manifest = self.worker.job = None
        self.busy(False)
        self.status.report("已撤回，未启动计算。")
        if self.closing:
            super().reject()

    def begin(self):
        self.status.report("准备输入…" if self.worker.job or self.worker.batch else "核验归档…")

    def stop(self):
        self.stop_button.setEnabled(False)
        self.status.report("正在停止…")
        self.queue.cancel(self)

    def task_failed(self, message):
        self.last_status = "failed"
        self.busy(False)
        self.status.report("操作失败 · {0}", partial(translate_error, message))

    def finish(self):
        self.last_status = "cancelled" if self.worker.stopped else "completed"
        if self.closing:
            super().reject()
            return
        if self.worker.report is not None:
            self.batch = self.worker.batch
            self.report, self.path = self.worker.report, self.worker.path
            self.loaded_manifest = self.worker.loaded_manifest
            self.replay_bar.setVisible(self.batch is not None)
            if self.batch is not None:
                self.replay_one.setEnabled(not self.worker.changed)
                self.replay_all.setEnabled(not self.worker.changed)
                self.replay_caption()
                if self.batch.last_status == "inputs_only":
                    self.last_status = "ready"
                elif not self.worker.stopped:
                    self.last_status = self.batch.last_status
            elif not self.worker.stopped:
                statuses = {r.status for r in self.report.rows}
                if statuses & {"failed", "damaged"}:
                    self.last_status = "failed"
                elif statuses != {"completed"}:
                    self.last_status = "cancelled"
            prefix = {"failed": "失败 · ", "cancelled": "已取消 · "}.get(self.last_status, "显示 · ")
            self.status.report(lambda: tr(prefix) + str(self.path))
            self.display(self.worker.task)
        elif self.worker.stopped:
            self.status.report("已取消，已写入的任务可重开 · {0}", self.worker.path)
        if self.worker.error:
            self.last_status = "failed"
            self.status.report("操作失败 · {0}", partial(translate_error, self.worker.error))
        self.busy(False)

    def replay_caption(self):
        job = self.batch.study
        note = tr("仅缓存最近 4 条，关闭或切换前可导出统计。")
        if self.worker.changed:
            note = tr("无法原样复算，环境不同 · ") + ", ".join(self.worker.changed)
        gpu = isinstance(self.batch, CudaBatch)
        width = GROUP_SIZE if gpu else job.workers
        device = tr("CUDA 每组最多 {0} 条", width) if gpu else tr("CPU 最多 {0} 进程", width)
        self.replay_info.setText(
            tr(
                "已载入　{0} 条，{1} 组 · {2} 模 · {3:g} ps · {4}　{5}",
                job.tasks, ceil(job.tasks / width), 2 * self.batch.radius + 1, self.batch.step * 1e12, device, note))

    def release_results(self):
        self.worker.batch = self.worker.report = None
        self.batch = self.record = self.report = None
        self.show_trajectory(False)
        self.overview.clear()
        self.comparison.view.clear()

    def reject(self):
        if self.workspace:
            self.workspace.close_page(self)
            return
        if self.queue.busy(self):
            self.closing = True
            self.stop()
        else:
            super().reject()

    def display(self, selected=None, *, translating=False):
        report = self.report
        self.suggest.setVisible(report.spatial)
        self.copy_counts.setVisible(report.distribution is not None)
        layer = self.layer.currentData() if translating else None
        self.layer.blockSignals(True)
        self.layer.clear()
        if report.spatial:
            for caption, metric in LAYERS.items():
                if self.suggest.isChecked() or metric != "candidate":
                    self.layer.addItem(tr(caption), metric)
        else:
            self.layer.addItem(tr("频率"), "frequency")
            self.layer.addItem(tr("累计比例"), "cumulative")
        if layer is not None:
            self.layer.setCurrentIndex(self.layer.findData(layer))
        self.layer.blockSignals(False)
        self.layer.setProperty("helpOptions", [self.layer.itemData(i) for i in range(self.layer.count())])
        bind(self.summary, "study.map" if report.spatial else "distribution")
        self.review_panel.setVisible(report.spatial)
        totals = Counter(row.status for row in report.rows)
        text = tr("已读 E04　") if report.spatial else tr("已读 E03　")
        text += "CUDA　" if isinstance(self.batch, CudaBatch) else "CPU　"
        if self.batch is not None:
            text += tr("本次会话　")
        text += "　".join(f"{tr(STATUS[key])} {n}" for key, n in totals.items())
        if report.spatial:
            counts = audit(report)
            text += (tr("　未判定 {0} · 候选供探索，请结合时序复核", counts['undecided']) if self.suggest.isChecked()
                     else tr("　盲审 · 已隐藏论文和程序建议"))
        elif report.distribution:
            d = report.distribution
            text += (tr(
                " / {0}　众数 {1}　单峰 {2}/{3}，95% 区间 {4:.1%}–{5:.1%}　与图估读 D = {6:.3f}（描述）",
                len(report.rows), ', '.join(map(str, d.mode)), d.counts[1], d.samples, d.interval[0], d.interval[1], d.distance))
        elif self.batch is not None:
            text += tr("　完成复算后显示峰区分布")
        else:
            text += tr("　无可统计样本，或含重复种子及其他输入")
        has_overview = report.spatial or report.distribution is not None
        for item in (self.overview, self.layer, self.legend, self.reset_overview):
            item.setVisible(has_overview)
        self.summary.setText(text)
        self.table.blockSignals(True)
        if not translating:
            self.table.clear()
            self.table.setCurrentCell(-1, -1)
        headings = [tr("编号"), tr("种子"), tr("状态"), tr("峰区"), tr("缓存/采样") if self.batch else tr("留存/采样")]
        if report.spatial:
            headings += ["Δ", "X", tr("候选"), tr("论文"), tr("人工")]
        self.table.setColumnCount(len(headings))
        self.table.setHorizontalHeaderLabels(headings)
        self.table.setRowCount(len(report.rows))
        for row in report.rows:
            frames = row.stored
            if self.batch and self.batch.record(row.index) is not None:
                frames = row.samples
            values = [row.index+1, row.seed, tr(STATUS[row.status]),
                      row.diagnosis.peaks if row.diagnosis else None, f"{frames}/{row.samples}"]
            if report.spatial:
                values.extend([row.delta, row.x, row.diagnosis.candidate if row.diagnosis else None,
                               row.paper, row.human])
            for col, value in enumerate(values):
                item = W.QTableWidgetItem("—" if value is None else str(value))
                item.setToolTip(translate_error(row.message))
                self.table.setItem(row.index, col, item)
        self.table.resizeColumnsToContents()
        for col in range(len(headings)):
            self.table.setColumnWidth(col, self.table.columnWidth(col)+10)
        self.table.blockSignals(False)
        self.redraw()
        if translating:
            if self.record is not None:
                self.show_frame(self.slider.value())
            elif selected >= 0:
                manual = self.manual.currentText()
                self.select_row(selected)
                self.manual.setCurrentText(manual)
            return
        if selected is None:
            selected = next((r.index for r in report.rows if r.diagnosis and
                             (self.batch is None or self.batch.record(r.index) is not None)), 0)
        self.table.selectRow(selected)

    def reset_chart(self):
        self.overview.autoRange()
        self.comparison.reset()
        if self.report and not self.report.spatial and self.report.distribution:
            self.overview.setXRange(-.6, len(self.report.distribution.counts)-.4, padding=0)
            if self.layer.currentData() == "cumulative":
                self.overview.setYRange(0, 1, padding=.045)
                if not self.link_axes.isChecked():
                    self.comparison.view.setYRange(0, 1, padding=.045)

    def redraw(self):
        if self.report is None:
            return
        plot = self.overview
        plot.clear()
        self.comparison.view.clear()
        self.comparison.hide()
        self.link_axes.hide()
        self.legend.clear()
        bind(self.legend, self.layer.currentData())
        self.legend.setProperty("helpLegend", self.report.spatial)
        if not self.report.spatial:
            plot_topics(plot, "peaks", self.layer.currentData(), "distribution", self.layer.currentData())
            plot.setTitle(tr("末帧半高峰区 · 不判定孤子稳定性"), color="#28455c")
            plot.setLabel("bottom", tr("峰区数"))
            label = "CDF" if self.layer.currentData() == "cumulative" else "P"
            plot.setLabel("left", label, color="#087970")
            plot.getAxis("left").resizeEvent()
            plot.getAxis("left").setTextPen("#087970")
            d = self.report.distribution
            if not d:
                return
            ref = np.pad(FIGURE_COUNTS, (0, len(d.counts)-len(FIGURE_COUNTS)))/1000
            x = np.arange(len(d.counts))
            self.link_axes.show()
            if self.layer.currentIndex() == 0:
                plot.addItem(pg.BarGraphItem(x=x-.19, height=d.counts/d.samples, width=.37,
                                             brush="#087970", pen=None))
                reference = pg.BarGraphItem(x=x+.19, height=ref, width=.37, brush="#ab7448", pen=None)
                plot.addItem(reference)
            else:
                edges = np.repeat(np.arange(len(x)+1), 2)[1:-1]
                plot.plot(edges, np.repeat(d.cdf, 2), pen=pg.mkPen("#087970", width=2))
                reference = plot.plot(edges, np.repeat(np.cumsum(ref), 2),
                                      pen=pg.mkPen("#ab7448", width=2, style=Qt.Qt.DashLine))
            self.comparison.compare(reference, label, "#ab7448",
                                    linked=self.link_axes.isChecked())
            self.legend.setText(tr("青色为本次，棕色为图 1(b) 估读"))
            self.reset_chart()
            return
        plot.setTitle(tr("相同制备态 · 点击工作点查看轨迹"), color="#28455c")
        plot_topics(plot, "delta", "norm.power", "study.map")
        plot.setLabel("bottom", tr("归一化失谐 Δ"))
        plot.setLabel("left", tr("归一化驱动强度 X"))
        key = self.layer.currentData()
        points = []
        for row in self.report.rows:
            if row.delta is None:
                continue
            value = row.human if key == "human" else getattr(row.diagnosis, key, None)
            if value is not None and key in ("width_s", "energy_j", "bandwidth_hz"):
                value *= 1e-12 if key == "bandwidth_hz" else 1e12
            points.append((row, value))
        values = [v for r, v in points if v is not None]
        categories = key in ("candidate", "human")
        if categories:
            self.legend.setText(tr("灰 ?  ·  蓝 CW  ·  绿 SMI  ·  橙 UMI  ·  红 UCS  ·  紫 SCS"))
        elif values:
            lo, hi = min(values), max(values)
            self.legend.setText(tr("浅 → 深　{0:.4g} 至 {1:.4g}　× 缺值", lo, hi))
        spots = []
        for row, v in points:
            if v is None:
                color = "#a4acb2"
            elif categories:
                color = COLORS[LABELS.index(v)]
            else:
                f = (v-lo)/(hi-lo) if hi > lo else .5
                color = (int(195-190*f), int(230-144*f), int(224-144*f))
            spots.append(dict(pos=(row.delta, row.x), data=row.index, brush=color,
                              symbol="x" if v is None else "s"))
        scatter = pg.ScatterPlotItem(size=14 if len(spots) < 300 else 6, pen=None)
        scatter.addPoints(spots)
        scatter.sigClicked.connect(self.point_clicked)
        plot.addItem(scatter)
        plot.autoRange()

    def point_clicked(self, item, points, event):
        self.table.selectRow(points[0].data())

    def show_trajectory(self, visible):
        from .analysis_ui import release_analysis
        self.empty.setVisible(not visible)
        self.trajectory.setVisible(visible)
        self.energy.setVisible(visible)
        self.fields.setVisible(visible)
        if not visible:
            release_analysis(self)
            self.playback.set_frames(0)
            self.slider.setEnabled(False)
            self.fields.clear()
            self.energy.clear()
            self.marker = None

    def select_row(self, index, column=None, previous=None, previous_column=None):
        if previous == index and index >= 0:
            return
        self.record = None
        self.review_button.setEnabled(False)
        self.show_trajectory(False)
        if index < 0:
            self.frame.clear()
            return
        row = self.report.rows[index]
        title = tr("编号 {0}   ·   种子 {1}", index + 1, row.seed)
        if self.report.spatial and row.delta is not None:
            title += f"   ·   Δ = {row.delta:g}，X = {row.x:g}"
        self.empty_title.setText(title)
        self.empty_detail.setText(tr(STATUS[row.status])+"　"+translate_error(row.message))
        self.manual.setCurrentText(row.human or "?")
        if self.batch is not None:
            r = self.batch.record(index)
            if r is None:
                if self.worker.changed:
                    self.empty_detail.setText(tr("请核对清单中的运行环境，恢复原环境后重开。"))
                    self.frame.setText(tr("环境有差异，已停用复算。"))
                    return
                action = (tr("从同一初态制备 200 ns，再跳到选中的工作点。")
                          if self.report.spatial else tr("从选中种子重新生成初态，执行扫频和停扫演化。"))
                self.empty_detail.setText(
                    tr("清单只保存输入。上方新建选项不影响复算。\n\n复算选中\n{0}\n\n整批复算\n清空本次会话的统计，按原顺序重算全部任务。", action))
                self.frame.setText(tr("点击“复算选中”重建该轨迹，已有统计不会重复计数。"))
                return
        elif not row.stored:
            self.frame.setText(tr(STATUS[row.status])+"　"+translate_error(row.message))
            return
        else:
            try:
                if self.loaded_manifest is not None and manifest_snapshot(self.path) != self.loaded_manifest:
                    raise ValueError(tr("批次输入已更改，请重新打开"))
                r = read_record(self.path, index)
            except (ValueError, OSError, KeyError) as error:
                self.frame.setText(translate_error(error))
                return
        self.record = r
        self.show_trajectory(True)
        self.review_button.setEnabled(row.status == "completed")
        self.energy.plot(r.time*1e6, r.energy*1e12, pen=pg.mkPen("#087970", width=1.5))
        self.marker = pg.InfiniteLine(pen="#ae6a39")
        self.energy.addItem(self.marker)
        self.energy.enableAutoRange()
        self.playback.set_frames(len(r.indices), len(r.indices)-1)
        self.slider.setEnabled(True)
        self.show_frame(len(r.indices)-1)

    def present_frame(self):
        self.fields.present()
        self.energy.viewport().repaint()
        self.frame.repaint()

    def show_frame(self, frame):
        if self.record is None:
            return
        r = self.record
        i = r.indices[frame]
        a = r.fields[frame]
        pulse = self.fields.draw(r.project, a, r.time[i], r.project.normalized)
        self.marker.setValue(r.time[i]*1e6)
        width = tr("无") if pulse.fwhm_s is None else f"{pulse.fwhm_s*1e15:.3g} fs"
        self.frame.setText(tr(
            "样本 {0}  ·  {1:.5g} µs  ·  半高峰区 {2}  ·  {3:.4g} W  ·  半高宽 {4}",
            i + 1, r.time[i] * 1000000.0, pulse.count, pulse.peak_w, width))

    def save_review(self):
        self.playback.pause()
        index = self.table.currentRow()
        value = self.manual.currentText()
        try:
            check_output_path(self.path)
            if self.batch is None:
                review(self.path, index, value, expected=self.report.archive_identity)
            else:
                self.batch.review(index, value)
            self.report.rows[index] = replace(self.report.rows[index], human=value)
            self.table.item(index, self.table.columnCount()-1).setText(value)
            self.redraw()
            self.status.report("已追加人工复核 · 编号 {0}，{1}", index + 1, value)
        except (OSError, ValueError, KeyError, RuntimeError, MemoryError) as error:
            self.status.report(partial(translate_error, str(error)))

    def export_csv(self):
        self.playback.pause()
        destination = Path(preferences.folder(self.preferences, "export")) / "tasks.csv"
        path, _ = W.QFileDialog.getSaveFileName(self, tr("逐条导出"), str(destination), "CSV (*.csv)")
        if path:
            try:
                check_output_path(path)
                export_tasks(path, self.report, self.batch)
                preferences.remember_folder(self.preferences, "export", path)
                self.status.report("已导出 · {0}", path)
            except (OSError, ValueError) as error:
                self.status.report(partial(translate_error, str(error)))

    def copy_distribution(self):
        distribution = self.report.distribution
        W.QApplication.clipboard().setText(str(distribution.counts.tolist()))
        self.status.report("已复制 {0}/{1} 条的频数，可粘贴至 E03 离线教程。", distribution.samples, len(self.report.rows))

    def save_chart(self):
        self.playback.pause()
        name, ok = W.QInputDialog.getText(self, tr("批次图表"), tr("原批次内的新目录名"))
        if not ok:
            return
        try:
            if not name.strip() or Path(name).name != name:
                raise ValueError(tr("请输入单个新目录名"))
            dest = self.path/name
            check_output_path(dest)
            source = next((k for k, v in LAYERS.items() if v == self.layer.currentData()), None)
            if source is None:
                source = ("频率", "累计比例")[self.layer.currentIndex()]
            export_chart_data(self.path, dest, self.report, source)
            with new_file(dest/"overview.png") as tmp:
                if not self.overview.grab().save(str(tmp), "PNG"):
                    raise OSError(tr("写入图像失败"))
            self.status.report("已保存图表、统计与输入索引 · {0}", dest)
        except (OSError, ValueError) as error:
            self.status.report(partial(translate_error, str(error)))
