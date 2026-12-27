"""Single-family dark-pulse experiments. Widths refer to the initial rectangle."""

from dataclasses import dataclass

import numpy as np

from .fourier import reconstruct
from .instability import equivalent_cavity
from .normalized import scales
from .observables import mean_intensity
from .project import Project, check_budget
from .segments import Protocol, Segment
from .units import scalar


def cw_levels(alpha, x):
    """Uniform solutions in ascending intensity, for a real positive pump."""
    alpha = scalar(alpha, "alpha")
    x = scalar(x, "X", positive=True)
    roots = np.roots([1., -2*alpha, 1+alpha**2, -x])
    rho = np.sort(roots.real[np.isreal(roots)])
    return np.sqrt(x)/(1+1j*(alpha-rho))


def _grid(modes, samples):
    if type(modes) is not int or modes < 3 or modes % 2 == 0:
        raise ValueError("expected a centered odd mode count of at least three")
    if type(samples) is not int or samples < 2:
        raise ValueError("expected at least two samples")
    check_budget(modes, samples)
    return np.arange(modes) - modes//2


def _rectangle(model, alpha, x, fraction, *, bright=False):
    levels = cw_levels(alpha, x)
    if len(levels) != 3 or not 0 < fraction < 1:
        raise ValueError("a rectangle needs two distinct CW plateaus and a width within one period")
    inside, outside = levels[0], levels[-1]
    if bright:
        inside, outside = outside, inside
    coefficients = (inside-outside)*fraction*np.sinc(model.mu*fraction)
    coefficients[model.pump_index] += outside
    return coefficients / scales(model)[1]


def fronts(width=6, *, change="none", modes=129, period=32., step=.0025, finish=80., samples=801):
    """Xue et al. (2015), Fig. S11. The fast-time period is a numerical choice."""
    period = scalar(period, "period", positive=True)
    alpha, x = 5., 2.55**2
    mu = _grid(modes, samples)
    m = equivalent_cavity(mu, alpha, 2*(2*np.pi/period)**2, x, 2*np.pi*200e6)
    field = _rectangle(m, alpha, x, scalar(width, "width", positive=True)/period)
    rate, _ = scales(m)
    times = np.linspace(0., scalar(finish, "finish", positive=True), samples)/rate
    protocol = None
    if change != "none":
        if change not in ("detune", "drive") or width != 2:
            raise ValueError("expected a width-2 detuning or drive intervention")
        target = 5.5 if change == "detune" else alpha
        protocol = Protocol((Segment(0., m.detuning),
                             Segment(33./rate, target*rate, drive_x=2.45**2 if change == "drive" else None)))
    return Project(m, field, times, normalized=True, protocol=protocol, method="RK4", nonlinear="fft-split",
                   step=scalar(step, "step", positive=True)/rate)


@dataclass(frozen=True)
class Notches:
    """Circular mid-level widths and centers, given as fractions of a round trip."""

    kind: str
    low: float
    high: float
    widths: tuple[float, ...] = ()
    centers: tuple[float, ...] = ()

    @property
    def count(self):
        return len(self.widths)


def notches(intensity):
    """Locate low intervals on a high background without interpreting them as solitons.

    Trim 2% at each end for plateau estimates. Wide low intervals and ambiguous
    crossings are reported separately, not relabelled as a bright or dark soliton.
    """
    values = np.asarray(intensity)
    if (values.ndim != 1 or values.dtype.kind not in "fiu" or values.size < 16
            or not np.isfinite(values).all() or np.min(values) < 0):
        raise ValueError("expected a nonnegative finite periodic intensity profile")
    values = values.astype(float, copy=False)
    n = len(values)
    low, high = np.quantile(values, [.02, .98])
    span = np.ptp(values)
    if span <= 1e-10*values.max():
        return Notches("cw", low, high)
    # Weak initial noise on a CW can have many crossings but no resolved plateaus.
    if high-low < max(.1*span, .01*high):
        return Notches("unresolved", low, high)
    level = (high+low)/2
    below = values < level
    if below.sum() >= n/2:
        return Notches("low_background", low, high)
    falling = np.flatnonzero(below & ~np.roll(below, 1))
    rising = np.flatnonzero(~below & np.roll(below, 1))

    def cross(indices):
        previous = values[indices-1]
        return indices-1+(level-previous)/(values[indices]-previous)

    start = cross(falling)
    end = cross(rising)
    if rising[0] < falling[0]:
        end = np.roll(end, -1)
    widths = (end-start) % n
    if (np.any(widths < 2) or np.any((np.roll(start, -1)-end) % n < 2)):
        return Notches("unresolved", low, high)
    return Notches("notches", low, high, tuple(widths/n), tuple(((start+widths/2)/n) % 1))


