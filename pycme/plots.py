"""Qt views of a single result. Display choices never change the simulation."""

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from .messages import tr, translate_error
from .normalized import scales
from .observables import (ModalTotals, circulating_power, mean_intensity, relative_output,
                          through_power, waveform)


def width_text(seconds):
    if 0 < seconds < 1e-12:
        return f"{seconds*1e15:.5g} fs"
    return f"{seconds*1e12:.5g} ps"


def selector(name, options):
    box = W.QComboBox()
    box.setSizeAdjustPolicy(W.QComboBox.AdjustToContents)
    box.setAccessibleName(name)
    for key, title in options:
        box.addItem(title, key)
    return box


class SlowTraces:
    """Compute each pair of traces once per loaded result, shared across panels."""

    def __init__(self, project, result):
        self.project = project
        self.result = result
        self._traces = {}
        self.eta = None

    def get(self, kind, normalized):
        p, r = self.project, self.result
        key = (kind, normalized)
        if key not in self._traces:
            if kind == "cavity":
                measure = mean_intensity if normalized else circulating_power
                series = measure(p.model, r.amplitudes)
            elif p.physical:
                watts = through_power(p, r.time, r.amplitudes)
                series = ModalTotals(watts.total*1e3, watts.comb*1e3)
            else:
                series = relative_output(p, r.amplitudes, self.eta)
            self._traces[key] = series
        return self._traces[key]

    def set_eta(self, eta):
        if eta != self.eta:
            self._traces.pop(("port", True), None)
            self.eta = eta


