"""Each request has a page, fixed inputs and an identity independent of tab order."""
import os
from threading import Event
from time import monotonic, sleep

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires GUI")
from PySide6 import QtCore, QtWidgets

from pycme.desktop import Window


def until(predicate, seconds=12):
    end = monotonic() + seconds
    while not predicate():
        assert monotonic() < end
        QtWidgets.QApplication.processEvents()
        sleep(.005)


def block(page):
    entered = Event()
    release = Event()

    def checkpoint(*args):
        entered.set()
        release.wait(15)

    page.worker.progress.connect(checkpoint, QtCore.Qt.DirectConnection)
    page.start()
    until(entered.is_set)
    return release


@pytest.fixture
def pair(qt_app, monkeypatch):
    monkeypatch.setattr(QtWidgets.QMessageBox, "question", lambda *a: QtWidgets.QMessageBox.Discard)
    a = Window("examples/seven_modes.json")
    b = Window("examples/seven_modes.json", queue=a.queue)
    a.show()
    b.show()
    yield a, b
    for win in (a, b):
        win.close()
    until(lambda: a.queue.active is None)
    qt_app.processEvents()


def test_fifo_withdraw_resubmit_cancel_and_drop_late_signals(pair):
    a, b = pair
    g = Window("examples/multi_pump.json", queue=a.queue)
    g.show()
    queue = a.queue
    order = []
    queue.started.connect(order.append)
    release = block(a)
    try:
        first = queue.current
        b.start()
        b.start()
        g.start()
        assert queue.waiting == [b, g]
        assert b.status == "queued" and not b.editor.isEnabled()
        assert g.status == "queued" and not g.editor.isEnabled() and not g.worker.isRunning()
        a.set_language("en")
        assert "2" in g.message.text()
        b.cancel_button.click()
        assert b.status == "withdrawn" and b.editor.isEnabled() and b.result is None
        assert "1" in g.message.text()
        b.edits["sample_every"].setText("3")
        expected = b.editor.snapshot()
        b.start()
        assert queue.waiting == [g, b]
        a.stop()
        assert order == [a] and not g.worker.isRunning()
    finally:
        release.set()
    until(lambda: queue.active is None)
    assert order == [a, g, b]
    assert g.result.status == "completed" and len(g.result.time) == 241
    assert a.status == "cancelled" and b.status == "completed"
    assert b.project.same_calculation(expected)
    assert not a.worker.isRunning() and not b.worker.isRunning() and not g.worker.isRunning()
    a.set_language("zh-CN")
    message = a.message.text()
    first.report(4, 20)
    first.complete()
    assert a.message.text() == message and order == [a, g, b]
    g.close()
    g.deleteLater()
