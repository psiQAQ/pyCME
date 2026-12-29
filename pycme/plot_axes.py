"""One shared horizontal range for a plot and its optional right ordinate."""

import pyqtgraph as pg
from PySide6 import QtCore as Qt


class PlotWidget(pg.PlotWidget):
    """Keep the plot's menus in its Qt ownership tree, even with menus disabled."""

    def __init__(self, **options):
        super().__init__(**options)
        # Otherwise cyclic collection (possibly on a solver thread) can outlive
        # the plot and destroy the orphaned QMenus outside the GUI thread.
        for menu in (self.getPlotItem().getMenu(), self.getViewBox().menu):
            if menu is not None and menu.parent() is None:
                menu.setParent(self, menu.windowFlags())


class OrdinateView(pg.ViewBox):
    """Only a gesture on the right scale targets this view."""

    def wheelEvent(self, event, axis=None):
        if axis == 1 and self.mouseEnabled()[1]:
            super().wheelEvent(event, axis)
        else:
            event.ignore()

    def mouseDragEvent(self, event, axis=None):
        if axis == 1 and self.mouseEnabled()[1]:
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
        self.axis.geometryChanged.connect(self.fit_label)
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

    def fit_label(self):
        # The label is rotated by 90 degrees. In short plots let it extend
        # into the empty bottom-right corner rather than clip its top end.
        label = self.axis.label
        if label is not None and label.y() < label.boundingRect().width():
            label.setY(label.boundingRect().width())

    def align(self):
        if self.view.isVisible():
            self.view.setGeometry(self.main.geometry())
            self.sync_x()

    def sync_x(self):
        if self.view.isVisible():
            self.view.setXRange(*self.main.viewRange()[0], padding=0)

    def attach(self, view):
        if self.axis.linkedView() is not view:
            self.axis.linkToView(view)
            self.axis.linkedViewChanged(view)

    def compare(self, item, title, color, *, linked, left=True):
        """A common scale includes both series in the primary data bounds."""
        independent = left and not linked
        target = self.view if independent else self.main
        if item not in target.addedItems:
            if independent:
                self.plot.removeItem(item)
                self.view.addItem(item)
            else:
                self.view.removeItem(item)
                self.plot.addItem(item)
        self.plot.showAxis("left", left)
        self.plot.showAxis("right")
        self.view.setVisible(independent)
        self.view.setMouseEnabled(x=False, y=independent)
        self.attach(target)
        self.axis.setTextPen(color)
        if self.axis.labelText != title:
            self.axis.setLabel(title, color=color)
            self.axis.resizeEvent()
            self.fit_label()
        self.align()

    def reset(self):
        if self.view.isVisible() and self.view.mouseEnabled()[1]:
            self.view.enableAutoRange(axis="y")

    def hide(self):
        self.view.hide()
        self.plot.hideAxis("right")
        self.plot.showAxis("left")
        self.plot.getAxis("left").setTextPen("#456078")

    def phase(self, visible, intensity_visible):
        self.attach(self.view)
        self.view.setMouseEnabled(x=False, y=False)
        self.plot.showAxis("left", intensity_visible)
        self.plot.getAxis("left").setTextPen("#087970")
        self.plot.showAxis("right", visible)
        self.view.setVisible(visible)
        if visible:
            self.axis.setTextPen("#99336f")
            if self.axis.labelText != "phase / 2π":
                self.axis.setLabel("phase / 2π", color="#99336f")
                self.axis.resizeEvent()
                self.fit_label()
            self.view.setYRange(-.5, .5, padding=0)
            self.align()
