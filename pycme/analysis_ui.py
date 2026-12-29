"""Read-only Qt inspector shared by documents, grid points and retained study frames."""
from decimal import Decimal
from functools import partial
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from .analysis import analyze, default_range, flatten, reading_unit, replay_analysis
from .case_readings import PRESETS, references
from .hints import bind
from .localization import StatusLabel, translate_widgets
from .messages import tr, translate_error
from .normalized import scales
from .plot_axes import PlotWidget
from .solve import Trajectory


PAGES = {"time": "时间动力学", "space": "空间结构", "spectrum": "光谱与色散", "power": "功率与效率"}
REASONS = {
    "single_frame": "只有单帧复场", "low_signal": "调制度不足", "few_cycles": "完整周期不足",
    "undersampled": "每周期采样不足", "sampling": "采样不足或间隔不等",
    "irregular": "周期间隔不规则", "changing_drive": "所选时段内驱动变化",
    "transient": "振荡未持续", "inconsistent": "峰值与非泵功率的周期不一致",
    "incomplete": "轨迹未完成", "sparse": "保留帧不连续", "missing_eta": "未设定外耦合占比 η",
    "nonuniform_loss": "逐模损耗需要逐模端口标定", "no_pump": "入射泵浦为零",
}


def _source(page, kind):
    if kind == "project":
        panel = page.case_panel
        if panel is not None and not panel.isHidden():
            if panel.trajectory is None:
                return None
            return panel.project, panel.trajectory, panel.playback
        if page.result is None:
            return None
        return page.analysis_view(page.project), page.result, page.playback
    if kind == "grid":
        from .grid import analysis_input
        point = getattr(page, "field_point", None)
        if point is not None:
            return *analysis_input(page.result, point), page.playback
    elif kind == "batch":
        record = getattr(page, "record", None)
        if record is not None and len(record.indices):
            continuous = np.all(np.diff(record.indices) == 1)
            status = record.status if continuous else "sparse"
            r = Trajectory(record.time[record.indices], record.fields, status)
            return record.project, r, page.playback
    return None


def release_analysis(page):
    dialog = getattr(page, "analysis_dialog", None)
    if dialog is not None:
        dialog.close()
        page.analysis_dialog = None


def translate_analysis(page):
    dialog = getattr(page, "analysis_dialog", None)
    if dialog is not None:
        dialog.translate()


def analysis_menu(page, bar, kind):
    menu = page.analysis_menu = bar.addMenu("分析")
    actions = page.analysis_actions = {}
    page.analysis_dialog = None

    def show(key):
        if key == "case":
            from .case_ui import open_study
            open_study(page)
            return
        inputs = _source(page, kind)
        if inputs is None:
            return
        p, r, playback = inputs
        playback.pause()
        dialog = page.analysis_dialog
        if dialog is None:
            dialog = AnalysisDialog(page, p, r, playback, key)
            page.analysis_dialog = dialog
            dialog.finished.connect(lambda: setattr(page, "analysis_dialog", None))
        else:
            dialog.tabs.setCurrentIndex(list(PAGES).index(key))
        dialog.show()
        dialog.raise_()

    def refresh():
        has_data = _source(page, kind)
        for key in PAGES:
            allowed = has_data is not None
            if allowed and key == "time":
                allowed = len(has_data[1].time) > 1 and has_data[1].status != "sparse"
            actions[key].setEnabled(allowed)
        if kind == "project":
            actions["case"].setVisible(page.editor.base.preset in PRESETS)
            actions["case"].setEnabled(not page.queue.busy(page))

    for key, caption in PAGES.items():
        actions[key] = menu.addAction(caption)
        actions[key].triggered.connect(partial(show, key))
        bind(actions[key], "analysis."+key)
    if kind == "project":
        menu.addSeparator()
        actions["case"] = menu.addAction("案例研究…")
        actions["case"].triggered.connect(partial(show, "case"))
        bind(actions["case"], "analysis.case")
    menu.aboutToShow.connect(refresh)


