"""Compact, keyboard-operable controls shared by the desktop panels."""
from PySide6 import QtCore as Qt, QtWidgets as W

from .hints import bind


class Selector(W.QComboBox):
    """Do not change a value while scrolling through the parameter pane."""

    def wheelEvent(self, event):
        event.ignore()


class Segments(W.QWidget):
    """One mutually exclusive choice, including when a button is clicked twice."""

    changed = Qt.Signal(object)

    def __init__(self, options, topic):
        super().__init__()
        self.setObjectName("segments")
        self.setAttribute(Qt.Qt.WA_StyledBackground)
        self.setStyleSheet("""
            #segments {background: #edf2f6; border-radius: 6px}
            QPushButton {background: transparent; border: 1px solid transparent; border-radius: 4px;
                         color: #334f68; font-weight: normal; padding: 5px 3px}
            QPushButton:hover {background: #dfebee}
            QPushButton:checked {background: #087970; color: white; font-weight: bold}
            QPushButton:disabled {color: #98a6b4}
            QPushButton:checked:disabled {background: #d3e2e2; color: #4f7070}
            QPushButton:focus {border-color: #dc851b}
        """)
        layout = W.QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)
        self.group = W.QButtonGroup(self)
        self.buttons = {}
        for key, title in options:
            b = self.buttons[key] = W.QPushButton(title)
            b.setCheckable(True)
            b.setCursor(Qt.Qt.PointingHandCursor)
            b.setAutoDefault(False)
            bind(b, topic)
            self.group.addButton(b, len(self.buttons)-1)
            layout.addWidget(b, 1)
        self.group.button(0).setChecked(True)
        self.group.idClicked.connect(lambda _: self.changed.emit(self.currentData()))

    def currentData(self):
        return list(self.buttons)[self.currentIndex()]

    def currentIndex(self):
        return self.group.checkedId()

    def setCurrentIndex(self, index):
        if index != self.currentIndex():
            self.group.button(index).setChecked(True)
            self.changed.emit(self.currentData())

    def select(self, key):
        self.setCurrentIndex(self.group.id(self.buttons[key]))


class Section(W.QFrame):
    """The header is a toggle and a handle. Move the widget, never reconstruct its form."""

    def __init__(self, title, stack):
        super().__init__()
        stack.addWidget(self)
        self.stack = stack
        self.setObjectName("section")
        self.setStyleSheet("""
            #section {background: white; border-bottom: 1px solid #e2e9f0}
            QToolButton {color: #05756c; font-weight: bold; border: none;
                         padding: 6px 3px; text-align: left; background: transparent}
            QToolButton:hover, QToolButton:focus {background: #eff7f6; border-radius: 5px}
        """)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(2, 1, 2, 4)
        layout.setSpacing(2)
        self.header = W.QToolButton()
        self.header.setToolButtonStyle(Qt.Qt.ToolButtonTextBesideIcon)
        self.header.setSizePolicy(W.QSizePolicy.Expanding, W.QSizePolicy.Fixed)
        self.header.setText(title)
        self.header.setCursor(Qt.Qt.PointingHandCursor)
        self.header.setCheckable(True)
        bind(self.header, "section")
        self.header.installEventFilter(self)
        self.anchor = None
        layout.addWidget(self.header)
        self.content = W.QWidget()
        layout.addWidget(self.content)
        self.form = W.QFormLayout(self.content)
        self.form.setContentsMargins(5, 2, 5, 5)
        self.form.setVerticalSpacing(5)
        self.form.setFieldGrowthPolicy(W.QFormLayout.AllNonFixedFieldsGrow)
        self.header.toggled.connect(self.expand)
        self.header.setChecked(True)

    def expand(self, expanded):
        self.header.setArrowType(Qt.Qt.DownArrow if expanded else Qt.Qt.RightArrow)
        self.content.setVisible(expanded)

    def eventFilter(self, obj, event):
        if event.type() == Qt.QEvent.MouseButtonPress and event.button() == Qt.Qt.LeftButton:
            self.anchor = event.globalPosition().toPoint()
        elif event.type() == Qt.QEvent.MouseMove and self.anchor is not None:
            if (event.globalPosition().toPoint()-self.anchor).manhattanLength() >= W.QApplication.startDragDistance():
                self.header.setCursor(Qt.Qt.ClosedHandCursor)
        elif event.type() == Qt.QEvent.MouseButtonRelease and self.anchor is not None:
            point = event.globalPosition().toPoint()
            distance = (point-self.anchor).manhattanLength()
            self.anchor = None
            self.header.setCursor(Qt.Qt.PointingHandCursor)
            if distance >= W.QApplication.startDragDistance():
                self.header.setDown(False)
                y = self.parentWidget().mapFromGlobal(point).y()
                position = 0
                for i in range(self.stack.count()):
                    card = self.stack.itemAt(i).widget()
                    if card is not self and card.isVisible() and y >= card.geometry().top():
                        position = i
                self.stack.removeWidget(self)
                self.stack.insertWidget(position, self)
                return True
        return super().eventFilter(obj, event)
