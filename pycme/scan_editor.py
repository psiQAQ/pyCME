"""Independent, sparse drive paths on a shared time axis."""
from dataclasses import replace
import math

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtGui as G, QtWidgets as W

from .controls import Selector
from .messages import diagnostic, tr, translate_error
from .path_io import load_paths, save_paths
from .plot_axes import PlotWidget, RightAxis
from .pumps import Node, Program, Pump
from .sampling import Sampling, same_tick, snap_times


COLORS = ("#096c73", "#aa491d", "#435fa4", "#85458b", "#477436", "#b42c51", "#407497")
ALIGNMENTS = {
    "green": ("#def4e6", "命中采样点"),
    "blue": ("#dfedff", "命中积分步，错过采样点"),
    "red": ("#ffe3e1", "未命中整步或采样点"),
}


def sampling_text(grid, scale, normalized):
    unit = "T" if normalized else "μs"
    frequency = (f"{grid.frequency/scale:.7g} / T" if normalized
                 else f"{grid.frequency:.7g} Hz")
    step_count = grid.steps if grid.steps is not None else tr("自适应")
    text = tr("积分步数 {0}    输出 {1} 帧", step_count, grid.count)
    text += tr("\n采样间隔 {0}    频率 {1}", f"{grid.interval*scale:.7g} {unit}", frequency)
    last = grid.interval*(grid.count-1)
    text += tr("\n计划终点 {0}    积分终点 {1}", f"{grid.end*scale:.8g}", f"{grid.finish*scale:.8g} {unit}")
    if not same_tick(grid.finish, last):
        text += tr("\n末帧 {0}，积分末态另存", f"{last*scale:.8g} {unit}")
    return text


def choice(options):
    box = Selector()
    for key, name in options:
        box.addItem(tr(name), key)
    return box


def button(name, slot):
    b = W.QPushButton(tr(name))
    b.setAutoDefault(False)
    b.clicked.connect(slot)
    return b


def line(*widgets):
    layout = W.QHBoxLayout()
    layout.setSpacing(6)
    for widget in widgets:
        if widget is None:
            layout.addStretch()
        elif isinstance(widget, str):
            layout.addWidget(W.QLabel(tr(widget)))
        elif isinstance(widget, W.QLayout):
            layout.addLayout(widget)
        else:
            layout.addWidget(widget)
    return layout


class SparseCell(W.QStyledItemDelegate):
    """An interpolated hint paints in the blank cell but is never editor input."""
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        # Selection must never turn a missed or aligned node into a blue row.
        if option.state & W.QStyle.State_Selected:
            option.state &= ~W.QStyle.State_Selected
            option.font.setBold(True)
        value = index.data(Qt.Qt.UserRole)
        if value:
            option.text = value
            option.font.setItalic(True)
            option.palette.setColor(G.QPalette.Text, G.QColor("#66798b"))


