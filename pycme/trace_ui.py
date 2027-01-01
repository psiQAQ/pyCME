"""Select independent curve quantities and navigate the retained samples."""
import math

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from .controls import Selector
from .hints import bind, plot_topics
from .localization import translate_widgets
from .messages import tr, translate_error
from .normalized import scales
from .plot_axes import PlotWidget, RightAxis
from .traces import Quantity, read_curves


TITLES = {
    "cavity_total": "腔内 · 总功率",
    "cavity_comb": "腔内 · 去泵浦",
    "cavity_pump": "腔内 · 泵浦齿",
    "cavity_mode": "腔内 · 指定齿",
    "through_total": "腔外 · 总功率",
    "through_comb": "腔外 · 去泵浦",
    "through_pump": "腔外 · 泵浦齿",
    "through_mode": "腔外 · 指定齿",
    "detuning": "输入光失谐",
    "input_power": "输入光功率",
}
POWER_KINDS = ("cavity", "port", "input")
DEFAULTS = {"cavity": ("cavity_total", "cavity_comb"),
            "port": ("through_total", "through_comb"),
            "input": ("input_power", "detuning")}
COLORS = ("#a25612", "#00776c")


def scale_unit(request, normalized):
    unit = request.unit(normalized)
    if normalized:
        return 1., "α" if unit == "alpha" else unit
    if unit == "rad/s":
        return 1/(math.tau*1e6), "MHz"
    if request.quantity.startswith("cavity"):
        return 1., "W"
    return 1e3, "mW"


def fill_pumps(box, project, selected):
    """Identify the source by key, even after another source was removed."""
    with Qt.QSignalBlocker(box):
        box.clear()
        for i, p in enumerate(project.pumps):
            box.addItem(f"#{i+1}", p.key)
            box.setItemData(i, f"μ = {p.mu}", Qt.Qt.ToolTipRole)
        box.setPlaceholderText(tr("重选"))
        box.setCurrentIndex(0 if selected is None else box.findData(selected))


def pump_number(box):
    if box.currentIndex() < 0:
        raise ValueError(tr("已删除所选输入光，请重新选择。"))
    return box.currentIndex()+1


