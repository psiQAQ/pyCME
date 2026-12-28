"""The timer moves only through retained samples, never integration substeps."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires gui")
from PySide6 import QtCore as Qt, QtTest

from pycme.playback import PlaybackBar


@pytest.fixture
def bar(qt_app):
    player = PlaybackBar()
    player.show()
    qt_app.processEvents()
    yield player
    player.close()
    player.deleteLater()
    qt_app.sendPostedEvents(None, Qt.QEvent.DeferredDelete)


def test_direction_boundary_loop_pause_and_invalid_input(bar):
    for count in (0, 1):
        bar.set_frames(count)
        assert bar.isHidden()
    bar.set_frames(5, 4)
    assert bar.isVisible() and not bar.loop.isChecked() and bar.speed.text() == "20"
    bar.play.click()
    assert bar.slider.value() == 0
    bar.pause()
    assert not bar.timer.isActive()
    bar.speed.setText("-20")
    bar.play.click()
    assert bar.slider.value() == 4
    bar.home.click()
    assert bar.slider.value() == 0 and not bar.playing
    for invalid in ("-", "", "0", "-0", "1.2", "3e2", "2147483648", "-2147483649", "23-"):
        bar.speed.setText(invalid)
        assert not bar.play.isEnabled()
    bar.speed.setText("+40")
    bar.play.click()
    QtTest.QTest.keyClick(bar.slider, Qt.Qt.Key_Right)
    assert not bar.playing and bar.slider.value() == 1
    bar.play.click()
    bar.speed.setText("-1")
    assert not bar.playing
    bar.play.click()
    bar.strategy.setCurrentIndex(1)
    assert not bar.playing
    bar.play.click()
    bar.hide()
    assert not bar.playing and not bar.timer.isActive()


@pytest.mark.parametrize("fps", [1, -1, 20, -20, 40, -40])
@pytest.mark.parametrize("count", [2, 5, 801])
@pytest.mark.parametrize("pace", [False, True])
def test_slow_visible_paints_never_queue_or_skip_a_boundary(bar, fps, count, pace):
    now = 0
    direction = 1 if fps > 0 else -1
    start, finish = (0, count-1) if fps > 0 else (count-1, 0)
    bar.set_frames(count, start)
    bar.speed.setText(str(fps))
    bar.strategy.setCurrentIndex(int(pace))
    seen = [start]
    def paint():
        nonlocal now
        assert not bar.timer.isActive()
        seen.append(bar.slider.value())
        now += 100_000_000
    bar.clock = lambda: now
    bar.present = paint
    bar.play.click()
    while bar.playing:
        assert len(seen) <= count
        assert bar.timer.isActive()
        now += bar.timer.interval()*1_000_000
        bar.timer.stop()
        bar.advance()
    assert seen[-1] == finish
    if not pace or abs(fps) == 1 or count == 2:
        assert seen == list(range(start, finish+direction, direction))
    else:
        assert len(seen) < count and seen[1] == start+direction
        assert seen[2] == start+direction*min(count-1, 1+abs(fps)//10)
    bar.advance()
    assert bar.slider.value() == finish
    bar.loop.setChecked(True)
    bar.play.click()
    assert bar.slider.value() == start
    for _ in range(2*count):
        now += 10_000_000_000
        bar.timer.stop()
        bar.advance()
        if bar.slider.value() == start:
            break
    assert seen[-2:] == [finish, start]
    assert bar.playing


def test_delayed_tick_at_arbitrary_frame_and_resume_reset_the_clock(bar):
    now = 0
    bar.clock = lambda: now
    bar.set_frames(5, 2)
    bar.strategy.setCurrentIndex(1)
    bar.play.click()
    now = 100_000_000
    bar.advance()
    assert bar.slider.value() == 4 and not bar.playing
    bar.speed.setText("-20")
    bar.play.click()
    bar.pause()
    now += 100_000_000_000
    bar.play.click()
    now += 50_000_000
    bar.advance()
    assert bar.slider.value() == 3
    bar.set_frames(1)
    bar.advance()
    assert bar.slider.value() == 0 and not bar.timer.isActive()
