"""Editing the scalar controls of an existing project, including modal losses."""

import json

import numpy as np
from PySide6 import QtWidgets as W

from .project import MAX_JSON_BYTES, Project
from .solve import DEFAULT_ATOL, DEFAULT_RTOL


FIELDS = {
    "power": "泵浦功率 P   ·   W",
    "detuning": "失谐 Δ₀   ·   rad/s",
    "phase": "泵浦相位   ·   rad",
    "omega0": "中心 ω₀   ·   rad/s",
    "d1": "自由光谱范围 D₁   ·   rad/s",
    "d2": "二阶色散 D₂   ·   rad/s",
    "g0": "Kerr g₀   ·   rad/s/photon",
    "kappa0": "内损耗 κ₀   ·   s⁻¹",
    "kappa_ex": "耦合 κₑₓ   ·   s⁻¹",
}


class Editor(W.QWidget):
    def __init__(self):
        super().__init__()
        self.form = W.QFormLayout(self)
        self.form.setContentsMargins(16, 12, 16, 16)
        self.form.setVerticalSpacing(8)
        self.edits = {}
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
        self.row("step", "固定步长   ·   s")
        self.row("rtol", "相对容差")
        self.row("atol", "绝对容差")
        self.method.currentTextChanged.connect(self.show_controls)
        self.show_controls(self.method.currentText())

    def heading(self, text):
        label = W.QLabel(text)
        label.setObjectName("group")
        self.form.addRow(label)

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

    def load(self, project):
        self.base = project
        self.method.setCurrentText(project.solver["method"])
        for key in FIELDS:
            from_table = project.model.mode_table_csv is not None and key in ("d2", "kappa0", "kappa_ex")
            self.edits[key].setReadOnly(from_table)
            if from_table:
                self.edits[key].setText("由模式表提供")
                continue
            value = getattr(project.model, key)
            if isinstance(value, np.ndarray):
                value = float(value[0]) if np.all(value == value[0]) else value.tolist()
            self.edits[key].setText(json.dumps(value))
            self.edits[key].setCursorPosition(0)
        for key, default in (("step", None), ("rtol", DEFAULT_RTOL), ("atol", DEFAULT_ATOL)):
            value = project.solver.get(key, default)
            self.edits[key].setText("" if value is None else str(value))

    def snapshot(self):
        data = self.base.to_dict()
        method = self.method.currentText()
        solver = dict(method=method, nonlinear=self.base.solver["nonlinear"])
        data["solver"] = solver
        controls = ("step",) if method == "RK4" else ("rtol", "atol")
        for key in (*FIELDS, *controls):
            if self.edits[key].isReadOnly():
                continue
            target = data["model_si"] if key in FIELDS else solver
            try:
                target[key] = json.loads(self.edits[key].text())
            except ValueError as error:
                self.edits[key].setFocus()
                raise ValueError(f"{key} 需要有效数值") from error
        try:
            return Project.from_json(json.dumps(data))
        except ValueError as error:
            for key in self.edits:
                if key in str(error):
                    self.edits[key].setFocus()
                    break
            raise
