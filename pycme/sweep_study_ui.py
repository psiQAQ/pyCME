"""Dedicated recovery and capture tabs sharing the desktop computation queue."""

from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from . import preferences
from .desktop import backend_selector, button, check_output_path, label
from .evolution import Evolution
from .fourier import reconstruct
from .lesson_ui import SWEEP_STUDIES
from .localization import StatusLabel, translate_widgets
from .menus import ButtonAction, command, language_menu
from .messages import tr, translate_error
from .normalized import scales
from .sweep import internal_holds
from .sweep_charts import TrialView
from .sweep_study import (_held_plan, _stability_input, StudyResult,
                          capture_plan, compare_capture, run_study)


class _Worker(Qt.QThread):
    progress = Qt.Signal(int, int)

    def run(self):
        self.error = ""
        self.result = None
        previous = -1

        def report(done, total):
            nonlocal previous
            value = int(done*1000/total)
            if value != previous:
                previous = value
                self.progress.emit(value, 1000)

        try:
            self.result = run_study(self.plan, backend=self.backend, workers=self.workers,
                                    progress=report, cancelled=self.isInterruptionRequested)
        except Exception as error:
            self.error = str(error) or type(error).__name__


def _spin(start, end, value):
    box = W.QSpinBox()
    box.setRange(start, end)
    box.setValue(value)
    return box