@dataclass(frozen=True)
class Tail:
    """Finite-window evidence. A repeat period uses the time units of the input."""

    kind: str
    period: float | None = None


def _repeat_time(times, trace):
    from scipy.signal import find_peaks

    span = np.ptp(trace)
    if not span:
        return None
    peaks, properties = find_peaks(trace, prominence=.25*span)
    if len(peaks) < 4:
        return None
    repeats = np.diff(times[peaks])
    duration = float(np.median(repeats))
    prominence = properties["prominences"]
    if (duration < 8*np.max(np.diff(times)) or np.ptp(repeats) > .1*duration
            or np.median(prominence[-2:]) < .7*np.median(prominence[:2])):
        return None
    return duration


def classify_tail(times, widths, trough, power):
    """Check persistence using all frames of a constant-drive observation interval.

    Each row of widths is an ordered set of fractional widths. The trough is
    normalized by the plateau contrast. The caller checks the profile type first.
    """
    times, widths, trough, power = map(np.asarray, (times, widths, trough, power))
    if (times.ndim != 1 or widths.ndim != 2 or widths.shape[0] != len(times)
            or trough.shape != times.shape or power.shape != times.shape
            or not all(np.isfinite(v).all() for v in (times, widths, trough, power))
            or np.any(np.diff(times) <= 0)):
        raise ValueError("expected finite observations on an increasing time grid")
    if len(times) < 12:
        return Tail("undetermined")
    if not widths.shape[1]:
        return Tail("cw" if not np.any(power) else "undetermined")
    if np.min(widths) <= 0 or power.mean() <= 0:
        return Tail("undetermined")
    stable_width = np.all(np.ptp(widths, axis=0) <= .01*widths.mean(axis=0))
    stable_power = np.ptp(power) <= .01*power.mean()
    if stable_power and stable_width and np.ptp(trough) <= .01:
        return Tail("steady")
    if not stable_power:
        period = _repeat_time(times, power)
        if period:
            signals = [w for w in widths.T if np.ptp(w) > .01*w.mean()]
            if np.ptp(trough) > .01:
                signals.append(trough)
            for trace in signals:
                other = _repeat_time(times, trace)
                if other and any(abs(other/(period*h)-1) <= .05 for h in (.5, 1., 2.)):
                    return Tail("breathing", period)
    return Tail("undetermined")


def observe_tail(project, result, *, part=-1, size=None):
    """Classify the second half of a constant segment. Periods are in T."""
    if (result.status != "completed" or result.project_json != project.to_json()
            or project.scan is not None):
        raise ValueError("expected a complete matching constant or segmented result")
    first, last, model = project.parts[part]
    start = np.searchsorted(result.time, (result.time[first]+result.time[last])/2)
    t = result.time[start:last+1]
    if len(t) < 12:
        return Tail("undetermined")
    fields = result.amplitudes[start:last+1]
    power = mean_intensity(model, fields).comb
    rate, _ = scales(model)
    widths, minima, contrasts = [], [], []
    for state in fields:
        intensity = abs(reconstruct(model, state, size or max(1024, 8*model.mu.size))[1])**2
        profile = notches(intensity)
        if profile.kind not in ("cw", "notches") or (widths and profile.count != len(widths[0])):
            return Tail("undetermined")
        widths.append(sorted(profile.widths))
        minima.append(intensity.min())
        contrasts.append(profile.high-profile.low)
    if not widths[0]:
        return Tail("cw")
    return classify_tail(t*rate, widths, np.array(minima)/np.mean(contrasts), power)
