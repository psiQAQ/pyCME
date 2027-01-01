"""Single-family dark-pulse experiments. Widths refer to the initial rectangle."""

from dataclasses import dataclass

import numpy as np

from .fourier import reconstruct
from .instability import equivalent_cavity
from .model import complex_state
from .normalized import scales
from .observables import mean_intensity, relative_output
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


def _rectangle(model, alpha, x, fraction, *, bright=False, sampled=False):
    levels = cw_levels(alpha, x)
    if len(levels) != 3 or not 0 < fraction < 1:
        raise ValueError("a rectangle needs two distinct CW plateaus and a width within one period")
    inside, outside = levels[0], levels[-1]
    if bright:
        inside, outside = outside, inside
    if sampled:
        # A separate, fixed 1024-point preparation. The solver still uses its own
        # de-aliased FFT length. Split the one Nyquist bin if both ends are kept.
        if model.mu.size > 1025:
            raise ValueError("the sampled rectangle has only 1024 independent bins")
        grid = np.arange(-512, 512)/1024
        values = np.where(abs(grid) < fraction/2, inside, outside)
        spectrum = np.fft.fft(np.fft.ifftshift(values))/1024
        coefficients = spectrum[model.mu % 1024]
        if model.mu.size == 1025:
            coefficients[[0, -1]] *= .5
        return coefficients/scales(model)[1]
    coefficients = (inside-outside)*fraction*np.sinc(model.mu*fraction)
    coefficients[model.pump_index] += outside
    return coefficients / scales(model)[1]


def fronts(width=6, *, change="none", modes=129, period=32., step=.0025, finish=80., samples=801,
           dispersion_scale=1.):
    """Prepare a square dip of the indicated full width on one fast-time period.

    The coefficient of -i times the second derivative is unity in Xue et al.
    (2015), Eq. S2. At fixed plotted width and period, changing that coefficient
    changes the dispersion, while the initial modal projection stays identical.
    """
    period = scalar(period, "period", positive=True)
    unit_period = period / np.sqrt(scalar(dispersion_scale, "dispersion_scale", positive=True))
    alpha, x = 5., 2.55**2
    mu = _grid(modes, samples)
    m = equivalent_cavity(mu, alpha, 2*(2*np.pi/unit_period)**2, x, 2*np.pi*200e6)
    field = _rectangle(m, alpha, x, scalar(width, "width", positive=True)/period)
    rate, _ = scales(m)
    times = np.linspace(0., scalar(finish, "finish", positive=True), samples)/rate
    protocol = None
    if change != "none":
        if change not in ("detune", "drive") or width not in (2, 4):
            raise ValueError("expected a width-2 or width-4 detuning or drive intervention")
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


def profile_size(model):
    """Resolve edges on the same fast-time grid as the teaching data, at least 4096 points."""
    return max(4096, 8*(model.mu.size-1))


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
            or times[-1]-times[peaks[-1]] > 1.1*duration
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


def observe_tail(project, result, *, part=-1, size=None, cancelled=None):
    """Classify the second half of a constant segment. Periods are in T."""
    if (result.status != "completed" or result.project_json != project.to_json()
            or project.scan is not None):
        raise ValueError("expected a complete matching constant or segmented result")
    if project.program is not None:
        if part == -1:
            last = len(result.time)-1
            begin = 0.
        else:
            bounds = project.program.times
            begin, end = list(zip(bounds, bounds[1:]))[part]
            last = np.searchsorted(result.time, end-4*np.spacing(end))-1
            if last < 0 or result.time[last] < begin:
                return Tail("undetermined")
        finish = float(result.time[last])
        begin = max(begin, project.program.steady_since(finish))
        model = project.model_at(finish)
    else:
        first, last, model = project.parts[part]
        begin = result.time[first]
    start = np.searchsorted(result.time, (begin+result.time[last])/2)
    t = result.time[start:last+1]
    if len(t) < 12:
        return Tail("undetermined")
    fields = result.amplitudes[start:last+1]
    power = mean_intensity(model, fields).comb
    rate, _ = scales(model)
    widths, minima, contrasts = [], [], []
    for state in fields:
        if cancelled and cancelled():
            return None
        intensity = abs(reconstruct(model, state, profile_size(model) if size is None else size)[1])**2
        profile = notches(intensity)
        if profile.kind not in ("cw", "notches") or (widths and profile.count != len(widths[0])):
            return Tail("undetermined")
        widths.append(sorted(profile.widths))
        minima.append(intensity.min())
        contrasts.append(profile.high-profile.low)
    if not widths[0]:
        return Tail("cw")
    return classify_tail(t*rate, widths, np.array(minima)/np.mean(contrasts), power)


def conversion(bright=False, *, sampled=False, modes=257, step=.0025, finish=80., samples=801):
    """Xue et al. (2017), Fig. 2. Compare two preparations at the same pump."""
    if type(bright) is not bool or type(sampled) is not bool:
        raise ValueError("bright and sampled must be booleans")
    mu = _grid(modes, samples)
    length, round_trip, coupling = 2*np.pi*231e-6, 1.e-11, .0122
    loss = coupling/2
    beta2 = -200.e-27 if bright else 200.e-27
    d2 = -beta2*length*(2*np.pi/round_trip)**2/(2*loss)
    x, alpha = length*coupling*.6/loss**3, .1/loss
    model = equivalent_cavity(mu, alpha, -2*d2, x, coupling/round_trip)
    initial = _rectangle(model, alpha, x, .08 if bright else .4, bright=bright, sampled=sampled)
    rate, _ = scales(model)
    times = np.linspace(0., scalar(finish, "finish", positive=True), samples)/rate
    project = Project(model, initial, times, normalized=True, method="RK4", nonlinear="fft-split",
                      step=scalar(step, "step", positive=True)/rate)
    return project.with_analysis_eta(1.)


@dataclass(frozen=True)
class Efficiency:
    """Internal comb fraction and two through-port fractions of the input pump."""

    internal: float
    external: float | None = None
    residual: float | None = None

    @property
    def pump_db(self):
        if self.residual is None or self.residual <= 0:
            return None
        return float(10*np.log10(self.residual))


def efficiency(project, state):
    """Envelope power ratios with a common photon energy, without imposing balance."""
    if project.physical or project.protocol is not None or project.scan is not None:
        raise ValueError("expected a constant normalized project")
    if project.program is not None:
        path = project.program
        if (len(project.pumps) != 1 or project.pumps[0].mu != 0 or path.shifts
                or len(set(path.deltas[0].y)) != 1 or len(set(path.powers[0].y)) != 1):
            raise ValueError("expected a constant normalized project")
    m = project.model
    field = complex_state(state, m.mu.size)
    inside = mean_intensity(m, field)
    if inside.total == 0:
        raise ValueError("zero intracavity intensity has no comb fraction")
    internal = float(inside.comb/inside.total)
    eta = project.postprocess_eta
    if eta is None:
        return Efficiency(internal)
    port = relative_output(project, field[None, :], eta, times=np.array([0.]))
    # Compute the residual independently, including the incident complex amplitude.
    rate, _ = scales(m)
    residual = abs(1-2*eta*rate*field[m.pump_index]/m.drive)**2
    return Efficiency(internal, float(port.comb[0]), float(residual))