class PlotPanel(W.QFrame):
    """One plot with a private view range, units and sample readout."""

    def __init__(self, title):
        super().__init__()
        self.setObjectName("panel")
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 5)
        layout.setSpacing(3)
        self.tools = W.QHBoxLayout()
        self.heading = W.QLabel(title)
        self.heading.setObjectName("title")
        self.tools.addWidget(self.heading)
        self.tools.addStretch()
        layout.addLayout(self.tools)
        self.info = W.QLabel()
        self.info.setObjectName("muted")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.plot = pg.PlotWidget(background="w")
        self.plot.setMinimumSize(285, 94)
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.showGrid(x=False, y=True, alpha=.16)
        for side in ("left", "bottom"):
            axis = self.plot.getAxis(side)
            axis.enableAutoSIPrefix(False)
            axis.setTextPen("#456078")
            axis.setPen("#cbd7df")
        layout.addWidget(self.plot)
        self.reset = W.QPushButton("复位")
        self.reset.setObjectName("resetZoom")
        self.reset.setCursor(Qt.Qt.PointingHandCursor)
        self.reset.clicked.connect(self.reset_zoom)
        self.tools.addWidget(self.reset)
        self.units = None

    def reset_zoom(self):
        self.plot.enableAutoRange()

    def axes(self, key, x, y):
        self.plot.setLabel("bottom", x, color="#395671")
        self.plot.setLabel("left", y, color="#395671")
        if key != self.units:
            self.reset_zoom()
            self.units = key

    def setup_wave(self):
        self.wave_unit = selector("快时间纵轴", [
            ("normalized", "归一化强度 |u|²"),
            ("envelope", "包络强度 |A|²"),
            ("watts", "瞬时循环功率 · W"),
        ])
        self.tools.insertWidget(1, self.wave_unit)
        self.curve = self.plot.plot(pen=pg.mkPen("#305bb2", width=2), fillLevel=0,
                                    antialias=True, brush=(64, 111, 203, 24))

    def draw_wave(self, project, pulse, normalized):
        m = project.model
        valid = m.g0 > 0 and m.kappa[m.pump_index] > 0
        box = self.wave_unit
        for i, enabled in enumerate((valid, project.physical, project.physical)):
            box.model().item(i).setEnabled(bool(enabled))
        unit = box.currentData()
        if not box.model().item(box.currentIndex()).isEnabled():
            unit = "normalized" if valid else "envelope"
            with Qt.QSignalBlocker(box):
                box.setCurrentIndex(box.findData(unit))
        values = waveform(project, pulse, unit)
        x = pulse.time_s * (m.d1 if normalized else 1e12)
        self.curve.setData(x, values)
        y_label = {"normalized": tr("归一化强度 |u|²"), "envelope": tr("包络强度 |A|²"),
                   "watts": tr("循环功率 / W")}[unit]
        self.axes((normalized, unit), tr("方位角 θ / rad") if normalized else tr("快时间 τ / ps"),
                  y_label)
        width = "—"
        if pulse.fwhm_s is not None:
            width = f"{m.d1*pulse.fwhm_s:.5g} rad" if normalized else width_text(pulse.fwhm_s)
        peak = f"≈ {values.max():.6g} W" if unit == "watts" else f"{values.max():.6g}"
        text = tr("半高峰区 {0}  ·  宽度 {1}  ·  峰值 {2}", pulse.count, width, peak)
        if not valid:
            text += tr("  ·  归一化需要正的 g₀ 和线宽")
        self.info.setText(text)

    def setup_power(self):
        self.heading.hide()
        self.content = selector("图表内容", [
            ("cavity", "腔内循环功率"), ("port", "波导输出功率")])
        self.lines = selector("功率曲线", [
            ("both", "总量与梳齿"), ("total", "仅总量"), ("comb", "仅梳齿 · 去泵浦")])
        self.tools.insertWidget(0, self.content)
        self.tools.insertWidget(1, self.lines)
        self.curve = self.plot.plot(pen=pg.mkPen("#a25612", width=2), antialias=True)
        dashed = pg.mkPen("#00776c", width=2, style=Qt.Qt.DashLine)
        self.comb = self.plot.plot(pen=dashed, antialias=True)
        self.cursor = pg.InfiniteLine(angle=90, pen=pg.mkPen("#233850", width=1.5))
        self.plot.addItem(self.cursor, ignoreBounds=True)
        self.series = None

    def draw_power(self, project, traces, normalized, index):
        port = self.content.currentData() == "port"
        self.content.setItemText(self.content.findData("cavity"),
                                 tr("归一化平均强度") if normalized else tr("腔内循环功率"))
        self.content.setItemText(self.content.findData("port"),
                                 tr("波导输出功率") if project.physical else tr("相对输出光子流"))
        if port:
            unit = "mW" if project.physical else ""
            y = tr("输出功率 / mW") if project.physical else tr("光子流比")
        else:
            unit = "" if normalized else "W"
            y = "Σ|uμ|²" if normalized else tr("循环功率 / W")
        x = tr("慢时间 T") if normalized else tr("慢时间 t / μs")
        self.axes((self.content.currentData(), normalized, unit, self.lines.currentData()), x, y)
        self.unit = unit
        self.series = None
        self.cursor.hide()
        unavailable = ""
        if traces is None:
            unavailable = tr("运行仿真后显示慢时间曲线。")
        elif port and not project.physical and traces.eta is None:
            unavailable = tr("请填写外耦合占比 η（0 < η ≤ 1）。")
        else:
            try:
                self.series = traces.get(self.content.currentData(), normalized)
            except (ArithmeticError, ValueError) as error:
                unavailable = translate_error(error)
        self.lines.setEnabled(not unavailable)
        if unavailable:
            self.curve.clear()
            self.comb.clear()
            self.info.setTextFormat(Qt.Qt.PlainText)
            self.info.setText(unavailable)
            return
        self.info.setTextFormat(Qt.Qt.RichText)
        self.times = traces.result.time * (scales(project.model)[0] if normalized else 1e6)
        self.curve.setData(self.times, self.series.total)
        self.comb.setData(self.times, self.series.comb)
        self.curve.setVisible(self.lines.currentData() != "comb")
        self.comb.setVisible(self.lines.currentData() != "total")
        self.cursor.show()
        self.mark_sample(index)

    def mark_sample(self, index):
        if self.series is None:
            return
        self.cursor.setValue(self.times[index])
        readings = []
        if self.curve.isVisible():
            name = tr("总功率") if self.unit else tr("总量")
            readings.append(f'<span style="color:#a25612">━━ {name} '
                            f'{self.series.total[index]:.6g} {self.unit}</span>')
        if self.comb.isVisible():
            name = tr("梳齿 · 去泵浦")
            readings.append(f'<span style="color:#00776c">┄┄ {name} '
                            f'{self.series.comb[index]:.6g} {self.unit}</span>')
        if self.unit == "mW":
            readings.append(tr("参考频率近似"))
        self.info.setText(" &nbsp; ".join(readings))
