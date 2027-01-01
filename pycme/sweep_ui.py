"""Whole-sweep navigation. The document owns playback and the selected sample."""

import html

import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from .messages import tr
from .sweep import CRITERIA, STAGES


LABELS = {"primary": "主梳", "mi": "不规则 MI", "breather": "呼吸态",
          "single": "单孤子", "off": "消失后"}
STATUS = {"detected": "已检出", "absent": "未检出", "unresolved": "待判定"}
READINGS = {
    "spacing": "主梳间距 / FSR", "frames": "连续帧数",
    "energy_span": "能量相对极差", "peak_span": "峰高相对极差",
    "side_fraction": "平均非泵占比", "rms_modes": "平均均方根谱宽 / FSR",
    "r3": "交流主峰三格占比", "period_T": "呼吸周期 / T",
    "peak_period_1": "前窗峰高周期 / T", "peak_period_2": "后窗峰高周期 / T",
    "comb_period_1": "前窗去泵量周期 / T", "comb_period_2": "后窗去泵量周期 / T",
    "cycles_1": "前窗完整周期间隔数", "cycles_2": "后窗完整周期间隔数",
    "comb_span": "去泵量相对极差", "min_contrast": "最小峰均比",
    "count": "半高峰区数", "secondary": "最大次峰数", "width_span": "半高全宽相对极差",
    "peak": "平均归一化峰高", "fwhm_turns": "平均半高全宽 / 圈", "total": "全环平均归一化强度",
    "max_side_fraction": "最大非泵占比", "max_contrast": "最大峰均比",
}
REASONS = {
    "sampling": "采样或驻留时长不足", "holds": "需要四段内部驻留和有效的非线性与线宽",
    "incomplete": "轨迹不完整", "pulse_count": "半高峰区数不为一或无法确定宽度",
    "no_pump": "没有有效泵浦", "low_signal": "调制幅度不足", "few_cycles": "可辨周期数不足",
    "unresolved_peak": "交流主峰分辨率不足", "undersampled": "周期采样过疏",
    "transient": "振荡正在衰减", "irregular": "峰间隔不规则", "inconsistent": "周期不一致",
}
CONDITIONS = {
    "primary": "至少 10 帧保持成对的倍频格，间距大于 1 FSR，非泵占比 ≥ 0.01%。",
    "mi": "能量和峰值相对极差 > 2%，非泵占比 > 1%，谱宽 > 1 FSR，交流主峰三格占比 < 30%。",
    "breather": "两个晚窗均有局域脉冲，峰高和非泵量持续振荡，周期一致或为低次谐波。",
    "single": "整个晚窗只有一个稳定局域峰，峰均比 ≥ 4，能量相对极差 < 10⁻⁵，峰高、宽度及非泵量各 < 10⁻³。",
    "off": "泵仍开启，末窗非泵占比 < 10⁻⁸，峰均比 < 1.01。结合此前的脉冲判断是否发生消失。",
}


def stage_text(stage):
    label = tr(LABELS[stage.name])
    state = tr(STATUS[stage.status])
    if stage.reason:
        state += " · " + tr(REASONS.get(stage.reason, "未满足全部判据"))
    return f"{label}   {state}"


def stage_details(data, stage):
    lines = [stage_text(stage)]
    if stage.first < stage.last:
        a, b = data.time[stage.first], data.time[stage.last]
        lines.append(f"T = {a:.6g} – {b:.6g}   ·   α = {data.alpha[stage.frame]:.6g}   ·   "
                     f"#{stage.first+1} – {stage.last+1}")
    lines.append(tr(CONDITIONS[stage.name]))
    return "\n".join(lines)


