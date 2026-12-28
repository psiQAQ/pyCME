"""Contextual Qt help. Native status, error and full-value tips remain independent."""

import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtWidgets as W

from . import messages
from .english import EN
from .help_topics import TOPICS


_ALIASES = {
    "简体中文": "语言", "English": "语言", "打开目录": "选取…", "导出目录": "选取…",
    "打开发布说明与下载": "检查更新…", "共用基础与离线教程": "离线教程",
    "构建并打开": "构建并打开离线教程", "推导与操作": "当前案例推导",
    "新建": "新建工程", "＋ 新建": "新建工程", "复制标签页": "duplicate",
    "工程参数": "systems", "归一化参数": "systems", "参数与图表": "systems",
    "多种子统计": "E03", "工作区间与复核": "E04",
    "起始种子": "seed", "输出采样数": "samples", "采样": "samples",
    "求解器": "solver", "积分设置": "solver", "模型": "新建工程",
    "扫描预览": "grid.layout", "演化方式": "grid.mode", "演化路径": "grid.mode",
    "计算网格": "grid.units", "保存内容": "grid.storage", "失谐方向": "grid.direction",
    "步长 / ps": "step", "步长 ΔT": "norm.step", "尾窗": "末段占比",
    "CPU 进程": "CPU 并行数", "失谐 Δ": "delta", "驱动强度 X": "norm.power",
    "独立标注": "human", "人工复核": "human", "自动候选": "candidate",
    "下限": "low", "上限": "high", "计算与存档": "grid.storage",
}
_ENGLISH = {value: key for key, value in EN.items() if key in TOPICS or key in _ALIASES}


def bind(control, topic):
    control.setProperty("helpTopic", topic)


def plot_topics(plot, x, y, body, right=None):
    plot.setProperty("helpAxes", [x, y, right])
    bind(plot, body)


def source(text):
    key = _ENGLISH.get(text, text)
    return _ALIASES.get(key, key)


def choice(box, index):
    if index < 0:
        return box.property("helpTopic")
    options = box.property("helpOptions")
    if options and index < len(options):
        return options[index]
    name = source(box.itemText(index))
    return name if name in TOPICS else box.property("helpTopic")


def topic_for(control, pos):
    parent = control.parentWidget()
    if isinstance(parent, pg.PlotWidget) and control is parent.viewport():
        axes = parent.property("helpAxes")
        if axes:
            point = parent.mapToScene(pos)
            for side, topic in zip(("bottom", "left", "right"), axes):
                axis = parent.getAxis(side)
                if topic and axis.isVisible() and axis.rect().contains(axis.mapFromScene(point)):
                    return topic
        return parent.property("helpTopic")
    if isinstance(control, (W.QMenuBar, W.QMenu)):
        action = control.actionAt(pos)
        if action:
            return action.property("helpTopic") or source(action.text())
    if isinstance(control, W.QTabBar):
        index = control.tabAt(pos)
        if index >= 0:
            return source(control.tabText(index))
    if isinstance(control, W.QComboBox):
        return choice(control, control.currentIndex())
    if isinstance(parent, W.QAbstractItemView) and control is parent.viewport():
        if isinstance(parent, W.QHeaderView):
            table, column = parent.parentWidget(), parent.logicalIndexAt(pos)
        elif isinstance(parent, W.QTableView):
            index = parent.indexAt(pos)
            if index.data(Qt.Qt.ToolTipRole):
                return None  # keep the original task failure
            metrics = parent.property("helpMetrics")
            if metrics and index.isValid() and index.row() < len(metrics):
                return metrics[index.row()]
            table, column = parent, index.column()
        else:
            table, column = None, -1
        if table and column >= 0:
            headers = table.property("helpHeaders")
            if headers and column < len(headers):
                return headers[column]
        box = parent.window().parentWidget()
        if isinstance(box, W.QComboBox):
            return choice(box, parent.indexAt(pos).row())
    if isinstance(parent, W.QAbstractSpinBox):
        control = parent
    if isinstance(parent, W.QDialogButtonBox) and isinstance(control, W.QAbstractButton):
        if parent.standardButton(control) == W.QDialogButtonBox.Cancel:
            return "dismiss"
        if parent.standardButton(control) == W.QDialogButtonBox.Ok:
            return "accept"
    topic = control.property("helpTopic")
    if not topic and isinstance(control, (W.QAbstractButton, W.QLabel)):
        topic = source(control.text())
        if isinstance(parent, W.QMessageBox) and parent.property("helpTopic"):
            return parent.property("helpTopic")
    return topic


