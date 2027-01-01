"""One continuous scan, with four internal observation holds and a final CW check."""

from dataclasses import dataclass, replace
import math

import numpy as np
from scipy.signal import find_peaks

from .analysis import _common_period, _peak_trace
from .fourier import fft_length
from .normalized import normalized_project, scales
from .observables import cavity_energy, pulse_metrics
from .oscillations import oscillation, three_bin_fraction, uniform
from .patterns import pattern_metrics
from .project import Project


STAGES = ("primary", "mi", "breather", "single", "off")
CRITERIA = "sweep-v1"


def soliton_sweep(*, seed=5):
    """Dimensionless, fixed-X demonstration. Only the input noise is seeded."""
    project = normalized_project(modes=97, x=10., alpha=-2.9, d2=.48, end_alpha=13.5,
                                 stop=222., finish=238., step=.0025, samples=4761,
                                 seed=seed, rms=1e-5)
    rate, _ = scales(project.model)
    knots = ((5., -.6), (29., -.6), (33., 3.5), (101., 3.5),
             (105., 5.25), (165., 5.25), (170., 7.5), (202., 7.5))
    scan = replace(project.scan, knots=tuple((t/rate, alpha*rate) for t, alpha in knots))
    noise = replace(project.perturbation, mu_min=-12, mu_max=12)
    return Project(project.model, noise, project.time_s, scan=scan,
                   normalized=True, locks=project.locks, method="RK4",
                   step=project.solver["step"], nonlinear="fft").as_path()


@dataclass(frozen=True)
class Stage:
    """Inclusive zero-based indices into the original, unthinned trajectory."""
    name: str
    status: str
    reason: str
    first: int
    last: int
    frame: int
    metrics: dict

    @property
    def detected(self):
        return self.status == "detected"


@dataclass(frozen=True)
class SweepReport:
    stages: tuple[Stage, ...]

    @property
    def captured(self):
        return self.stages[3].detected

    @property
    def complete(self):
        return all(stage.detected for stage in self.stages)


def _reading(name, first, last, passed, metrics, reason="", frame=None):
    status = "unresolved" if passed is None else ("detected" if passed else "absent")
    middle = (first+last)//2
    return Stage(name, status, "" if passed else reason or name, first, last,
                 middle if frame is None else frame, metrics)


def _span(values):
    mean = np.mean(values)
    return float(np.ptp(values)/mean) if mean else 0.


def _primary(model, field, first, last, size, cancelled):
    best = count = 0
    previous = spacing = None
    start = first
    for i in range(first, last+1):
        if cancelled and cancelled():
            raise InterruptedError("analysis cancelled")
        pattern = pattern_metrics(model.mu, field[i], size=size)
        k = pattern.spacing
        if k and k > 1 and pattern.comb_fraction >= 1e-4:
            count = count+1 if previous == k else 1
            if count > best:
                best, spacing, start = count, k, i-count+1
        else:
            count = 0
        previous = k
    measured = dict(spacing=spacing, frames=best)
    if best >= 10:
        return _reading("primary", start, start+best-1, True, measured)
    return _reading("primary", first, last, False if last-first >= 9 else None, measured)


def _mi(model, time, field, first, last, size, cancelled):
    # Ignore the first fifth after the ramp. A low concentration is only
    # meaningful if the AC peak is resolved away from DC and Nyquist.
    if last-first < 99 or not uniform(time[first:last+1]):
        return _reading("mi", first, last, None, {}, "sampling")
    a = field[first:last+1]
    energy = cavity_energy(model, a)
    power = abs(a)**2
    total = power.sum(axis=1)
    if (total == 0).any():
        return _reading("mi", first, last, False, {})
    weights = power/total[:, None]
    position = (weights*model.mu).sum(axis=1)
    width = np.sqrt((weights*(model.mu-position[:, None])**2).sum(axis=1))
    peaks, _ = _peak_trace(model.mu, a, size, cancelled)
    fraction = three_bin_fraction(energy)
    metrics = dict(energy_span=_span(energy), peak_span=_span(peaks),
                   side_fraction=float(np.mean(1-weights[:, model.pump_index])),
                   rms_modes=float(np.mean(width)), r3=fraction)
    active = (metrics["energy_span"] > .02 and metrics["side_fraction"] > .01
              and metrics["rms_modes"] > 1 and metrics["peak_span"] > .02)
    if active and fraction is None:
        return _reading("mi", first, last, None, metrics, "unresolved_peak")
    return _reading("mi", first, last, active and fraction < .3, metrics)