def _chart():
    graph = PlotWidget(background="white", enableMenu=False)
    graph.setMinimumSize(210, 100)
    graph.setSizePolicy(W.QSizePolicy.Expanding, W.QSizePolicy.Ignored)
    graph.hideButtons()
    graph.showGrid(x=True, y=True, alpha=.12)
    for side in ("left", "bottom"):
        axis = graph.getAxis(side)
        axis.enableAutoSIPrefix(False)
        axis.setPen("#61778a")
        axis.setTextPen("#344f65")
    return graph


class _Reader(Qt.QThread):
    error = ""

    def run(self):
        self.outcome, self.error = None, ""
        try:
            if self.path:
                self.outcome = replay_analysis(self.project, self.trajectory, self.path)
            else:
                self.outcome = analyze(self.project, self.trajectory,
                                       cancelled=self.isInterruptionRequested, **self.options)
        except Exception as error:
            self.error = str(error) or type(error).__name__


def _spin(lo, hi, value):
    box = W.QSpinBox()
    box.setRange(lo, hi)
    box.setValue(value)
    box.setKeyboardTracking(False)
    return box


def _region(plot, bounds, lo, hi, color):
    region = pg.LinearRegionItem((lo, hi), bounds=bounds, brush=pg.mkBrush(*color, 32),
                                 pen=pg.mkPen(*color, width=1.4))
    plot.addItem(region, ignoreBounds=True)
    return region


