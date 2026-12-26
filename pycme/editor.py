"""Editing the scalar controls of an existing project, including modal losses."""

import json
import secrets

import numpy as np
from PySide6 import QtCore as Qt, QtWidgets as W

from .messages import tr, translate_error
from .hints import bind
from .project import MAX_JSON_BYTES, Perturbation, Project, check_budget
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


NORMAL = {
    "power": "X", "detuning": "α", "end_rad_s": "α₁", "d2": "d₂",
    "kappa0": "κ₀/κ", "kappa_ex": "κₑₓ/κ", "start_s": "T₁", "stop_s": "T₂",
    "finish_s": "T₃", "step": "h", "rms": "σᵤ", "atol": "εᵤ",
}


class Editor(W.QWidget):
    edited = Qt.Signal()
    view_changed = Qt.Signal()

    def __init__(self):
        super().__init__()
        self.form = W.QFormLayout(self)
        self.form.setContentsMargins(16, 12, 16, 16)
        self.form.setVerticalSpacing(8)
        self.form.setFieldGrowthPolicy(W.QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.edits, self.normal, self.locks, self.rows = {}, {}, {}, {}
        self.values, self.invalid, self.captions = {}, {}, {}
        self.physical_view = 0
        self.view = W.QComboBox()
        self.view.addItems(["双列联动", "工程单位", "归一化"])
        self.view.setAccessibleName("参数与图表视图")
        self.view.currentIndexChanged.connect(self.change_view)
        self.form.addRow("参数与图表", self.view)
        self.reference_button = W.QPushButton("填写器件参考尺度…")
        self.form.addRow(self.reference_button)
        self.protocol = W.QLabel()
        self.protocol.setWordWrap(True)
        self.form.addRow(self.protocol)
        self.hint = W.QLabel("锁定侧随器件变化保持不变。点击「实 / 归」切换。")
        self.hint.setWordWrap(True)
        self.hint.setObjectName("muted")
        bind(self.hint, "lock.summary")
        self.form.addRow(self.hint)
        self.reset_button = W.QPushButton("恢复载入的参数与初态")
        self.reset_button.clicked.connect(self.restore_loaded)
        self.form.addRow(self.reset_button)
        self.scan_label = self.heading("线性扫频与停扫")
        self.row("end_rad_s", "终点 Δ₁/2π · MHz")
        self.row("start_s", "起扫时刻 · μs")
        self.row("stop_s", "停扫时刻 · μs")
        self.row("finish_s", "结束时刻 · μs")
        self.row("samples", "输出点数")
        self.noise_label = self.heading("一次性初始微扰")
        self.row("seed", "PCG64 种子")
        self.row("rms", "振幅 RMS   ·   √光子")
        self.seed_button = W.QPushButton("生成新种子")
        self.seed_button.clicked.connect(lambda: self.edits["seed"].setText(str(secrets.randbits(32))))
        self.form.addRow(self.seed_button)
        for key, label in FIELDS.items():
            if key == "power":
                self.pump_label = self.heading("连续波泵浦")
            if key == "omega0":
                self.device_label = self.heading("微腔参数")
            self.row(key, label)
        self.summary = W.QLabel()
        self.summary.setWordWrap(True)
        self.summary.setObjectName("muted")
        self.form.addRow(self.summary)
        self.heading("积分设置")
        self.method = W.QComboBox()
        self.method.addItems(["DOP853", "RK4"])
        self.form.addRow("求解器", self.method)
        self.row("step", "固定步长 · ps")
        self.row("rtol", "相对容差")
        self.row("atol", "绝对容差")
        self.method.currentTextChanged.connect(self.show_controls)
        self.method.currentTextChanged.connect(self.edited)
        self.show_controls(self.method.currentText())

    def heading(self, text):
        label = W.QLabel(text)
        label.setObjectName("group")
        self.form.addRow(label)
        return label

    def row(self, key, label):
        self.captions[key] = label
        row = self.rows[key] = W.QWidget()
        layout = W.QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.form.addRow(label, row)
        bind(self.form.labelForField(row), key)
        edit = self.edits[key] = W.QLineEdit()
        bind(edit, key)
        edit.setAccessibleName(label)
        edit.setMinimumWidth(84)
        edit.textChanged.connect(lambda text: self.change(key, edit, text, False))
        layout.addWidget(edit, 1)
        if key in NORMAL:
            lock = self.locks[key] = W.QToolButton()
            lock.setCheckable(True)
            bind(lock, "lock")
            lock.setAccessibleName(label + " 锁定侧")
            lock.setFixedSize(28, 26)
            lock.toggled.connect(lambda state: lock.setText(tr("归" if state else "实")))
            lock.setText("实")
            layout.addWidget(lock)
            if key == "power":
                name = self.drive = W.QComboBox()
                name.addItems(["X", "|F|"])
                name.setProperty("helpOptions", ["norm.power", "norm.drive"])
                name.setAccessibleName("归一化驱动表示")
                name.setStyleSheet("padding: 2px")
                name.currentIndexChanged.connect(lambda: self.render())
            else:
                name = W.QLabel(NORMAL[key])
                bind(name, "norm." + key)
            name.setFixedWidth(47)
            layout.addWidget(name)
            second = self.normal[key] = W.QLineEdit()
            bind(second, "norm." + key)
            second.setMinimumWidth(84)
            second.setAccessibleName(label + " 归一化 " + NORMAL[key])
            second.textChanged.connect(lambda text: self.change(key, second, text, True))
            layout.addWidget(second, 1)
            if key in ("kappa0", "kappa_ex"):
                edit.setMaxLength(MAX_JSON_BYTES)
                second.setMaxLength(MAX_JSON_BYTES)

    def change_view(self):
        if self.base.physical:
            self.physical_view = self.view.currentIndex()
        dual, engineering, normalized = (self.view.currentIndex() == i for i in range(3))
        for key, field in self.normal.items():
            self.edits[key].setVisible(not normalized and self.base.physical)
            self.locks[key].setVisible(dual and self.base.physical)
            self.rows[key].layout().itemAt(2).widget().setVisible(not engineering)
            field.setVisible(not engineering)
        self.hint.setVisible(dual)
        bind(self.noise_label, "norm.rms" if normalized else "rms")
        bind(self.device_label, "norm.d2" if normalized else "omega0")
        for key in ("omega0", "g0", "d1", "kappa0", "kappa_ex"):
            self.form.setRowVisible(self.rows[key], self.base.physical)
        for key, field in self.normal.items():
            label = self.form.labelForField(self.rows[key])
            bind(label, "norm." + key if normalized else key)
            label.setText(tr(self.captions[key]) if not normalized else
                          {"detuning": tr("起始失谐"), "end_rad_s": tr("终点失谐"), "power": tr("驱动强度"),
                           "start_s": tr("起扫时刻"), "stop_s": tr("停扫时刻"), "finish_s": tr("结束时刻"),
                           "step": tr("固定步长"), "rms": tr("微扰 RMS"), "d2": tr("色散"),
                           "kappa0": tr("内损耗"), "kappa_ex": tr("耦合"), "atol": tr("绝对容差")}[key])
        self.update_drive_help()
        self.view_changed.emit()

    def update_drive_help(self):
        drive = "norm.drive" if self.drive.currentIndex() else "norm.power"
        bind(self.normal["power"], drive)
        caption = drive if self.view.currentIndex() == 2 else "power"
        bind(self.pump_label, caption)
        bind(self.form.labelForField(self.rows["power"]), caption)

    def show_controls(self, name):
        for key in ("step", "rtol", "atol"):
            self.form.setRowVisible(self.rows[key], (key == "step") == (name == "RK4"))

    def translate_controls(self):
        project = self.base
        self.protocol.setText((tr("归一化工程 · 固定 X") if project.normalized else tr("器件工程 · 固定输入功率"))
                              + (tr(" · 缺少实际器件尺度") if not project.physical else ""))
        bind(self.protocol, "独立归一化 · 固定 X" if project.normalized else "实际器件 · 固定输入功率")
        bind(self.summary, "norm.power")
        for key, lock in self.locks.items():
            caption = tr(self.captions[key])
            lock.setText(tr("归" if lock.isChecked() else "实"))
            lock.setAccessibleName(caption + tr(" 锁定侧"))
            self.normal[key].setAccessibleName(caption + tr(" 归一化 ") + NORMAL[key])
        if self.invalid:
            self.summary.setText(self.invalid_message(next(iter(self.invalid))))
            for key, (field, _) in self.invalid.items():
                field.setToolTip(self.invalid_message(key))
        if project.model.mode_table_csv is not None:
            for key in ("d2", "kappa0", "kappa_ex"):
                for field in (self.edits[key], self.normal[key]):
                    with Qt.QSignalBlocker(field):
                        field.setText(tr("由模式表提供"))
        with Qt.QSignalBlocker(self):
            self.change_view()

    def restore_loaded(self):
        self.load(self.base)
        self.edited.emit()

    def load(self, project):
        self.base = project
        self.invalid.clear()
        with Qt.QSignalBlocker(self.method):
            self.method.setCurrentText(project.solver["method"])
        self.show_controls(self.method.currentText())
        self.reference_button.setVisible(not project.physical)
        with Qt.QSignalBlocker(self.view):
            self.view.setCurrentIndex(self.physical_view if project.physical else 2)
            self.view.setEnabled(project.physical)
        self.values = dict(step=project.solver.get("step"), rtol=project.solver.get("rtol", DEFAULT_RTOL),
                           atol=project.solver.get("atol", DEFAULT_ATOL),
                           finish_s=project.time_s[-1], samples=len(project.time_s))
        self.form.setRowVisible(self.scan_label, project.scan is not None)
        for key in ("start_s", "stop_s", "end_rad_s"):
            self.form.setRowVisible(self.rows[key], project.scan is not None)
            if project.scan is not None:
                self.values[key] = getattr(project.scan, key)
        for item in (self.noise_label, self.seed_button, self.rows["seed"], self.rows["rms"]):
            self.form.setRowVisible(item, project.perturbation is not None)
        if project.perturbation is not None:
            for key in ("seed", "rms"):
                self.values[key] = getattr(project.perturbation, key)
        for key in FIELDS:
            value = getattr(project.model, key)
            if isinstance(value, np.ndarray):
                value = float(value[0]) if np.all(value == value[0]) else value.tolist()
            self.values[key] = value
        for key, lock in self.locks.items():
            lock.setChecked(key in project.locks)
        self.render()
        self.translate_controls()

    def locked(self):
        return [k for k, lock in self.locks.items() if lock.isChecked() and k in self.values]

    def change(self, key, field, text, normalized):
        try:
            if key in ("kappa0", "kappa_ex") and text.lstrip().startswith("["):
                raw = json.loads(text)
                if len(raw) != self.base.model.mu.size:
                    raise ValueError("需要为每个模式提供一个损耗值")
                value = [scalar(v, key, nonnegative=True) for v in raw]
                if not normalized:
                    value = engineering_input(key, value)
            elif key in ("seed", "samples"):
                value = int(text)
            else:
                raw = float(text)
                value = scalar(raw, key) if normalized else engineering_input(key, raw)
                if key in ("kappa0", "kappa_ex", "power", "rms") and value < 0:
                    raise ValueError("不能为负值")
                if normalized and key == "power" and self.drive.currentIndex():
                    value = value**2
            self.values = change_parameter(self.values, self.base.model.pump_index,
                                           self.locked(), key, value, normalized)
        except (ValueError, ArithmeticError, RecursionError) as error:
            self.invalid[key] = (field, str(error))
        else:
            self.invalid.pop(key, None)
        self.render(field)
        self.edited.emit()

    def invalid_message(self, key):
        return self.invalid_detail(key)()

    def invalid_detail(self, key=None):
        key = key or next(iter(self.invalid))
        caption, reason = self.captions[key], self.invalid[key][1]
        return lambda: tr("{0} 输入无效 · {1}", f"{tr(caption)} ({key})", translate_error(reason))

    def render(self, current=None):
        m = self.base.model
        self.update_drive_help()
        factors = normalized_factors(self.values, m.pump_index)
        for key, value in self.values.items():
            table = m.mode_table_csv is not None and key in ("d2", "kappa0", "kappa_ex")
            for normalized, fields in ((False, self.edits), (True, self.normal)):
                if key not in fields:
                    continue
                field = fields[key]
                missing = normalized and key not in factors
                field.setReadOnly(table or missing)
                if normalized:
                    self.locks[key].setEnabled(not table and not missing)
                invalid = key in self.invalid and field is self.invalid[key][0]
                field.setStyleSheet("border:1px solid #ba493e" if invalid else "")
                if invalid:
                    field.setToolTip(self.invalid_message(key))
                    continue
                if field is current:
                    field.setToolTip(field.text())
                    continue
                if table:
                    text = tr("由模式表提供")
                elif value is None or missing:
                    text = ""
                elif normalized:
                    number = np.asarray(value)*factors[key]
                    if key == "power" and self.drive.currentIndex():
                        number = np.sqrt(number)
                    text = engineering_text("", number)
                else:
                    text = engineering_text(key, value)
                field.setPlaceholderText(tr("缺少尺度") if missing else "")
                field.setToolTip(tr("需要正加载线宽，场与功率还需正 g₀，功率需外耦合。") if missing else text)
                if field.text() != text:
                    with Qt.QSignalBlocker(field):
                        field.setText(text)
                        field.setCursorPosition(0)
        if self.invalid:
            message = self.invalid_message(next(iter(self.invalid)))
        else:
            items = []
            if "d2" in factors and m.mode_table_csv is None:
                items.append(f"β = {-2*self.values['d2']*factors['d2']:.6g}")
            if "power" in factors:
                x = self.values["power"]*factors["power"]
                items.append(f"X = {x:.7g}" if self.drive.currentIndex() else f"|F| = {np.sqrt(x):.7g}")
            if self.base.physical and "detuning" in factors:
                items.append(f"κ/2π = {1/(np.pi*1e6*factors['detuning']):.7g} MHz")
            message = "   ·   ".join(items) or tr("归一化需要正的参考线宽")
        self.summary.setText(message)

    def value(self, key):
        if key in self.invalid:
            field, _ = self.invalid[key]
            field.setFocus()
            raise ValueError(self.invalid_message(key))
        if self.values[key] is None:
            raise ValueError(tr("{0} 需要有效数值", key))
        return self.values[key]

    def snapshot(self):
        data = self.base.to_dict()
        locks = self.locked()
        if locks or self.base.normalized:
            data.update(version=2, normalized=self.base.normalized, calibrated=self.base.calibrated,
                        locks=locks)
        elif self.base.locks:
            data["locks"] = []
        if self.base.scan is not None:
            data["scan"] = {key: self.value(key) for key in data["scan"]}
        finish, samples = self.value("finish_s"), self.value("samples")
        times = self.base.time_s
        if samples != len(times):
            check_budget(self.base.model.mu.size, samples)
            if samples < 2:
                raise ValueError(tr("输出至少需要两个采样点"))
            data["time_s"] = np.linspace(times[0], finish, samples).tolist()
        elif finish != times[-1]:
            if finish <= times[0]:
                raise ValueError("finish_s must follow the initial time")
            scaled = times[0] + (times-times[0]) * ((finish-times[0])/(times[-1]-times[0]))
            scaled[-1] = finish
            data["time_s"] = scaled.tolist()
        if self.base.perturbation is not None:
            original = self.base.perturbation
            seed, rms = self.value("seed"), self.value("rms")
            noise = Perturbation(seed=seed, rms=rms, mu_min=original.mu_min, mu_max=original.mu_max)
            if noise.seed != original.seed or noise.rms != original.rms:
                if seed == original.seed and original.numpy_version != np.__version__ and original.rms:
                    field = self.base.initial * (rms / original.rms)
                    version = original.numpy_version
                else:
                    field = noise.field(self.base.model.mu)
                    version = np.__version__
                data["initial"].update(real=field.real.tolist(), imag=field.imag.tolist())
                data["initial"]["perturbation"].update(seed=seed, rms=rms, numpy_version=version)
        method = self.method.currentText()
        solver = dict(method=method, nonlinear=self.base.solver["nonlinear"])
        data["solver"] = solver
        controls = ("step",) if method == "RK4" else ("rtol", "atol")
        for key in (*FIELDS, *controls):
            if self.edits[key].isReadOnly():
                continue
            target = data["model_si"] if key in FIELDS else solver
            target[key] = self.value(key)
        try:
            return Project.from_json(json.dumps(data))
        except ValueError as error:
            for key in self.edits:
                if key in str(error):
                    self.edits[key].setFocus()
                    break
            raise
