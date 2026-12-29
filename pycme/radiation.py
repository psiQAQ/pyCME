"""E12: prepared pulses with second- and third-order dispersion."""

from dataclasses import dataclass, replace
import math

import numpy as np

from .model import Scan, complex_state
from .observables import pulse_metrics
from .project import Project, check_budget
from .scaling import coen
from .units import scalar


PRESETS = {
    "E12-plus-v1": ("色散波 · r = +0.0075", "Dispersive wave · r = +0.0075"),
    "E12-zero-v1": ("零三阶色散 · r = 0", "No third-order dispersion · r = 0"),
    "E12-minus-v1": ("镜像对照 · r = −0.0075", "Mirror control · r = −0.0075"),
    "E12-weak-v1": ("Herr 扫频 · 弱二阶色散", "Herr scan · weak second-order dispersion"),
    "E12-strong-v1": ("Herr 扫频 · 强二阶色散", "Herr scan · strong second-order dispersion"),
    "E12-herrplus-v1": ("Herr 扫频 · 正三阶色散", "Herr scan · positive third-order dispersion"),
    "E12-herrminus-v1": ("Herr 扫频 · 负三阶色散", "Herr scan · negative third-order dispersion"),
}

_RATIOS = {"E12-plus-v1": .0075, "E12-minus-v1": -.0075, "E12-zero-v1": 0.}
HERR_SCANS = {"E12-weak-v1": (.004, 0.), "E12-strong-v1": (.07, 0.),
              "E12-herrplus-v1": (.04, .0024), "E12-herrminus-v1": (.04, -.0024)}


