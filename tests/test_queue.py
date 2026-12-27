"""Each request has a page, fixed inputs and an identity independent of tab order."""
import os
from threading import Event
from time import monotonic, sleep

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6", reason="requires GUI")
from PySide6 import QtCore, QtWidgets

from pycme.desktop import Window
from pycme.replay import SeedBatch
from pycme.study import Study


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
    a.open_grid()
    g = a.grid
    g.columns.setValue(2)
    g.rows.setValue(3)
    g.mode.setCurrentIndex(g.mode.findData("scan"))
    g.direction.setCurrentIndex(g.direction.findData("roundtrip"))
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
        assert g.busy and not g.inputs.isEnabled() and not g.worker.isRunning()
        a.set_language("en")
        assert "2" in g.status.text()
        b.cancel_button.click()
        assert b.status == "withdrawn" and b.editor.isEnabled() and b.result is None
        assert "1" in g.status.text()
        b.edits["phase"].setText(".2")
        expected = b.editor.snapshot()
        b.start()
        assert queue.waiting == [g, b]
        a.stop()
        assert order == [a] and not g.worker.isRunning()
    finally:
        release.set()
    until(lambda: queue.active is None)
    assert order == [a, g, b]
    assert g.result.status == "completed" and len(g.result.points) == 12
    assert a.status == "cancelled" and b.status == "completed"
    assert b.project.same_calculation(expected)
    assert not a.worker.isRunning() and not b.worker.isRunning() and not g.worker.isRunning()
    a.set_language("zh-CN")
    message = a.message.text()
    first.report(4, 20)
    first.complete()
    assert a.message.text() == message and order == [a, g, b]


def test_replay_rechecks_inputs_and_queued_batch_never_starts_on_withdrawal(pair, tmp_path):
    a, b = pair
    b.open_study(0)
    d = b.study
    path = tmp_path/"原始清单"
    SeedBatch.create(path, Study(seed=77, count=1), radius=3, step=5e-10)
    d.reopen(path)
    until(lambda: a.queue.active is None)
    assert d.report is not None
    release = block(a)
    try:
        d.start(tmp_path/"withdrawn")
        assert not d.worker.isRunning() and not d.seed.isEnabled()
        d.stop_button.click()
        assert not (tmp_path/"withdrawn").exists()
        d.repeat(0)
        b.start()
        source = path/"seeds.json"
        source.write_text("{}", encoding="utf-8")
    finally:
        release.set()
    until(lambda: a.queue.active is None)
    assert d.worker.error and d.batch.last_status == "inputs_only"
    assert b.status == "completed" and b.result is not None
    assert not d.stop_button.isEnabled()


def test_dispatch_rejects_new_collision_without_replacing_the_old_output(pair, tmp_path):
    a, b = pair
    a.open_study(0)
    d = a.study
    path = tmp_path/"出队时被占用"
    release = block(a)
    try:
        d.start(path)
        b.start()
        path.mkdir()
        (path/"keep").write_text("keep", encoding="utf-8")
    finally:
        release.set()
    until(lambda: a.queue.active is None)
    assert d.worker.error and list(path.iterdir()) == [path/"keep"]
    assert b.status == "completed"
