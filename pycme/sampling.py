"""Integer RK steps and the independent output lattice (seconds internally)."""
from collections import Counter
from dataclasses import dataclass
import math

import numpy as np

from .units import scalar


def same_tick(a, b):
    return abs(a - b) <= 4 * max(math.ulp(a), math.ulp(b))


def whole_intervals(duration, interval):
    """A product one ulp above a typed decimal endpoint still reaches it."""
    ratio = duration / interval
    if not math.isfinite(ratio) or ratio >= 2**52:
        raise ValueError("time step is too small for the time range")
    nearest = round(ratio)
    if same_tick(nearest * interval, duration):
        return nearest
    return math.floor(ratio)


@dataclass(frozen=True)
class Alignment:
    color: str
    step: float | None
    sample: float


@dataclass(frozen=True)
class Sampling:
    """Choose a fixed step with a stride, or a dense-output interval."""
    end: float
    step: float | None = None
    every: int | None = None
    interval: float | None = None

    def __post_init__(self):
        object.__setattr__(self, "end", scalar(self.end, "end", positive=True))
        if self.step is not None:
            if type(self.every) is not int or self.every < 1 or self.interval is not None:
                raise ValueError("RK4 needs a positive integer sample_every and no output interval")
            step = scalar(self.step, "step", positive=True)
            object.__setattr__(self, "step", step)
            interval = step * self.every
        else:
            if self.every is not None or self.interval is None:
                raise ValueError("DOP853 needs an output interval in place of sample_every")
            interval = self.interval
        object.__setattr__(self, "interval", scalar(interval, "output interval", positive=True))
        if self.count > 262144:
            raise ValueError("more than 262144 output times; increase the sampling interval")

    @property
    def steps(self):
        return None if self.step is None else whole_intervals(self.end, self.step)

    @property
    def finish(self):
        return self.end if self.step is None else self.steps * self.step

    @property
    def count(self):
        if self.step is None:
            return 1 + whole_intervals(self.end, self.interval)
        return 1 + self.steps // self.every

    @property
    def frequency(self):
        return 1. / self.interval

    @property
    def times(self):
        indices = np.arange(self.count, dtype=float)
        if self.step is not None:
            return (indices * self.every) * self.step
        times = indices * self.interval
        if same_tick(times[-1], self.end):
            times[-1] = self.end
        return times

    def alignment(self, t):
        # Ties go to the earlier lattice point. The last control can extend the run.
        def nearest(h):
            i = whole_intervals(t, h)
            midpoint = (i + .5) * h
            return i + int(t > midpoint and not same_tick(t, midpoint))

        index = nearest(self.interval)
        if self.step is None:
            sample = index * self.interval
            step = None
        else:
            sample = (index * self.every) * self.step
            step = nearest(self.step) * self.step
        if same_tick(t, sample):
            color = "green"
        elif step is None or same_tick(t, step):
            color = "blue"
        else:
            color = "red"
        return Alignment(color, step, sample)


def snap_times(times, grid, row=None):
    """Propose all changes together. Never merge a pair of independent controls."""
    moves = [grid.alignment(t).sample if i and row in (None, i) else t
             for i, t in enumerate(times)]
    seen = Counter(moves)
    errors = set()
    for i, (old, target) in enumerate(zip(times, moves, strict=True)):
        if same_tick(old, target):
            moves[i] = old
        elif (seen[target] > 1 or (i and target <= times[i-1])
              or (i+1 < len(times) and target >= times[i+1])):
            errors.add(i)
            moves[i] = old
    return moves, errors