class SweepPanel(W.QFrame):
    def __init__(self, playback, save):
        super().__init__()
        self.playback = playback
        self.data = None
        self.plot = None
        self.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Maximum)
        self.setObjectName("panel")
        self.setStyleSheet("QPushButton, QComboBox {padding: 3px 5px; font-size: 12px}"
                           "QPushButton:checked {background: #087970; color: white}")
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 2)
        layout.setSpacing(1)
        row = W.QHBoxLayout()
        row.setSpacing(4)
        layout.addLayout(row)
        self.toggle = W.QToolButton()
        self.toggle.setCheckable(True)
        self.toggle.setChecked(True)
        self.toggle.toggled.connect(self.expand)
        row.addWidget(self.toggle)
        self.mode = W.QComboBox()
        self.mode.addItems(["环内强度", "频谱演化"])
        self.mode.setSizeAdjustPolicy(W.QComboBox.AdjustToContents)
        self.mode.currentIndexChanged.connect(self.paint_map)
        row.addWidget(self.mode)
        self.buttons = []
        for i in range(len(STAGES)):
            button = W.QPushButton()
            button.setCheckable(True)
            button.clicked.connect(lambda checked, index=i: self.jump(index))
            row.addWidget(button, 1)
            self.buttons.append(button)
        self.last = W.QPushButton("末帧")
        self.last.clicked.connect(lambda: self.seek(len(self.data.time)-1))
        row.addWidget(self.last)
        self.info = W.QPushButton("判据与读数")
        self.info.clicked.connect(self.details)
        row.addWidget(self.info)
        self.export = W.QPushButton("CSV")
        self.export.clicked.connect(lambda: save("stages"))
        row.addWidget(self.export)
        self.compact = True
        self.hide()

    def make_plot(self):
        plot = self.plot = pg.PlotWidget(background="w")
        plot.setMinimumHeight(140)
        plot.setMaximumHeight(212)
        plot.setMenuEnabled(False)
        plot.hideButtons()
        plot.setMouseEnabled(x=False, y=False)
        plot.showAxis("top")
        for key in ("left", "bottom", "top"):
            plot.getAxis(key).setTextPen("#294965")
            plot.getAxis(key).setPen("#d1dde6")
            plot.getAxis(key).enableAutoSIPrefix(False)
        plot.getAxis("top").setStyle(tickLength=0)
        plot.getAxis("left").setWidth(63)
        self.image = pg.ImageItem(axisOrder="row-major")
        plot.addItem(self.image)
        palette = pg.ColorMap([0, .08, .28, .55, .8, 1],
                              ["#0d1f42", "#154574", "#037c92", "#22b1a2", "#f2ce63", "#fff4c4"])
        self.bar = pg.ColorBarItem(values=(0, 1), width=10, colorMap=palette,
                                   interactive=False, colorMapMenu=False)
        self.bar.axis.setTextPen("#294965")
        self.bar.setImageItem(self.image, insert_in=plot.getPlotItem())
        self.cursor = pg.InfiniteLine(pen=pg.mkPen("#ffffff", width=1.5), movable=False)
        plot.addItem(self.cursor)
        plot.scene().sigMouseClicked.connect(self.clicked)
        self.layout().addWidget(plot)

    def display(self, data):
        if data is self.data:
            return
        self.data = data
        if data is None:
            self.hide()
            if self.plot is not None:
                self.image.clear()
            return
        if self.plot is None:
            self.make_plot()
        self.translate()
        self.paint_map()
        self.expand(self.toggle.isChecked())
        self.mark(self.playback.slider.value())
        self.show()

    def expand(self, show):
        self.toggle.setArrowType(Qt.Qt.DownArrow if show else Qt.Qt.RightArrow)
        if self.plot is not None:
            self.plot.setVisible(show)
        self.mode.setVisible(show)

    def translate(self):
        if self.data is None:
            return
        self.toggle.setToolTip(tr("展开或折叠全程演化图"))
        self.export.setToolTip(tr("导出五阶段读数 CSV"))
        self.plot.setToolTip(tr("点击慢时间选帧。上方标出判读窗口的失谐，同一视图的颜色范围全程固定。"))
        applicable = any(s.reason not in ("holds", "not_applicable") for s in self.data.report.stages)
        for control in (*self.buttons, self.info, self.export):
            control.setVisible(applicable)
        short = {"mi": "MI", "single": "单孤子", "off": "CW"} if self.compact else {}
        for button, stage in zip(self.buttons, self.data.report.stages, strict=True):
            marker = {"detected": "", "absent": " ×", "unresolved": " ?"}[stage.status]
            button.setText(tr(short.get(stage.name, LABELS[stage.name])) + marker)
            button.setEnabled(stage.last > stage.first)
            button.setToolTip(stage_details(self.data, stage))
        self.mode.setItemText(0, "|u|²" if self.compact else tr("环内强度"))
        self.mode.setItemText(1, "dB" if self.compact else tr("频谱演化"))
        self.mode.setFixedWidth(55 if self.compact else 113)
        self.mode.setToolTip(tr("环内强度") + " / " + tr("频谱演化"))
        self.last.setText(tr("到末帧" if self.compact else "末帧"))
        self.info.setText(tr("判据与读数"))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = self.width() < 810
        if compact != self.compact:
            self.compact = compact
            self.translate()

    def paint_map(self):
        data = self.data
        if data is None:
            return
        spectrum = self.mode.currentIndex() == 1
        if spectrum:
            matrix = data.spectrum
            levels = (-80, 0)
            y, height = float(data.mu[0])-.5, len(data.mu)
            label = "μ"
        else:
            matrix = data.intensity
            levels = (0., float(matrix.max()) or 1.)
            y, height = -.5-.5/len(matrix), 1.
            label = "θ/2π"
        t = data.time
        step = (t[-1]-t[0])/(matrix.shape[1]-1)
        self.image.setImage(matrix, autoLevels=False, levels=levels)
        self.image.setRect(Qt.QRectF(t[0]-.5*step, y, matrix.shape[1]*step, height))
        self.bar.setLevels(levels)
        self.bar.getAxis("left").setLabel("dB" if spectrum else ("|u|²" if data.scaled else "|A|²"),
                                            color="#294965")
        self.plot.setLabel("left", label, color="#294965")
        self.plot.setLabel("bottom", "T" if data.scaled else "t / μs", color="#294965")
        margin = .055*(t[-1]-t[0])
        positions = [(min(max(t[stage.frame], t[0]+margin), t[-1]-margin), f"α {data.alpha[stage.frame]:.4g}")
                     for stage in data.report.stages if stage.first < stage.last]
        self.plot.getAxis("top").setTicks([positions])
        self.plot.setRange(xRange=(t[0], t[-1]), yRange=(y, y+height), padding=0)

    def clicked(self, event):
        view = self.plot.getViewBox()
        if self.data is not None and view.sceneBoundingRect().contains(event.scenePos()):
            self.seek(self.data.nearest(view.mapSceneToView(event.scenePos()).x()))

    def seek(self, i):
        self.playback.pause()
        self.playback.slider.setValue(i)
        self.mark(i)

    def jump(self, index):
        self.seek(self.data.report.stages[index].frame)

    def mark(self, index):
        if self.data is None:
            return
        self.cursor.setValue(self.data.time[index])
        for button, stage in zip(self.buttons, self.data.report.stages, strict=True):
            button.setChecked(stage.first <= index <= stage.last and stage.last > stage.first)

    def details(self):
        self.playback.pause()
        dialog = W.QDialog(self)
        dialog.setWindowTitle(tr("判据与读数") + " · " + CRITERIA)
        dialog.resize(740, 540)
        layout = W.QVBoxLayout(dialog)
        text = W.QTextBrowser()
        layout.addWidget(text)
        origin = self.data.backend.upper()
        if self.data.seed is not None:
            origin += f" · {tr('种子')} {self.data.seed}"
        sections = [f"<b>{html.escape(origin)}</b><br>", html.escape(tr("相对极差为极差除以均值。右栏为阶段 CSV 的列名。"))]
        for stage in self.data.report.stages:
            title, *lines = stage_details(self.data, stage).splitlines()
            values = []
            for name, value in stage.metrics.items():
                label = html.escape(tr(READINGS[name]))
                number = "—" if value is None else f"{float(value):.7g}"
                values.append(f'<tr><td width="43%">{label}</td><td width="23%">{number}</td>'
                              f'<td style="color:#53667a"><code>{html.escape(name)}</code></td></tr>')
            sections.append(f'<h3 style="color:#087970">{html.escape(title)}</h3>' +
                            "<br>".join(html.escape(line) for line in lines) +
                            '<table width="100%" cellpadding="3">' + "".join(values) + "</table>")
        text.setHtml("".join(sections))
        close = W.QPushButton(tr("关闭"))
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, alignment=Qt.Qt.AlignRight)
        dialog.exec()
        dialog.deleteLater()
