"""A single device or fixed-X draft. Units are presentation, never stored input."""
from copy import copy
from dataclasses import replace
import math
from pathlib import Path
import secrets

import numpy as np
from PySide6 import QtCore as Qt, QtWidgets as W

from .controls import Section, Segments, Selector
from .cuda_plan import RADICES
from .dispersion import ModalData, _configure_modes, mode_limits
from .herr import D2_HZ, D3_HZ
from .hints import bind
from .literature import EXCITATION, HERR_PRESETS, TITLES, example
from .messages import tr, translate_error
from .normalized import from_device, scales
from .parameters import exchange_coordinates
from .project import CENTER_NOISE, MAX_JSON_BYTES, check_budget
from .segment_editor import SegmentTable
from .solve import DEFAULT_ATOL, DEFAULT_RTOL
from .units import change_parameter, engineering_input, engineering_text, normalized_factors, scalar


FIELDS = {
    "power": "泵浦功率 P   ·   mW",
    "detuning": "失谐 Δ₀/2π · MHz",
    "phase": "泵浦相位    2π ×",
    "omega0": "中心 ω₀/2π · THz",
    "d1": "FSR D₁/2π · GHz",
    "d2": "色散 D₂/2π · MHz",
    "g0": "g₀/2π · Hz/photon",
    "kappa0": "内损耗 κ₀/2π · MHz",
    "kappa_ex": "耦合 κₑₓ/2π · MHz",
}

COEFFICIENTS = ("d2", "d3", "d4", "d5")
RATES = ("kappa0", "kappa_ex")
DEVICE = ("omega0", "d1", "g0", *RATES)
FREQUENCIES = {"MHz": 1e6, "kHz": 1e3, "Hz": 1., "mHz": 1e-3, "μHz": 1e-6}
NORMAL = {
    "power": "驱动强度", "detuning": "起始失谐 α", "end_rad_s": "终点失谐 α₁",
    "d2": "d₂", "d3": "d₃", "d4": "d₄", "d5": "d₅",
    "start_s": "起扫 T₁", "stop_s": "停扫 T₂", "finish_s": "结束 T₃",
    "step": "步长 ΔT", "rms": "微扰 σᵤ", "atol": "绝对容差 εᵤ",
}


def preset_for(project):
    """Use the case's recorded sampling rule, including old projects without a v2 seed."""
    if project.preset not in TITLES:
        return None
    rule = project.perturbation.algorithm if project.perturbation else CENTER_NOISE
    original = example(project.preset, algorithm=rule)
    if project.preset in EXCITATION:
        if (project.protocol is None or project.protocol.reference != original.protocol.reference
                or len(project.protocol.rows) != len(original.protocol.rows)
                or project.protocol.rows[0].start_s != 0.
                or any(tuple(dict(row.shifts_hz)) != tuple(dict(original.protocol.rows[0].shifts_hz))
                       for row in project.protocol.rows)):
            raise ValueError(tr("E07 需要与预设一致的段数、参照和模号。"))
    if not project.normalized:
        return original
    normalized = original if original.normalized else from_device(original)
    m = project.model
    if not project.calibrated and m.g0 == 1. and m.kappa[m.pump_index] == 2.:
        return exchange_coordinates(normalized)
    return normalized


def polynomial(model):
    return tuple(getattr(model, k) or 0. for k in COEFFICIENTS)


def limits(mu):
    return int(mu[0]), int(mu[-1])