class AnalysisDialog(W.QDialog):
    def __init__(self, parent, project, trajectory, playback, key="time"):
        super().__init__(parent)
        self.setAttribute(Qt.Qt.WA_DeleteOnClose)
        self.project, self.trajectory, self.playback = project, trajectory, playback
        self.report = None
        self.reader = _Reader(self)
        self.reader.project, self.reader.trajectory = project, trajectory
        self.reader.finished.connect(self.finished_reading)
        self.setWindowTitle("轨迹分析 · pyCME")
        screen = self.screen().availableGeometry()
        self.resize(min(1070, screen.width()-32), min(740, screen.height()-54))
        self.reader.pending = False
        m, t = project.model, trajectory.time
        count = len(t)
        frame = playback.slider.value() if playback else count-1
        self.frame = _spin(0, count-1, frame)
        self.frame.valueChanged.connect(self.frame_changed)
        if playback:
            playback.slider.valueChanged.connect(self.frame.setValue)
        self.temporal = count > 1 and trajectory.status != "sparse"
        scaled = m.g0 > 0 and m.kappa[m.pump_index] > 0
        rate, self.factor = scales(m) if scaled else (1., 1.)
        self.unit = "T" if scaled else "s"
        self.time = t*rate
        self.tabs = W.QTabBar()
        self.tabs.setExpanding(True)
        for name in PAGES.values():
            self.tabs.addTab(tr(name))
        self.tabs.setTabEnabled(0, self.temporal)
        self.tabs.setCurrentIndex(list(PAGES).index(key) if self.temporal or key != "time" else 1)
        layout = W.QVBoxLayout(self)
        layout.addWidget(self.tabs)

        self.drawer = W.QToolButton()
        self.drawer.setCheckable(True)
        self.drawer.setChecked(True)
        self.drawer.setToolButtonStyle(Qt.Qt.ToolButtonTextBesideIcon)
        self.drawer.setArrowType(Qt.Qt.DownArrow)
        self.drawer.setText("观察区间与谱带")
        tools = W.QHBoxLayout()
        tools.addWidget(self.drawer)
        tools.addStretch()
        self.series = W.QComboBox()
        for title in ("分带振荡", "峰值与非泵功率", "慢时间频谱", "固定角度 · 交替强度"):
            self.series.addItem(title)
        self.series.model().item(3).setEnabled(False)
        self.series.currentIndexChanged.connect(self.refresh_view)
        tools.addWidget(self.series)
        layout.addLayout(tools)
        self.settings = W.QWidget()
        self.settings.setSizePolicy(W.QSizePolicy.Expanding, W.QSizePolicy.Minimum)
        self.drawer.toggled.connect(self.toggle)
        controls = W.QGridLayout(self.settings)
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setRowMinimumHeight(0, 136)
        self.overview = _chart()
        self.overview.setMinimumHeight(118)
        self.overview.setVisible(self.temporal)
        self.interval = None
        self.start = self.end = None
        if self.temporal:
            first, last = default_range(project, t)
            comb = np.sum(abs(trajectory.amplitudes[:, m.mu != 0]*self.factor)**2, axis=1)
            self.overview.plot(self.time, comb, pen=pg.mkPen("#087970", width=1.3))
            self.interval = _region(self.overview, (self.time[0], self.time[-1]),
                                    self.time[first], self.time[last], (0, 122, 118))
            self.frame_cursor = pg.InfiniteLine(self.time[frame], pen="#b35d16")
            self.overview.addItem(self.frame_cursor, ignoreBounds=True)
            self.interval.sigRegionChanged.connect(self.mark)
            self.mark()
        controls.addWidget(self.overview, 0, 0)
        self.spectral = _chart()
        bind(self.overview, "analysis.time")
        bind(self.spectral, "analysis.bands")
        bind(self.series, "analysis.series")
        self.spectral.setMinimumHeight(118)
        self.spectrum_line = self.spectral.plot(pen=pg.mkPen("#354e65", width=1.4))
        controls.addWidget(self.spectral, 0, 1)
        lo, hi = int(m.mu[0]), int(m.mu[-1])
        radius = min(5, -lo, hi)
        self.band_a = _region(self.spectral, (lo, hi), -radius, max(lo, -1), (0, 121, 112))
        self.band_b = _region(self.spectral, (lo, hi), min(hi, 1), radius, (195, 96, 26))
        self.band_analysis = W.QCheckBox("分带分析")
        bind(self.band_analysis, "analysis.bands")
        self.band_analysis.setChecked(bool(radius))
        self.band_analysis.setVisible(self.temporal)
        for band in (self.band_a, self.band_b):
            band.setVisible(bool(radius) and self.temporal)
            band.sigRegionChanged.connect(self.changed)
        self.include = W.QCheckBox("谱带包含泵模")
        bind(self.include, "analysis.bands")
        self.include.setVisible(self.temporal)
        self.include.setEnabled(bool(radius))
        self.ranges = W.QLabel()
        self.ranges.setWordWrap(True)
        self.ranges.setTextInteractionFlags(Qt.Qt.TextSelectableByMouse)
        row = W.QHBoxLayout()
        row.addWidget(self.ranges, 1)
        row.addWidget(self.band_analysis)
        row.addWidget(self.include)
        controls.addLayout(row, 1, 0, 1, 2)

        self.threshold = W.QDoubleSpinBox()
        self.threshold.setDecimals(3)
        self.threshold.setRange(-300., -.001)
        self.threshold.setValue(-30.)
        self.threshold.setKeyboardTracking(False)
        self.order = _spin(0, max(-lo, hi), 8 if (project.preset or "").startswith("E10") else 0)
        self.size_box = W.QComboBox()
        for size in (1024, 2048, 4096, 8192, 16384, 32768, 65536):
            if size >= len(m.mu):
                self.size_box.addItem(str(size), size)
        self.size_box.setCurrentIndex(max(0, self.size_box.findData(4096)))
        herr = project.scan is not None and (project.preset or "").startswith("E12-")
        self.main = _spin(1, 32768, 30 if herr else 80)
        self.far_left = _spin(1, 32768, 55 if herr else 360)
        self.far_right = _spin(1, 32768, 80 if herr else 440)
        boxes = W.QGridLayout()
        items = (("帧索引", self.frame), ("重建点数", self.size_box), ("格点门限 / dB", self.threshold),
                 ("梳距检验 k", self.order), ("主谱半径", self.main),
                 ("远端 |μ| 起", self.far_left), ("远端 |μ| 止", self.far_right))
        for i, (name, control) in enumerate(items):
            caption = W.QLabel(name)
            boxes.addWidget(caption, 0, i)
            boxes.addWidget(control, 1, i)
            bind(control, "analysis.spectrum" if i >= 4 else "analysis.space")
            if control is not self.frame:
                signal = control.currentIndexChanged if control is self.size_box else control.valueChanged
                signal.connect(self.changed)
        self.band_analysis.toggled.connect(self.toggle_bands)
        self.include.toggled.connect(self.changed)
        controls.addLayout(boxes, 2, 0, 1, 2)
        self.settings.setMinimumHeight(136 + 2*controls.verticalSpacing()
                                       + row.minimumSize().height() + boxes.minimumSize().height())
        layout.addWidget(self.settings)
        self.apply_button = W.QPushButton("计算读数")
        self.apply_button.setObjectName("primary")
        self.apply_button.clicked.connect(lambda: self.apply())
        self.open_button = W.QPushButton("重开分析记录")
        self.open_button.clicked.connect(self.reopen)
        self.json_button = W.QPushButton("另存分析 JSON")
        self.csv_button = W.QPushButton("导出读数 CSV")
        self.json_button.clicked.connect(lambda: self.save(False))
        self.csv_button.clicked.connect(lambda: self.save(True))
        commands = W.QHBoxLayout()
        self.status = StatusLabel()
        self.status.setWordWrap(True)
        commands.addWidget(self.status, 1)
        for button in (self.apply_button, self.open_button, self.json_button, self.csv_button):
            button.setAutoDefault(False)
            commands.addWidget(button)
        layout.addLayout(commands)
        self.split = W.QSplitter()
        self.plot = _chart()
        self.table = W.QTableWidget(0, 2)
        self.table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, W.QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, W.QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.split.addWidget(self.plot)
        self.split.addWidget(self.table)
        self.split.setSizes([550, 410])
        layout.addWidget(self.split, 1)
        self.tabs.currentChanged.connect(self.refresh_view)
        self.guide = W.QLabel()
        self.guide.setWordWrap(True)
        self.guide.setTextInteractionFlags(Qt.Qt.TextSelectableByMouse)
        layout.addWidget(self.guide)
        self.frame_changed(frame)
        self.translate()
        self.apply()

    def toggle(self, expanded):
        self.settings.setVisible(expanded)
        self.drawer.setArrowType(Qt.Qt.DownArrow if expanded else Qt.Qt.RightArrow)

    def toggle_bands(self, enabled):
        for region in (self.band_a, self.band_b):
            region.setVisible(enabled and self.temporal)
        self.include.setEnabled(enabled)
        self.changed()

    def selected_bands(self):
        return () if not self.band_analysis.isChecked() else tuple(
            tuple(round(v) for v in region.getRegion()) for region in (self.band_a, self.band_b))

    def mark(self):
        self.start, self.end = (int(np.argmin(abs(self.time-x))) for x in self.interval.getRegion())
        if self.playback:
            self.playback.slider.mark((self.start, self.end))
        if hasattr(self, "ranges"):
            self.changed()

    def frame_changed(self, index):
        if self.playback:
            self.playback.slider.setValue(index)
        if self.temporal:
            self.frame_cursor.setValue(self.time[index])
        m = self.project.model
        amp = abs(self.trajectory.amplitudes[index])*self.factor
        mask = amp > 0
        self.spectrum_line.setData(m.mu[mask], 20*np.log10(amp[mask]))
        self.changed()

    def changed(self):
        bands = self.selected_bands()
        if self.temporal:
            text = "  ·  ".join(f"{key}   μ = {a}…{b}" for key, (a, b) in zip("AB", bands))
            self.ranges.setText(f"{self.unit} = {self.time[self.start]:.6g}…{self.time[self.end]:.6g}    {text}")
        self.reader.pending = True
        self.json_button.setEnabled(False)
        self.csv_button.setEnabled(False)
        if self.report is not None:
            self.status.report("选区已更改。请重新计算读数。")

    def apply(self, path=None):
        if self.reader.isRunning():
            return
        self.reader.project = self.project
        self.reader.options = dict(first=self.start, last=self.end, frame=self.frame.value(),
                                   bands=self.selected_bands(), include_pump=self.include.isChecked(),
                                   threshold_db=self.threshold.value(), order=self.order.value() or None,
                                   size=self.size_box.currentData(), main_radius=self.main.value(),
                                   far_window=(self.far_left.value(), self.far_right.value()))
        if not self.temporal:
            self.reader.options.update(first=self.frame.value(), last=self.frame.value())
        self.reader.path = path
        self.reader.pending = False
        self.apply_button.setEnabled(False)
        self.open_button.setEnabled(False)
        self.json_button.setEnabled(False)
        self.csv_button.setEnabled(False)
        self.status.report("正在分析…")
        self.reader.start()

    def restore(self, options):
        indices = ((self.order, options["order"] or 0), (self.main, options["main_radius"]),
                   (self.far_left, options["far_window"][0]), (self.far_right, options["far_window"][1]))
        if any(value > 2**31-1 for _, value in indices):
            raise ValueError(tr("记录中的模号超出桌面输入范围。"))
        self.frame.setValue(options["frame"])
        if self.temporal:
            self.interval.setRegion([self.time[options[k]] for k in ("first", "last")])
        self.band_analysis.setChecked(bool(options["bands"]))
        for region, limits in zip((self.band_a, self.band_b), options["bands"]):
            region.setRegion(limits)
        self.include.setChecked(options["include_pump"])
        # Python records need not use the default GUI increments or window bounds.
        floor = options["threshold_db"]
        self.threshold.setDecimals(max(3, -Decimal(str(floor)).as_tuple().exponent))
        self.threshold.setRange(min(-300., floor), max(-.001, floor))
        self.threshold.setValue(floor)
        for control, value in indices:
            control.setMaximum(max(control.maximum(), value))
            control.setValue(value)
        size = options["size"]
        if self.size_box.findData(size) < 0:
            self.size_box.addItem(str(size), size)
        self.size_box.setCurrentIndex(self.size_box.findData(size))

    def finished_reading(self):
        self.open_button.setEnabled(True)
        self.apply_button.setEnabled(True)
        if self.reader.error:
            self.status.report("分析失败    {0}", partial(translate_error, self.reader.error))
            return
        if self.reader.pending:
            self.status.report("选区已更改。请重新计算读数。")
            return
        if self.reader.path:
            try:
                self.restore(self.reader.outcome.selection)
            except ValueError as error:
                self.status.report("分析失败    {0}", str(error))
                return
            self.reader.pending = False
        self.report = self.reader.outcome
        self.json_button.setEnabled(True)
        self.csv_button.setEnabled(True)
        self.status.report("已分析第 {0} 至 {1} 帧，单帧读数取第 {2} 帧。",
                           *(self.report.selection[k] for k in ("first", "last", "frame")))
        if not self.report.spectra and self.series.currentIndex() == 2:
            self.series.setCurrentIndex(1)
        self.series.model().item(2).setEnabled(bool(self.report.spectra))
        self.series.model().item(0).setEnabled("band_a" in self.report.traces)
        self.series.model().item(3).setEnabled("even" in self.report.traces)
        if "even" not in self.report.traces and self.series.currentIndex() == 3:
            self.series.setCurrentIndex(1)
        if "band_a" not in self.report.traces and self.series.currentIndex() == 0:
            self.series.setCurrentIndex(1)
        self.refresh_view()

    def refresh_view(self):
        page = list(PAGES)[self.tabs.currentIndex()]
        self.series.setVisible(page == "time")
        bind(self.plot, "analysis."+page)
        if self.report is None:
            return
        report = self.report
        values = report.metrics
        self.plot.clear()
        traces = report.traces
        x = traces["time"]
        yunit = values["intensity_unit"]
        frame = report.selection["frame"]
        field = self.trajectory.amplitudes[frame]
        mode = self.project.model.mu
        blue = "#006d77"
        amber = "#b85821"

        def curve(abscissa, data, color=blue):
            symbols = dict(symbol="o", symbolSize=6, symbolBrush=color) if len(data) == 1 else {}
            self.plot.plot(abscissa, data, pen=pg.mkPen(color, width=1.6), **symbols)

        bottom = self.unit
        if page == "time":
            series = self.series.currentIndex()
            if series == 2 and report.spectra:
                for key, color in (("comb", blue), ("peak", amber)):
                    y = report.spectra[key]
                    curve(report.spectra["frequency"], y/y.max() if y.max() else y, color)
                left = tr("归一化振幅")
                bottom = tr("频率") + " / " + reading_unit("frequency", self.unit)
                legend = tr("非泵功率 · 峰值强度")
            elif series == 3 and "even" in traces:
                curve(x, traces["even"], blue)
                curve(x, traces["odd"], amber)
                left = tr("强度") + " / " + yunit
                legend = tr("θ = jπ/4 的平均强度 · 偶数 j 与奇数 j")
            else:
                keys = ("band_a", "band_b") if series == 0 and "band_a" in traces else ("comb", "peak")
                for key, color in zip(keys, (blue, amber)):
                    curve(x, traces[key], color)
                left = tr("强度") + " / " + yunit
                legend = tr("谱带 A · 谱带 B") if keys[0] == "band_a" else tr("非泵功率 · 峰值强度")
        elif page == "space" and "angle" in traces:
            curve(x, traces["angle"])
            if "peak_angle" in traces:
                curve(x, traces["peak_angle"], amber)
            legend = tr("环形矩 · 峰位")
            left = "θ / rad"
        elif page == "space":
            size = report.selection["size"]
            bins = np.zeros(size, complex)
            bins[mode % size] = field*self.factor
            curve(np.arange(size)/size-.5, np.fft.fftshift(abs(np.fft.ifft(bins, norm="forward"))**2))
            legend, bottom = tr("快时间波形"), "θ / 2π"
            left = tr("强度") + " / " + yunit
        elif page == "spectrum":
            mask = abs(field) > 0
            curve(mode[mask], 20*np.log10(abs(field[mask])*self.factor))
            for side in ("left", "right"):
                mu = values["spectrum"][side]["mu"]
                if mu is not None:
                    self.plot.addItem(pg.InfiniteLine(mu, pen=pg.mkPen(amber), label=f"μ = {mu}"))
            legend, bottom = tr("频谱与远端峰"), "μ"
            left = tr("强度") + " / dB " + f"(ref. 1 {yunit})"
        else:
            curve(x, traces["comb"])
            curve(x, traces["total"], amber)
            legend = tr("非泵功率 · 总功率")
            left = tr("模强度之和") + " / " + yunit
        self.plot.setTitle(legend, color="#344f65", size="10pt")
        self.plot.setLabel("bottom", bottom)
        self.plot.setLabel("left", left)
        self.plot.enableAutoRange()
        if self.temporal:
            self.overview.setLabel("bottom", self.unit)
            self.overview.setLabel("left", "B / " + yunit)
        self.spectral.setLabel("bottom", "μ")
        self.spectral.setLabel("left", tr("强度") + " / dB")
        self.table.setHorizontalHeaderLabels([tr("物理量"), tr("当前读数")])
        rows = []
        for key, value in flatten(values):
            name = key.split(".")[0]
            if name not in DISPLAY[page] or (key.endswith("reason") and not value):
                continue
            label = " · ".join(tr(LABELS.get(word, word)) for word in key.split("."))
            unit = reading_unit(key, self.unit)
            shown = reading(value, unit, key)
            rows.append((label, shown))
        self.table.setRowCount(len(rows))
        for i, pair in enumerate(rows):
            for j, text in enumerate(pair):
                item = W.QTableWidgetItem(text)
                item.setToolTip(text)
                self.table.setItem(i, j, item)
        preset = self.project.preset
        if preset in PRESETS:
            titles = ("论文", "理论与方法", "本机基准")
            self.guide.setText("\n".join(f"{tr(label)}  ·  {value}"
                                        for label, value in zip(titles, references(preset))))
        else:
            self.guide.setText(tr("拖动色块选择时间与两组模号。读数取自已有复场，调整选区后请重新计算读数。"))

    def translate(self):
        translate_widgets(self)
        for i, name in enumerate(PAGES.values()):
            self.tabs.setTabText(i, tr(name))
        self.refresh_view()

    def reopen(self):
        path, _ = W.QFileDialog.getOpenFileName(self, tr("重开分析记录"), "", "JSON (*.json)")
        if path:
            self.apply(path)

    def save(self, csv):
        if self.reader.pending or self.reader.isRunning() or self.report is None:
            return
        suffix = "csv" if csv else "json"
        name = "导出读数 CSV" if csv else "另存分析 JSON"
        path, _ = W.QFileDialog.getSaveFileName(
            self, tr(name), "analysis."+suffix, f"{suffix.upper()} (*.{suffix})",
            options=W.QFileDialog.DontConfirmOverwrite)
        if not path:
            return
        try:
            path = Path(path)
            if not path.suffix:
                path = path.with_suffix("."+suffix)
            if csv:
                self.report.export_csv(path)
            else:
                self.report.save(path)
            self.status.report("已保存    {0}", path.name)
        except (OSError, ValueError) as error:
            self.status.report("导出失败    {0}", partial(translate_error, str(error)))

    def done(self, code):
        if self.reader.isRunning():
            self.reader.requestInterruption()
            self.reader.wait()
        if self.playback:
            self.playback.slider.mark(None)
        super().done(code)


