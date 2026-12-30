"""Inspect individual trials and distinguish signed kicks from independent draws."""

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from .messages import tr
from .normalized import scales
from .sweep_study import compare_capture
from .sweep_ui import LABELS, REASONS, STATUS


KIND = {"amplitude": "振幅", "phase": "相位", "broadband": "宽带噪声", "seed": "独立初场", "control": "未扰动"}
STATE = dict(STATUS, cancelled="已取消", failed="失败")
COLORS = {"detected": "#087970", "absent": "#a94425", "unresolved": "#956020",
          "cancelled": "#65758a", "failed": "#b33131"}


def number(value):
    return "—" if value is None else f"{value:.5g}"


def trial_name(case):
    if case.kind == "seed":
        return f"{tr(KIND[case.kind])}   {case.seed}"
    if case.kind == "control":
        return tr(KIND[case.kind])
    return f"{tr(KIND[case.kind])}   {case.level*case.sign:+g}"


def reason_text(row):
    if not row.reason:
        return "—"
    if row.status != "completed":
        return row.reason
    if row.reason == "residual":
        return tr("对齐后末窗误差仍超过门限")
    parts = []
    for value in row.reason.split(", "):
        key, sep, code = value.partition("/")
        detail = tr(REASONS.get(code if sep else key, "未满足全部判据"))
        parts.append(tr(LABELS[key]) + " · " + detail if sep and key in LABELS else detail)
    return " / ".join(parts)


def _rate(name, values):
    lower, upper = values["bounds"]
    text = f"{tr(name)}  {values['success']}/{values['n']} ({lower:.1%})"
    if values["wilson"]:
        a, b = values["wilson"]
        text += f"  ·  Wilson 95% {a:.1%}–{b:.1%}"
    if lower != upper:
        text += tr("   ·   可能范围 {0:.1%} – {1:.1%}", lower, upper)
    text += tr("   ·   未通过 {0}，未定 {1}，失败 {2}，待算 {3}", values["absent"], values["unresolved"],
               values["failed"], values["pending"])
    return text


def readings(study, other=None):
    plan = study.plan
    backend = study.backend.upper()
    if plan.kind == "stability":
        rate, _ = scales(plan.source.model)
        time = plan.source.time_s[plan.frame]
        title = f"{backend}   ·   #{plan.frame+1}   ·   T = {time*rate:.6g}   ·   α = {plan.base.model.detuning/rate:.6g}"
        return title + "\n" + _rate("恢复", study.summary("local", "complete"))
    local = study.summary("local", "captured")
    all_five = study.summary("local", "complete")
    lines = [tr("{0}   ·   邻近初场   ·   捕获 {1}/{3}，五段齐全 {2}/{3}",
                backend, local["success"], all_five["success"], local["n"])]
    for key, name in (("captured", "独立初场捕获"), ("complete", "五段齐全")):
        lines.append(_rate(name, study.summary("seed", key)))
        if other:
            counts = compare_capture(study, other, key)
            lines.append(tr("配对   ·   两者均通过 {0}，仅本次 {1}，仅对照 {2}，均未通过 {3}，未定或缺失 {4}",
                            counts["both"], counts["left"], counts["right"], counts["neither"], counts["unknown"]))
    return "\n".join(lines)


