"""Qt views of a single result. Display choices never change the simulation."""

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from .messages import tr, translate_error
from .hints import bind, plot_topics, source
from .localization import translate_widgets
from .normalized import scales
from .plot_axes import RightAxis
from .dark import notches
from .literature import CONVERSION, EXCITATION, FRONTS
from .observables import (ModalTotals, centered_waveform, circulating_trace, mean_intensity,
                          pulse_metrics, reference_frequencies, relative_output, spectrum,
                          spectrum_readout, through_power)


def width_text(seconds):
    if 0 < seconds < 1e-12:
        return f"{seconds*1e15:.5g} fs"
    return f"{seconds*1e12:.5g} ps"


class PlotChoice(W.QComboBox):
    """Reserve space for the visible caption, even on small research pages."""

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        hint.setWidth(self.fontMetrics().horizontalAdvance(self.currentText()) + 32)
        return hint

    def sizeHint(self):
        return self.minimumSizeHint()


def selector(name, options):
    box = PlotChoice()
    box.currentTextChanged.connect(box.updateGeometry)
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


class FieldChart(pg.PlotWidget):
    # QGraphicsView's hint follows the previous scene size. In a resizable
    # scroll area this can permanently lock plots to an earlier window height.
    def sizeHint(self):
        return self.minimumSize()