def _prepared(x, alpha, b, d3, modes, step, finish, samples, ramp=None):
    if type(modes) is not int or modes < 3 or modes % 2 == 0:
        raise ValueError("expected a centred odd window with at least three modes")
    if type(samples) is not int or samples < 2:
        raise ValueError("expected at least two output samples")
    check_budget(modes, samples)
    # Seed on the unperturbed lower CW branch using the same projection as E05.
    seed = coen(x, alpha, d2=b, radius=modes//2, step=step, end=finish)
    kappa = seed.model.kappa[seed.model.pump_index]
    model = replace(seed.model, d3=d3*kappa, fixed_x=True)
    times = np.linspace(0., finish, samples) * (2/kappa)
    scan = None
    if ramp is not None:
        start, stop, end_alpha = ramp
        scan = Scan(start_s=start*(2/kappa), stop_s=stop*(2/kappa), end_rad_s=end_alpha*kappa/2)
    return Project(model, seed.initial, times, normalized=True, scan=scan,
                   method="RK4", step=step*2/kappa, nonlinear="fft-split")


def cherenkov(r=.0075, *, alpha=10., modes=1025, step=None, finish=20., samples=201):
    """Cherenkov et al., Figs. 1 and 3. r = D3/D2, time T = κt/2."""
    r = scalar(r, "D3/D2")
    if step is None:
        step = .0003125 if modes == 1025 else .00015625
    return _prepared(4.1**2, alpha, .01, .01*r, modes, step, finish, samples)


def herr_scan(b=.04, d3=.0024, *, x=30., modes=None, step=None, prepare=10.,
              duration=100., hold=20., end_alpha=45., samples=1301):
    """Herr et al., Fig. 4(a–c). b = D2/κ, d3 = D3/κ. X and timing are local choices."""
    b = scalar(b, "D2/κ", positive=True)
    d3 = scalar(d3, "D3/κ")
    prepare = scalar(prepare, "prepare", nonnegative=True)
    duration = scalar(duration, "duration", positive=True)
    hold = scalar(hold, "hold", nonnegative=True)
    end_alpha = scalar(end_alpha, "end_alpha")
    if modes is None:
        modes = 513 if b == .004 else 257
    if step is None:
        if d3:
            step = {257: .000625, 385: .0003125}.get(modes, .00015625)
        else:
            step = .0025 if b == .004 else .00125
    stop = prepare + duration
    return _prepared(x, 10., b, d3, modes, step, stop+hold, samples,
                     (prepare, stop, end_alpha))


def example(preset):
    if preset in _RATIOS:
        project = cherenkov(_RATIOS[preset])
    elif preset in HERR_SCANS:
        project = herr_scan(*HERR_SCANS[preset])
    else:
        raise ValueError("unknown E12 preset")
    project.preset = preset
    return project


@dataclass(frozen=True)
class Prediction:
    root: float | None
    center: float | None
    width: float | None
    recoil: float
    speed: float
    speed_z: float


def theory(alpha, b, r, f=4.1):
    """Cubic dispersion only. Eqs. 30, 34, 42, 45, with angles in rad per T."""
    alpha = scalar(alpha, "alpha", positive=True)
    b = scalar(b, "D2/κ", positive=True)
    r = scalar(r, "D3/D2")
    f = scalar(f, "f", positive=True)
    if r == 0:
        return Prediction(None, None, None, 0., 0., 0.)
    root = -3/r
    center = root - 2*r/(3*b)*(alpha-(f/alpha)**2)
    speed = alpha*r/3
    return Prediction(root, center, 2*abs(r)/(3*b), speed/b, speed, speed/math.sqrt(2*b))


def dispersion_roots(model):
    """Isolated zeros of linearly interpolated Dint within the physical mode grid.

    Omit the pumped mode and flat zero intervals. A sign change is evidence of
    a crossing between measured samples, not of a radiating mode.
    """
    mu, offsets = model.mu, model.dint
    zero = offsets == 0
    isolated = zero & (mu != 0)
    isolated[1:] &= ~zero[:-1]
    isolated[:-1] &= ~zero[1:]
    negative = np.signbit(offsets)
    crossings = ~zero[:-1] & ~zero[1:] & (negative[:-1] != negative[1:])
    i = np.flatnonzero(crossings)
    between = mu[i] + offsets[i]/(offsets[i]-offsets[i+1])
    return tuple(np.sort(np.r_[mu[isolated], between]).tolist())


@dataclass(frozen=True)
class FarPeak:
    """Raw strongest-line power and median background, even for a rejected peak."""
    mu: int | None
    power: float | None
    background: float | None
    visible: bool | None
    relative: float | None


@dataclass(frozen=True)
class Radiation:
    moment: float | None
    main_mu: int | None
    main_interp: float | None
    main_power: float | None
    left: FarPeak
    right: FarPeak


def _far_peak(mu, power, lo, hi, reference):
    if lo < mu[0] or hi > mu[-1]:
        return FarPeak(None, None, None, None, None)
    start = int(lo-mu[0])
    region = power[start:start+hi-lo+1]
    j = start + int(region.argmax())
    peak = float(power[j])
    relative = peak/reference if reference else None
    if j < 6 or j+6 >= len(mu) or abs(mu[j]) <= 6:
        return FarPeak(None, peak, None, None, relative)
    background = float(np.median(np.r_[power[j-6:j-2], power[j+3:j+7]]))
    # An operational contrast test, not a detector noise model or a plotting floor.
    visible = bool(peak > max(power[j-1], power[j+1]) and peak >= 10**.3*background)
    return FarPeak(int(mu[j]) if visible else None, peak, background, visible, relative)


def _main_lines(mu, power, radius):
    indices = np.flatnonzero((mu != 0) & (abs(mu) <= radius))
    if not len(indices):
        return None, None, None
    j = indices[power[indices].argmax()]
    peak = float(power[j])
    if not peak:
        return None, None, 0.
    tied = indices[power[indices] >= peak*(1-64*np.finfo(float).eps)]
    line = int(mu[j]) if len(tied) == 1 else None
    if abs(mu[j]) == 1 and np.all(abs(mu[tied]) == 1):
        # The pump is not a sample of the sech envelope. Bridge it using both wings.
        selected = indices[abs(mu[indices]) <= 3]
        if len(selected) != 6:
            return line, None, peak
    elif line is not None and abs(line) < radius and 0 < j < len(mu)-1:
        selected = slice(j-1, j+2)
    else:
        return line, None, peak
    if np.any(power[selected] <= 0):
        return line, None, peak
    offset = 0 if abs(mu[j]) == 1 else line
    logs = np.log(power[selected])-math.log(peak)
    curvature, slope, _ = np.polyfit(mu[selected]-offset, logs, 2)
    if curvature >= 0:
        return line, None, peak
    position = float(offset-slope/(2*curvature))
    if not mu[selected].min() < position < mu[selected].max():
        position = None
    return line, position, peak


@np.errstate(over="raise", invalid="raise")
def measure(model, state, *, main_radius=80, window=(360, 440)):
    """Read raw photon numbers without assuming a particular dispersion law.

    The signed first moment includes all modes and is normalized by total photons.
    The main line and the log-power interpolation exclude the driven mode. Both
    signed windows use the strongest line and its two adjacent bins. Visibility
    requires a strict maximum at least 3 dB above the median at offsets ±3…6.
    A missing window or insufficient flanking samples yields visible=None.
    """
    if type(main_radius) is not int or main_radius <= 0:
        raise ValueError("expected a positive main radius")
    if (not isinstance(window, (tuple, list)) or len(window) != 2
            or not all(type(x) is int for x in window) or not 0 < window[0] <= window[1]):
        raise ValueError("expected a positive inclusive window")
    lo, hi = window
    mu = model.mu
    power = np.abs(complex_state(state, len(mu)))**2
    total = power.sum()
    moment = float(np.sum(mu*power)/total) if total else None
    line, fitted, peak = _main_lines(mu, power, main_radius)
    return Radiation(moment, line, fitted, peak,
                     _far_peak(mu, power, -hi, -lo, peak),
                     _far_peak(mu, power, lo, hi, peak))


def herr_metrics(model, state, *, size=4096):
    """Peak / angular mean and FWHM in radians at a single scan sample."""
    m = pulse_shape(model, state, size=size)
    return m["peak_to_mean"], m["fwhm_rad"]


def pulse_shape(model, state, *, size=4096):
    """Describe one frame. Compare opposite arcs only for an isolated narrow peak.

    Each ripple is the population standard deviation of the intensity in one
    arc divided by peak intensity. A satellite can also raise this statistic.
    The angles are relative to the sampled peak, with positive θ as in the FFT.
    """
    pulse = pulse_metrics(model, state, size)
    y = pulse.intensity
    ratio = float(y.max()/y.mean()) if y.any() else None
    width = None if pulse.fwhm_s is None else float(model.d1*pulse.fwhm_s)
    metrics = dict(peak_to_mean=ratio, fwhm_rad=width)
    # Keep the 0.30–1.20 rad arcs at least two widths from the peak.
    if pulse.count == 1 and width is not None and 4*math.tau/size <= width <= .15:
        offsets = np.arange(math.ceil(.30*size/math.tau), math.floor(1.20*size/math.tau)+1)
        j = int(y.argmax())
        for side, sign in (("negative", -1), ("positive", 1)):
            arc = y[(j+sign*offsets) % size]/y[j]
            metrics["ripple_"+side] = float(np.std(arc))
    return metrics
