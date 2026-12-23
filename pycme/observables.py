"""Observations of one slow-time sample in the pump's reference frame."""

from dataclasses import dataclass

import numpy as np

from .model import complex_state


@dataclass(frozen=True, eq=False)
class Spectrum:
    photons: np.ndarray
    phase: np.ma.MaskedArray
    reference_omega: np.ndarray
    cold_omega: np.ndarray


def reference_frequencies(model, detuning):
    """Reference grid in rad/s, static [mode] or scanned [time, mode]."""
    return (model.omega0 - np.asarray(detuning)[..., None]) + model.d1 * model.mu


def spectrum(model, amplitudes, *, detuning=None):
    """Intracavity photon counts, phase (rad) and frequency axes (rad/s)."""
    a = complex_state(amplitudes, model.mu.size)
    reference = reference_frequencies(model, model.detuning if detuning is None else detuning)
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
