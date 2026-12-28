"""Switch the language of existing Qt controls without rebuilding the project."""

from pathlib import Path

import pyqtgraph as pg
from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from . import messages
from .english import EN
from .messages import tr


def default_config():
    folder = Qt.QStandardPaths.writableLocation(Qt.QStandardPaths.AppConfigLocation)
    return Path(folder) / "preferences.ini"


def system_language():
    return "zh-CN" if Qt.QLocale.system().language() == Qt.QLocale.Chinese else "en"


def install_language(language):
    if language not in ("en", "zh-CN"):
        raise ValueError("Unsupported language")
    app = W.QApplication.instance()
    messages.language = language
    if getattr(app, "standard_translator", None) is not None:
        app.removeTranslator(app.standard_translator)
        app.standard_translator = None
    if language == "zh-CN":
        translator = Qt.QTranslator()
        folder = Qt.QLibraryInfo.path(Qt.QLibraryInfo.TranslationsPath)
        if translator.load("qtbase_zh_CN", folder):
            app.standard_translator = translator
            app.installTranslator(translator)


class StatusLabel(W.QLabel):
    """Keep the last operation's message independent of any displayed result."""

    def __init__(self, source="", *, width=None):
        super().__init__()
        self.setTextFormat(Qt.Qt.TextFormat.PlainText)
        self.setObjectName("muted")
        self.elide_width = width
        self.report(source)

    def report(self, source, *values):
        self.source = source
        self.values = values
        self.refresh()

    def refresh(self):
        if callable(self.source):
            text = self.source()
        else:
            args = (value() if callable(value) else value for value in self.values)
            text = tr(self.source, *args)
        if self.elide_width:
            self.setToolTip(text)
            text = self.fontMetrics().elidedText(text, Qt.Qt.TextElideMode.ElideMiddle, self.elide_width)
        self.setText(text)


def _caption(widget, name, current, setter):
    # Keep the source on the Qt object. A later dynamic caption takes precedence.
    key = "source_" + name
    source = widget.property(key)
    if current in EN:
        source = current
        widget.setProperty(key, source)
    if source and current in (source, EN[source]):
        setter(tr(source))


def translate_widgets(window):
    """Static captions only. Never overwrite an edit, data cell or selection."""
    for control in [window, *window.findChildren(W.QWidget)]:
        if isinstance(control, StatusLabel):
            control.refresh()
            continue
        if control.isWindow():
            _caption(control, "title", control.windowTitle(), control.setWindowTitle)
        _caption(control, "tip", control.toolTip(), control.setToolTip)
        _caption(control, "accessible", control.accessibleName(), control.setAccessibleName)
        if isinstance(control, (W.QLabel, W.QAbstractButton)):
            _caption(control, "text", control.text(), control.setText)
        elif isinstance(control, W.QLineEdit):
            _caption(control, "hint", control.placeholderText(), control.setPlaceholderText)
        elif isinstance(control, W.QSpinBox):
            _caption(control, "prefix", control.prefix(), control.setPrefix)
        elif isinstance(control, W.QGroupBox):
            _caption(control, "group", control.title(), control.setTitle)
        elif isinstance(control, W.QComboBox):
            with Qt.QSignalBlocker(control):
                for i in range(control.count()):
                    _caption(control, f"item{i}", control.itemText(i),
                             lambda text: control.setItemText(i, text))
            # Blocking index changes also suppresses the plot selectors' size update.
            control.updateGeometry()
        elif isinstance(control, W.QTabWidget):
            for i in range(control.count()):
                _caption(control, f"tab{i}", control.tabText(i),
                         lambda text: control.setTabText(i, text))
        elif isinstance(control, W.QTableWidget):
            for i in range(control.columnCount()):
                item = control.horizontalHeaderItem(i)
                if item:
                    _caption(control, f"column{i}", item.text(), item.setText)
        elif isinstance(control, pg.PlotWidget):
            plot = control.getPlotItem()
            for side in ("bottom", "left"):
                _caption(control, side, plot.getAxis(side).labelText,
                         lambda text: plot.setLabel(side, text))
            _caption(control, "plot", plot.titleLabel.text, plot.setTitle)
    for menu in window.findChildren(W.QMenu):
        _caption(menu, "menu", menu.title(), menu.setTitle)
    for action in window.findChildren(QtGui.QAction):
        _caption(action, "action", action.text(), action.setText)
