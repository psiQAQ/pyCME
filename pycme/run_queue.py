"""FIFO for top-level desktop calculations. All dispatch happens on the UI thread."""

from PySide6 import QtCore as Qt


class _Submission(Qt.QObject):
    """Connect this run's signals to this page, even if its tab is moved or closed."""

    def __init__(self, queue, page, progress):
        super().__init__(queue)
        self.queue = queue
        self.page = page
        self.worker = page.worker
        self.progress = progress
        self.cancelling = False
        self.connections = []

    def start(self):
        try:
            self.page.begin()
            self.connections.append(self.progress.connect(self.report, Qt.Qt.QueuedConnection))
            self.connections.append(self.worker.finished.connect(self.complete, Qt.Qt.QueuedConnection))
            self.worker.start()
        except Exception as error:
            self.settle(error)
            return
        self.queue.started.emit(self.page)

    @Qt.Slot(int, int)
    @Qt.Slot(str)
    def report(self, *args):
        if self.queue.current is self and not self.cancelling:
            self.page.progress(*args)

    @Qt.Slot()
    def complete(self):
        if self.queue.current is not self:
            return
        self.worker.wait()
        self.settle()

    def settle(self, failure=None):
        for connection in self.connections:
            Qt.QObject.disconnect(connection)
        self.queue.current = None
        try:
            if failure is None:
                try:
                    self.page.finish()
                except Exception as error:
                    failure = error
            if failure is not None:
                self.page.task_failed(str(failure) or type(failure).__name__)
        finally:
            self.queue.settled.emit(self.page)
            self.deleteLater()
            self.queue.dispatch()


class RunQueue(Qt.QObject):
    started = Qt.Signal(object)
    settled = Qt.Signal(object)
    changed = Qt.Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.current = None
        self._pending = []
        self.paused = False

    @property
    def active(self):
        return self.current.page if self.current else None

    @property
    def waiting(self):
        return [request.page for request in self._pending]

    def busy(self, page):
        return self.active is page or page in self.waiting

    def submit(self, page, progress):
        if self.busy(page):
            raise RuntimeError("Only one request per page")
        self._pending.append(_Submission(self, page, progress))
        self.dispatch()

    def dispatch(self):
        if not self.paused and not self.current and self._pending:
            self.current = self._pending.pop(0)
            self.current.start()
        for position, request in enumerate(self._pending, 1):
            request.page.queued(position)
        self.changed.emit()

    def cancel(self, page):
        if self.active is page:
            self.current.cancelling = True
            self.current.worker.requestInterruption()
            self.changed.emit()
        elif page in self.waiting:
            request = self._pending.pop(self.waiting.index(page))
            request.deleteLater()
            page.withdrawn()
            self.settled.emit(page)
            self.dispatch()
