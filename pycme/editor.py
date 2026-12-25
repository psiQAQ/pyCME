"""Editing the scalar controls of an existing project, including modal losses."""

import json
import secrets

import numpy as np
from PySide6 import QtWidgets as W

from .project import MAX_JSON_BYTES, Perturbation, Project
from .solve import DEFAULT_ATOL, DEFAULT_RTOL
from .units import engineering_input, engineering_text, scalar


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


class Editor(W.QWidget):
    def __init__(self):
        super().__init__()
        self.form = W.QFormLayout(self)
        self.form.setContentsMargins(16, 12, 16, 16)
        self.form.setVerticalSpacing(8)
        self.edits = {}
        self.reset_button = W.QPushButton("恢复载入的参数与初态")
        self.reset_button.clicked.connect(lambda: self.load(self.base))
        self.form.addRow(self.reset_button)
        self.scan_label = self.heading("线性扫频与停扫")
        self.row("end_rad_s", "终点 Δ₁/2π · MHz")
        self.row("start_s", "起扫时刻 · μs")
        self.row("stop_s", "停扫时刻 · μs")
        self.row("finish_s", "结束时刻 · μs")
        self.edits["finish_s"].setToolTip("保持样本数，按总时长等比缩放慢时间轴")
        self.noise_label = self.heading("一次性初始微扰")
        self.row("seed", "PCG64 种子")
        self.row("rms", "振幅 RMS   ·   √光子")
        self.seed_button = W.QPushButton("生成新种子")
        self.seed_button.clicked.connect(lambda: self.edits["seed"].setText(str(secrets.randbits(32))))
        self.form.addRow(self.seed_button)
        for key, label in FIELDS.items():
            if key == "power":
                self.heading("连续波泵浦")
            if key == "omega0":
                self.heading("微腔参数")
            self.row(key, label)
        self.heading("积分设置")
        self.method = W.QComboBox()
        self.method.addItems(["DOP853", "RK4"])
        self.form.addRow("求解器", self.method)
        self.row("step", "固定步长 · ps")
        self.row("rtol", "相对容差")
        self.row("atol", "绝对容差")
        self.method.currentTextChanged.connect(self.show_controls)
        self.show_controls(self.method.currentText())

    def heading(self, text):
        label = W.QLabel(text)
        label.setObjectName("group")
        self.form.addRow(label)
        return label

    def row(self, key, label):
        edit = W.QLineEdit()
        if key in ("kappa0", "kappa_ex"):
            edit.setMaxLength(MAX_JSON_BYTES)
        edit.setAccessibleName(label)
        edit.setMinimumWidth(192)
        self.edits[key] = edit
        self.form.addRow(label, edit)

    def show_controls(self, name):
        for key in ("step", "rtol", "atol"):
            self.form.setRowVisible(self.edits[key], (key == "step") == (name == "RK4"))

    def display_value(self, key, value):
        text = "" if value is None else engineering_text(key, value)
        self.original[key] = (text, value)
        self.edits[key].setText(text)
        self.edits[key].setCursorPosition(0)

    def load(self, project):
        self.original = {}
        self.base = project
        self.method.setCurrentText(project.solver["method"])
        self.form.setRowVisible(self.scan_label, project.scan is not None)
        for key in ("start_s", "stop_s", "end_rad_s", "finish_s"):
            self.form.setRowVisible(self.edits[key], project.scan is not None)
            if project.scan is not None:
                value = project.time_s[-1] if key == "finish_s" else getattr(project.scan, key)
                self.display_value(key, value)
        for item in (self.noise_label, self.seed_button, self.edits["seed"], self.edits["rms"]):
            self.form.setRowVisible(item, project.perturbation is not None)
        if project.perturbation is not None:
            for key in ("seed", "rms"):
                self.display_value(key, getattr(project.perturbation, key))
        for key in FIELDS:
            from_table = project.model.mode_table_csv is not None and key in ("d2", "kappa0", "kappa_ex")
            self.edits[key].setReadOnly(from_table)
            if from_table:
                self.edits[key].setText("由模式表提供")
                continue
            value = getattr(project.model, key)
            if isinstance(value, np.ndarray):
                value = float(value[0]) if np.all(value == value[0]) else value.tolist()
            self.display_value(key, value)
        for key, default in (("step", None), ("rtol", DEFAULT_RTOL), ("atol", DEFAULT_ATOL)):
            value = project.solver.get(key, default)
            self.display_value(key, value)

    def value(self, key):
        text = self.edits[key].text().strip()
        original, value = self.original[key]
        if original == text and value is not None:
            return value
        try:
            raw = json.loads(text)
        except ValueError as error:
            self.edits[key].setFocus()
            raise ValueError(f"{key} 需要有效数值") from error

        return engineering_input(key, raw)

    def snapshot(self):
        data = self.base.to_dict()
        if self.base.scan is not None:
            data["scan"] = {key: self.value(key) for key in data["scan"]}
            finish = scalar(self.value("finish_s"), "finish_s")
            times = self.base.time_s
            if finish != times[-1]:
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
