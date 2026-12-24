"""Observations of one slow-time sample in the pump's reference frame."""

from dataclasses import dataclass

import numpy as np
from scipy.constants import hbar

from .fourier import reconstruct
from .model import complex_state
from .units import numeric_array


@dataclass(frozen=True, eq=False)
class Spectrum:
    photons: np.ndarray
    phase: np.ma.MaskedArray
    reference_omega: np.ndarray
    cold_omega: np.ndarray

    @property
    def db(self):
        """Decibels relative to one photon. Exactly dark bins have no finite dB."""
        nonzero = self.photons > 0
        values = np.zeros_like(self.photons)
        np.log10(self.photons, out=values, where=nonzero)
        return np.ma.array(10*values, mask=~nonzero)


def reference_frequencies(model, detuning):
    """Reference grid in rad/s, static [mode] or scanned [time, mode]."""
    if isinstance(detuning, list):
        omega = np.array([model.pump_omega(value) for value in detuning])[:, None]
    else:
        omega = model.pump_omega(detuning)
    return omega + model.d1 * model.mu


def spectrum(model, amplitudes, *, detuning=None):
    """Intracavity photon counts, phase (rad) and frequency axes (rad/s)."""
    a = complex_state(amplitudes, model.mu.size)
    reference = model.pump_omega(detuning) + model.d1 * model.mu
    phase = np.ma.array(np.angle(a), mask=(a == 0))
    with np.errstate(over="raise", invalid="raise"):
        return Spectrum(np.abs(a)**2, phase, reference, model.omega)


def through_port(model, amplitudes, *, detuning=None):
    """Return modal amplitudes in sqrt(photons/s), including the incident pump."""
    a = complex_state(amplitudes, model.mu.size)
    with np.errstate(over="raise", invalid="raise"):
        out = -np.sqrt(model.kappa_ex) * a
        out[model.pump_index] += model.incident_at(model.detuning if detuning is None else detuning)
        return out


@np.errstate(over="raise", invalid="raise")
def cavity_energy(model, amplitudes):
    """Energy in J of the populated cold modes, weighted by hbar*omega_mu."""
    state = numeric_array(amplitudes, "amplitudes")
    if (state.ndim not in (1, 2) or state.shape[-1] != model.mu.size
            or state.dtype.kind not in "iufc" or not np.isfinite(state).all()):
        raise ValueError("expected a finite field with one column per retained mode")
    photons = np.abs(np.asarray(state, dtype=np.complex128))**2
    return np.sum(photons * (hbar * model.omega), axis=-1)


@dataclass(frozen=True, eq=False)
class Pulse:
    time_s: np.ndarray
    intensity: np.ndarray
    count: int
    peak_w: float
    fwhm_s: float | None


@np.errstate(over="raise", invalid="raise")
def pulse_metrics(model, amplitudes, size=None):
    """Periodic half-maximum regions, strongest width and approximate circulating watts.

    Count connected regions above half of the global maximum without subtracting
    the background. Interpolate edge crossings. A CW has no isolated pulse.
    """
    if size is None:
        size = max(1024, 8*model.mu.size)
    tau, field = reconstruct(model, amplitudes, size)
    intensity = np.abs(field)**2
    peak = int(np.argmax(intensity))
    period = 2*np.pi/model.d1
    watts = hbar*model.omega0*intensity[peak]/period
    half = intensity[peak]/2
    above = intensity > half
    count = int(np.count_nonzero(above & ~np.roll(above, 1)))
    width = None
    if count:
        below = np.flatnonzero(~above)

        def distance(direction):
            offset = int(np.min(((below - peak)*direction) % size))
            edge = (peak + direction*offset) % size
            inside = intensity[(edge - direction) % size]
            return offset - 1 + (inside - half)/(inside - intensity[edge])

        width = (distance(1) + distance(-1)) * period/size
    return Pulse(tau, intensity, count, float(watts), width)


@dataclass(frozen=True)
class HoldStatistics:
    samples: int
    count_range: tuple[int, int]
    energy_span_j: float
    peak_span_w: float
    width_span_s: float | None


def hold_statistics(project, result, *, start_s=None, cancelled=None):
    """Peak-to-peak changes during a hold or an explicit constant-drive window."""
    if result.project_json != project.to_json():
        raise ValueError("result does not belong to this project")
    if project.scan is None and start_s is None:
        return None
    hold = project.scan.stop_s if project.scan is not None else project.time_s[0]
    start = hold if start_s is None else start_s
    if not hold <= start <= project.time_s[-1]:
        raise ValueError("start_s must lie within the hold")
    first = np.searchsorted(result.time, start)
    tail = result.amplitudes[first:]
    if len(tail) < 2:
        return None
    counts, watts, widths = [], [], []
    for a in tail:
        if cancelled is not None and cancelled():
            return None
        pulse = pulse_metrics(project.model, a)
        counts.append(pulse.count)
        watts.append(pulse.peak_w)
        if pulse.fwhm_s is not None:
            widths.append(pulse.fwhm_s)
    energy = cavity_energy(project.model, tail)
    return HoldStatistics(len(tail), (min(counts), max(counts)), float(np.ptp(energy)),
                          float(np.ptp(watts)), float(np.ptp(widths)) if len(widths) == len(tail) else None)