class Editor(W.QWidget):
    edited = Qt.Signal()
    import_requested = Qt.Signal()
    export_requested = Qt.Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("editor")
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 8)
        layout.setSpacing(2)
        self.stack = W.QVBoxLayout()
        layout.addLayout(self.stack)
        self.cards = {}
        self.edits, self.rows, self.units, self.captions = {}, {}, {}, {}
        self.invalid = {}
        self.gpu = False
        self.reset_button = W.QPushButton("恢复载入的参数与初态")
        self.reset_button.clicked.connect(self.restore_loaded)
        self.card("device", "器件与模式")
        self.modes = W.QLineEdit()
        self.modes.setAccessibleName("模式数")
        self.modes.editingFinished.connect(self.finish_modes)
        self.modes.textChanged.connect(self.window_edit)
        self.gpu_modes = Selector()
        self.gpu_modes.setAccessibleName("GPU 模式数")
        self.gpu_modes.currentIndexChanged.connect(self.choose_modes)
        self.original = W.QPushButton("恢复原窗")
        self.original.clicked.connect(self.restore_window)
        row = W.QHBoxLayout()
        for control in (self.modes, self.gpu_modes, self.original):
            row.addWidget(control)
        self.form.addRow("模式数", row)
        self.mode_label = self.form.labelForField(row)
        for key in DEVICE:
            self.row(key, FIELDS[key])

        self.card("dispersion", "积分色散")
        self.source = Segments([("builtin", "内置"), ("table", "原模式表"),
                                ("polynomial", "手动多项式"), ("file", "导入 JSON")], "source.curve")
        self.source.changed.connect(self.select_source)
        self.form.addRow(self.source)
        for char, key in zip("₂₃₄₅", COEFFICIENTS, strict=True):
            self.row(key, f"D{char}/2π")
        self.file_name = W.QLabel()
        self.file_name.setTextFormat(Qt.Qt.PlainText)
        self.file_name.setObjectName("muted")
        self.file_name.setWordWrap(True)
        self.file_name.setMinimumWidth(0)
        self.file_name.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Preferred)
        self.form.addRow(self.file_name)
        self.file_button = W.QPushButton("导入色散文件")
        self.file_button.clicked.connect(self.import_requested)
        self.export_button = W.QPushButton("导出色散")
        self.export_button.clicked.connect(self.export_requested)
        actions = W.QHBoxLayout()
        actions.addWidget(self.file_button, 1)
        actions.addWidget(self.export_button)
        self.form.addRow(actions)

        self.card("pump", "连续波泵浦")
        self.row("power", FIELDS["power"])
        self.row("detuning", FIELDS["detuning"])
        self.row("phase", "泵浦相位")
        self.eta_edit = W.QLineEdit()
        self.eta_edit.setAccessibleName("外耦合占比 η")
        self.eta_edit.setPlaceholderText("选填 · 0 < η ≤ 1")
        self.form.addRow("外耦合占比 η", self.eta_edit)
        bind(self.eta_edit, "eta")
        bind(self.form.labelForField(self.eta_edit), "eta")
        self.eta_notice = W.QLabel()
        self.eta_notice.setObjectName("warning")
        self.eta_notice.setWordWrap(True)
        self.form.addRow(self.eta_notice)
        self.timeline = SegmentTable()
        self.timeline.edited.connect(self.edited)
        self.form.addRow(self.timeline)
        self.step_note = W.QLabel()
        self.step_note.setWordWrap(True)
        self.step_note.setObjectName("muted")
        bind(self.step_note, "E06")
        self.form.addRow(self.step_note)
        self.card("scan", "扫频与采样")
        self.row("end_rad_s", "终点 Δ₁/2π · MHz")
        self.row("start_s", "起扫时刻 · μs")
        self.row("stop_s", "停扫时刻 · μs")
        self.scan_button = W.QPushButton()
        self.scan_button.clicked.connect(self.edit_scan)
        self.form.addRow(self.scan_button)
        self.row("finish_s", "结束时刻 · μs")
        self.row("samples", "输出点数")
        self.card("noise", "一次性初始微扰")
        self.row("seed", "PCG64 种子")
        self.row("rms", "振幅 RMS   ·   √光子")
        self.seed_button = W.QPushButton("生成新种子")
        self.seed_button.clicked.connect(lambda: self.edits["seed"].setText(str(secrets.randbits(32))))
        self.form.addRow(self.seed_button)
        self.card("solver", "积分设置")
        self.method = Segments([("DOP853", "DOP853"), ("RK4", "RK4")], "solver")
        self.method.changed.connect(self.method_changed)
        self.form.addRow("求解器", self.method)
        self.row("step", "固定步长 · ps")
        self.row("rtol", "相对容差")
        self.row("atol", "绝对容差")
        self.summary = W.QLabel()
        self.summary.setWordWrap(True)
        self.summary.setObjectName("warning")
        layout.addWidget(self.summary)
        layout.addWidget(self.reset_button)
        layout.addStretch()
        self.original_order = tuple(self.cards)

    def card(self, key, title):
        card = self.cards[key] = Section(title, self.stack)
        self.form = card.form

    def layout_state(self):
        names = list(self.cards)
        names.sort(key=lambda k: self.stack.indexOf(self.cards[k]))
        return [(k, self.cards[k].header.isChecked()) for k in names]

    def restore_layout(self, order=None):
        if (not isinstance(order, list) or len(order) != len(self.cards)
                or not all(isinstance(x, (tuple, list)) and len(x) == 2 and isinstance(x[0], str)
                           and x[0] in self.cards and type(x[1]) is bool for x in order)
                or len({x[0] for x in order}) != len(self.cards)):
            order = [(key, True) for key in self.original_order]
        for i, (key, expanded) in enumerate(order):
            card = self.cards[key]
            self.stack.removeWidget(card)
            self.stack.insertWidget(i, card)
            card.header.setChecked(expanded)

    def row(self, key, label):
        caption, _, unit = label.partition("·")
        self.captions[key] = caption.strip()
        row = self.rows[key] = W.QWidget()
        line = W.QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(4)
        self.form.addRow(caption.strip(), row)
        if key == "phase":
            prefix = W.QLabel("2π ×")
            bind(prefix, key)
            line.addWidget(prefix)
        if key == "power":
            self.drive = Segments([("X", "X"), ("F", "|F|")], "norm.power")
            bind(self.drive.buttons["F"], "norm.drive")
            self.drive.changed.connect(lambda: self.display_value("power"))
            line.addWidget(self.drive)
        edit = self.edits[key] = W.QLineEdit()
        edit.setMinimumWidth(70)
        edit.textChanged.connect(lambda text: self.change(key, text))
        line.addWidget(edit, 1)
        if key in COEFFICIENTS:
            units = self.units[key] = Selector()
            for name in FREQUENCIES:
                units.addItem(name, name)
            units.setAccessibleName(f"{key.upper()}/2π")
            units.setCurrentText("MHz" if key == "d2" else "Hz")
            units.currentIndexChanged.connect(lambda: self.display_value(key))
        else:
            units = self.units[key] = W.QLabel(unit.strip())
            units.setMinimumWidth(54)
        line.addWidget(units)

    def form_for(self, key):
        return self.rows[key].parentWidget().layout()

    def label(self, key):
        return self.form_for(key).labelForField(self.rows[key])

    def show_row(self, key, visible):
        self.form_for(key).setRowVisible(self.rows[key], visible)

    def method_changed(self):
        for key in ("step", "rtol", "atol"):
            self.show_row(key, (key == "step") == (self.method.currentData() == "RK4"))
        self.show_invalid()
        self.edited.emit()

    def restore_loaded(self):
        self.load(self.loaded)
        eta = self.loaded.postprocess_eta
        self.eta_edit.setText("" if eta is None else str(eta))
        self.edited.emit()

    def edit_scan(self):
        from .scan_editor import ScanDialog

        try:
            scan = self.read_scan()
            initial = self.value("detuning")
            rate = scales(self.base.model)[0] if self.base.normalized else None
        except ValueError as error:
            W.QMessageBox.warning(self, tr("扫频路径"), translate_error(error))
            return
        dialog = ScanDialog(self, scan, initial, rate)
        if dialog.exec() == W.QDialog.Accepted:
            self.knots = dialog.scan().knots
            self.update_scan_button()
            self.edited.emit()
        dialog.deleteLater()

    def read_scan(self):
        return replace(self.base.scan, knots=self.knots,
                       **{k: self.value(k) for k in ("start_s", "stop_s", "end_rad_s")})

    def update_scan_button(self):
        self.scan_button.setVisible(self.base.scan is not None)
        self.scan_button.setText(tr("编辑扫频路径 · {0} 个内部节点…", len(self.knots)))

    def load(self, project, *, path=None):
        self.base = self.loaded = project
        self.knots = project.scan.knots if project.scan else ()
        self.invalid.clear()
        self.preset = preset_for(project)
        self.modal = ModalData.from_project(project)
        self.curve = self.modal.curve
        self.file_path = path
        m = project.model
        self.retained = limits(m.mu)
        self.csv = self.modal.losses is not None and self.modal.losses.csv is not None
        self.builtin = self.preset is not None and np.array_equal(m.mu, self.preset.model.mu)
        self.herr = self.builtin and project.preset in HERR_PRESETS
        selected = self.modal.source
        match = self.builtin and np.array_equal(m.dint, self.preset.model.dint)
        if match and selected != "file":
            selected = "builtin"
        self.source.buttons["builtin"].setVisible(self.builtin)
        self.source.buttons["table"].setVisible(self.csv and not self.herr)
        if selected == "table" and self.herr:
            self.source.buttons["table"].show()
        self.known = polynomial(self.preset.model) if self.builtin else (0.,)*4
        if self.herr:
            # Published coefficients in device units. A normalized exchange file
            # may have a different internal linewidth while retaining d_j = D_j/κ.
            original = example(project.preset).model
            ratio = m.kappa[m.pump_index]/original.kappa[original.pump_index] if project.normalized else 1.
            self.known = (math.tau*D2_HZ*ratio, math.tau*D3_HZ*ratio, 0., 0.)
        manual = polynomial(m) if self.modal.source == "polynomial" else self.known
        self.values = dict(zip(COEFFICIENTS, manual, strict=True))
        self.values.update(step=project.solver.get("step"), rtol=project.solver.get("rtol", DEFAULT_RTOL),
                           atol=project.solver.get("atol", DEFAULT_ATOL),
                           finish_s=float(project.time_s[-1]), samples=len(project.requested_time_s))
        for key in ("start_s", "stop_s", "end_rad_s"):
            self.show_row(key, project.scan is not None)
            if project.scan is not None:
                self.values[key] = getattr(project.scan, key)
        self.cards["noise"].setVisible(project.perturbation is not None)
        if project.perturbation is not None:
            for key in ("seed", "rms"):
                self.values[key] = getattr(project.perturbation, key)
        for key in FIELDS:
            if key not in COEFFICIENTS:
                value = getattr(m, key)
                if key in RATES:
                    value = float(value[m.pump_index])
                self.values[key] = value
        for key in DEVICE:
            self.show_row(key, not project.normalized)
        self.drive.setVisible(project.normalized)
        self.cards["pump"].form.setRowVisible(self.eta_edit, not project.physical)
        for key, unit in self.units.items():
            unit.setVisible(not project.normalized)
        with Qt.QSignalBlocker(self.source), Qt.QSignalBlocker(self.method), Qt.QSignalBlocker(self.drive):
            self.source.select(selected)
            self.method.select(project.solver["method"])
            self.drive.select("X")
        timeline = project.preset in EXCITATION
        segmented = project.protocol is not None
        self.timeline.load(project.protocol if timeline else None)
        self.show_row("detuning", not timeline)
        self.source.setEnabled(not segmented)
        self.export_button.setEnabled(not segmented)
        self.modes.setEnabled(self.preset is None and not segmented)
        for key in ("power", "phase", "detuning", *DEVICE):
            self.edits[key].setReadOnly(segmented or (key in RATES and (
                self.modal.losses is not None or project.normalized)))
        self.set_bounds(self.retained)
        with Qt.QSignalBlocker(self):
            self.method_changed()
            self.select_source()
        self.translate_controls()
        for key in self.edits:
            self.display_value(key)

    def capture(self):
        """Keep incomplete text as well as the unrounded value of every valid field."""
        return dict(base=self.base, loaded=self.loaded, values=self.values.copy(), invalid=self.invalid.copy(),
                    text={k: edit.text() for k, edit in self.edits.items()}, path=self.file_path,
                    curve=self.curve, source=self.source.currentData(), drive=self.drive.currentData(),
                    method=self.method.currentData(), units={k: self.units[k].currentText() for k in COEFFICIENTS},
                    modes=self.modes.text(), exact=self.exact, layout=self.layout_state(),
                    schedule=self.timeline.capture(), knots=self.knots)

    def restore(self, state):
        with Qt.QSignalBlocker(self):
            self.load(state["base"], path=state["path"])
            self.loaded = state["loaded"]
            self.curve = state["curve"]
            self.drive.select(state["drive"])
            self.method.select(state["method"])
            self.source.select(state["source"])
            for key, unit in state["units"].items():
                self.units[key].setCurrentText(unit)
            self.values = state["values"].copy()
            self.invalid = state["invalid"].copy()
            for key, edit in self.edits.items():
                with Qt.QSignalBlocker(edit):
                    edit.setText(state["text"][key])
            self.exact = state["exact"]
            with Qt.QSignalBlocker(self.modes):
                self.modes.setText(state["modes"])
            self.timeline.restore(state["schedule"])
            self.knots = state["knots"]
            self.restore_layout(state["layout"])
            self.select_source()
            self.translate_controls()

    def set_bounds(self, bounds):
        lo, hi = bounds
        with Qt.QSignalBlocker(self.modes):
            self.modes.setText(str(hi-lo+1))
        self.exact = (lo, hi) if lo != -hi else None

    def window_edit(self):
        self.exact = None
        self.edited.emit()

    def finish_modes(self):
        try:
            n = int(self.modes.text())
            lo, hi = self.bounds()
        except ValueError:
            return
        if hi-lo+1 != n:
            self.modes.setText(str(hi-lo+1))

    def bounds(self):
        if self.exact is not None:
            return self.exact
        try:
            n = int(self.modes.text())
            return mode_limits(n)
        except ValueError:
            raise ValueError(tr("请输入 1 至 32767 的模式数，偶数会加一。")) from None

    def choose_modes(self):
        n = self.gpu_modes.currentData()
        if n is not None:
            self.modes.setText(str(n))

    def set_backend(self, backend):
        self.gpu = backend == "cuda"
        self.refresh_modes()

    def refresh_modes(self):
        editable = self.preset is None and self.base.protocol is None
        use_menu = self.gpu and editable
        self.modes.setVisible(not use_menu)
        self.gpu_modes.setVisible(use_menu)
        topic = "modes" if editable else "modes.case"
        bind(self.modes, topic)
        bind(self.mode_label, "modes.gpu" if use_menu else topic)
        bind(self.gpu_modes, "modes.gpu")
        grids = []
        if self.modal.losses:
            grids.append(self.modal.losses.mu)
        if self.source.currentData() == "file" and self.curve:
            grids.append(self.curve.mu)
        if not self.base.perturbation:
            grids.append(self.base.initial_mu)
        self.original_bounds = self.retained
        if self.retained[0] == -self.retained[1]:
            for mu in grids:
                if mu[0] != -mu[-1]:
                    self.original_bounds = limits(mu)
                    break
        self.original.setVisible(editable and not use_menu and self.original_bounds[0] != -self.original_bounds[1])
        if use_menu:
            with Qt.QSignalBlocker(self.gpu_modes):
                self.gpu_modes.clear()
                for n in RADICES:
                    if all(mu[0] <= -(n//2) and mu[-1] >= n//2 for mu in grids):
                        self.gpu_modes.addItem(str(n), n)
                try:
                    lo, hi = self.bounds()
                    current = self.gpu_modes.findData(hi-lo+1) if lo == -hi else -1
                except ValueError:
                    current = -1
                self.gpu_modes.setPlaceholderText(tr("当前 {0} · 请另选或用 CPU", self.modes.text()))
                self.gpu_modes.setCurrentIndex(current)

    def restore_window(self):
        self.set_bounds(self.original_bounds)
        self.edited.emit()

    def select_source(self):
        manual = self.source.currentData() == "polynomial"
        for key in COEFFICIENTS:
            self.show_row(key, manual)
            self.edits[key].setReadOnly(not manual or self.base.protocol is not None)
        self.show_file()
        self.refresh_modes()
        self.show_invalid()
        self.edited.emit()

    def show_file(self):
        selected = self.source.currentData() == "file"
        loaded = self.curve is not None
        self.file_name.setVisible(selected and loaded)
        self.file_button.setVisible(selected)
        self.file_button.setText(tr("替换色散文件") if loaded else tr("导入色散文件"))
        topic = "curve.normalized" if self.base.normalized else "curve.device"
        bind(self.export_button, "导出色散 JSON…")
        for button in (self.file_button, self.source.buttons["file"]):
            bind(button, topic)
        if selected and loaded:
            path = str(self.file_path) if self.file_path else tr("工程内嵌色散")
            lo, hi = limits(self.curve.mu)
            self.file_name.setText(self.fontMetrics().elidedText(path, Qt.Qt.ElideMiddle, 224)
                                   + f"   ·   μ = {lo} … {hi}")
            self.file_name.setToolTip(path)

    def use_curve(self, curve, path, bounds=None):
        """Stage and validate the entire selection before touching the user's draft."""
        chosen = bounds or self.bounds()
        if self.preset is not None and chosen != self.retained:
            raise ValueError(tr("案例已绑定模式窗。"))
        self.snapshot(bounds=chosen, curve=curve)
        self.curve = curve
        self.file_path = Path(path)
        self.set_bounds(chosen)
        with Qt.QSignalBlocker(self.source):
            self.source.select("file")
        self.select_source()

    def translate_controls(self):
        norm = self.base.normalized
        self.timeline.translate()
        self.update_scan_button()
        self.describe_segments()
        bind(self.cards["noise"].header, "norm.rms" if norm else "rms")
        bind(self.cards["device"].header, "modes" if norm else "omega0")
        bind(self.cards["dispersion"].header, "norm.d2" if norm else "source.curve")
        for key, edit in self.edits.items():
            name = NORMAL.get(key, self.captions[key]) if norm else self.captions[key]
            self.label(key).setText(tr(name))
            edit.setAccessibleName(tr(name))
            topic = "norm."+key if norm and key in NORMAL else key
            if norm and key == "power" and self.drive.currentIndex():
                topic = "norm.drive"
            if key == "power":
                bind(self.cards["pump"].header, topic)
            for item in (self.label(key), edit, self.units[key]):
                bind(item, topic)
            if key in RATES and self.modal.losses:
                with Qt.QSignalBlocker(edit):
                    edit.setText(tr("由模式表提供"))
        self.show_file()
        self.refresh_modes()
        self.show_invalid()

    def describe_segments(self):
        p = self.base
        self.step_note.setVisible(p.protocol is not None and p.preset not in EXCITATION)
        if p.protocol is None or p.preset in EXCITATION:
            return
        if p.normalized:
            from .normalized import scales
            rate, factor = scales(p.model)
            text = [f"T = {p.time_s[i]*rate:.6g}   α = {m.detuning/rate:.6g}   "
                    f"X = {abs(m.drive*factor/rate)**2:.6g}" for i, _, m in p.parts]
        else:
            text = [f"{p.time_s[i]*1e6:.6g} µs   Δ₀/2π = {m.detuning/(math.tau*1e6):.6g} MHz"
                    for i, _, m in p.parts]
        self.step_note.setText(tr("分段时序") + "\n" + "\n".join(text))

    def display_value(self, key):
        edit = self.edits[key]
        if key == "power":
            topic = "norm.drive" if self.drive.currentIndex() else "norm.power"
            for item in (self.label(key), edit, self.cards["pump"].header):
                bind(item, topic if self.base.normalized else key)
        if key in self.invalid:
            return
        value = self.values.get(key)
        if value is None:
            text = ""
        elif key in RATES and self.modal.losses:
            text = tr("由模式表提供")
        elif self.base.normalized and key in NORMAL:
            factor = normalized_factors(self.values, 0).get(key)
            if factor is None:
                text = "0"
                edit.setReadOnly(True)
            else:
                shown = value*factor
                if key == "power" and self.drive.currentIndex():
                    shown = math.sqrt(shown)
                text = format(shown, ".14g")
        elif key in COEFFICIENTS:
            text = format(value/(math.tau*FREQUENCIES[self.units[key].currentData()]), ".14g")
        else:
            text = engineering_text(key, value)
        with Qt.QSignalBlocker(edit):
            edit.setText(text)
        edit.setCursorPosition(0)

    def change(self, key, text):
        if self.edits[key].isReadOnly():
            self.display_value(key)
            return
        try:
            if key in ("seed", "samples"):
                value = int(text)
                if value < 0:
                    raise ValueError("不能为负值")
            else:
                raw = scalar(float(text), key)
                if key in (*RATES, "power", "rms") and raw < 0:
                    raise ValueError("不能为负值")
                if self.base.normalized and key in NORMAL:
                    if key == "power" and self.drive.currentIndex():
                        raw = raw**2
                    factors = normalized_factors(self.values, 0)
                    value = raw/factors[key]
                elif key in COEFFICIENTS:
                    value = raw*(math.tau*FREQUENCIES[self.units[key].currentData()])
                else:
                    value = engineering_input(key, raw)
                value = scalar(value, key)
            if self.base.normalized and key == "detuning":
                # Keep X fixed even when changing the initial detuning.
                if self.values["omega0"] <= value:
                    raise ValueError("pump frequency must be positive")
                locked = {"power"} if "power" in factors else set()
                self.values = change_parameter(self.values, 0, locked, key, value)
        except (ValueError, ArithmeticError) as error:
            self.invalid[key] = str(error)
        else:
            self.values[key] = value
            self.invalid.pop(key, None)
        self.show_invalid()
        self.edited.emit()

    def invalid_detail(self, key=None):
        key = key or next(k for k in self.edits if k in self.invalid and not self.rows[k].isHidden())
        caption = NORMAL.get(key, self.captions[key]) if self.base.normalized else self.captions[key]
        reason = self.invalid[key]
        return lambda: tr("{0} 输入无效 · {1}", f"{tr(caption)} ({key})", translate_error(reason))

    def show_invalid(self):
        errors = []
        for key in self.edits:
            broken = key in self.invalid
            if broken and not self.rows[key].isHidden():
                errors.append(self.invalid_detail(key)())
            self.edits[key].setToolTip(self.invalid_detail(key)() if broken else "")
            if key in COEFFICIENTS:
                self.units[key].setEnabled(not broken)
        self.drive.setEnabled("power" not in self.invalid)
        self.summary.setText(errors[0] if errors else "")
        self.summary.setVisible(bool(errors))

    def value(self, key):
        if key in self.invalid:
            raise ValueError(self.invalid_detail(key)())
        if self.values[key] is None:
            raise ValueError(tr("{0} 需要有效数值", key))
        return self.values[key]

    def time_grid(self, size):
        finish, samples = self.value("finish_s"), self.value("samples")
        times = self.base.requested_time_s
        check_budget(size, samples)
        if samples != len(times):
            if samples < 2:
                raise ValueError(tr("输出至少需要两个采样点"))
            return np.linspace(times[0], finish, samples)
        if finish != times[-1]:
            if finish <= times[0]:
                raise ValueError("finish_s must follow the initial time")
            scaled = times[0] + (times-times[0]) * ((finish-times[0])/(times[-1]-times[0]))
            scaled[-1] = finish
            return scaled
        return times

    def snapshot(self, *, curve=None, bounds=None):
        """Build and preflight the final combination, never an intermediate RK4 step/window."""
        base = self.base
        bounds = bounds or self.bounds()
        if base.perturbation is not None:
            base = base.with_noise(seed=self.value("seed"), rms=self.value("rms"))
        m = base.model
        method = self.method.currentData()
        keys = ("step",) if method == "RK4" else ("rtol", "atol")
        solver = {key: self.value(key) for key in keys}
        solver.update(method=method, nonlinear=base.solver["nonlinear"])
        # The copy shares only the original immutable arrays. with_model validates
        # the new fields, time grid, scan, solver and stability at their final size.
        draft = copy(base)
        draft.solver = solver
        draft.time_s = draft.requested_time_s = self.time_grid(bounds[1]-bounds[0]+1)
        if base.scan is not None:
            draft.scan = self.read_scan()
        changes = {key: self.value(key) for key in FIELDS if key != "d2"}
        if self.timeline.protocol is not None:
            draft.protocol = self.timeline.read()
            changes["detuning"] = draft.protocol.rows[0].detuning
        if draft.protocol is not None and draft.protocol.rows[-1].start_s >= draft.time_s[-1]:
            raise ValueError(tr("最后一段起点必须早于仿真结束时刻。"))
        if self.modal.losses:
            for key in RATES:
                changes.pop(key)
        data = self.modal
        source = "file" if curve is not None else self.source.currentData()
        retained = curve if curve is not None else self.curve
        if retained is not data.curve:
            data = replace(data.replace_curve(m, retained), source=data.source)
            draft.modal_data = data
        choice = {}
        if source == "polynomial":
            coeff = tuple(self.value(k) for k in COEFFICIENTS)
            if self.herr and coeff == self.known:
                source = "builtin"
            elif data.source != "polynomial" or coeff != polynomial(m):
                choice = dict(coefficients=(coeff[0], *(v or None for v in coeff[1:])))
        if source == "builtin":
            original = self.preset.model
            if self.herr:
                if not self.csv or not np.array_equal(data.losses.offsets, original.dint):
                    raise ValueError(tr("未保留原案例模式表，请恢复文献预设。"))
                source = "table"
            elif data.source != "polynomial" or polynomial(m) != self.known:
                choice = dict(coefficients=tuple(getattr(original, key) for key in COEFFICIENTS))
        if source == "file" and retained is None:
            raise ValueError(tr("请先导入匹配的色散 JSON。"))
        if source in ("file", "table") and (source != data.source or retained is not self.modal.curve):
            choice = dict(source=source)
        if choice or bounds != limits(m.mu):
            return _configure_modes(draft, changes, bounds=bounds, **choice)
        if m.mode_table_csv:
            changes.update(mu=None, kappa0=None, kappa_ex=None, d2=None)
        result = draft.with_model(replace(m, **changes))
        if len(result.to_json(include_analysis=True).encode("utf-8")) > MAX_JSON_BYTES:
            raise ValueError("project JSON exceeds 16 MiB")
        return result
