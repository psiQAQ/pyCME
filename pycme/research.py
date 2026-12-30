"""Descriptive readouts for Jaramillo-Villegas et al., Figs. 1(b) and 2."""

from dataclasses import dataclass

import numpy as np
from scipy.stats import binomtest

from .observables import pulse_metrics


# Estimated frequency counts from the plotted bars, not author-supplied data.
FIGURE_COUNTS = (6, 12, 38, 117, 277, 312, 194, 37, 7)
WINDOW_S = 350e-9
LABELS = ("?", "CW", "SMI", "UMI", "UCS", "SCS")


@dataclass(frozen=True)
class Distribution:
    samples: int
    counts: np.ndarray
    cdf: np.ndarray
    mode: tuple
    interval: tuple[float, float]
    distance: float


def distribution(peaks):
    """Pass one count per valid independent sample, including zeros."""
    if not len(peaks):
        return None
    values = np.asarray(peaks)
    if (values.ndim != 1 or values.dtype.kind not in "iu"
            or np.any(values < 0) or np.any(values > 32768)):
        raise ValueError("invalid peak count")
    counts = np.bincount(values.astype(int), minlength=len(FIGURE_COUNTS))
    n = len(values)
    cdf = np.cumsum(counts)/n
    ref = np.pad(np.cumsum(FIGURE_COUNTS)/1000, (0, len(cdf)-len(FIGURE_COUNTS)),
                 constant_values=1.)
    interval = binomtest(int(counts[1]), n).proportion_ci()
    return Distribution(n, counts, cdf, tuple(np.flatnonzero(counts == max(counts)).tolist()),
                        tuple(interval), float(np.max(np.abs(cdf-ref))))


@dataclass(frozen=True)
class Diagnosis:
    peaks: int
    peak_w: float
    width_s: float | None
    bandwidth_hz: float
    energy_j: float
    span: float
    periodicity: float
    contrast: float
    side_fraction: float
    comb_fraction: float
    candidate: str | None


def three_bin_fraction(trace):
    """Fraction of AC power near a resolved peak on a uniform sampling grid."""
    power = abs(np.fft.rfft((trace-trace.mean())*np.hanning(len(trace))))**2
    peak = int(np.argmax(power[1:]))+1
    if 4 <= peak < len(power)-2 and power[1:].sum() > 0:
        return float(power[peak-1:peak+2].sum()/power[1:].sum())
    return None


def diagnose(model, times, energy, field, *, recommend=True, window_s=WINDOW_S):
    """Exploratory, coordinate-blind descriptors of the tail and last field."""
    pulse = pulse_metrics(model, field)
    weights = abs(field)**2
    total = weights.sum()
    mu = model.mu
    if total:
        weights /= total
    center = np.dot(weights, mu)
    bandwidth = np.sqrt(np.dot(weights, (mu-center)**2))*model.d1/(2*np.pi)
    side = weights[mu != 0].sum()
    comb = 0.
    if pulse.count >= 2 and side:
        comb = weights[(mu != 0) & (mu % pulse.count == 0)].sum()/side
    mean = pulse.intensity.mean()
    contrast = pulse.intensity.max()/mean if mean else 0.
    first = np.searchsorted(times, np.nextafter(times[-1]-window_s, -np.inf))
    tail = energy[first:]
    t = times[first:]
    span = np.ptp(tail)/tail.mean() if tail.mean() else 0.
    # Fraction of AC energy in the strongest resolved three-bin band.
    periodicity = 0.
    resolved = False
    valid = (len(t) >= 100 and t[-1]-t[0] >= window_s*(1-1e-9)
             and np.allclose(np.diff(t), t[1]-t[0], rtol=1e-8, atol=0))
    if valid and span > 1e-12:
        fraction = three_bin_fraction(tail)
        if fraction is not None:
            resolved = True
            periodicity = fraction
    candidate = None
    if recommend:
        candidate = "?"
        if valid and total and tail.mean() > 0:
            if span < 1e-3:
                if side < 1e-8 and contrast < 1.01:
                    candidate = "CW"
                elif comb > .95 and pulse.count >= 2:
                    candidate = "SMI"
                elif contrast >= 4 and pulse.count:
                    candidate = "SCS"
            elif span > .02 and side > .01 and resolved:
                if periodicity >= .6 and contrast >= 4 and pulse.count:
                    candidate = "UCS"
                elif periodicity < .3 and bandwidth > model.d1/(2*np.pi):
                    candidate = "UMI"
    return Diagnosis(pulse.count, pulse.peak_w, pulse.fwhm_s, float(bandwidth),
                     float(energy[-1]), float(span), float(periodicity), float(contrast),
                     float(side), float(comb), candidate)