class SweepStudyPage(W.QWidget):
    def __init__(self, workspace, section):
        super().__init__(workspace)
        self.workspace = workspace
        self.section = section
        self.queue = workspace.queue
        self.worker = _Worker(self)
        self.stability = section == "sweep-stability"
        self.source_sample = None
        self.study = None
        self.unsaved = False
        self.last_status = "ready"
        self.build()
        self.menu()
        if workspace.last_document:
            self.backend.setCurrentIndex(self.backend.findData(workspace.last_document.backend.currentData()))
        translate_widgets(self)
        self.refresh_sources()

    def build(self):
        body = W.QVBoxLayout(self)
        top = W.QHBoxLayout()
        body.addLayout(top)
        top.addWidget(label(SWEEP_STUDIES[self.section], "title"))
        top.addStretch()
        self.open_button = button("打开研究", lambda: self.choose("open"))
        self.save_button = button("另存研究", lambda: self.choose("save"))
        self.export_button = button("导出读数 CSV", lambda: self.choose("csv"))
        self.pair = button("配对比较", lambda: self.choose("pair"))
        self.pair.setVisible(not self.stability)
        self.guide_button = button("离线教程", self.open_guide)
        for item in (self.open_button, self.save_button, self.export_button, self.pair, self.guide_button):
            top.addWidget(item)
        main = W.QHBoxLayout()
        body.addLayout(main, 1)
        controls = W.QFrame()
        controls.setObjectName("panel")
        controls.setFixedWidth(296)
        main.addWidget(controls)
        left = W.QVBoxLayout(controls)
        self.inputs = W.QWidget()
        layout = W.QVBoxLayout(self.inputs)
        layout.setContentsMargins(0, 0, 0, 0)
        left.addWidget(self.inputs)
        layout.addWidget(label("来源工程", "group"))
        self.source = W.QComboBox()
        self.source.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
        layout.addWidget(self.source)
        self.visit = button("查看来源工程", self.visit_source)
        layout.addWidget(self.visit)
        self.note = label("从上次计算的稳定窗取一帧，保持泵和失谐。未计算的修改不会带入。" if self.stability else
                          "从当前输入重扫。分别检验起始噪声附近的扰动和一组独立初场。")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        layout.addWidget(label("研究参数", "group"))
        form = W.QFormLayout()
        layout.addLayout(form)
        self.frame = _spin(1, 1, 1)
        self.duration = _spin(15, 100, 30)
        self.start_seed = _spin(0, 2_147_483_647, 1000)
        self.count = _spin(1, 256, 64)
        if self.stability:
            form.addRow("单孤子帧", self.frame)
            form.addRow("续算时长 T", self.duration)
        else:
            form.addRow("首个独立种子", self.start_seed)
            form.addRow("独立种子数量", self.count)
        self.levels = W.QLineEdit("1e-6, 1e-4, 1e-2")
        self.levels.setToolTip("相对复场范数，逗号分隔，按升序填写。每级包含振幅、相位、宽带噪声的正负扰动。")
        form.addRow("扰动 ε", self.levels)
        self.backend = backend_selector()
        if self.backend.count() > 1:
            form.addRow("计算后端", self.backend)
        self.workers = W.QComboBox()
        for n in (1, 2, 4):
            self.workers.addItem(str(n), n)
        self.workers.setCurrentIndex(1)
        form.addRow("CPU 进程", self.workers)
        self.budget = label("")
        self.budget.setWordWrap(True)
        layout.addWidget(self.budget)
        left.addStretch()
        self.progress_bar = W.QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        left.addWidget(self.progress_bar)
        actions = W.QHBoxLayout()
        self.run_button = button("运行研究", self.start)
        self.run_button.setObjectName("primary")
        self.stop_button = button("取消", self.stop)
        actions.addWidget(self.run_button, 1)
        actions.addWidget(self.stop_button)
        left.addLayout(actions)
        self.view = TrialView(self.stability)
        main.addWidget(self.view, 1)
        footer = W.QHBoxLayout()
        body.addLayout(footer)
        self.status = StatusLabel()
        self.status.setWordWrap(True)
        footer.addWidget(self.status, 1)
        self.open_input = button("打开选中输入", lambda: self.inspect(False))
        self.replay = button("复算选中", lambda: self.inspect(True))
        footer.addWidget(self.open_input)
        footer.addWidget(self.replay)
        self.source.currentIndexChanged.connect(self.source_changed)
        for box in (self.frame, self.duration, self.start_seed, self.count):
            box.valueChanged.connect(self.validate)
        self.levels.textChanged.connect(self.validate)
        self.backend.currentIndexChanged.connect(self.validate)
        self.workers.currentIndexChanged.connect(self.validate)

    def menu(self):
        host = self.workspace
        self.bar = bar = W.QMenuBar(self)
        self.layout().setMenuBar(bar)
        file = bar.addMenu("文件")
        new = command(file, "新建工程", host.create_dialog, "Ctrl+N")
        project = command(file, "打开项目", host.open_dialog)
        ButtonAction(file, "打开研究", self.open_button, "Ctrl+O")
        ButtonAction(file, "另存研究", self.save_button, "Ctrl+Shift+S")
        ButtonAction(file, "导出读数 CSV", self.export_button)
        command(file, "关闭标签页", host.close_current, "Ctrl+W")
        command(file, "退出", host.close, "Ctrl+Q")
        simulation = bar.addMenu("仿真")
        ButtonAction(simulation, "运行研究", self.run_button, "F5")
        ButtonAction(simulation, "取消", self.stop_button, "Shift+F5")
        ButtonAction(simulation, "复算选中", self.replay)
        host.add_research_menu(self, simulation)
        self.document_actions.update({new: "新建工程", project: "打开项目"})
        settings = bar.addMenu("设置")
        language_menu(settings, host)
        settings.addAction(host.hover_action)
        command(settings, "全局偏好…", host.show_preferences, "Ctrl+,")
        help_menu = bar.addMenu("帮助")
        command(help_menu, "离线教程", self.open_guide, "F1")

    def guide_section(self):
        return "run-" + self.section

    def open_guide(self):
        self.workspace.open_guide(section=self.guide_section())

    def translate_results(self):
        self.view.display(self.study, self.view.other)
        if not self.queue.busy(self):
            self.refresh_sources()

    def refresh_sources(self, *, archive=False):
        if self.queue.busy(self):
            return
        selected = 0 if archive else self.source.currentData()
        if self.stability and selected != 0:
            candidates = [doc.serial for doc in self.workspace.documents
                          if isinstance(doc.hold, Evolution) and doc.hold.report.captured]
            if candidates and selected not in candidates:
                selected = candidates[-1]
        with Qt.QSignalBlocker(self.source):
            self.source.clear()
            if self.study:
                self.source.addItem(tr("本次研究的输入"), 0)
            for doc in self.workspace.documents:
                if doc.editor.knots or (self.stability and isinstance(doc.hold, Evolution)):
                    self.source.addItem(f"{doc.serial}  {doc.filename.caption}", doc.serial)
            index = self.source.findData(selected)
            if index < 0 and self.workspace.last_document:
                index = self.source.findData(self.workspace.last_document.serial)
            self.source.setCurrentIndex(max(index, 0))
        self.source_changed()

    def document(self):
        return next((doc for doc in self.workspace.documents if doc.serial == self.source.currentData()), None)

    def visit_source(self):
        doc = self.document()
        if doc is not None:
            self.workspace.tabs.setCurrentWidget(doc)
        elif self.source.currentData() == 0 and self.study:
            self.workspace.add_document(self.study.plan.source, title="孤子形成与消失")
        else:
            self.workspace.open_lesson("soliton_sweep")

    def source_changed(self):
        doc = self.document()
        self.visit.setText(tr("查看来源工程" if doc or self.study else "打开完整扫频示例"))
        if self.stability:
            sample = None
            with Qt.QSignalBlocker(self.frame):
                if doc and isinstance(doc.hold, Evolution) and doc.hold.report.captured:
                    single = doc.hold.report.stages[3]
                    i = doc.sample_slider.value()
                    sample = (doc.serial, i)
                    self.frame.setRange(single.first+1, single.last+1)
                    if sample != self.source_sample:
                        self.frame.setValue(i+1 if single.first <= i <= single.last else single.frame+1)
                elif self.source.currentData() == 0:
                    i = self.study.plan.frame+1
                    self.frame.setRange(i, i)
                else:
                    self.frame.setRange(1, 1)
            self.source_sample = sample
        self.validate()

    def make_plan(self):
        levels = tuple(float(x.strip()) for x in self.levels.text().replace("，", ",").split(","))
        if self.source.currentData() == 0 and self.study:
            previous = self.study.plan
            if self.stability:
                return _held_plan(previous.source, previous.frame, previous.base.initial,
                                  self.duration.value(), levels)
            project = previous.source
        else:
            doc = self.document()
            if not doc:
                raise ValueError(tr("请先打开完整扫频示例。"))
            if self.stability:
                if not isinstance(doc.hold, Evolution) or not doc.hold.report.captured:
                    raise ValueError(tr("请在来源页按 F5，等待检出稳定单孤子后返回。"))
                return _stability_input(doc.project, doc.result, doc.hold.report.stages[3], self.frame.value()-1,
                                        levels, self.duration.value())
            project = doc.editor.snapshot()
        return capture_plan(project, levels=levels, first_seed=self.start_seed.value(), count=self.count.value())

    def validate(self):
        busy = self.queue.busy(self)
        self.stop_button.setEnabled(busy)
        self.inputs.setEnabled(not busy)
        self.open_button.setEnabled(not busy)
        self.save_button.setEnabled(bool(self.study) and not busy)
        self.pair.setEnabled(bool(self.study) and not busy)
        self.export_button.setEnabled(bool(self.study) and not busy)
        for item in (self.open_input, self.replay):
            item.setEnabled(bool(self.study and self.study.rows) and not busy)
        self.workers.setEnabled(self.backend.currentData() == "cpu")
        self.run_button.setEnabled(False)
        if busy:
            return
        try:
            plan = self.make_plan()
            budget = plan.budget(self.backend.currentData(), self.workers.currentData())
            self.budget.setText(tr("{0} 条轨迹，每组最多 {1} 条\n内存约 {2:.0f} MiB，显存约 {3:.0f} MiB\n研究记录约 {4:.1f} MiB",
                                   budget["trials"], budget["width"], budget["ram"]/2**20,
                                   budget["device"]/2**20, budget["archive"]/2**20))
            self.run_button.setEnabled(True)
            if self.study is None:
                self.preview(plan)
        except (ValueError, ArithmeticError, RuntimeError, OSError, MemoryError) as error:
            self.budget.setText(translate_error(str(error)))
            if self.study is None:
                self.preview(None)

    def preview(self, plan):
        view = self.view
        view.table.hide()
        view.key.setText(tr("每个幅度均做正负扰动。固定驱动下检查最后 10 个 T 的单孤子和复场误差。"
                            if self.stability else "每个幅度均做正负扰动。独立种子另计，检查中途的稳定单孤子和全部五段。"))
        view.summary.setText(tr("复场的相对扰动分为振幅、相位和全带宽复噪声三类。未扰动轨迹单独作为对照。"))
        chart = view.plot
        chart.clear()
        source = self.document()
        project = plan.base if plan else (source.preview if source else None)
        if project and (project.model.g0 <= 0 or project.model.kappa[project.model.pump_index] <= 0):
            project = None
        if project and plan is None and len(internal_holds(project)) != 4:
            chart.hide()
            view.summary.setText(translate_error("select a pumped sweep with four interior holds"))
            return
        chart.setVisible(project is not None)
        if project is None:
            view.summary.setText(self.budget.text() if source else tr("请先打开完整扫频示例。"))
            return
        chart.setLogMode(y=False)
        chart.getAxis("left").setTicks(None)
        rate, factor = scales(project.model)
        if self.stability and plan:
            _, field = reconstruct(plan.base.model, plan.base.initial, size=max(1024, len(plan.base.initial)))
            x = (np.arange(len(field))-len(field)//2)/len(field)
            y = np.fft.fftshift(abs(field*factor)**2)
            chart.setLabel("bottom", "θ/2π", color="#294965")
            chart.setLabel("left", "|u|²", color="#294965")
        else:
            if self.stability:
                view.summary.setText(tr("请在来源页按 F5，等待检出稳定单孤子后返回。"))
                view.key.setText(tr("这里显示输入的扫频路径。阴影是待检验的驻留段。"))
                a, b = internal_holds(project)[3]
                chart.addItem(pg.LinearRegionItem((a*rate, b*rate), movable=False, brush="#08797024"))
            points = (*project.scan.points(project.model.detuning),
                      (project.time_s[-1], project.scan.end_rad_s))
            x, y = np.asarray(points).T
            x, y = x*rate, y/rate
            chart.setLabel("bottom", "T", color="#294965")
            chart.setLabel("left", "α", color="#294965")
        chart.plot(x, y, pen=pg.mkPen("#087970", width=2))
        chart.enableAutoRange()

    def start(self):
        if self.queue.busy(self):
            return
        try:
            plan = self.make_plan()
            backend = self.backend.currentData()
            workers = self.workers.currentData()
            plan.budget(backend, workers)
            if self.unsaved and not self.confirm_discard():
                return
            self.worker.plan = plan
            self.worker.backend = backend
            self.worker.workers = workers
            self.progress_bar.setValue(0)
            self.queue.submit(self, self.worker.progress)
        except (ValueError, ArithmeticError, RuntimeError, OSError, MemoryError) as error:
            self.task_failed(str(error))

    def begin(self):
        self.validate()
        self.status.report("正在运行研究，已完成的试验将在停止后保留。")

    def progress(self, done, total):
        self.progress_bar.setValue(done)
        if done == total:
            self.status.report("正在检查末窗和各阶段判据…")

    def queued(self, position):
        self.validate()
        self.status.report("排队中 · 第 {0} 项", position)

    def stop(self):
        self.stop_button.setEnabled(False)
        self.status.report("正在停止，等待当前计算返回…")
        self.queue.cancel(self)

    def withdrawn(self):
        self.last_status = "withdrawn"
        self.status.report("已撤回，未启动计算。")
        self.validate()

    def task_failed(self, message):
        self.last_status = "failed"
        self.status.report("运行失败    {0}", translate_error(message))
        self.validate()

    def finish(self):
        if self.worker.result is None:
            self.task_failed(self.worker.error)
            return
        self.display(self.worker.result, saved=False)
        self.worker.result = None

    def display(self, study, *, saved):
        self.study = study
        self.unsaved = not saved
        self.last_status = study.status
        self.view.plot.show()
        self.view.table.show()
        self.view.plot.setLogMode(y=self.stability)
        self.view.display(study)
        if saved:
            plan = study.plan
            self.levels.setText(", ".join(str(e) for e in plan.levels))
            if self.stability:
                self.duration.setValue(round(plan.duration))
            else:
                self.start_seed.setValue(plan.first_seed)
                self.count.setValue(plan.count)
            self.backend.setCurrentIndex(self.backend.findData(study.backend))
        self.refresh_sources(archive=True)
        self.progress_bar.setValue(round(1000*len(study.rows)/len(study.plan.cases)))
        if study.error:
            self.status.report("运行失败    {0}", translate_error(study.error))
        elif study.status == "cancelled":
            self.status.report("已取消。保留 {0}/{1} 条试验记录。", len(study.rows), len(study.plan.cases))
        else:
            self.status.report("已记录 {0}/{1} 条试验，选中一行可在新页复算。", len(study.rows), len(study.plan.cases))
        self.workspace.label_page(self)

    def confirm_discard(self):
        box = W.QMessageBox
        choice = box.question(self, tr(SWEEP_STUDIES[self.section]), tr("另存本次研究记录吗？"),
                              box.Save | box.Discard | box.Cancel, box.Cancel)
        return choice == box.Discard or (choice == box.Save and self.choose("save"))

    def choose(self, action):
        if self.queue.busy(self):
            return False
        key = "open" if action in ("open", "pair") else "export"
        directory = preferences.folder(self.workspace.preferences, key)
        kind = "CSV (*.csv)" if action == "csv" else "pyCME (*.json)"
        if key == "open":
            path, _ = W.QFileDialog.getOpenFileName(self, tr("打开研究"), directory, kind)
        else:
            path, _ = W.QFileDialog.getSaveFileName(self, tr("保存到新文件"), directory, kind,
                                                    options=W.QFileDialog.DontConfirmOverwrite)
        if not path:
            return False
        try:
            if not self.transfer(action, path):
                return False
            preferences.remember_folder(self.workspace.preferences, key, path)
            return True
        except (ValueError, ArithmeticError, RuntimeError, OSError, RecursionError, TypeError) as error:
            self.status.report("操作失败    {0}", translate_error(str(error)))
            return False

    def transfer(self, action, path):
        if self.queue.busy(self):
            return False
        if action in ("open", "pair"):
            read = StudyResult.load(path)
            if "sweep-"+read.plan.kind != self.section:
                raise ValueError(tr("请在对应的研究页打开这份记录。"))
            if action == "pair":
                compare_capture(self.study, read)
                compare_capture(self.study, read, group="local")
                self.view.display(self.study, read)
                self.status.report("绿色圆点为本次，蓝色三角为对照 · {0}", Path(path).name)
            else:
                if self.unsaved and not self.confirm_discard():
                    return False
                self.display(read, saved=True)
        else:
            check_output_path(path)
            if action == "save":
                self.study.save(path)
                self.unsaved = False
                self.workspace.label_page(self)
            elif action == "csv":
                self.study.export(path)
            else:
                raise ValueError("unknown study file command")
            self.status.report("已保存    {0}", path)
        return True

    def inspect(self, run):
        i = self.view.table.currentRow()
        if self.study is None or i < 0 or self.queue.busy(self):
            return
        project = self.study.project(i)
        doc = self.workspace.add_document(project, title=f"{self.section} · #{i+1}")
        if doc is None:
            return
        doc.basic_lesson = self.section
        backend = doc.backend.findData(self.study.backend)
        if backend < 0:
            doc.message.report("请明确选择可用的计算后端。")
            return
        doc.backend.setCurrentIndex(backend)
        if run:
            doc.start()

    def release_results(self):
        self.study = None
        self.view.study = self.view.other = None