def _breather(model, time, field, first, last, size, cancelled):
    t = time[first:last+1]
    if len(t) < 49 or not uniform(t):
        return _reading("breather", first, last, None, {}, "sampling")
    a = field[first:last+1]
    peaks, _ = _peak_trace(model.mu, a, size, cancelled)
    power = abs(a)**2
    comb = power[:, model.mu != 0].sum(axis=1)
    split = len(t)//2
    metrics = {}
    periods = []
    for number, window in enumerate((slice(None, split+1), slice(split, None)), start=1):
        y = oscillation(t[window], peaks[window])
        b = oscillation(t[window], comb[window])
        period = _common_period(y.period, b.period)
        metrics[f"peak_period_{number}"] = y.period
        metrics[f"comb_period_{number}"] = b.period
        metrics[f"cycles_{number}"] = min(y.cycles, b.cycles)
        if not period:
            reason = y.reason or b.reason or "inconsistent"
            insufficient = reason in ("sampling", "few_cycles", "undersampled")
            return _reading("breather", first, last, None if insufficient else False, metrics, reason)
        periods.append(period)
    metrics["period_T"] = float(np.mean(periods))
    metrics["peak_span"] = _span(peaks)
    metrics["comb_span"] = _span(comb)
    metrics["min_contrast"] = float(np.min(peaks/power.sum(axis=1)))
    # Require spatial localization even on the low part of the breathing cycle.
    ok = _span(periods) <= .05 and metrics["min_contrast"] >= 2
    return _reading("breather", first, last, ok, metrics, frame=first+int(np.argmax(peaks)))


def single_window(model, time, field, first, last, *, size=4096, cancelled=None):
    """Test an already isolated, fixed-drive interval. time is normalized T."""
    t = time[first:last+1]
    if len(t) < 101 or t[-1]-t[0] < 10-1e-9 or np.diff(t).max() > .1+1e-10:
        return _reading("single", first, last, None, {}, "sampling")
    a = field[first:last+1]
    power = abs(a)**2
    energy = cavity_energy(model, a)
    comb = power[:, model.mu != 0].sum(axis=1)
    peaks, widths, contrasts = [], [], []
    n_secondary = 0
    for state in a:
        if cancelled and cancelled():
            raise InterruptedError("analysis cancelled")
        shape = pulse_metrics(model, state, size=size)
        if shape.count != 1 or shape.fwhm_s is None:
            return _reading("single", first, last, False, dict(count=shape.count), "pulse_count")
        y = shape.intensity
        # Cut the periodic ring at the trough. A pulse straddling the array
        # boundary must not be counted twice or lose its prominence.
        centered = np.roll(y, -int(y.argmin()))
        maxima, _ = find_peaks(np.r_[centered, centered[0]], prominence=.1*np.ptp(y))
        n_secondary = max(n_secondary, len(maxima)-1)
        peaks.append(y.max())
        widths.append(shape.fwhm_s*model.d1/math.tau)
        contrasts.append(y.max()/y.mean())
    _, factor = scales(model)
    metrics = dict(energy_span=_span(energy), peak_span=_span(peaks), width_span=_span(widths),
                   comb_span=_span(comb), secondary=n_secondary, min_contrast=float(min(contrasts)),
                   peak=float(np.mean(peaks)*factor**2), fwhm_turns=float(np.mean(widths)),
                   total=float(np.mean(power.sum(axis=1))*factor**2))
    passed = (not n_secondary and metrics["min_contrast"] >= 4
              and metrics["energy_span"] < 1e-5
              and max(metrics["peak_span"], metrics["width_span"], metrics["comb_span"]) < 1e-3)
    return _reading("single", first, last, passed, metrics)