def reading(value, unit="1", key=""):
    if value is None:
        return tr("未分辨")
    if isinstance(value, bool):
        return tr("是" if value else "否")
    if isinstance(value, str):
        return tr(REASONS.get(value, value))
    if key in ("internal", "external", "residual_pump", "comb_fraction", "pattern.comb_fraction", "probe_span"):
        return f"{value:.6%}"
    return f"{value:.9g}" + (" "+unit if unit != "1" else "")


DISPLAY = {
    "time": ("period", "frequency", "frequency_hz", "resolution", "reason", "comb_span",
             "phase_rad", "correlation", "peak", "comb", "start", "stop"),
    "space": ("pattern_order", "pattern", "peak_to_mean", "fwhm_rad", "speed", "peak_speed",
              "speed_z", "residual", "peak_residual", "frame_time", "ripple_negative", "ripple_positive"),
    "spectrum": ("spectrum", "roots", "gvd_zero", "alpha", "b", "r", "prediction", "frame_time"),
    "power": ("internal", "external", "residual_pump", "balance", "eta", "storage", "loss",
              "port_residual", "port_reason", "x", "alpha", "peak_to_mean", "frame_time"),
}

LABELS = {
    "period": "周期", "frequency": "频率", "frequency_hz": "实际频率", "resolution": "频率分辨率",
    "reason": "周期判据", "comb_span": "非泵相对极差", "phase_rad": "功率相位差 B−A",
    "correlation": "分带相关系数", "peak": "峰值", "comb": "非泵", "cycles": "完整周期数",
    "jitter": "周期波动", "start": "区间起点", "stop": "区间终点", "frame_time": "取样时刻",
    "speed": "角漂移速度", "peak_speed": "峰位速度", "speed_z": "漂移速度 v_z",
    "residual": "环形矩拟合残差", "peak_residual": "峰位拟合残差", "pattern_order": "环上周期数",
    "pattern": "图案", "spacing": "格点间隔", "peak_count": "峰数", "gaps": "相邻峰距 / 圈",
    "strongest_pair": "最强模对", "harmonic_ratio": "谐波功率比", "off_lattice": "格点外份额",
    "comb_fraction": "非泵份额", "peak_to_mean": "峰均比", "fwhm_rad": "半高全宽",
    "ripple_negative": "负向起伏 σ(I)/峰值 · 0.3–1.2 rad",
    "ripple_positive": "正向起伏 σ(I)/峰值 · 0.3–1.2 rad",
    "spectrum": "频谱", "moment": "全谱一阶矩", "main_mu": "主峰模号", "main_interp": "主峰插值",
    "main_power": "主峰强度", "left": "左翼", "right": "右翼", "mu": "μ", "power": "强度",
    "background": "背景中值", "visible": "可分辨", "relative": "相对主峰",
    "roots": "冷腔零点", "gvd_zero": "零色散模", "prediction": "理论", "root": "非零根",
    "center": "色散波中心", "width": "色散波宽度", "recoil": "谱反冲",
    "alpha": "Δ", "x": "X", "b": "D₂ / κ", "r": "D₃ / D₂", "eta": "η",
    "internal": "腔内非泵份额", "external": "外转换效率", "residual_pump": "剩余泵透射",
    "balance": "1 − ηext − Tpump", "storage": "储能变化项", "loss": "内损耗项",
    "port_residual": "端口收支残差", "port_reason": "端口条件",
}