class ScanDialog(W.QDialog):
    TIME, DELTA, D_MODE, POWER, P_MODE, LOCAL, SHIFT, SNAP = range(8)

    def __init__(self, parent, project, *, next_key=1, selected=(), current_key=None):
        super().__init__(parent)
        self.setWindowTitle(tr("输入光与扫频路径"))
        self.resize(1070, 790)
        self.base = project.as_path()
        self.normalized = project.normalized
        self.program = self.base.program
        self.pumps = self.program.pumps
        self.next_key = max(next_key, max(p.key for p in self.pumps)+1)
        self.current = next((i for i,p in enumerate(self.pumps) if p.key == current_key), 0)
        self.selected = set(selected)
        self.grid = self.base.sampling
        self.mode_limits = int(project.model.mu[0]), int(project.model.mu[-1])
        self.realized = self.base.realized
        self.build()
        self.units()
        self.refresh(0)

    def build(self):
        layout = W.QVBoxLayout(self)
        self.count, self.number = W.QLabel(), W.QLabel()
        self.add_pump = button("+", self.add)
        self.delete_pump = button("−", self.drop)
        self.previous = button("‹", lambda: self.switch(-1))
        self.next = button("›", lambda: self.switch(1))
        for b, title in ((self.add_pump, "添加输入光"), (self.delete_pump, "删除当前输入光"),
                         (self.previous, "上一束"), (self.next, "下一束")):
            b.setFixedSize(34, 28)
            b.setStyleSheet("padding: 0; font-size: 17px; font-weight: bold")
            b.setToolTip(tr(title))
            b.setAccessibleName(tr(title))
        self.mode = W.QSpinBox()
        self.norm_mode = W.QSpinBox()
        for control in (self.mode, self.norm_mode):
            control.setRange(*self.mode_limits)
            control.setKeyboardTracking(False)
        self.mode.valueChanged.connect(lambda mu: self.modify(mu=mu))
        self.norm_mode.valueChanged.connect(self.change_reference)
        self.reference = choice((("cold", "冷腔谐振"), ("grid", "等间隔网格")))
        self.reference.currentIndexChanged.connect(lambda: self.modify(reference=self.reference.currentData()))
        self.lock = choice((("cold", "冷腔失谐"), ("laser", "激光频率") if self.base.physical
                            else ("grid", "网格频差")))
        self.lock.currentIndexChanged.connect(self.relock)
        layout.addLayout(line("输入光总数", self.delete_pump, self.count, self.add_pump, None,
                              "编辑第", self.previous, self.number, self.next, None,
                              "注入梳齿 μ", self.mode, None, "归一化参考 μ", self.norm_mode))
        self.phase = W.QLineEdit()
        self.phase.setMaximumWidth(138)
        self.phase.editingFinished.connect(self.set_phase)
        self.phase_mode = choice((("fixed", "固定相位"), ("locked", "随机后锁定"), ("random", "每次运行随机")))
        self.phase_mode.currentIndexChanged.connect(self.choose_phase)
        self.draw = button("重抽", lambda: self.replace_pump(self.pump.redraw()))
        layout.addLayout(line("显示失谐参照", self.reference, None, "锁定", self.lock, None,
                              self.phase_mode, "2π ×", self.phase, self.draw))
        self.step = W.QLineEdit()
        self.stride = W.QLineEdit()
        self.step_label = W.QLabel()
        self.step.setMaximumWidth(123)
        self.stride.setMaximumWidth(84)
        self.step.textChanged.connect(self.update_sampling)
        self.stride.textChanged.connect(self.update_sampling)
        self.stride_label = W.QLabel(tr("每 K 步采样"))
        for w in (self.stride, self.stride_label):
            w.setVisible(self.grid.step is not None)
        self.timing = W.QLabel()
        self.timing.setWordWrap(True)
        self.timing.setObjectName("muted")
        sampling = W.QGroupBox(tr("积分设置与采样"))
        row = line(self.step_label, self.step, self.stride_label, self.stride, self.timing)
        row.setStretch(4, 1)
        sampling.setLayout(row)
        layout.addWidget(sampling)
        self.table = W.QTableWidget(0, 8)
        self.table.setItemDelegate(SparseCell(self.table))
        self.table.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(W.QAbstractItemView.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(132)
        self.table.itemChanged.connect(self.commit_cell)
        self.table.currentCellChanged.connect(self.update_buttons)
        self.table.setMouseTracking(True)
        note = W.QLabel(tr("灰色斜体是插值。两列独立到达各自的目标值，末值保持到全局终点。"))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.insert_button = button("插入节点", self.insert)
        self.append_button = button("追加节点", self.append)
        self.remove_button = button("删除节点", self.remove)
        self.snap_all = button("全部吸附到采样点", lambda: self.snap())
        self.import_button = button("导入路径", self.import_file)
        self.export_button = button("导出路径", self.export_file)
        controls = line(self.insert_button, self.append_button, self.remove_button, self.snap_all,
                        None, self.import_button, self.export_button)
        self.preview_mode = choice((("current", "当前输入光"), ("some", "组合"), ("all", "全部输入光")))
        self.preview_mode.currentIndexChanged.connect(self.preview)
        self.expand = W.QToolButton()
        self.expand.setCheckable(True)
        self.expand.setChecked(True)
        self.expand.setText(tr("选择输入光"))
        self.expand.setToolButtonStyle(Qt.Qt.ToolButtonTextBesideIcon)
        self.expand.toggled.connect(self.preview)
        self.selection = W.QScrollArea()
        self.selection.setWidgetResizable(True)
        self.selection.setFixedHeight(54)
        self.selection.setFrameStyle(W.QFrame.NoFrame)
        self.selection.setVerticalScrollBarPolicy(Qt.Qt.ScrollBarAlwaysOff)
        self.boxes = {}
        self.plot = PlotWidget(background="white", enableMenu=False)
        self.plot.setMinimumHeight(135)
        self.right = RightAxis(self.plot)
        self.plot.showGrid(x=True, y=True, alpha=.15)
        for side in ("bottom", "left"):
            self.plot.getAxis(side).enableAutoSIPrefix(False)
        self.detunings, self.powers = [], []
        self.plot.scene().sigMouseMoved.connect(self.inspect)
        self.readout = W.QLabel()
        self.readout.setWordWrap(True)
        self.readout.setTextInteractionFlags(Qt.Qt.TextSelectableByMouse)
        self.readout.setMaximumHeight(70)
        split = W.QSplitter(Qt.Qt.Vertical)
        top, bottom = W.QWidget(), W.QWidget()
        rows, preview = W.QVBoxLayout(top), W.QVBoxLayout(bottom)
        for section in (rows, preview):
            section.setContentsMargins(0, 0, 0, 0)
        rows.addWidget(self.table)
        rows.addLayout(controls)
        preview.addLayout(line(self.preview_mode, self.expand, None, "实线 · 失谐    虚线 · 输入功率"))
        preview.addWidget(self.selection)
        preview.addWidget(self.plot, 1)
        preview.addWidget(self.readout)
        split.addWidget(top)
        split.addWidget(bottom)
        split.setChildrenCollapsible(False)
        split.setSizes([260, 260])
        layout.addWidget(split, 1)
        self.error = W.QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet("color: #a73824")
        self.error.setTextFormat(Qt.Qt.PlainText)
        self.buttons = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
        self.ok = self.buttons.button(W.QDialogButtonBox.Ok)
        self.ok.setText(tr("应用"))
        self.buttons.button(W.QDialogButtonBox.Cancel).setText(tr("放弃修改"))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        for b in self.buttons.buttons():
            b.setAutoDefault(False)
        footer = line(self.error, self.buttons)
        footer.setStretch(0, 1)
        layout.addLayout(footer)

    @property
    def pump(self):
        return self.pumps[self.current]

    def units(self):
        rate = self.program.rate
        self.ts, self.ds, self.ps = ((rate, 1/rate, 1.) if self.normalized
                                     else (1e6, 1/(math.tau*1e6), 1e3))
        self.labels = ("T", "α", "X") if self.normalized else ("t / μs", "Δ/2π / MHz", "P / mW")
        self.table.setHorizontalHeaderLabels([self.labels[0], self.labels[1], tr("失谐到达"),
                                             self.labels[2], tr("功率到达"), tr("局部 α"),
                                             tr("模移 μ=MHz"), tr("对齐")])
        self.plot.setLabel("bottom", self.labels[0], color="#456078")
        self.plot.setLabel("left", self.labels[1], color="#456078")
        step = self.grid.step
        self.step_scale = rate if self.normalized else 1e12 if step else 1e6
        self.step_value = step or self.grid.interval
        self.step_label.setText(tr(("步长 ΔT" if self.normalized else "步长 / ps") if step
                                   else ("输出间隔 ΔT" if self.normalized else "输出间隔 / μs")))
        with Qt.QSignalBlocker(self.step), Qt.QSignalBlocker(self.stride):
            self.step.setText(format(self.step_value*self.step_scale, ".14g"))
            self.stride.setText(str(self.grid.every or 1))

    def refresh(self, row=None):
        self.error.clear()
        self.count.setText(str(len(self.pumps)))
        self.number.setText(str(self.current+1))
        self.previous.setEnabled(self.current > 0)
        self.next.setEnabled(self.current+1 < len(self.pumps))
        self.delete_pump.setEnabled(len(self.pumps) > 1)
        p = self.pump
        with Qt.QSignalBlocker(self.mode), Qt.QSignalBlocker(self.norm_mode):
            self.mode.setValue(p.mu)
            self.norm_mode.setValue(self.base.model.reference_mu)
        for box, value in ((self.lock,p.lock), (self.reference,p.reference), (self.phase_mode,p.phase_mode)):
            with Qt.QSignalBlocker(box):
                box.setCurrentIndex(box.findData(value))
        self.phase.setReadOnly(p.phase_mode != "fixed")
        self.draw.setEnabled(p.phase_mode == "locked")
        self.phase.setText(tr("运行时抽取") if p.phase_mode == "random" and not self.realized
                           else format((p.phase/math.tau) % 1, ".14g"))
        self.set_choices()
        if row is None:
            row = self.table.currentRow()
        self.populate(max(0, min(row, len(p.nodes)-1)))
        self.update_sampling()
        self.update_buttons()
        self.preview()

    def set_choices(self):
        if list(self.boxes) == [p.key for p in self.pumps]:
            return
        self.selected.intersection_update(p.key for p in self.pumps)
        self.boxes = {}
        content = W.QWidget()
        layout = W.QHBoxLayout(content)
        layout.setContentsMargins(2, 0, 2, 0)
        for i, p in enumerate(self.pumps):
            box = self.boxes[p.key] = W.QCheckBox(tr("输入光 {0}", i+1))
            box.setStyleSheet("color: " + COLORS[(p.key-1) % len(COLORS)])
            box.setChecked(p.key in self.selected)
            box.toggled.connect(self.preview)
            layout.addWidget(box)
        layout.addStretch()
        self.selection.setWidget(content)

    def populate(self, current):
        i = self.current
        shift = i == 0 and self.base.physical
        table = self.table
        with Qt.QSignalBlocker(table):
            table.clearContents()
            table.setRowCount(len(self.pump.nodes))
            table.setColumnHidden(self.SHIFT, not shift)
            for r, n in enumerate(self.pump.nodes):
                for c in range(self.SNAP+1):
                    item = W.QTableWidgetItem()
                    if c in (self.LOCAL, self.SNAP, self.D_MODE, self.P_MODE) or (c == self.TIME and not r):
                        item.setFlags(item.flags() & ~Qt.Qt.ItemIsEditable)
                    table.setItem(r, c, item)
                table.item(r, self.TIME).setText(format(n.time*self.ts, ".14g"))
                values = ((self.DELTA, "detuning", self.program.detuning(i,n.time)*self.ds),
                          (self.POWER, "power", self.program.power(i,n.time)*self.ps))
                for col, field, value in values:
                    item = table.item(r, col)
                    specified = getattr(n, field) is not None
                    if specified:
                        item.setText(format(value, ".14g"))
                    else:
                        item.setData(Qt.Qt.UserRole, format(value, ".10g"))
                    if r and specified:
                        arrival = choice((("linear", "线性"), ("step", "保持后跳变")))
                        arrival.setCurrentIndex(arrival.findData(getattr(n, field+"_mode")))
                        arrival.currentIndexChanged.connect(
                            lambda _, k=r, f=field, a=arrival: self.arrive(k, f, a.currentData()))
                        table.setCellWidget(r, col+1, arrival)
                local = self.program.local_alpha(i,n.time)
                table.item(r,self.LOCAL).setText("—" if local is None else format(local, ".9g"))
                if n.shifts_hz is not None:
                    data = ", ".join(f"{mu}={v/1e6:.12g}" for mu,v in n.shifts_hz)
                    table.item(r,self.SHIFT).setText(data or "0")
            table.selectRow(current)
            table.setCurrentCell(current, self.TIME)

    def update_sampling(self):
        try:
            value = self.step.text().strip()
            step = (self.step_value if value == format(self.step_value*self.step_scale, ".14g")
                    else float(value)/self.step_scale)
            if self.grid.step is not None:
                self.grid = Sampling(self.program.end, step=step, every=int(self.stride.text()))
            else:
                self.grid = Sampling(self.program.end, interval=step)
        except (ValueError, ArithmeticError) as exc:
            self.ok.setEnabled(False)
            self.timing.setText(tr("请检查采样设置") + " · " + translate_error(exc))
            self.snap_all.setEnabled(False)
            for row in range(self.table.rowCount()):
                btn = self.table.cellWidget(row, self.SNAP)
                if btn:
                    btn.setEnabled(False)
            return
        self.ok.setEnabled(True)
        self.timing.setText(sampling_text(self.grid, self.ts, self.normalized))
        self.snap_all.setEnabled(True)
        with Qt.QSignalBlocker(self.table):
            for row, node in enumerate(self.pump.nodes):
                hit = self.grid.alignment(node.time)
                color, why = ALIGNMENTS[hit.color]
                if hit.step is None and hit.color == "blue":
                    why = "自适应积分到达节点，错过输出点"
                tip = tr(why)
                if hit.step is not None:
                    tip += tr("\n最近整步 {0}", f"{hit.step*self.ts:.12g}")
                tip += tr("\n最近采样点 {0}", f"{hit.sample*self.ts:.12g}")
                tip += tr("\n时间单位 {0}", "T" if self.normalized else "μs")
                if hit.sample > self.program.end and not same_tick(hit.sample, self.program.end):
                    tip += "\n" + tr("吸附会延长仿真")
                for col in range(self.SNAP+1):
                    item = self.table.item(row, col)
                    item.setBackground(G.QColor(color))
                    extra = ("\n" + tr("填写 μ=频移，逗号分隔。空白沿用，0 清空。")
                             if col == self.SHIFT else "")
                    item.setToolTip(tip + extra)
                    widget = self.table.cellWidget(row, col)
                    if widget:
                        widget.setToolTip(tip)
                        if col != self.SNAP:
                            widget.setStyleSheet(f"background-color: {color}; padding: 0 3px; color:#213b54")
                if hit.color == "green":
                    self.table.removeCellWidget(row, self.SNAP)
                else:
                    snap = button("吸附", lambda checked=False, r=row: self.snap(r))
                    snap.setStyleSheet(f"background-color:{color}; padding: 1px; color:#125b67")
                    snap.setToolTip(tip)
                    self.table.setCellWidget(row, self.SNAP, snap)

    def update_buttons(self):
        r = self.table.currentRow()
        self.insert_button.setEnabled(r >= 0 and len(self.pump.nodes) > 1)
        self.remove_button.setEnabled(r > 0)

    def snapshot(self):
        if not self.ok.isEnabled():
            raise ValueError(tr("请检查采样设置"))
        options = (dict(step=self.grid.step, sample_every=self.grid.every) if self.grid.step
                   else dict(output_interval=self.grid.interval))
        return self.base.with_pumps(self.pumps, realized=self.realized, **options)

    def accept(self):
        try:
            self.snapshot()
        except (ArithmeticError, ValueError, MemoryError) as exc:
            self.error.setText(diagnostic(exc, self.base))
            return
        super().accept()

    def apply_pumps(self, pumps, index, row=None):
        program = Program(self.base.model, pumps, calibrated=self.base.calibrated)
        self.program, self.current = program, index
        self.pumps = program.pumps
        self.refresh(row)

    def failed(self, error):
        self.refresh()
        self.error.setText(translate_error(error))

    def replace_pump(self, pump, row=None):
        pumps = list(self.pumps)
        pumps[self.current] = pump
        try:
            self.apply_pumps(pumps, self.current, row)
        except (ValueError, ArithmeticError) as exc:
            self.failed(exc)

    def modify(self, **values):
        self.replace_pump(replace(self.pump, **values))

    def switch(self, step):
        self.current += step
        self.refresh(0)

    def add(self):
        # Start off at the unshifted center, with a common editable end time.
        pump = Pump((Node(0., 0., 0.), Node(self.program.end, 0.)), key=self.next_key)
        self.next_key += 1
        self.apply_pumps((*self.pumps, pump), len(self.pumps), 0)

    def drop(self):
        pumps = list(self.pumps)
        removed = pumps.pop(self.current)
        # A mode shift belongs to the resonator, not to the deleted source.
        if self.current == 0 and any(n.shifts_hz is not None for n in removed.nodes):
            nodes = {n.time:n for n in pumps[0].nodes}
            for n in removed.nodes:
                if n.shifts_hz is not None:
                    if n.time not in nodes:
                        upcoming = next((k for k in pumps[0].nodes
                                         if k.time > n.time and k.detuning is not None), None)
                        nodes[n.time] = Node(n.time, self.program.deltas[1].at(n.time),
                                             detuning_mode=upcoming.detuning_mode if upcoming else "linear")
                    nodes[n.time] = replace(nodes[n.time], shifts_hz=n.shifts_hz)
            pumps[0] = replace(pumps[0], nodes=tuple(nodes.values()))
        try:
            self.apply_pumps(pumps, min(self.current,len(pumps)-1), 0)
        except ValueError as exc:
            self.failed(exc)

    def change_reference(self, mu):
        try:
            project = self.snapshot().with_reference(mu)
        except (ValueError, ArithmeticError) as exc:
            self.failed(exc)
            return
        self.program = project.program
        self.pumps = project.pumps
        self.base = project
        self.units()
        self.refresh()

    def relock(self):
        self.replace_pump(self.program.relock(self.current, self.lock.currentData()))

    def choose_phase(self):
        mode = self.phase_mode.currentData()
        pump = replace(self.pump, phase_mode=mode)
        if mode == "random":
            self.realized = False
        elif mode == "locked":
            pump = pump.redraw()
        self.replace_pump(pump)

    def set_phase(self):
        if self.phase.isReadOnly() or self.phase.text() == format((self.pump.phase/math.tau) % 1, ".14g"):
            return
        try:
            turns = float(self.phase.text())
            if not 0 <= turns <= 1:
                raise ValueError(tr("相位请输入 0 到 1 之间的圈数"))
            self.modify(phase=math.tau*turns)
        except ValueError as exc:
            self.failed(exc)

    def set_nodes(self, nodes, row):
        try:
            pump = replace(self.pump, nodes=tuple(nodes))
            self.replace_pump(pump, row)
        except (ValueError, ArithmeticError) as exc:
            self.failed(exc)

    def change_node(self, row, **values):
        nodes = list(self.pump.nodes)
        try:
            new = replace(nodes[row], **values)
            old = nodes[row]
            nodes[row] = new
            nodes.sort(key=lambda node: node.time)
            pump = replace(self.pump, nodes=tuple(nodes))
            # Preserve the extra jumps generated when changing a frequency lock.
            if old.time != new.time and old.shifts_hz is not None:
                self.retime(nodes, {old.time:new.time}, nodes.index(new))
            else:
                self.replace_pump(pump, nodes.index(new))
        except (ValueError, ArithmeticError) as exc:
            self.failed(exc)

    def arrive(self, row, column, mode):
        self.change_node(row, **{column+"_mode":mode})

    def commit_cell(self, item):
        row, col = item.row(), item.column()
        raw = item.text().strip()
        n = self.pump.nodes[row]
        try:
            if col == self.TIME and row:
                self.change_node(row, time=float(raw)/self.ts)
            elif col == self.POWER:
                self.change_node(row, power=float(raw)/self.ps if raw else None)
            elif col == self.DELTA:
                # Subtract exactly the current display-to-control offset. Changing
                # this cell cannot change the lock or the other column's knots.
                value = None
                if raw:
                    shown = self.program.detuning(self.current, n.time)
                    control = self.program.deltas[self.current].at(n.time)
                    value = float(raw)/self.ds - (shown-control)
                self.change_node(row, detuning=value)
            elif col == self.SHIFT:
                shifts = None
                if raw:
                    shifts = []
                    if raw != "0":
                        for term in raw.replace("，", ",").split(","):
                            mu, hz = term.split("=")
                            shifts.append((int(mu),float(hz)*1e6))
                self.change_node(row, shifts_hz=shifts)
        except (ValueError, ArithmeticError):
            self.failed(tr("第 {0} 行需要有效数值。", row+1))

    def insert(self):
        nodes = list(self.pump.nodes)
        r = max(self.table.currentRow(), 1)
        t = .5*(nodes[r].time+nodes[r-1].time)
        # Split the existing affine or held interval without changing its shape.
        nxt = next((n for n in nodes[r:] if n.detuning is not None), None)
        nodes.insert(r, Node(t, self.program.deltas[self.current].at(t),
                             detuning_mode=nxt.detuning_mode if nxt else "linear"))
        self.set_nodes(nodes, r)

    def append(self):
        nodes = list(self.pump.nodes)
        last = nodes[-1]
        t = (self.program.end if last.time < self.program.end
             else last.time + max(self.grid.interval, last.time/10))
        nodes.append(Node(t, self.program.deltas[self.current].at(t)))
        self.set_nodes(nodes, len(nodes)-1)

    def remove(self):
        r = self.table.currentRow()
        if r > 0:
            nodes = list(self.pump.nodes)
            removed = nodes.pop(r)
            if removed.shifts_hz is not None:
                self.retime(nodes, {removed.time:None}, r-1)
            else:
                self.set_nodes(nodes, r-1)

    def retime(self, nodes, mapping, row):
        pumps = list(self.pumps)
        pumps[self.current] = replace(self.pump, nodes=tuple(nodes))
        if mapping:
            for i,p in enumerate(pumps):
                if not p.offsets:
                    continue
                offsets = sorted((mapping.get(t,t), d) for t,d in p.offsets
                                 if mapping.get(t,t) is not None)
                pumps[i] = replace(p, offsets=tuple(offsets))
        self.apply_pumps(pumps, self.current, row)

    def snap(self, row=None):
        old = self.pump.nodes
        times, conflicts = snap_times([n.time for n in old], self.grid, row)
        try:
            nodes = [replace(n, time=t) for n,t in zip(old,times,strict=True)]
            changes = {n.time:t for n,t in zip(old,times,strict=True)
                       if n.time != t and n.shifts_hz is not None}
            self.retime(nodes, changes, row)
            if conflicts:
                self.error.setText(tr("吸附冲突，保留原时间的行 · {0}",
                                      ", ".join(str(i+1) for i in sorted(conflicts))))
        except ValueError as exc:
            self.failed(exc)

    def preview(self):
        mode = self.preview_mode.currentData()
        self.expand.setVisible(mode == "some")
        self.expand.setArrowType(Qt.Qt.DownArrow if self.expand.isChecked() else Qt.Qt.RightArrow)
        self.selection.setVisible(mode == "some" and self.expand.isChecked())
        self.selected = {k for k,b in self.boxes.items() if b.isChecked()}
        self.visible = [i for i,p in enumerate(self.pumps)
                        if mode == "all" or (mode == "some" and p.key in self.selected)
                        or (mode == "current" and i == self.current)]
        self.plot.clear()
        for item in self.powers:
            self.right.view.removeItem(item)
        self.detunings, self.powers = [], []
        x, times = self.program.preview_times()
        for i in self.visible:
            p = self.pumps[i]
            color = COLORS[(p.key-1) % len(COLORS)]
            symbol = ("o","s","t","d","t1","p","h")[(p.key-1) % 7]
            ys = (self.program.detuning(i,times)*self.ds, self.program.power(i,times)*self.ps)
            for k, (field,values) in enumerate(zip(("detuning","power"),ys,strict=True)):
                points = {n.time for n in p.nodes if getattr(n,field) is not None}
                # The point table contains left limits as well as true nodes.
                # Only the right-continuous, explicit targets get a marker.
                sizes = [7 if j % 2 == 0 and t in points else 0 for j,t in enumerate(x)]
                pen = pg.mkPen(color, width=2, style=Qt.Qt.DashLine if k else Qt.Qt.SolidLine)
                curve = self.plot.plot(x*self.ts, values, pen=pen, symbol=symbol,
                                       symbolSize=sizes, symbolBrush=color, symbolPen="white")
                if k:
                    self.right.compare(curve, self.labels[2], "#456078", linked=False)
                    self.powers.append(curve)
                else:
                    self.detunings.append(curve)
        if not self.powers:
            self.right.hide()
        self.plot.setXRange(0., self.program.end*self.ts, padding=.015)
        self.plot.enableAutoRange(axis="y")
        self.right.reset()
        self.read_at(0.)

    def inspect(self, pos):
        if self.plot.sceneBoundingRect().contains(pos):
            x = self.plot.getViewBox().mapSceneToView(pos).x()
            self.read_at(min(self.program.end, max(0., x/self.ts)))

    def read_at(self, t):
        readings = [f"{self.labels[0]} = {t*self.ts:.7g}"]
        for i in self.visible:
            p = self.pumps[i]
            color = COLORS[(p.key-1) % len(COLORS)]
            ref = tr("冷腔") if p.reference == "cold" else tr("网格")
            d = self.program.detuning(i,t)*self.ds
            power = self.program.power(i,t)*self.ps
            readings.append(f'<span style="color:{color}">#{i+1} μ={p.mu} · {ref} '
                            f'{self.labels[1]} {d:.6g} · {self.labels[2]} {power:.6g}</span>')
        self.readout.setText("　".join(readings) if self.visible else tr("请选择要预览的输入光"))
        self.readout.setToolTip("<br>".join(readings))

    def import_file(self):
        path, _ = W.QFileDialog.getOpenFileName(self, tr("导入路径"), "", "JSON / CSV (*.json *.csv)")
        if path:
            try:
                pumps = load_paths(path, self.base.model, calibrated=self.base.calibrated)
                self.apply_pumps(pumps, 0, 0)
                self.next_key = max(self.next_key, max(p.key for p in pumps)+1)
                self.realized = False
            except (OSError, ValueError, ArithmeticError) as exc:
                self.failed(exc)

    def export_file(self):
        path, selected = W.QFileDialog.getSaveFileName(self, tr("导出路径"), "pumps.json",
                                                       "JSON (*.json);;CSV (*.csv)")
        if path:
            try:
                if not path.lower().endswith((".json", ".csv")):
                    path += ".csv" if "csv" in selected else ".json"
                save_paths(path, self.program)
            except (OSError, ValueError) as exc:
                self.error.setText(translate_error(exc))
