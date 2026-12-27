"""Qt views of a single result. Display choices never change the simulation."""

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from .messages import tr, translate_error
from .hints import bind, plot_topics, source
from .localization import translate_widgets
from .normalized import scales
from .dark import notches
from .literature import CONVERSION, DARK_PRESETS, EXCITATION, FRONTS
from .observables import (ModalTotals, circulating_trace, mean_intensity, reference_frequencies,
                          relative_output, through_power, waveform)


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
        # A time-axis switch does not change the through-port observable.
        key = (kind, normalized) if kind == "cavity" else "port"
        if key not in self._traces:
            if kind == "cavity":
                series = (mean_intensity(p.model, r.amplitudes) if normalized else
                          circulating_trace(p, r.time, r.amplitudes))
            elif p.physical:
                watts = through_power(p, r.time, r.amplitudes)
                series = ModalTotals(watts.total*1e3, watts.comb*1e3)
            else:
                series = relative_output(p, r.amplitudes, self.eta, times=r.time)
            self._traces[key] = series
        return self._traces[key]

    def set_eta(self, eta):
        if eta != self.eta:
            self._traces.pop("port", None)
            self.eta = eta


class PlotPanel(W.QFrame):
    """One plot with a private view range, units and sample readout."""

    changed = Qt.Signal(object)
    activated = Qt.Signal(object)
    removed = Qt.Signal(object)

    def __init__(self, kind, saved=None):
        super().__init__()
        self.setObjectName("panel")
        self.setStyleSheet("""
            QComboBox {padding: 3px 5px}
            QComboBox#content {font-weight: bold; color: #153d60}
            QPushButton {padding: 2px 6px; font-size: 12px; font-weight: normal}
        """)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 5)
        layout.setSpacing(3)
        self.tools = W.QHBoxLayout()
        self.content = selector("图表内容", [
            ("spectrum", "腔内频谱"), ("wave", "快时间波形"),
            ("cavity", "腔内循环功率"), ("port", "波导输出功率"), ("dispersion", "积分色散")])
        self.content.setObjectName("content")
        self.content.setCurrentIndex(self.content.findData(kind))
        self.frequency = selector("光谱横轴", [
            ("mode", "模号 μ"), ("cold", "冷腔 THz"), ("reference", "参考 THz"), ("relative", "相对 GHz")])
        self.scale = selector("光谱纵轴", [("linear", "光子数"), ("db", "dB · 参考 1 光子")])
        self.dispersion_unit = selector("色散纵轴", [("MHz", "MHz"), ("kHz", "kHz")])
        bind(self.dispersion_unit, "积分色散")
        self.wave_unit = selector("快时间纵轴", [
            ("normalized", "归一化强度 |u|²"), ("envelope", "包络强度 |A|²"),
            ("watts", "瞬时循环功率 · W")])
        self.lines = selector("功率曲线", [
            ("both", "总量与梳齿"), ("total", "仅总量"), ("comb", "仅梳齿 · 去泵浦")])
        if saved:
            for name in ("frequency", "scale", "wave_unit", "lines", "dispersion_unit"):
                value = saved.get(name)
                if isinstance(value, str):
                    box = getattr(self, name)
                    box.setCurrentIndex(max(0, box.findData(value)))
        self.preferred_wave = self.wave_unit.currentData()
        self.wave_unit.currentIndexChanged.connect(self.remember_wave)
        self.preferred_frequency = self.frequency.currentData()
        self.frequency.currentIndexChanged.connect(self.remember_frequency)
        self.tools.addWidget(self.content)
        for box in (self.frequency, self.scale, self.wave_unit, self.lines, self.dispersion_unit):
            self.tools.addWidget(box)
            box.currentIndexChanged.connect(self.option_changed)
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
        self.y_labels = None
        self.plot.getAxis("left").geometryChanged.connect(self.fit_y_label)
        # Reserve enough space for signed exponents even on the first paint.
        self.plot.getAxis("left").setStyle(
            autoExpandTextSpace=False, tickTextWidth=self.plot.fontMetrics().horizontalAdvance("-1.5e-100"))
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
        self.remove = W.QPushButton("−")
        self.remove.setAccessibleName("移除图区")
        bind(self.remove, "移除图区")
        self.remove.setCursor(Qt.Qt.PointingHandCursor)
        self.remove.clicked.connect(self.remove_panel)
        self.tools.addWidget(self.remove)
        self.tools.addWidget(self.reset)
        for control in (self.content, self.frequency, self.scale, self.plot.viewport(), self.reset):
            control.installEventFilter(self)
        self.content.currentIndexChanged.connect(self.setup)
        self.setup()
        translate_widgets(self)

    @property
    def kind(self):
        return self.content.currentData()

    def eventFilter(self, obj, event):
        if event.type() in (Qt.QEvent.FocusIn, Qt.QEvent.MouseButtonPress, Qt.QEvent.Wheel):
            self.activated.emit(self)
        return False

    def remove_panel(self):
        self.removed.emit(self)

    def option_changed(self):
        self.changed.emit(self)

    def remember_wave(self):
        self.preferred_wave = self.wave_unit.currentData()

    def remember_frequency(self):
        self.preferred_frequency = self.frequency.currentData()

    def choices(self):
        return dict(kind=self.kind, frequency=self.preferred_frequency, scale=self.scale.currentData(),
                    wave_unit=self.preferred_wave, lines=self.lines.currentData(),
                    dispersion_unit=self.dispersion_unit.currentData())

    def setup(self):
        self.plot.clear()
        self.curve = self.comb = self.stems = self.cursor = self.series = self.times = None
        self.units = None
        self.info.setTextFormat(Qt.Qt.PlainText)
        spectrum = self.kind == "spectrum"
        self.frequency.setVisible(spectrum or self.kind == "dispersion")
        self.dispersion_unit.setVisible(self.kind == "dispersion")
        self.scale.setVisible(spectrum)
        self.wave_unit.setVisible(self.kind == "wave")
        self.lines.setVisible(self.kind in ("cavity", "port"))
        if spectrum:
            self.stems = self.plot.plot(pen=pg.mkPen("#10857d", width=2), connect="pairs")
            self.curve = self.plot.plot(pen=None, symbol="o", symbolBrush="#10857d", symbolPen="w")
        elif self.kind == "wave":
            self.curve = self.plot.plot(pen=pg.mkPen("#305bb2", width=2), fillLevel=0,
                                        antialias=True, brush=(64, 111, 203, 24))
        elif self.kind == "dispersion":
            self.original = self.plot.plot(pen=pg.mkPen("#7c8fbd", width=1.6, style=Qt.Qt.DashLine))
            self.curve = self.plot.plot(pen=pg.mkPen("#087970", width=2), antialias=True,
                                        symbolBrush="#087970", symbolPen="w", symbolSize=5)
        else:
            self.setup_power()
        self.option_changed()

    def update_titles(self, project, normalized):
        self.content.setItemText(self.content.findData("cavity"),
                                 tr("归一化平均强度") if normalized else tr("腔内循环功率"))
        self.content.setItemText(self.content.findData("port"),
                                 tr("波导输出功率") if project.physical else tr("相对输出光子流"))
        self.frequency.setEnabled(project.physical and not normalized)
        with Qt.QSignalBlocker(self.frequency):
            axis = self.preferred_frequency if self.frequency.isEnabled() else "mode"
            self.frequency.setCurrentIndex(self.frequency.findData(axis))
        self.scale.setItemText(0, "|uμ|²" if normalized else tr("光子数"))
        self.scale.setItemText(1, tr("dB · 参考 |uμ|² = 1") if normalized else tr("dB · 参考 1 光子"))

    def reset_zoom(self):
        self.plot.enableAutoRange()

    def fit_y_label(self):
        if self.y_labels is None:
            return
        full, compact, length = self.y_labels
        axis = self.plot.getAxis("left")
        label = full if length <= axis.geometry().height() else compact
        if axis.labelText != label:
            axis.setLabel(label, color="#395671")

    def axes(self, key, x, y, compact):
        if self.plot.getAxis("bottom").labelText != x:
            self.plot.setLabel("bottom", x, color="#395671")
        if self.y_labels is None or self.y_labels[:2] != (y, compact):
            self.y_labels = None
            axis = self.plot.getAxis("left")
            axis.setLabel(y, color="#395671")
            self.y_labels = (y, compact, axis.label.sceneBoundingRect().height())
            self.fit_y_label()
        if key != self.units:
            self.reset_zoom()
            self.units = key

    def frequency_axis(self, model, reference_omega):
        axis = self.frequency.currentData() if self.frequency.isEnabled() else "mode"
        mu = model.mu
        title = tr("模式编号 μ")
        if axis == "cold":
            mu = model.omega/(2*np.pi*1e12)
            title = tr("冷腔频率 / THz")
        elif axis == "reference":
            mu = reference_omega/(2*np.pi*1e12)
            title = tr("参考频率 / THz")
        elif axis == "relative":
            mu = model.mu*(model.d1/(2*np.pi*1e9))
            title = tr("相对参考频率 / GHz")
        return axis, mu, title

    def draw_dispersion(self, project, frame=None, preset=None):
        self.original.clear()
        if project is None:
            self.curve.clear()
            self.info.setText(tr("输入不完整或无效，暂停色散预览。"))
            return
        normalized = project.normalized
        self.dispersion_unit.setVisible(not normalized)
        self.frequency.setEnabled(not normalized)
        t = project.time_s[0] if frame is None else project.time_s[frame]
        m = project.model_at(t)
        reference = reference_frequencies(m, project.detuning_at(t))
        axis, x, title = self.frequency_axis(m, reference)
        unit = self.dispersion_unit.currentData()
        if normalized:
            values = m.dint/scales(m)[0]
            y = "qμ"
        else:
            values = m.dint/(2*np.pi*(1e6 if unit == "MHz" else 1e3))
            y = f"Dᵢₙₜ/(2π) [{unit}]"
        self.axes((axis, normalized, unit), title, y, "qμ" if normalized else unit)
        plot_topics(self.plot, source(self.frequency.currentText()), "积分色散", "积分色散")
        bind(self.info, "积分色散")
        context = tr("当前输入 · 初始失谐") if frame is None else tr("计算结果 · 第 {0} 帧", frame+1)
        if (preset is not None and preset.time_s[0] <= t <= preset.time_s[-1]
                and np.array_equal(preset.model.mu, m.mu)):
            ref = preset.model_at(t)
            baseline = ref.dint/(scales(ref)[0] if normalized else 2*np.pi*(1e6 if unit == "MHz" else 1e3))
            if not np.array_equal(values, baseline):
                # Compare ordinates at identical mode numbers on the current grid.
                self.original.setData(x, baseline)
                context += tr(" · 虚线为内置值（同模）")
        self.info.setText(f"{context}    ·    μ = {m.mu[0]} … {m.mu[-1]}")
        self.curve.setData(x, values, symbol="o" if len(x) <= 129 else None)

    def draw_spectrum(self, model, spec, normalized):
        axis, mu, title = self.frequency_axis(model, spec.reference_omega)
        factor = scales(model)[1]**2 if normalized else 1.
        photons = spec.photons.sum()
        if normalized:
            self.info.setText(tr("{0} 模 · Σ|uμ|² = {1:.6g}", model.mu.size, photons*factor))
        else:
            self.info.setText(tr("{0} 个模式    ·    总光子数 {1:.6g}", model.mu.size, photons))
        values = spec.photons*factor
        floor = 0.
        y = self.scale.itemText(0)
        if self.scale.currentData() == "db":
            db = spec.db + 10*np.log10(factor)
            mu, values = mu[~db.mask], db.compressed()
            y = "dB"
            if values.size:
                floor = np.min(values) - 3
        compact = "dB" if y == "dB" else ("|uμ|²" if normalized else "|aμ|²")
        self.axes((axis, normalized, self.scale.currentData()), title, y, compact)
        plot_topics(self.plot, source(self.frequency.currentText()), source(self.scale.currentText()), "腔内频谱")
        bind(self.info, source(self.scale.itemText(0)))
        self.curve.setData(mu, values, symbolSize=5 if len(mu) > 40 else 8)
        stems = np.column_stack((np.full_like(values, floor), values))
        self.stems.setData(np.repeat(mu, 2), stems.ravel())

    def draw_wave(self, project, pulse, normalized, *, time=None):
        m = project.model if time is None else project.model_at(time)
        valid = m.g0 > 0 and m.kappa[m.pump_index] > 0
        box = self.wave_unit
        for i, enabled in enumerate((valid, project.physical, project.physical)):
            box.model().item(i).setEnabled(bool(enabled))
        unit = self.preferred_wave
        if not box.model().item(box.findData(unit)).isEnabled():
            unit = "normalized" if valid else "envelope"
        if box.currentData() != unit:
            with Qt.QSignalBlocker(box):
                box.setCurrentIndex(box.findData(unit))
        values = waveform(project, pulse, unit, time=time)
        x = pulse.time_s * (m.d1 if normalized else 1e12)
        centered = project.preset in DARK_PRESETS
        if centered:
            # The guide cuts the ring opposite zero. Never track a peak or dip.
            x = x - x[len(x)//2]
            values = np.fft.fftshift(values)
        self.curve.setData(x, values)
        y_label = {"normalized": tr("归一化强度 |u|²"), "envelope": tr("包络强度 |A|²"),
                   "watts": tr("循环功率 / W")}[unit]
        short = {"normalized": "|u|²", "envelope": "|A|²", "watts": "P / W"}
        self.axes((normalized, unit, centered), tr("方位角 θ / rad") if normalized else tr("快时间 τ / ps"),
                  y_label, short[unit])
        plot_topics(self.plot, "angle" if normalized else "fast", source(box.currentText()), "快时间波形")
        bind(self.info, "peaks")
        width = "—"
        if pulse.fwhm_s is not None:
            width = f"{m.d1*pulse.fwhm_s:.5g} rad" if normalized else width_text(pulse.fwhm_s)
        peak = f"≈ {values.max():.6g} W" if unit == "watts" else f"{values.max():.6g}"
        key = project.preset
        if key in FRONTS or key in EXCITATION or (key in CONVERSION and not CONVERSION[key][0]):
            profile = notches(pulse.intensity)
            if profile.count:
                widths = " / ".join(f"{2*np.pi*w:.4g} rad" if normalized else width_text(2*np.pi*w/m.d1)
                                    for w in profile.widths[:3])
                if profile.count > 3:
                    widths += " …"
                text = tr("暗谷 {0}  ·  宽度 {1}  ·  谷底 {2:.5g}", profile.count, widths, values.min())
            else:
                text = tr("连续波") if profile.kind == "cw" else tr("未分辨出高背景上的暗谷")
            bind(self.info, "dips")
        else:
            text = tr("半高峰区 {0}  ·  宽度 {1}  ·  峰值 {2}", pulse.count, width, peak)
        if not valid:
            text += tr("  ·  归一化需要正的 g₀ 和线宽")
        elif unit != self.preferred_wave:
            text += tr("  ·  缺少器件尺度，仅显示无量纲强度")
        self.info.setText(text)

    def setup_power(self):
        self.curve = self.plot.plot(pen=pg.mkPen("#a25612", width=2), antialias=True,
                                    symbol=None, symbolBrush="#a25612", symbolPen="w", symbolSize=10)
        dashed = pg.mkPen("#00776c", width=2, style=Qt.Qt.DashLine)
        self.comb = self.plot.plot(pen=dashed, antialias=True,
                                   symbol=None, symbolBrush="#00776c", symbolPen="w", symbolSize=7)
        self.cursor = pg.InfiniteLine(angle=90, pen=pg.mkPen("#233850", width=1.5))
        self.cursor.setZValue(-1)
        self.plot.addItem(self.cursor, ignoreBounds=True)
        self.series = None

    def draw_power(self, project, traces, normalized, index):
        port = self.kind == "port"
        if port:
            unit = "mW" if project.physical else ""
            y = tr("输出功率 / mW") if project.physical else tr("光子流比")
        else:
            unit = "" if normalized else "W"
            y = "Σ|uμ|²" if normalized else tr("循环功率 / W")
        x = tr("慢时间 T") if normalized else tr("慢时间 t / μs")
        compact = ("P/" + unit) if unit else ("R" if port else "Σ|uμ|²")
        self.axes((self.kind, normalized, unit, self.lines.currentData()), x, y, compact)
        topic = source(self.content.currentText())
        plot_topics(self.plot, "T" if normalized else "slow", topic, "plot")
        bind(self.info, topic)
        self.unit = unit
        self.series = self.times = None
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
        single = len(self.times) == 1
        self.curve.setData(self.times, self.series.total, symbol="o" if single else None)
        self.comb.setData(self.times, self.series.comb, symbol="d" if single else None)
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
