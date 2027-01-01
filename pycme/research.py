"""Descriptive readouts for Jaramillo-Villegas et al., Figs. 1(b) and 2."""

from dataclasses import dataclass

import numpy as np

from .observables import pulse_metrics
from .oscillations import three_bin_fraction


WINDOW_S = 350e-9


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