class Ordinate(W.QWidget):
    def __init__(self, right, changed):
        super().__init__()
        self.optional = right
        self.keys = {}
        self.kind = Selector()
        self.pump = Selector()
        self.mode = W.QSpinBox()
        self.mode.setPrefix("μ ")
        self.mode.setKeyboardTracking(False)
        self.title = W.QLabel("右轴" if right else "左轴")
        self.title.setStyleSheet(f"color:{COLORS[int(right)]}; font-weight:bold")
        self.kind.setAccessibleName(self.title.text())
        self.kind.setSizeAdjustPolicy(W.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.kind.setMinimumContentsLength(8)
        self.pump.setAccessibleName("输入光编号")
        self.mode.setAccessibleName("梳齿编号")
        row = W.QHBoxLayout(self)
        row.setContentsMargins(0,0,0,0)
        row.setSpacing(4)
        row.addWidget(self.title)
        row.addWidget(self.kind,1)
        row.addWidget(self.pump)
        row.addWidget(self.mode)
        self.kind.currentIndexChanged.connect(changed)
        self.mode.valueChanged.connect(changed)
        self.pump.currentIndexChanged.connect(self.remember)
        self.pump.currentIndexChanged.connect(changed)

    def remember(self):
        self.keys[self.kind.currentData()] = self.pump.currentData()

    def options(self, allow_detuning, selection):
        with Qt.QSignalBlocker(self.kind):
            self.kind.clear()
            if self.optional:
                self.kind.addItem("无", "none")
            for key,title in TITLES.items():
                if key != "detuning" or allow_detuning:
                    self.kind.addItem(title, key)
            self.kind.setCurrentIndex(max(0, self.kind.findData(selection)))
            # Record source labels again when the x axis changes the list of quantities.
            translate_widgets(self.kind)

    def update_inputs(self, project):
        key = self.kind.currentData()
        self.mode.setVisible(key.endswith("_mode"))
        self.pump.setVisible(key in ("input_power", "detuning"))
        with Qt.QSignalBlocker(self.mode):
            self.mode.setRange(int(project.model.mu[0]), int(project.model.mu[-1]))
        if key in ("input_power", "detuning"):
            fill_pumps(self.pump, project, self.keys.get(key))
            if self.pump.currentIndex() >= 0:
                self.remember()

    def request(self):
        key = self.kind.currentData()
        if key == "none":
            return None
        if key in ("input_power", "detuning"):
            return Quantity(key,pump=pump_number(self.pump))
        return Quantity(key, mode=self.mode.value() if key.endswith("_mode") else 0)

    def settings(self):
        return dict(quantity=self.kind.currentData(), number=self.mode.value(), keys=self.keys.copy())

    def restore(self, saved):
        if not isinstance(saved, dict):
            return
        number = saved.get("number")
        if type(number) is int and abs(number) <= 32768:
            with Qt.QSignalBlocker(self.mode):
                self.mode.setRange(-32768, 32768)
                self.mode.setValue(number)
        keys = saved.get("keys")
        if isinstance(keys, dict):
            self.keys = {k:v for k,v in keys.items() if k in ("input_power", "detuning")
                         and type(v) is int and v > 0}


class TraceControls(W.QWidget):
    """Two y axes share one retained frame number and an optional time inset."""
    def __init__(self, panel, saved):
        super().__init__()
        self.panel = panel
        self.x = Selector()
        self.x.addItem("慢时间", "time")
        self.x.addItem("输入光失谐", "detuning")
        self.x.setAccessibleName("横轴")
        self.x_pump = Selector()
        self.x_pump.setAccessibleName("横轴输入光")
        self.x_key = None
        self.dynamic = W.QCheckBox("动态泵浦齿")
        self.dynamic.setToolTip("关泵后立即把该齿计入去泵浦功率。同齿任一路开启时仍计作泵浦齿。")
        self.local_button = W.QPushButton("局部时间")
        self.local_button.setCheckable(True)
        self.previous = W.QPushButton("‹")
        self.next = W.QPushButton("›")
        self.matches = W.QLabel()
        self.matches.setToolTip("相同失谐附近的候选帧")
        for button in (self.previous, self.next):
            button.setFixedWidth(23)
            button.setStyleSheet("padding: 0; font-size: 15px; font-weight: bold")
        self.previous.setToolTip("上一候选帧")
        self.next.setToolTip("下一候选帧")
        self.previous.clicked.connect(lambda: self.cycle(-1))
        self.next.clicked.connect(lambda: self.cycle(1))
        for control in (self.x, self.next, self.previous, self.local_button):
            bind(control, "图中定位")
        bind(self.dynamic, "泵浦齿集合")
        self.candidates = np.empty(0, dtype=int)
        self.index = 0
        header = self.header = W.QWidget()
        bar = W.QHBoxLayout(header)
        bar.setContentsMargins(0,0,0,0)
        bar.setSpacing(4)
        for item in (self.x,self.x_pump,self.previous,self.matches,self.next,self.local_button):
            bar.addWidget(item)
        panel.tools.addWidget(header)
        self.left = Ordinate(False,panel.option_changed)
        self.right = Ordinate(True,panel.option_changed)
        row = W.QHBoxLayout(self)
        row.setContentsMargins(0,0,0,0)
        row.addWidget(self.left,1)
        row.addWidget(self.right,1)
        row.addWidget(self.dynamic)
        panel.layout().addWidget(self)
        self.saved = saved if isinstance(saved,dict) else {}
        self.kind = None
        self.time = None
        self.local = None
        self.x.currentIndexChanged.connect(self.change_x)
        self.x_pump.currentIndexChanged.connect(self.change_pump)
        self.dynamic.toggled.connect(panel.option_changed)
        self.local_button.clicked.connect(lambda: self.expand(reveal=True))
        self.marks = []
        self.overlay = []
        self.linked = False

    def setup(self):
        p = self.panel
        self.time = self.last_result = None
        self.candidates = np.empty(0,dtype=int)
        self.marks = []
        self.overlay = []
        self.header.setVisible(p.kind in POWER_KINDS)
        self.setVisible(p.kind in POWER_KINDS)
        if self.local:
            self.local.hide()
        if p.kind not in POWER_KINDS:
            return
        if p.kind != self.kind:
            self.kind = p.kind
            saved, self.saved = self.saved, {}
            with Qt.QSignalBlocker(self.x), Qt.QSignalBlocker(self.dynamic):
                self.x.setCurrentIndex(int(saved.get("horizontal") == "detuning"))
                self.dynamic.setChecked(saved.get("dynamic") is True)
            if type(saved.get("horizontal_key")) is int:
                self.x_key = saved["horizontal_key"]
            for axis, name, default in zip((self.left,self.right), ("left","right"), DEFAULTS[p.kind]):
                entry = saved.get(name)
                if isinstance(entry,dict):
                    default = entry.get("quantity",default)
                    axis.restore(entry)
                axis.options(self.x.currentData()=="time", default)
        self.update_buttons()

    def choices(self):
        return dict(horizontal=self.x.currentData(), horizontal_key=self.x_key,
                    dynamic=self.dynamic.isChecked(), left=self.left.settings(), right=self.right.settings())

    def change_x(self):
        for axis in (self.left,self.right):
            axis.options(self.x.currentData()=="time", axis.kind.currentData())
        self.candidates = np.empty(0,dtype=int)
        self.panel.option_changed()

    def change_pump(self):
        self.x_key = self.x_pump.currentData()
        self.candidates = np.empty(0,dtype=int)
        self.panel.option_changed()

    def update_buttons(self):
        sweep = self.x.currentData() == "detuning"
        self.x_pump.setVisible(sweep)
        for tool in (self.previous, self.next, self.local_button):
            tool.setVisible(sweep)
            tool.setEnabled(self.time is not None)
        count = len(self.candidates)
        self.matches.setVisible(sweep and count > 0)
        self.matches.setText(f"{int(np.searchsorted(self.candidates,self.index))+1}/{count}" if count else "")
        self.previous.setEnabled(bool(np.any(self.candidates < self.index)))
        self.next.setEnabled(bool(np.any(self.candidates > self.index)))

    def requests(self, project):
        for axis in (self.left,self.right):
            axis.update_inputs(project)
        self.dynamic.setVisible(any(axis.kind.currentData().endswith(("_comb", "_pump"))
                                    for axis in (self.left,self.right)))
        horizontal = None
        if self.x.currentData() == "detuning":
            fill_pumps(self.x_pump,project,self.x_key)
            horizontal = Quantity("detuning", pump=pump_number(self.x_pump))
            self.x_key = self.x_pump.currentData()
        return horizontal, self.left.request(), self.right.request()

    def expand(self, *, reveal=False):
        if self.local is None:
            self.local = PlotWidget(background="w", enableMenu=False)
            self.local.setMinimumHeight(108)
            self.local.setMaximumHeight(160)
            self.local.hideButtons()
            for side in ("left", "bottom"):
                self.local.getAxis(side).enableAutoSIPrefix(False)
            self.local.showGrid(x=False,y=True,alpha=.15)
            self.local_right = RightAxis(self.local)
            self.local_left = self.local.plot(pen=pg.mkPen(COLORS[0],width=1.6))
            self.local_second = self.local.plot(pen=pg.mkPen(COLORS[1],width=1.6,style=Qt.Qt.DashLine))
            self.local_cursor = pg.InfiniteLine(angle=90, pen=pg.mkPen("#233850",width=1.5))
            self.local.addItem(self.local_cursor,ignoreBounds=True)
            self.local.scene().sigMouseClicked.connect(self.local_click)
            self.panel.layout().addWidget(self.local)
        show = self.time is not None and self.x.currentData()=="detuning" and self.local_button.isChecked()
        self.local.setVisible(show)
        if show:
            self.mark(self.index)
            if reveal:
                Qt.QTimer.singleShot(0, self, self.reveal_local)

    def reveal_local(self):
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, W.QScrollArea):
            parent = parent.parentWidget()
        if parent and self.local.isVisible():
            viewport = parent.viewport()
            bottom = self.local.mapTo(viewport, self.local.rect().bottomLeft()).y()
            if bottom >= viewport.height():
                bar = parent.verticalScrollBar()
                bar.setValue(bar.value() + bottom - viewport.height() + 8)

    def local_click(self, event):
        if (self.time is not None and event.button() == Qt.Qt.LeftButton
                and self.local.getViewBox().sceneBoundingRect().contains(event.scenePos())):
            x = self.local.getViewBox().mapSceneToView(event.scenePos()).x()
            self.panel.sampleRequested.emit(int(np.argmin(abs(self.time-x))))

    def draw(self, project, traces, normalized, index):
        p = self.panel
        self.index = index
        if traces is None or getattr(self, "last_result", None) is not traces.result:
            self.candidates = np.empty(0, dtype=int)
        self.last_result = traces.result if traces else None
        self.time = p.series = p.times = None
        self.cursor_labels = []
        self.clear_marks()
        self.update_buttons()
        self.time_label = tr("慢时间 T") if normalized else tr("慢时间 t / μs")
        self.time_factor = scales(project.model)[0] if normalized else 1e6
        if self.local:
            self.local.hide()
        p.cursor.hide()
        p.link_axes.hide()
        p.right.hide()
        p.curve.clear()
        p.comb.clear()
        p.info.setTextFormat(Qt.Qt.PlainText)
        try:
            x, a, b = self.requests(project)
            self.indices = (x,a,b)

            def topic(q):
                if q.quantity.startswith("cavity"):
                    return "归一化平均强度" if normalized else "腔内循环功率"
                if q.quantity.startswith("through"):
                    return "相对输出光子流" if normalized else "波导输出功率"
                return ("norm." if normalized else "") + ("power" if q.quantity == "input_power" else "detuning")

            plot_topics(p.plot, topic(x) if x else ("T" if normalized else "slow"),
                        topic(a), topic(a), topic(b) if b else None)
            bind(p.info, topic(a))
            bind(self.left.kind, topic(a))
            bind(self.right.kind, topic(b) if b else None)
            if traces is None:
                p.info.setText(tr("运行仿真后显示慢时间曲线。"))
                return
            if any(q and q.quantity.startswith("through") for q in (a,b)) and not project.physical and traces.eta is None:
                raise ValueError(tr("请填写外耦合占比 η（0 < η ≤ 1）。"))
            values = traces.curves([q for q in (x,a,b) if q],normalized,self.dynamic.isChecked())
        except (ValueError, ArithmeticError) as exc:
            p.info.setText(translate_error(exc))
            return
        self.time = traces.result.time*self.time_factor
        if len(self.candidates) and self.candidates[-1] >= len(self.time):
            self.candidates = np.empty(0,dtype=int)
        p.times = values[x]*scale_unit(x,normalized)[0] if x else self.time
        names = []
        ys = []
        for q in (a,b):
            if q:
                factor, unit = scale_unit(q,normalized)
                ys.append(values[q]*factor)
                names.append((self.legend(project,q),unit))
        p.series = tuple(ys)
        self.cursor_labels = names
        self.x_title = self.time_label
        if x:
            self.x_title = self.legend(project,x) + " / " + scale_unit(x,normalized)[1]
        self.linked = bool(b and names[0][1] == names[1][1] and p.link_axes.isChecked())
        p.link_axes.setVisible(bool(b and names[0][1] == names[1][1]))
        p.plot.getAxis("left").setTextPen(COLORS[0])
        p.axes((x,a,b,normalized,self.linked),self.x_title,
               " / ".join(names[0]),names[0][1])
        if b:
            p.right.compare(p.comb,names[1][1],COLORS[1],linked=self.linked)
        p.comb.setVisible(bool(b))
        p.curve.show()
        self.connected = self.connections(project, x, traces.result.time)
        for side, (q,curve,y) in enumerate(zip((a,b),(p.curve,p.comb),ys)):
            points = len(y) == 1 or len(y) <= max(20,p.plot.width()//8)
            # Draw a complete input path and superimpose only actual output frames.
            if not x and q.quantity in ("detuning","input_power"):
                end = None if traces.result.status == "completed" else traces.result.final_time
                xx, tt = project.program.preview_times()
                if end is not None:
                    xx, tt = np.r_[xx[xx<end],end], np.r_[tt[xx<end],end]
                setting = read_curves(project,tt,None,[q],normalized=normalized)[q]
                curve.setData(xx*self.time_factor, setting*scale_unit(q,normalized)[0],
                              symbol=None, connect="all")
                if points:
                    self.dot(side,p.times,y)
            else:
                curve.setData(p.times,y,symbol="o" if points else None,
                              symbolSize=5,connect=self.connected)
            self.marks.append(self.dot(side,[],[],size=9))
        p.info.setTextFormat(Qt.Qt.RichText)
        p.cursor.show()
        p.refresh_paths()
        if self.local:
            self.expand()
        self.mark(index)

    @staticmethod
    def legend(project,q):
        name = tr(TITLES[q.quantity])
        if q.quantity.endswith("_mode"):
            name += f" μ={q.mode}"
        elif q.quantity in ("detuning","input_power"):
            name += f" #{q.pump}"
            if q.quantity == "detuning":
                name += " · " + tr("冷腔" if project.pumps[q.pump-1].reference=="cold" else "网格")
        return name

    def clear_marks(self):
        for view,dot in self.overlay:
            view.removeItem(dot)
        self.overlay.clear()
        self.marks.clear()

    def dot(self, side, x, y, size=5):
        dot = pg.PlotDataItem(x,y,pen=None,symbol="o",symbolBrush=COLORS[side],
                              symbolPen="white",symbolSize=size)
        view = self.panel.right.view if side and not self.linked else self.panel.plot
        view.addItem(dot,ignoreBounds=True)
        self.overlay.append((view,dot))
        return dot

    @staticmethod
    def connections(project,x,times):
        # Do not join two frames with a line across a detuning jump.
        if not x:
            return "all"
        path = project.program
        _,t = path.preview_times()
        values = path.detuning(x.pump-1,t)
        different = ~np.isclose(values[1::2],values[2::2],rtol=1e-12,atol=1e-10)
        jumps = np.asarray(path.times[1:])[different]
        links = np.ones(len(times),dtype=np.int32)
        gaps = np.searchsorted(times,jumps)
        links[gaps[(gaps>0) & (gaps<len(times))]-1] = 0
        return links

    def mark(self,index):
        if self.time is None:
            return
        self.index = index
        if len(self.candidates):
            slot = np.searchsorted(self.candidates, index)
            if slot == len(self.candidates) or self.candidates[slot] != index:
                self.candidates = np.empty(0, dtype=int)
        p = self.panel
        p.cursor.setValue(p.times[index])
        values = []
        for i,(field,mark,(name,unit)) in enumerate(zip(p.series,self.marks,self.cursor_labels)):
            mark.setData([p.times[index]],[field[index]])
            values.append(f'<span style="color:{COLORS[i]}">{name} {field[index]:.6g} {unit}</span>')
        if self.indices[0]:
            values.append(f"#{index+1}  {self.time_label} = {self.time[index]:.7g}")
        p.info.setText(" &nbsp; ".join(values))
        self.update_buttons()
        if self.local and not self.local.isHidden():
            selection = slice(max(0,index-25), index+26)
            t = self.time[selection]
            self.local.setLabel("bottom",self.time_label,color="#456078")
            self.local.setLabel("left",self.cursor_labels[0][1],color=COLORS[0])
            self.local_left.setData(t,p.series[0][selection],symbol="o",symbolSize=4)
            if len(p.series)>1:
                self.local_right.compare(self.local_second,self.cursor_labels[1][1],COLORS[1],
                                         linked=self.linked)
                self.local_second.setData(t,p.series[1][selection])
            else:
                self.local_second.clear()
                self.local_right.hide()
            self.local_cursor.setValue(self.time[index])
            self.local.enableAutoRange()
            self.local_right.reset()

    def plot_click(self,event):
        p = self.panel
        if self.time is None or event.button() != Qt.Qt.LeftButton:
            return
        rect = p.right.main.sceneBoundingRect()
        if not rect.contains(event.scenePos()):
            return
        distance = np.full(len(p.times),np.inf)
        for i,y in enumerate(p.series):
            view = p.right.view if i and not self.linked else p.right.main
            point = view.mapSceneToView(event.scenePos())
            (x0,x1),(y0,y1) = view.viewRange()
            if x1<=x0 or y1<=y0:
                continue
            dx = (p.times-point.x())*rect.width()/(x1-x0)
            dy = (y-point.y())*rect.height()/(y1-y0)
            distance = np.minimum(distance,np.hypot(dx,dy))
        tied = np.flatnonzero(distance <= distance.min()+1e-7)
        if len(tied):
            self.select(int(tied[np.argmin(abs(tied-self.index))]))

    def select(self,i):
        p = self.panel
        if self.x.currentData()=="detuning":
            # One nearest frame per continuous crossing, including all frames
            # of a dwell. Never invent a frame at a skipped detuning.
            d = p.times-p.times[i]
            a = np.abs(d)
            near = a <= 8*math.ulp(max(1.,abs(p.times[i])))
            crossings = np.flatnonzero((np.signbit(d[:-1]) != np.signbit(d[1:]))
                                       & self.connected[:-1].astype(bool))
            best = crossings + (a[crossings+1] < a[crossings])
            near[best] = True
            self.candidates = np.flatnonzero(near)
        self.index = i
        self.update_buttons()
        self.panel.sampleRequested.emit(i)

    def cycle(self, step):
        choices = self.candidates
        if step > 0:
            nxt = choices[choices>self.index]
        else:
            nxt = choices[choices<self.index][::-1]
        if len(nxt):
            self.index = int(nxt[0])
            self.panel.sampleRequested.emit(self.index)
            self.update_buttons()
