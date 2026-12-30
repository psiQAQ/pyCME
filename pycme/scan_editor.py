"""Edit interior detuning knots without rounding unchanged SI values."""

from dataclasses import replace
import math

import numpy as np
import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from .messages import tr, translate_error


class ScanDialog(W.QDialog):
    def __init__(self, parent, scan, initial, rate):
        super().__init__(parent)
        self.setWindowTitle(tr("扫频路径"))
        self.resize(690, 440)
        self.source = scan
        self.initial = initial
        self.factors = (rate, 1/rate) if rate else (1e6, 1/(math.tau*1e6))
        labels = ("T", "α") if rate else ("t / μs", "Δ₀/2π / MHz")
        layout = W.QVBoxLayout(self)
        note = W.QLabel(tr("在两行之间线性扫频。相邻行失谐相同即停扫。起点和终点在工程参数中修改。"))
        note.setWordWrap(True)
        layout.addWidget(note)
        body = W.QHBoxLayout()
        layout.addLayout(body, 1)
        self.table = W.QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(labels)
        self.table.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
        self.table.setSelectionBehavior(W.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(W.QAbstractItemView.SingleSelection)
        self.table.setMinimumWidth(220)
        body.addWidget(self.table, 2)
        plot = pg.PlotWidget(background="w")
        plot.setMenuEnabled(False)
        plot.setLabel("bottom", labels[0])
        plot.setLabel("left", labels[1])
        for axis in ("bottom", "left"):
            plot.getAxis(axis).setTextPen("#294965")
        plot.showGrid(x=True, y=True, alpha=.16)
        self.curve = plot.plot(pen=pg.mkPen("#087970", width=2), symbol="o", symbolSize=6,
                               symbolBrush="#087970", symbolPen=None)
        body.addWidget(plot, 3)
        controls = W.QHBoxLayout()
        layout.addLayout(controls)
        self.add_button = W.QPushButton(tr("插入节点"))
        self.remove_button = W.QPushButton(tr("移除节点"))
        self.add_button.clicked.connect(self.insert)
        self.remove_button.clicked.connect(self.remove)
        for button in (self.add_button, self.remove_button):
            button.setAutoDefault(False)
            controls.addWidget(button)
        controls.addStretch()
        buttons = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
        self.apply_button = buttons.button(W.QDialogButtonBox.Ok)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        controls.addWidget(buttons)
        self.error = W.QLabel()
        self.error.setObjectName("warning")
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        for i, point in enumerate(scan.points(initial)):
            self._row(i, point, i in (0, len(scan.knots)+1))
        self.table.cellChanged.connect(self.refresh)
        self.table.itemSelectionChanged.connect(self.update_buttons)
        self.table.selectRow(0)
        self.refresh()

    def _row(self, row, point, locked=False):
        with Qt.QSignalBlocker(self.table):
            self.table.insertRow(row)
            for column, value in enumerate(point):
                item = W.QTableWidgetItem(format(value*self.factors[column], ".14g"))
                item.setData(Qt.Qt.UserRole, float(value))
                if locked:
                    item.setFlags(item.flags() & ~Qt.Qt.ItemIsEditable)
                self.table.setItem(row, column, item)

    def scan(self):
        points = []
        for row in range(1, self.table.rowCount()-1):
            point = []
            for col, factor in enumerate(self.factors):
                item = self.table.item(row, col)
                old = item.data(Qt.Qt.UserRole)
                text = item.text().strip()
                if text != format(old*factor, ".14g"):
                    try:
                        old = float(text)/factor
                    except ValueError:
                        raise ValueError(tr("第 {0} 行需要有效数值。", row+1)) from None
                point.append(old)
            points.append(point)
        return replace(self.source, knots=points)

    def update_buttons(self):
        self.remove_button.setEnabled(0 < self.table.currentRow() < self.table.rowCount()-1)

    def refresh(self):
        try:
            scan = self.scan()
        except ValueError as exc:
            self.error.setText(translate_error(exc))
            self.curve.clear()
            valid = False
        else:
            self.error.clear()
            time, delta = np.array(scan.points(self.initial)).T
            self.curve.setData(time*self.factors[0], delta*self.factors[1])
            valid = True
        self.apply_button.setEnabled(valid)
        self.add_button.setEnabled(valid)
        self.update_buttons()

    def insert(self):
        points = self.scan().points(self.initial)
        index = max(1, min(self.table.currentRow()+1, len(points)-1))
        midpoint = tuple(.5*a+.5*b for a, b in zip(points[index-1], points[index]))
        self._row(index, midpoint)
        self.table.selectRow(index)
        self.refresh()

    def remove(self):
        index = self.table.currentRow()
        if 0 < index < self.table.rowCount()-1:
            self.table.removeRow(index)
            self.refresh()
