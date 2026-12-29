"""Replay a sequence of retained fields on the Qt thread."""

from time import monotonic_ns

from PySide6 import QtCore as Qt, QtGui, QtWidgets as W

from .hints import bind
from .localization import translate_widgets
from .messages import tr


class Timeline(W.QSlider):
    """Mark an analysis interval without changing transport or the current frame."""
    selection = None

    def mark(self, selection):
        self.selection = selection
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.selection is None or self.maximum() == 0:
            return
        option = W.QStyleOptionSlider()
        self.initStyleOption(option)
        points = []
        for value in self.selection:
            option.sliderPosition = value
            handle = self.style().subControlRect(W.QStyle.CC_Slider, option,
                                                 W.QStyle.SC_SliderHandle, self)
            points.append(handle.center().x())
        painter = QtGui.QPainter(self)
        painter.setPen(QtGui.QPen(QtGui.QColor("#087970"), 3))
        painter.drawLine(points[0], self.height()-2, points[1], self.height()-2)
        painter.end()


class PlaybackBar(W.QWidget):
    """The slider owns the selection. Leave the mapping to physical time to the page."""

    def __init__(self, present=None):
        super().__init__()
        self.present = present
        self.clock = monotonic_ns
        self.playing = False
        self.timer = Qt.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.Qt.PreciseTimer)
        self.timer.timeout.connect(self.advance)

        layout = W.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.play = W.QToolButton()
        self.play.clicked.connect(self.toggle)
        self.home = W.QToolButton()
        self.home.setIcon(self.style().standardIcon(W.QStyle.SP_MediaSkipBackward))
        self.home.setAccessibleName("回到起点")
        self.home.clicked.connect(self.rewind)
        self.loop = W.QCheckBox("循环")
        self.speed = W.QLineEdit("20")
        self.speed.setAccessibleName("回放速度")
        self.speed.setAlignment(Qt.Qt.AlignCenter)
        self.speed.setFixedWidth(self.speed.fontMetrics().horizontalAdvance("−0000") + 18)
        self.speed.textChanged.connect(self.check_speed)
        self.unit = W.QLabel("帧/秒")
        self.strategy = W.QComboBox()
        self.strategy.setSizeAdjustPolicy(W.QComboBox.AdjustToContents)
        self.strategy.setAccessibleName("回放策略")
        self.strategy.addItem("逐帧", "every")
        self.strategy.addItem("保持速度", "pace")
        self.strategy.currentIndexChanged.connect(self.pause)
        self.slider = Timeline(Qt.Qt.Horizontal)
        self.slider.setAccessibleName("选择慢时间样本")
        self.slider.actionTriggered.connect(self.pause)
        self.slider.sliderPressed.connect(self.pause)
        self.slider.installEventFilter(self)
        for button, topic in ((self.play, "play.toggle"), (self.home, "play.home"),
                              (self.loop, "play.loop"), (self.speed, "play.speed"),
                              (self.unit, "play.speed"), (self.strategy, "play.strategy"),
                              (self.slider, "frame")):
            layout.addWidget(button, int(button is self.slider))
            bind(button, topic)
        self.pause()
        self.set_frames(0)
        translate_widgets(self)

    def set_frames(self, count, index=0):
        self.pause()
        self.slider.mark(None)
        with Qt.QSignalBlocker(self.slider):
            self.slider.setRange(0, max(0, count-1))
            self.slider.setValue(index)
        self.setVisible(count > 1)
        self.check_speed()

    def eventFilter(self, obj, event):
        if event.type() in (Qt.QEvent.MouseButtonPress, Qt.QEvent.Wheel, Qt.QEvent.KeyPress):
            self.pause()
        return False

    def hideEvent(self, event):
        self.pause()
        super().hideEvent(event)

    def check_speed(self):
        self.pause()
        text = self.speed.text()
        digits = text[1:] if text.startswith(("+", "-")) else text
        fps = int(text) if digits.isascii() and digits.isdecimal() and len(digits) <= 10 else 0
        self.fps = fps if -(2**31) <= fps < 2**31 else 0
        self.play.setEnabled(self.fps != 0 and self.slider.maximum() > 0)
        caption = "帧/秒" if self.fps else "非零整数"
        self.unit.setProperty("source_text", caption)
        self.unit.setText(tr(caption))
        self.speed.setStyleSheet("" if self.fps else "border: 1px solid #ae3720")

    def rewind(self):
        self.pause()
        self.slider.setValue(0)

    def pause(self):
        self.timer.stop()
        self.playing = False
        self.play.setIcon(self.style().standardIcon(W.QStyle.SP_MediaPlay))
        self.play.setProperty("source_accessible", "播放")
        self.play.setAccessibleName(tr("播放"))

    def toggle(self):
        if self.playing:
            self.pause()
            return
        if not self.isVisible() or not self.play.isEnabled():
            return
        self.playing = True
        self.play.setIcon(self.style().standardIcon(W.QStyle.SP_MediaPause))
        self.play.setProperty("source_accessible", "暂停")
        self.play.setAccessibleName(tr("暂停"))
        self.direction = 1 if self.fps > 0 else -1
        self.last = self.slider.maximum() if self.direction > 0 else 0
        self.origin = self.slider.value()
        self.started = self.clock()
        if self.origin == self.last:
            self.advance()
        else:
            self.schedule()

    def schedule(self):
        if not self.playing:
            return
        count = abs(self.slider.value() - self.origin) + 1
        remaining = self.started + count*1_000_000_000//abs(self.fps) - self.clock()
        self.timer.start(max(1, (remaining+999_999)//1_000_000))

    def advance(self):
        if not self.playing:
            return
        now = self.clock()
        index = self.slider.value()
        if index == self.last:
            # Show both ends, even if painting the previous turn was slow.
            index = self.slider.maximum() - self.last
            self.started, self.origin = now, index
        elif self.strategy.currentData() == "every":
            index += self.direction
            self.started, self.origin = now, index
        else:
            elapsed = (now-self.started)*abs(self.fps)//1_000_000_000
            step = max(abs(index-self.origin)+1, elapsed)
            index = self.origin + self.direction * min(step, abs(self.last-self.origin))
        self.slider.setValue(index)
        # Complete the visible paint before arming a single new timeout.
        if self.present is not None:
            self.present()
        if index == self.last and not self.loop.isChecked():
            self.pause()
        else:
            self.schedule()