def _off(model, time, field, first, last, size, cancelled):
    if last-first < 50 or time[last]-time[first] < 5-1e-9:
        return _reading("off", first, last, None, {}, "sampling")
    a = field[first:last+1]
    power = abs(a)**2
    if not model.drive or np.min(power[:, model.pump_index]) <= 0:
        return _reading("off", first, last, False, {}, "no_pump")
    total = power.sum(axis=1)
    peaks, _ = _peak_trace(model.mu, a, size, cancelled)
    metrics = dict(max_side_fraction=float(np.max(power[:, model.mu != 0].sum(axis=1)/total)),
                   max_contrast=float(np.max(peaks/total)))
    passed = metrics["max_side_fraction"] < 1e-8 and metrics["max_contrast"] < 1.01
    return _reading("off", first, last, passed, metrics, frame=last)


def internal_holds(project):
    """Find flat intervals from actual nodes, never from rounded frame labels."""
    if project.scan is None:
        return []
    points = project.scan.points(project.model.detuning)
    holds = []
    for (a, left), (b, right) in zip(points, points[1:]):
        if left == right:
            if holds and holds[-1][1] == a:
                holds[-1] = (holds[-1][0], b)
            else:
                holds.append((a, b))
    return holds


def _windows(project, holds, rate):
    time = project.time_s*rate
    holds = [*holds, (project.scan.stop_s, project.time_s[-1])]
    for name, (begin, end) in zip(STAGES, holds, strict=True):
        start, stop = begin*rate, end*rate
        if name == "mi":
            start += .2*(stop-start)
        duration = {"breather": 20., "single": 10., "off": 5.}.get(name)
        if duration is not None:
            start = max(start, stop-duration)
        tol = 16*math.ulp(max(abs(stop), abs(start)))
        first = int(time.searchsorted(start-tol))
        last = int(time.searchsorted(stop+tol, side="right"))-1
        if duration and stop-start < duration-1e-9:
            first = last
        yield name, first, last


def stage_samples(project):
    """Select just the original recorded frames needed for the five checks."""
    mask = np.zeros(len(project.time_s), dtype=bool)
    holds = internal_holds(project)
    if len(holds) == 4 and project.model.g0 > 0 and project.model.kappa[project.model.reference_index] > 0:
        for _, first, last in _windows(project, holds, scales(project.model)[0]):
            if last > first:
                mask[first:last+1] = True
    return mask


def classify_sweep(project, result, *, size=None, cancelled=None, selected=False):
    """Inspect four prescribed holds plus the postscan tail, never the display pixels."""
    if result.project_json is not None:
        project = project.for_result(result)
    holds = internal_holds(project)
    model = project.model
    size = fft_length(size if size is not None else max(4096, 8*len(model.mu)), len(model.mu))
    if size > 262144:
        raise ValueError("fast-time analysis limited to 262144 samples")
    expected = project.time_s[stage_samples(project)] if selected else project.time_s
    if result.status != "completed" or not np.array_equal(result.time, expected):
        reason = "incomplete"
    elif project.program is not None and project.scan is None:
        reason = "not_applicable"
    elif len(holds) != 4 or model.g0 <= 0 or model.kappa[model.reference_index] <= 0:
        reason = "holds"
    else:
        reason = ""
    if reason:
        return SweepReport(tuple(_reading(key, 0, 0, None, {}, reason) for key in STAGES))
    rate, _ = scales(model)
    time = result.time*rate
    field = result.amplitudes
    if field.shape != (len(time), len(model.mu)) or not np.isfinite(field).all():
        raise ValueError("expected a finite field for every time and mode")
    stages = []
    for name, begin, end in _windows(project, holds, rate):
        if end <= begin:
            stages.append(_reading(name, max(0, end), max(0, end), None, {}, "sampling"))
            continue
        first = int(result.time.searchsorted(project.time_s[begin])) if selected else begin
        last = first+end-begin
        if name == "primary":
            stage = _primary(model, field, first, last, size, cancelled)
        elif name == "mi":
            stage = _mi(model, time, field, first, last, size, cancelled)
        elif name == "breather":
            stage = _breather(model, time, field, first, last, size, cancelled)
        elif name == "single":
            stage = single_window(model, time, field, first, last, size=size, cancelled=cancelled)
        else:
            stage = _off(model, time, field, first, last, size, cancelled)
        if selected:
            offset = begin - first
            stage = replace(stage, first=stage.first+offset, last=stage.last+offset,
                            frame=stage.frame+offset)
        stages.append(stage)
    return SweepReport(tuple(stages))
