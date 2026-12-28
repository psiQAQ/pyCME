"""One shared horizontal range for a plot and its optional right ordinate."""

import pyqtgraph as pg
from PySide6 import QtCore as Qt


class OrdinateView(pg.ViewBox):
    """Only a gesture on the right scale targets this view."""

    def wheelEvent(self, event, axis=None):
        if axis == 1:
            super().wheelEvent(event, axis)
        else:
            event.ignore()

    def mouseDragEvent(self, event, axis=None):
        if axis == 1:
            super().mouseDragEvent(event, axis)
        else:
            event.ignore()


class RightAxis(Qt.QObject):
    def __init__(self, plot):
        super().__init__(plot)
        self.plot = plot
        self.main = plot.getViewBox()
        self.axis = plot.getAxis("right")
        self.axis.enableAutoSIPrefix(False)
        self.axis.setPen("#cbd7df")
        # Draw above dense spectrum stems. Gestures on the canvas still belong
        # to the primary view, including in phase-only mode.
        self.view = OrdinateView(enableMenu=False)
        self.view.setParentItem(self.main.parentItem())
        self.view.setZValue(self.main.zValue() + 1)
        self.view.setAcceptedMouseButtons(Qt.Qt.NoButton)
        self.view.setMouseEnabled(x=False, y=False)
        self.axis.linkToView(self.view)
        self.main.sigResized.connect(self.align)
        self.main.geometryChanged.connect(self.align)
        self.main.sigXRangeChanged.connect(self.sync_x)
        self.hide()

    def align(self):
        self.view.setGeometry(self.main.geometry())
        self.sync_x()

    def sync_x(self):
        self.view.setXRange(*self.main.viewRange()[0], padding=0)

    def hide(self):
        self.view.hide()
        self.plot.hideAxis("right")
        self.plot.showAxis("left")
        self.plot.getAxis("left").setTextPen("#456078")

    def phase(self, visible, intensity_visible):
        self.plot.showAxis("left", intensity_visible)
        self.plot.getAxis("left").setTextPen("#087970")
        self.plot.showAxis("right", visible)
        self.view.setVisible(visible)
        if visible:
            self.axis.setTextPen("#99336f")
            self.axis.setLabel("phase / 2π", color="#99336f")
            self.view.setYRange(-.5, .5, padding=0)
            self.align()
