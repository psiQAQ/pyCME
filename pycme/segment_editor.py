"""E07's fixed-size schedule. Preserve unrounded inputs until a cell is edited."""
import math

from PySide6 import QtCore as Qt, QtWidgets as W

from .hints import bind
from .messages import tr
from .segments import Protocol, Segment
from .units import scalar
from .xue import ROUND_TRIP


class SegmentTable(W.QWidget):
    edited = Qt.Signal()

    def __init__(self):
        super().__init__()
        layout = W.QGridLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setHorizontalSpacing(4)
        layout.setVerticalSpacing(4)
        self.note = W.QLabel()
        self.note.setWordWrap(True)
        self.note.setObjectName("muted")
        bind(self.note, "E07")
        layout.addWidget(self.note, 0, 0, 1, 4)
        self.headers = []
        self.cells = [[] for _ in range(3)]
        for col, topic in enumerate(("cut.time", "cut.detuning", "cut.shift", "cut.shift")):
            label = W.QLabel()
            label.setAlignment(Qt.Qt.AlignCenter)
            bind(label, topic)
            layout.addWidget(label, 1, col)
            self.headers.append(label)
            for row in range(3):
                cell = W.QLineEdit()
                cell.setMinimumWidth(0)
                cell.setAlignment(Qt.Qt.AlignRight)
                cell.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
                cell.setReadOnly(row == col == 0)
                cell.textChanged.connect(self.changed)
                bind(cell, topic)
                layout.addWidget(cell, row+2, col)
                self.cells[row].append(cell)
            layout.setColumnStretch(col, 1)
        self.effective = W.QLabel()
        self.effective.setWordWrap(True)
        self.effective.setObjectName("muted")
        bind(self.effective, "cut.detuning")
        layout.addWidget(self.effective, 5, 0, 1, 4)
        self.protocol = None
        self.original = []

    def load(self, protocol):
        self.protocol = protocol
        self.original = []
        self.setVisible(protocol is not None)
        if protocol is None:
            return
        for i, cells in enumerate(self.cells):
            for cell in cells:
                cell.setVisible(i < len(protocol.rows))
            if i >= len(protocol.rows):
                continue
            row = protocol.rows[i]
            values = [row.start_s*1e6, row.detuning/(math.tau*1e6),
                      *(hz/1e6 for _, hz in row.shifts_hz)]
            self.original.append([format(v, ".7g") for v in values])
            for cell, value in zip(cells, self.original[i], strict=True):
                with Qt.QSignalBlocker(cell):
                    cell.setText(value)
                    cell.setCursorPosition(0)
        self.translate()

    def translate(self):
        if self.protocol is None:
            return
        bare = self.protocol.reference == "bare"
        reference = tr("裸泵模") if bare else tr("移频泵模")
        self.note.setText(tr("相对{0}的失谐。修改时序保留载入的初场。", reference))
        mu = [mode for mode, _ in self.protocol.rows[0].shifts_hz]
        names = [tr("起点") + "\nμs", "Δ₀/2π\nMHz",
                 *(f"μ={k:+d}\nMHz" if k else "μ=0\nMHz" for k in mu)]
        for label, name in zip(self.headers, names, strict=True):
            label.setText(name)
        for i, row in enumerate(self.protocol.rows):
            values = [f"{row.start_s*1e9:.10g} ns", f"{row.detuning*ROUND_TRIP:.10g} "+tr("rad/圈")+f" · {row.detuning/(math.tau*1e6):.14g} MHz",
                      *(f"{hz/1e6:+.10g} MHz" for _, hz in row.shifts_hz)]
            for cell, name, value in zip(self.cells[i], names, values, strict=True):
                cell.setAccessibleName(tr("第 {0} 段 · {1}", i+1, name.replace("\n", " ")))
                cell.setToolTip(tr("载入值 {0} · 参照 {1}", value, reference))
        self.update_detunings()

    def changed(self):
        if self.protocol is not None:
            self.update_detunings()
            self.edited.emit()

    def update_detunings(self):
        try:
            protocol = self.read()
        except ValueError as error:
            self.effective.setText(str(error))
            return
        values = [f"{row.effective_detuning(protocol.reference)/(math.tau*1e6):.6g}"
                  for row in protocol.rows]
        self.effective.setText(tr("有效 Δ₀/2π (MHz)\n{0}", " → ".join(values)))

    def capture(self):
        return [[cell.text() for cell in row] for row in self.cells[:len(self.original)]]

    def restore(self, state):
        for row, values in zip(self.cells, state):
            for cell, value in zip(row, values, strict=True):
                with Qt.QSignalBlocker(cell):
                    cell.setText(value)
        if self.protocol is not None:
            self.update_detunings()

    def read(self):
        rows = []
        for i, source in enumerate(self.protocol.rows):
            numbers = [source.start_s, source.detuning, *(hz for _, hz in source.shifts_hz)]
            for j, factor in enumerate((1e-6, math.tau*1e6, 1e6, 1e6)):
                text = self.cells[i][j].text()
                if text != self.original[i][j] and (i or j):
                    try:
                        numbers[j] = scalar(float(text)*factor, "cell")
                    except (ValueError, OverflowError):
                        raise ValueError(tr("第 {0} 段第 {1} 列需要有限数值。", i+1, j+1)) from None
            shifts = tuple((mu, hz) for (mu, _), hz in zip(source.shifts_hz, numbers[2:], strict=True))
            if rows and numbers[0] <= rows[-1].start_s:
                raise ValueError(tr("第 {0} 段起点必须晚于上一段。", i+1))
            rows.append(Segment(numbers[0], numbers[1], shifts))
        return Protocol(tuple(rows), self.protocol.reference)
