"""Spawn a bounded group of CPU solvers. Only the caller owns the archive."""

from concurrent.futures import ProcessPoolExecutor, wait
from dataclasses import replace
import multiprocessing as mp
import os

from scipy.fft import set_workers

from .project import Project


def _initialize(stop, samples):
    global _stop, _samples
    _stop, _samples = stop, samples


def _solve(index, snapshot):
    def report(n, _):
        _samples[index] = n

    with set_workers(1):
        result = Project.from_json(snapshot).run(cancelled=lambda: _stop.value, progress=report)
    # The normal immutable runtime view cannot cross the process boundary.
    return replace(result, runtime=dict(result.runtime, worker_pid=os.getpid()))


class SolverPool:
    """Submit at most one trajectory per child. The parent polls cancellation."""

    def __init__(self, workers, tasks):
        self.executor = None
        if workers == 1:
            return
        ctx = mp.get_context("spawn")
        self.stop = ctx.RawValue("b", 0)
        self.samples = ctx.RawArray("i", tasks)
        self.executor = ProcessPoolExecutor(max_workers=workers, mp_context=ctx,
                                            initializer=_initialize, initargs=(self.stop, self.samples))

    def run(self, inputs, cancelled, progress):
        if self.executor is None:
            (i, p), = inputs
            notify = None if progress is None else lambda n, total: progress(i, n, total)
            return [p.run(cancelled=cancelled, progress=notify)]
        futures = [self.executor.submit(_solve, i, p.to_json()) for i, p in inputs]
        last = {}
        while True:
            done, pending = wait(futures, timeout=.08)
            for future in done:
                if future.exception() is not None:
                    future.result()
            if progress:
                for i, p in inputs:
                    saved = self.samples[i]
                    if saved > last.get(i, 0):
                        progress(i, saved, len(p.time_s))
                        last[i] = saved
            if cancelled and cancelled():
                self.stop.value = 1
            if not pending:
                return [f.result() for f in futures]

    def close(self):
        if self.executor is not None:
            self.stop.value = 1
            self.executor.shutdown(wait=True, cancel_futures=True)
