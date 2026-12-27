"""Preview the supplied grid and its reference before changing any editor value."""
from math import isclose, tau

from PySide6 import QtCore as Qt, QtWidgets as W

from .controls import Selector
from .editor import limits
from .messages import tr


def preview(window, path, curve):
    e = window.editor
    dialog = W.QDialog(window)
    dialog.setWindowTitle(tr("导入色散 JSON…"))
    dialog.resize(506, 360)
    form = W.QFormLayout(dialog)

    def detail(caption, text):
        item = W.QLabel(text)
        item.setTextFormat(Qt.Qt.PlainText)
        item.setWordWrap(True)
        item.setTextInteractionFlags(Qt.Qt.TextSelectableByMouse)
        form.addRow(tr(caption), item)
        return item

    detail("文件", str(path))
    lo, hi = limits(curve.mu)
    unit = "qμ" if curve.normalized else "D_int/(2π) · Hz"
    detail("积分色散", f"{unit}    μ = {lo} … {hi}    N = {hi-lo+1}")
    desc = [str(curve.metadata[k]) for k in ("source", "case", "date", "description", "notes")
            if curve.metadata.get(k)]
    if desc:
        detail("来源", " · ".join(desc)[:500])
    for key, param, label in (("omega0_hz", "omega0", "ω₀/2π"), ("d1_hz", "d1", "D₁/2π")):
        if key in curve.metadata:
            current = e.value(param)/tau
            supplied = curve.metadata[key]
            row = detail(label, tr("文件 {0:.14g} Hz · 当前 {1:.14g} Hz", supplied, current))
            if not isclose(current, supplied, rel_tol=4e-15):
                row.setObjectName("warning")
                row.setText(row.text() + "\n" + tr("参考频率不同。确认后按原值载入，不重定参考网格。"))
    selection = Selector()
    options = {e.bounds(): tr("当前窗口")}
    if curve.active_window != (lo, hi):
        options.setdefault(curve.active_window, tr("文件选用窗口"))
    options.setdefault((lo, hi), tr("完整色散表"))
    for (left, right), title in options.items():
        selection.addItem(f"{title}    μ = {left} … {right}", (left, right))
    selection.setEnabled(e.preset is None)
    form.addRow(tr("计算窗口"), selection)
    table = W.QTableWidget(0, 2)
    table.setHorizontalHeaderLabels(["μ", unit])
    table.horizontalHeader().setStretchLastSection(True)
    table.verticalHeader().hide()
    table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
    selected = sorted({0, -lo, hi-lo, min(1, hi-lo), max(0, hi-lo-1)})
    table.setRowCount(len(selected))
    for i, j in enumerate(selected):
        table.setItem(i, 0, W.QTableWidgetItem(str(curve.mu[j])))
        table.setItem(i, 1, W.QTableWidgetItem(format(curve.values[j], ".16g")))
    form.addRow(tr("端点与泵浦模"), table)
    form.addRow(W.QLabel(tr("保留整表。只替换色散，不插值，不更改损耗或显式初态。")))
    buttons = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    choice = tuple(selection.currentData()) if dialog.exec() else None
    dialog.deleteLater()
    return choice