def placement(point, size, screen):
    """Place the help above and to the right when space allows, in logical pixels."""
    x, y = point.x() + 14, point.y() - size.height() - 12
    if x + size.width() > screen.right() + 1:
        x = point.x() - size.width() - 14
    if y < screen.top():
        y = point.y() + 20
    return Qt.QPoint(max(screen.left(), min(x, screen.right() + 1 - size.width())),
                     max(screen.top(), min(y, screen.bottom() + 1 - size.height())))


class HoverHelp(Qt.QObject):
    """One non-focusing popup for the main window and its owned dialogs."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.target = None
        flags = (Qt.Qt.ToolTip | Qt.Qt.FramelessWindowHint | Qt.Qt.WindowDoesNotAcceptFocus
                 | Qt.Qt.WindowTransparentForInput)
        self.tip = W.QLabel(window, flags)
        self.tip.setAttribute(Qt.Qt.WA_ShowWithoutActivating)
        self.tip.setAttribute(Qt.Qt.WA_TransparentForMouseEvents)
        self.tip.setTextFormat(Qt.Qt.PlainText)
        self.tip.setWordWrap(True)
        self.tip.setStyleSheet("QLabel { background: #102f47; color: #f6fbff; border: 1px solid #7295ac;"
                               " border-radius: 5px; padding: 8px 11px; font-size: 13px; }")
        self.timer = Qt.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)

    def toggle(self, checked):
        self.hide()
        settings = self.window.preferences
        if settings is not None:
            settings.setValue("help/hover", checked)
            settings.sync()
            if settings.status() != Qt.QSettings.NoError:
                self.window.statusBar().showMessage(messages.tr("设置未能写入，请检查配置目录。"), 6000)

    def hide(self):
        self.timer.stop()
        self.target = None
        self.tip.hide()

    def position_tip(self):
        screen = W.QApplication.screenAt(self.anchor) or self.target.screen()
        bounds = screen.availableGeometry()
        self.tip.setMaximumWidth(min(354, bounds.width()))
        self.tip.adjustSize()
        self.tip.move(placement(self.anchor, self.tip.size(), bounds))

    def display(self, widget, text, point):
        self.target = widget
        self.anchor = point
        self.tip.setText(text)
        self.position_tip()
        self.tip.show()
        self.timer.start(14000)

    def eventFilter(self, widget, event):
        kind = event.type()
        if kind == Qt.QEvent.ToolTip:
            self.hide()
            if not self.window.hover_action.isChecked() or not isinstance(widget, W.QWidget):
                return False
            owner = widget
            while owner is not None and owner is not self.window:
                owner = owner.parentWidget()
            if owner is None:
                return False
            topic = topic_for(widget, event.pos())
            if topic in TOPICS:
                language = 1 if messages.language == "en" else 0
                text = TOPICS[topic][language]
                if topic == "腔内频谱" and isinstance(widget.parentWidget(), pg.PlotWidget):
                    panel = widget.parentWidget().parentWidget()
                    if hasattr(panel, "spectrum_tip") and (values := panel.spectrum_tip(event.pos())):
                        text = values + "\n" + text
                if widget.toolTip():
                    if len(widget.toolTip()) > 250:
                        return False
                    text += "\n" + widget.toolTip()
                if widget.property("helpLegend") and topic not in ("candidate", "human"):
                    text += "\n" + TOPICS["grid.legend"][language]
                self.display(widget, text, event.globalPos())
                event.accept()
                return True
        elif self.target is not None:
            if kind in (Qt.QEvent.KeyPress, Qt.QEvent.MouseButtonPress, Qt.QEvent.Wheel,
                        Qt.QEvent.WindowDeactivate, Qt.QEvent.DragEnter):
                self.hide()
            elif kind in (Qt.QEvent.Leave, Qt.QEvent.Hide, Qt.QEvent.Destroy) and widget is self.target:
                self.hide()
            elif kind == Qt.QEvent.MouseMove:
                if event.buttons() or (event.globalPosition().toPoint() - self.anchor).manhattanLength() > 8:
                    self.hide()
            elif kind in (Qt.QEvent.Resize, Qt.QEvent.Move, Qt.QEvent.ScreenChangeInternal):
                if widget is self.target or isinstance(widget, W.QWidget) and widget.isAncestorOf(self.target):
                    if self.target.rect().contains(self.target.mapFromGlobal(self.anchor)):
                        self.position_tip()
                    else:
                        self.hide()
        return False