class PlotPanel(W.QFrame):
    """One plot with a private view range, units and sample readout."""

    changed = Qt.Signal(object)
    activated = Qt.Signal(object)
    removed = Qt.Signal(object)

    def __init__(self, kind, saved=None, *, fixed=False):
        super().__init__()
        self.setObjectName("panel")
        self.setStyleSheet("""
            QComboBox {padding: 3px 5px}
            QComboBox#content {font-weight: bold; color: #153d60}
            QPushButton {padding: 2px 5px; font-size: 12px; font-weight: normal}
            QPushButton#intensity:checked {color: white; background: #087970; border-color: #087970}
            QPushButton#phase:checked {color: white; background: #99336f; border-color: #99336f}
        """)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 4)
        layout.setSpacing(2)
        self.tools = W.QHBoxLayout()
        self.content = selector("图表内容", [
            ("spectrum", "腔内频谱"), ("wave", "快时间波形"),
            ("cavity", "腔内循环功率"), ("port", "波导输出功率"), ("dispersion", "积分色散")])
        self.content.setObjectName("content")
        self.content.setCurrentIndex(self.content.findData(kind))
        self.frequency = selector("光谱横轴", [
            ("mode", "模号 μ"), ("cold", "冷腔 THz"), ("reference", "参考 THz"), ("relative", "相对 GHz")])
        self.scale = selector("光谱纵轴", [("linear", "光子数"), ("db", "dB · 参考 1 光子"),
                                       ("pump", "dB · 泵模"), ("peak", "dB · 最强线")])
        self.scale.setCurrentIndex(1)
        self.dispersion_unit = selector("色散纵轴", [("MHz", "MHz"), ("kHz", "kHz")])
        bind(self.dispersion_unit, "积分色散")
        self.wave_axis = selector("快时间横轴", [("turns", "θ/2π"), ("ps", "τ / ps")])
        self.wave_unit = selector("快时间纵轴", [
            ("normalized", "归一化强度 |u|²"), ("envelope", "包络强度 |A|²"),
            ("watts", "瞬时循环功率 · W")])
        self.lines = selector("功率曲线", [
            ("both", "总量与梳齿"), ("total", "仅总量"), ("comb", "仅梳齿 · 去泵浦")])
        if saved:
            for name in ("frequency", "scale", "wave_axis", "wave_unit", "lines", "dispersion_unit"):
                value = saved.get(name)
                if isinstance(value, str):
                    box = getattr(self, name)
                    index = box.findData(value)
                    if index >= 0:
                        box.setCurrentIndex(index)
        self.preferred_wave = self.wave_unit.currentData()
        self.wave_unit.currentIndexChanged.connect(self.remember_wave)
        self.preferred_frequency = self.frequency.currentData()
        self.frequency.currentIndexChanged.connect(self.remember_frequency)
        self.tools.addWidget(self.content)
        self.show_intensity = W.QPushButton("强度")
        self.show_phase = W.QPushButton("相位")
        for control, name in ((self.show_intensity, "intensity"), (self.show_phase, "phase")):
            control.setObjectName(name)
            control.setCheckable(True)
            control.setChecked(True)
            self.tools.addWidget(control)
            control.clicked.connect(self.toggle_spectrum)
        self.phase_options = W.QPushButton("φ")
        self.phase_options.setAccessibleName("相位设置")
        bind(self.phase_options, "相位")
        self.build_phase_menu(saved or {})
        self.tools.addWidget(self.phase_options)
        for box in (self.frequency, self.scale, self.wave_axis, self.wave_unit, self.lines, self.dispersion_unit):
            self.tools.addWidget(box)
            box.currentIndexChanged.connect(self.option_changed)
        self.link_axes = W.QCheckBox("同刻度")
        self.link_axes.clicked.connect(self.change_link)
        self.tools.addWidget(self.link_axes)
        self.linked = {"cavity": False, "port": False, "dispersion": True}
        for key in self.linked:
            value = (saved or {}).get(key + "_linked")
            if isinstance(value, bool):
                self.linked[key] = value
        self.tools.addStretch()
        layout.addLayout(self.tools)
        self.info = W.QLabel()
        self.info.setObjectName("muted")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.plot = FieldChart(background="w") if fixed else pg.PlotWidget(background="w")
        self.plot.setMinimumSize(285, 94)
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.showGrid(x=False, y=True, alpha=.16)
        self.right = RightAxis(self.plot)
        self.cached_paths = ()
        self.right.main.sigRangeChanged.connect(self.refresh_paths)
        self.right.view.sigRangeChanged.connect(self.refresh_paths)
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
        layout.addWidget(self.plot, 1)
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
        if fixed:
            self.content.hide()
            self.remove.hide()
            self.plot.setMinimumHeight(132)
            layout.setContentsMargins(5, 3, 5, 3)
            self.setAccessibleName(self.content.currentText())
        for control in (self.content, self.frequency, self.scale, self.show_intensity,
                        self.show_phase, self.phase_options, self.plot.viewport(), self.reset):
            control.installEventFilter(self)
        self.content.currentIndexChanged.connect(self.setup)
        self.setup()
        translate_widgets(self)

    @property
    def kind(self):
        return self.content.currentData()

    def build_phase_menu(self, saved):
        menu = W.QMenu(self.phase_options)
        self.phase_options.setMenu(menu)
        group = QtGui.QActionGroup(menu)
        self.raw_phase = menu.addAction("原始复场相位")
        self.relative_phase = menu.addAction("相对腔内泵模")
        for action in (self.raw_phase, self.relative_phase):
            group.addAction(action)
            action.setCheckable(True)
            bind(action, "相位")
        if saved.get("relative_phase") is True:
            self.relative_phase.setChecked(True)
        else:
            self.raw_phase.setChecked(True)
        group.triggered.connect(self.option_changed)
        menu.addSeparator()
        self.gate = menu.addAction("相位门限 · 相对最强线")
        self.gate.setCheckable(True)
        self.gate.setChecked(saved.get("gate") is True)
        entry = W.QWidgetAction(menu)
        self.threshold = W.QDoubleSpinBox()
        self.threshold.setRange(-1e4, 0)
        self.threshold.setSuffix(" dB")
        self.threshold.setAccessibleName("相位门限 · 相对最强线")
        self.threshold.setKeyboardTracking(False)
        for item in (self.gate, self.threshold):
            bind(item, "phase.gate")
        value = saved.get("threshold")
        self.threshold.setValue(value if type(value) in (float, int) and -1e4 <= value <= 0 else -60)
        entry.setDefaultWidget(self.threshold)
        menu.addAction(entry)
        self.threshold.setEnabled(self.gate.isChecked())
        self.gate.toggled.connect(self.threshold.setEnabled)
        self.gate.toggled.connect(self.option_changed)
        self.threshold.valueChanged.connect(self.option_changed)
        self.show_intensity.setChecked(saved.get("spectrum_lines") != "phase")
        self.show_phase.setChecked(saved.get("spectrum_lines") != "intensity")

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

    def change_link(self, checked):
        self.linked[self.kind] = checked
        self.option_changed()

    def choices(self):
        visible = "both"
        if not self.show_phase.isChecked():
            visible = "intensity"
        elif not self.show_intensity.isChecked():
            visible = "phase"
        return dict(version=2, kind=self.kind, frequency=self.preferred_frequency, scale=self.scale.currentData(),
                    spectrum_lines=visible, relative_phase=self.relative_phase.isChecked(),
                    gate=self.gate.isChecked(), threshold=self.threshold.value(),
                    wave_axis=self.wave_axis.currentData(), wave_unit=self.preferred_wave,
                    lines=self.lines.currentData(),
                    dispersion_unit=self.dispersion_unit.currentData(),
                    **{key + "_linked": value for key, value in self.linked.items()})

    def toggle_spectrum(self):
        if not self.show_intensity.isChecked() and not self.show_phase.isChecked():
            self.sender().setChecked(True)
            return
        self.spectrum_controls()
        self.option_changed()

    def spectrum_controls(self):
        spectrum = self.kind == "spectrum"
        self.show_intensity.setVisible(spectrum)
        self.show_phase.setVisible(spectrum)
        self.phase_options.setVisible(spectrum and self.show_phase.isChecked())
        self.scale.setVisible(spectrum and self.show_intensity.isChecked())
        if spectrum:
            self.right.phase(self.show_phase.isChecked(), self.show_intensity.isChecked())

    @Qt.Slot()
    def refresh_paths(self):
        # A synchronous frame and Qt's queued paint can share the same stroke.
        # Discard it entirely for new samples and pans: partial invalidation can
        # leave fragments of the previous waveform in a zoomed viewport.
        for path in self.cached_paths:
            path.setCacheMode(W.QGraphicsItem.CacheMode.NoCache)
            path.setCacheMode(W.QGraphicsItem.CacheMode.DeviceCoordinateCache)

    def setup(self):
        self.cached_paths = ()
        self.plot.clear()
        self.right.view.clear()
        self.right.hide()
        self.link_axes.hide()
        self.link_axes.setChecked(self.linked.get(self.kind, False))
        self.spectral_data = None
        self.curve = self.comb = self.stems = self.cursor = self.series = self.times = None
        self.units = None
        self.y_labels = None
        self.y_color = {"spectrum": "#087970", "dispersion": "#087970", "wave": "#305bb2"}.get(
            self.kind, "#a25612")
        self.info.setTextFormat(Qt.Qt.PlainText)
        spectrum = self.kind == "spectrum"
        self.frequency.setVisible(spectrum or self.kind == "dispersion")
        self.dispersion_unit.setVisible(self.kind == "dispersion")
        self.spectrum_controls()
        self.wave_half_range = .5
        self.wave_axis.hide()
        self.wave_unit.hide()
        self.lines.setVisible(self.kind in ("cavity", "port"))
        if spectrum:
            self.phase_curve = pg.PlotDataItem(pen=None, symbol="o", symbolSize=5,
                                               symbolBrush="#99336f", symbolPen=None)
            self.right.view.addItem(self.phase_curve)
            self.stems = self.plot.plot(pen=pg.mkPen("#10857d", width=1), connect="pairs")
            self.curve = self.plot.plot(pen=None, symbol="o", symbolBrush="#10857d", symbolPen="w")
        elif self.kind == "wave":
            self.curve = self.plot.plot(pen=pg.mkPen("#305bb2", width=2), fillLevel=0,
                                        antialias=True, brush=(64, 111, 203, 24))
            self.cached_paths = (self.curve.curve,)
        elif self.kind == "dispersion":
            self.original = self.plot.plot(pen=pg.mkPen("#5169a3", width=1.6, style=Qt.Qt.DashLine))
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
        self.frequency.setVisible(self.kind in ("spectrum", "dispersion") and self.frequency.isEnabled())
        with Qt.QSignalBlocker(self.frequency):
            axis = self.preferred_frequency if self.frequency.isEnabled() else "mode"
            self.frequency.setCurrentIndex(self.frequency.findData(axis))
        self.scale.setItemText(0, "|uμ|²" if normalized else tr("光子数"))
        self.scale.setItemText(1, tr("dB · 参考 |uμ|² = 1") if normalized else tr("dB · 参考 1 光子"))

    def reset_zoom(self):
        self.plot.enableAutoRange()
        self.right.reset()
        if self.kind == "wave":
            self.plot.setXRange(-self.wave_half_range, self.wave_half_range, padding=0)
        if self.kind == "spectrum":
            self.right.phase(self.show_phase.isChecked(), self.show_intensity.isChecked())
            self.fit_spectrum_x()

    def manual_ranges(self):
        main = self.plot.getViewBox()
        x, y = main.viewRange()
        auto_x, auto_y = main.autoRangeEnabled()
        view = self.right.view
        right = None
        if view.isVisible() and view.mouseEnabled()[1] and not view.autoRangeEnabled()[1]:
            right = view.viewRange()[1]
        return None if auto_x else x, None if auto_y else y, right

    def restore_ranges(self, x, y, right):
        if x is not None:
            self.plot.setXRange(*x, padding=0)
        if y is not None:
            self.plot.setYRange(*y, padding=0)
        if right is not None and self.right.view.mouseEnabled()[1]:
            self.right.view.setYRange(*right, padding=0)

    def fit_spectrum_x(self):
        # Phase lives in the second view. With no intensity points the main
        # view has no data bounds to use for the shared horizontal range.
        if self.spectral_data is None:
            return
        x, _, intensity, _ = self.spectral_data
        if self.show_intensity.isChecked() and intensity.count():
            return
        view = self.plot.getViewBox()
        if view.autoRangeEnabled()[0]:
            margin = abs(x[-1]-x[0]) * .03 if len(x) > 1 else .5
            view.setRange(xRange=(x.min()-margin, x.max()+margin), disableAutoRange=False, padding=0)

    def fit_y_label(self):
        if self.y_labels is None:
            return
        full, compact, length = self.y_labels
        axis = self.plot.getAxis("left")
        label = full if length <= axis.geometry().height() else compact
        if axis.labelText != label:
            axis.setLabel(label, color=self.y_color)
            axis.resizeEvent()

    def axes(self, key, x, y, compact):
        if self.plot.getAxis("bottom").labelText != x:
            self.plot.setLabel("bottom", x, color="#395671")
            self.plot.getAxis("bottom").resizeEvent()
        if self.y_labels is None or self.y_labels[:2] != (y, compact):
            self.y_labels = None
            axis = self.plot.getAxis("left")
            axis.setLabel(y, color=self.y_color)
            # Updating a label after a language change does not necessarily
            # resize its axis. Recenter the text using its new measured width.
            axis.resizeEvent()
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
        if project is None:
            self.original.clear()
            self.right.hide()
            self.link_axes.hide()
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
        compact = "qμ" if normalized else unit
        plot_topics(self.plot, source(self.frequency.currentText()), "积分色散", "积分色散", "积分色散")
        bind(self.info, "积分色散")
        context = tr("当前输入 · 初始失谐") if frame is None else tr("计算结果 · 第 {0} 帧", frame+1)
        compare = False
        if (preset is not None and preset.time_s[0] <= t <= preset.time_s[-1]
                and np.array_equal(preset.model.mu, m.mu)):
            ref = preset.model_at(t)
            baseline = ref.dint/(scales(ref)[0] if normalized else 2*np.pi*(1e6 if unit == "MHz" else 1e3))
            if not np.array_equal(values, baseline):
                # Compare ordinates at identical mode numbers on the current grid.
                compare = True
                self.right.compare(self.original, compact, "#5169a3", linked=self.link_axes.isChecked())
                self.original.setData(x, baseline)
                context += tr(" · 虚线为内置值（同模）")
        if not compare:
            self.original.clear()
            self.right.hide()
        self.link_axes.setVisible(compare)
        self.plot.getAxis("left").setTextPen(self.y_color)
        self.axes((axis, normalized, unit, compare, self.link_axes.isChecked()), title, y, compact)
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
        scale = self.scale.currentData()
        threshold = self.threshold.value() if self.gate.isChecked() else None
        relative = self.relative_phase.isChecked()
        intensity, phase = spectrum_readout(model, spec, scale=scale, normalized=normalized,
                                           relative=relative, threshold=threshold)
        self.spectral_data = mu, model.mu, intensity, phase
        show_i = self.show_intensity.isChecked()
        show_p = self.show_phase.isChecked()
        y = "dB" if scale != "linear" else self.scale.itemText(0)
        compact = "dB" if y == "dB" else ("|uμ|²" if normalized else "|aμ|²")
        self.axes((axis, normalized, scale, show_i, show_p), title, y, compact)
        plot_topics(self.plot, source(self.frequency.currentText()), source(self.scale.currentText()),
                    "腔内频谱", "相位")
        bind(self.info, source(self.scale.itemText(0)))
        details = [self.info.text()]
        if show_i and not intensity.count():
            details.append(tr("泵模为零，无法作为 dB 参考") if scale == "pump" else tr("无非零谱线"))
        if show_p:
            if not phase.count():
                details.append(tr("泵模为零，相对相位无定义") if relative else tr("相位无定义"))
            else:
                details.append(tr("相对腔内泵模") if relative else tr("原始复场相位"))
                if threshold is not None:
                    details.append(tr("门限 {0:g} dB", threshold))
        self.info.setText("  ·  ".join(details))
        self.phase_curve.setData(mu[~np.ma.getmaskarray(phase)], phase.compressed())
        self.curve.setVisible(show_i)
        self.stems.setVisible(show_i)
        x = mu[~np.ma.getmaskarray(intensity)]
        values = intensity.compressed()
        self.curve.setData(x, values, symbolSize=5 if len(mu) > 40 else 8)
        floor = np.min(values) - 3 if scale != "linear" and values.size else 0.
        stems = np.column_stack((np.full_like(values, floor), values))
        self.stems.setData(np.repeat(x, 2), stems.ravel())
        self.fit_spectrum_x()

    def spectrum_tip(self, pos):
        if self.spectral_data is None:
            return ""
        view = self.plot.getViewBox()
        point = self.plot.mapToScene(pos)
        if not view.sceneBoundingRect().contains(point):
            return ""
        x, modes, intensity, phase = self.spectral_data
        index = np.argmin(abs(x - view.mapSceneToView(point).x()))
        lines = [f"μ = {modes[index]}"]
        if self.show_intensity.isChecked():
            value = "—" if np.ma.is_masked(intensity[index]) else f"{intensity[index]:.7g}"
            lines.append(f"{self.scale.currentText()}   {value}")
        if self.show_phase.isChecked():
            name = self.relative_phase.text() if self.relative_phase.isChecked() else self.raw_phase.text()
            value = "—" if np.ma.is_masked(phase[index]) else f"{phase[index]:.7g}"
            lines.append(f"{name} / 2π   {value}")
        return "\n".join(lines)

    def draw_wave(self, project, pulse, normalized, *, time=None):
        m = project.model if time is None else project.model_at(time)
        valid = m.g0 > 0 and m.kappa[m.pump_index] > 0
        self.wave_axis.setVisible(project.physical)
        ps = project.physical and self.wave_axis.currentData() == "ps"
        box = self.wave_unit
        box.setVisible(project.physical)
        for i, enabled in enumerate((valid, project.physical, project.physical)):
            if box.model().item(i).isEnabled() != bool(enabled):
                box.model().item(i).setEnabled(bool(enabled))
                box.view().setRowHidden(i, not enabled)
        unit = self.preferred_wave
        if not box.model().item(box.findData(unit)).isEnabled():
            unit = "normalized" if valid else "envelope"
        if box.currentData() != unit:
            with Qt.QSignalBlocker(box):
                box.setCurrentIndex(box.findData(unit))
        x, values = centered_waveform(project, pulse, unit, ps=ps, time=time)
        period_s = 2*np.pi/m.d1
        self.wave_half_range = period_s*5e11 if ps else .5
        self.curve.setData(x, values)
        self.refresh_paths()
        y_label = {"normalized": tr("归一化强度 |u|²"), "envelope": tr("包络强度 |A|²"),
                   "watts": tr("循环功率 / W")}[unit]
        short = {"normalized": "|u|²", "envelope": "|A|²", "watts": "P / W"}
        self.axes((ps, self.wave_half_range, unit), tr("快时间 τ / ps") if ps else "θ/2π",
                  y_label, short[unit])
        bind(self.wave_axis, "fast" if ps else "angle")
        plot_topics(self.plot, "fast" if ps else "angle", source(box.currentText()), "快时间波形")
        bind(self.info, "peaks")
        width = "—"
        if pulse.fwhm_s is not None:
            width = width_text(pulse.fwhm_s) if ps else tr("{0:.5g} 圈", pulse.fwhm_s/period_s)
        peak = f"≈ {values.max():.6g} W" if unit == "watts" else f"{values.max():.6g}"
        key = project.preset
        if key in FRONTS or key in EXCITATION or (key in CONVERSION and not CONVERSION[key][0]):
            profile = notches(pulse.intensity)
            if profile.count:
                widths = " / ".join(width_text(period_s*w) if ps else tr("{0:.5g} 圈", w)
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
        self.cached_paths = (self.curve.curve, self.comb.curve)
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
        topic = source(self.content.currentText())
        plot_topics(self.plot, "T" if normalized else "slow", topic, "plot", topic)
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
        which = self.lines.currentData()
        linked = self.link_axes.isChecked()
        self.link_axes.setVisible(which == "both" and not unavailable)
        if which == "total" or unavailable:
            self.right.hide()
        else:
            self.right.compare(self.comb, compact, "#00776c", linked=linked, left=which == "both")
        self.plot.getAxis("left").setTextPen("#a25612")
        self.axes((self.kind, normalized, unit, which, linked), x, y, compact)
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
        self.refresh_paths()
        self.curve.setVisible(which != "comb")
        self.comb.setVisible(which != "total")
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


def scrollable_plots(widget):
    """Keep the timeline reachable even when the plots need more height."""
    scroll = W.QScrollArea()
    scroll.setFrameShape(W.QFrame.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setMinimumHeight(175)
    scroll.setWidget(widget)
    return scroll


class FieldPlots(W.QWidget):
    """The paired spectrum and waveform in a scan or literature study."""

    def __init__(self):
        super().__init__()
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.current = None
        self.spectrum = PlotPanel("spectrum", fixed=True)
        self.wave = PlotPanel("wave", fixed=True)
        for panel in (self.spectrum, self.wave):
            layout.addWidget(panel, 1)
            panel.changed.connect(self.refresh)

    def clear(self):
        self.current = None
        self.spectrum.spectral_data = None
        self.spectrum.phase_curve.clear()
        self.spectrum.stems.clear()
        for panel in (self.spectrum, self.wave):
            panel.curve.clear()
            panel.info.clear()
            panel.units = None

    def draw(self, project, state, time, normalized, *, detuning=None):
        model = project.model if time is None else project.model_at(time)
        if detuning is None:
            detuning = project.detuning_at(time)
        spec = spectrum(model, state, detuning=detuning)
        pulse = pulse_metrics(model, state)
        self.current = project, model, time, normalized, spec, pulse
        self.refresh(self.spectrum)
        self.refresh(self.wave)
        return pulse

    def refresh(self, panel):
        if self.current is None:
            return
        project, model, time, normalized, spec, pulse = self.current
        panel.update_titles(project, normalized)
        if panel is self.spectrum:
            panel.draw_spectrum(model, spec, normalized)
        else:
            panel.draw_wave(project, pulse, normalized, time=time)

    def present(self):
        self.spectrum.plot.viewport().repaint()
        self.wave.plot.viewport().repaint()