class TrialView(W.QWidget):
    def __init__(self, stability):
        super().__init__()
        self.stability = stability
        self.study = self.other = None
        body = W.QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        self.summary = W.QLabel()
        self.summary.setTextFormat(Qt.Qt.PlainText)
        self.summary.setWordWrap(True)
        self.summary.setStyleSheet("background:white; padding:7px; border-radius:6px; color:#174567")
        body.addWidget(self.summary)
        self.key = W.QLabel()
        self.key.setWordWrap(True)
        body.addWidget(self.key)
        self.plot = chart = pg.PlotWidget(background="w")
        chart.setMinimumHeight(150)
        chart.setMenuEnabled(False)
        chart.hideButtons()
        chart.setMouseEnabled(x=False, y=False)
        chart.showGrid(x=True, y=True, alpha=.18)
        for axis in ("left", "bottom"):
            chart.getAxis(axis).setTextPen("#294965")
            chart.getAxis(axis).setPen("#d0dde6")
            chart.getAxis(axis).enableAutoSIPrefix(False)
        if stability:
            chart.setLogMode(y=True)
        else:
            chart.scene().sigMouseClicked.connect(self.locate)
        body.addWidget(chart, 3)
        self.table = table = W.QTableWidget()
        table.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        table.setSelectionMode(W.QAbstractItemView.SingleSelection)
        table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(25)
        table.horizontalHeader().setStretchLastSection(True)
        table.currentCellChanged.connect(self.draw)
        body.addWidget(table, 4)
        self.display(None)

    def display(self, study, other=None):
        row = self.table.currentRow() if self.study is study else -1
        self.study, self.other = study, other
        self.summary.setText(readings(study, other) if study else tr("运行研究或打开已保存的研究记录。"))
        headers = ["#", "初场或扰动", "单孤子"]
        if self.stability:
            headers += ["恢复", "原始误差", "对齐误差", "位移 / rad"]
        else:
            headers += ["五段齐全", "呼吸周期 T"]
        if other:
            headers.append("对照捕获 / 五段")
        headers += ["峰高", "半高宽 / 圈", "判读说明"]
        table = self.table
        with Qt.QSignalBlocker(table):
            table.clear()
            table.setColumnCount(len(headers))
            table.setHorizontalHeaderLabels([tr(h) for h in headers])
            table.setRowCount(len(study.rows) if study else 0)
            if study:
                for i, (case, reading) in enumerate(zip(study.plan.cases, study.rows)):
                    cells = [str(i+1), trial_name(case), tr(STATE[reading.captured]), tr(STATE[reading.complete])]
                    if self.stability:
                        if reading.raw is None:
                            cells.extend(["—"]*3)
                        else:
                            cells += [number(max(reading.raw[-201:])), number(max(reading.aligned[-201:])),
                                      number(reading.shift[-1])]
                    else:
                        cells.append(number(reading.period))
                    if other:
                        pair = other.rows[i] if i < len(other.rows) else None
                        cells.append(f"{tr(STATE[pair.captured])} / {tr(STATE[pair.complete])}" if pair else "—")
                    cells += [number(reading.peak), number(reading.width), reason_text(reading)]
                    for j, text in enumerate(cells):
                        item = W.QTableWidgetItem(text)
                        if j in (2, 3):
                            state = reading.captured if j == 2 else reading.complete
                            item.setForeground(QtGui.QColor(COLORS[state]))
                        item.setToolTip(text)
                        table.setItem(i, j, item)
            table.resizeColumnsToContents()
            table.setColumnWidth(len(headers)-1, 205)
            if table.rowCount():
                table.setCurrentCell(min(1, table.rowCount()-1) if row < 0 else row, 0)
        self.draw()

    def locate(self, event):
        view = self.plot.getViewBox()
        if not self.study or not view.sceneBoundingRect().contains(event.scenePos()):
            return
        i = round(view.mapSceneToView(event.scenePos()).x())-1
        if 0 <= i < len(self.study.rows):
            self.table.setCurrentCell(i, 0)

    def draw(self):
        self.plot.clear()
        i = self.table.currentRow()
        if self.stability:
            self.key.setText(tr("蓝线为原始误差，绿线为平移对齐误差。阴影标出末窗，虚线为恢复门限。"))
            self.plot.setLabel("bottom", "T", color="#294965")
            self.plot.setLabel("left", tr("相对复场误差"), color="#294965")
            if i < 0:
                return
            row = self.study.rows[i]
            if row.raw is None or i == 0:
                self.key.setText(tr("未扰动对照作为误差基准。选择一条扰动记录查看曲线。"))
                return
            p = self.study.plan.base
            t = p.time_s*scales(p.model)[0]
            area = pg.LinearRegionItem((t[-201], t[-1]), brush="#08797014", pen=None, movable=False)
            self.plot.addItem(area)
            level = self.study.plan.cases[i].level*.1
            self.plot.plot(t, np.full(len(t), level), pen=pg.mkPen("#c16c17", style=Qt.Qt.DashLine))
            for curve, color in ((row.raw, "#315dd3"), (row.aligned, "#087970")):
                self.plot.plot(t, np.where(curve > 0, curve, np.nan), pen=pg.mkPen(color, width=2))
        else:
            self.key.setText(tr("按试验序号排列。竖线右侧为独立种子，点击图中任一列可选中对应记录。"))
            self.plot.setLabel("bottom", tr("试验序号"), color="#294965")
            self.plot.setLabel("left", "")
            ticks = [(-1, tr("待判定")), (0, tr("未捕获")), (1, tr("单孤子")), (2, tr("五段齐全"))]
            self.plot.getAxis("left").setTicks([ticks])
            if i < 0:
                return
            split = len(self.study.plan.cases)-self.study.plan.count+.5
            self.plot.addLine(x=split, pen=pg.mkPen("#cf761a", style=Qt.Qt.DashLine))
            self.plot.addLine(x=i+1, pen=pg.mkPen("#294965", width=1))
            for j, study in enumerate((self.study, self.other)):
                if not study:
                    continue
                x = np.arange(1, len(study.rows)+1)
                y = [2 if r.complete == "detected" else 1 if r.captured == "detected"
                     else 0 if r.captured == "absent" else -1 for r in study.rows]
                self.plot.plot(x, np.asarray(y)-j*.15, pen=None, symbol="t" if j else "o",
                               symbolSize=7, symbolBrush="#315dd3" if j else "#087970", symbolPen=None)
            self.plot.setRange(xRange=(0, len(self.study.plan.cases)+1), yRange=(-1.35, 2.3), padding=0)
