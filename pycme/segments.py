"""Prescribed changes in the linear resonances of a single mode family."""

from dataclasses import dataclass, replace
import math

import numpy as np

from .jsonio import check_keys
from .solve import Trajectory, solver_options
from .units import scalar


@dataclass(frozen=True)
class Segment:
    """Right-continuous settings. Shifts are absolute Hz relative to the bare curve."""

    start_s: float
    detuning: float  # angular frequency in the protocol's specified reference
    shifts_hz: tuple[tuple[int, float], ...] = ()
    drive_x: float | None = None

    def __post_init__(self):
        object.__setattr__(self, "start_s", scalar(self.start_s, "segment start"))
        object.__setattr__(self, "detuning", scalar(self.detuning, "segment detuning"))
        if self.drive_x is not None:
            object.__setattr__(self, "drive_x", scalar(self.drive_x, "X", nonnegative=True))
        if not isinstance(self.shifts_hz, (list, tuple)) or len(self.shifts_hz) > 2:
            raise ValueError("expected at most two mode shifts")
        shifts = {}
        for pair in self.shifts_hz:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("expected a mode number and frequency shift")
            mu, value = pair
            if type(mu) is not int or mu in shifts:
                raise ValueError("expected unique integer mode numbers")
            shifts[mu] = scalar(value, "frequency shift")
        object.__setattr__(self, "shifts_hz", tuple(sorted(shifts.items())))

    def effective_detuning(self, reference):
        """Pump detuning in rad/s, including its shift exactly once."""
        if reference == "bare":
            return self.detuning + math.tau*dict(self.shifts_hz).get(0, 0.)
        if reference == "shifted":
            return self.detuning
        raise ValueError("unknown pump detuning reference")

    def effective(self, model, reference):
        if model.fixed_x:
            if self.shifts_hz:
                raise ValueError("frequency shifts require a physical device")
            # The equivalent watts change with photon energy even at constant X.
            from .normalized import scales
            rate, factor = scales(model)
            drive = model.drive if self.drive_x is None else math.sqrt(self.drive_x)*rate/factor
            power = model.pump_power(drive, detuning=self.detuning)
            return replace(model, detuning=self.detuning, power=power)
        if self.drive_x is not None:
            raise ValueError("X steps require a normalized project")
        if not self.shifts_hz:
            return replace(model, detuning=self.detuning)
        offsets = np.zeros(model.mu.size)
        for mu, value in self.shifts_hz:
            if not model.mu[0] <= mu <= model.mu[-1]:
                raise ValueError(f"shifted mode {mu} outside the window")
            offsets[model.pump_index + mu] = math.tau * value
        pump = offsets[model.pump_index]
        return replace(model, omega0=model.omega0 + pump,
                       detuning=self.effective_detuning(reference),
                       d2=None, d3=None, d4=None, d5=None,
                       dint_rad_s=model.dint + (offsets - pump))


@dataclass(frozen=True)
class Protocol:
    """Two or three constant intervals, using the same pump reference throughout."""

    rows: tuple[Segment, ...]
    reference: str = "bare"

    def __post_init__(self):
        if self.reference not in ("bare", "shifted"):
            raise ValueError("unknown pump detuning reference")
        if (not isinstance(self.rows, (list, tuple)) or len(self.rows) not in (2, 3)
                or not all(isinstance(row, Segment) for row in self.rows)):
            raise ValueError("expected two or three segments")
        object.__setattr__(self, "rows", tuple(self.rows))
        for i, row in enumerate(self.rows[1:], 2):
            if row.start_s <= self.rows[i-2].start_s:
                raise ValueError(f"segment {i}: start times must increase")

    def to_dict(self):
        return dict(reference=self.reference, rows=[
            dict(start_s=r.start_s, detuning=r.detuning,
                 shifts_hz=[list(pair) for pair in r.shifts_hz], drive_x=r.drive_x)
            for r in self.rows])

    @classmethod
    def from_dict(cls, data):
        check_keys(data, "protocol", ("reference", "rows"))
        rows = data["rows"]
        if not isinstance(rows, list) or len(rows) not in (2, 3):
            raise ValueError("expected two or three segments")
        for row in rows:
            check_keys(row, "segment", ("start_s", "detuning", "shifts_hz", "drive_x"))
        return cls(tuple(Segment(**row) for row in rows), data["reference"])

    def prepare(self, model, requested, solver):
        if model.mode_table_csv is not None or model.dint_rad_s is not None:
            raise ValueError("segments require a bare polynomial dispersion")
        starts = [r.start_s for r in self.rows]
        if starts[0] != requested[0] or starts[-1] >= requested[-1]:
            raise ValueError("segments must start at the first sample and before the end")
        # A decimal switch entered in µs can be a couple of ulps away from the
        # identical sample in ns. Keep the exact switch, not a vanishing RK step.
        samples = requested.copy()
        for cut in starts[1:]:
            i = np.searchsorted(requested, cut)
            for j in (i-1, i):
                if (0 < j < len(samples)-1 and abs(requested[j]-cut) <= 2*math.ulp(cut)
                        and requested[j-1] < cut < requested[j+1]):
                    samples[j] = cut
                    break
        times = np.union1d(samples, starts)
        indices = np.searchsorted(times, starts).tolist() + [len(times)-1]
        parts = []
        for i, row in enumerate(self.rows):
            begin, end = indices[i:i+2]
            try:
                active = row.effective(model, self.reference)
                options = solver_options(active, times[begin:end+1], **solver)
            except ValueError as error:
                raise ValueError(f"segment {i+1}: {error}") from error
            parts.append((begin, end, active))
        return times, tuple(parts), options


def segment_project(project, index, initial):
    """Use the regular single-interval solver, starting from the exact previous field."""
    start, end, model = project.parts[index]
    return type(project)(model, initial, project.time_s[start:end+1],
                         normalized=project.normalized, **project.solver)


def run_segments(project, run, cancelled, progress):
    """Reference integration for a single legacy protocol, with exact state handoff."""
    snapshot = project.to_json()
    project = type(project).from_json(snapshot)
    times = project.time_s
    fields = np.empty((len(times), len(project.initial)), np.complex128)
    fields[0] = project.initial
    steps, low, high = 0, 0., 0.
    runtime = None
    for part, (start, _, _) in enumerate(project.parts):
        child = segment_project(project, part, fields[start])

        def notify(count, total):
            progress(start + count, len(times))

        result = run(child, cancelled=cancelled, progress=notify if progress else None)
        if part and runtime != result.runtime:
            raise RuntimeError("solver runtime changed between segments")
        runtime = result.runtime
        count = start + len(result.time)
        fields[start+1:count] = result.amplitudes[1:]
        if result.steps:
            low = min(low, result.min_step) if steps else result.min_step
            high = max(high, result.max_step)
            steps += result.steps
        if result.status != "completed":
            break
    return Trajectory(times[:count], fields[:count], result.status, result.message,
                      steps, low, high, snapshot, runtime)
