"""Truncated modal equations. All amplitudes are in sqrt(photons)."""

import numpy as np

from .model import mode_numbers
from .units import numeric_array, scalar


def complex_state(a, n):
    state = numeric_array(a, "state")
    if state.shape != (n,) or state.dtype.kind not in "iufc" or not np.isfinite(state).all():
        raise ValueError("state must contain one finite complex amplitude per mode")
    return np.asarray(state, dtype=np.complex128)


@np.errstate(over="raise", invalid="raise")
def kerr_direct(mu, a):
    """Independent cubic sum over physical modes, discarding out-of-band terms."""
    modes = mode_numbers(mu).tolist()
    return _direct(modes, complex_state(a, len(modes)))


def _direct(modes, state):
    positions = {m: index for index, m in enumerate(modes)}
    result = np.zeros(len(modes), dtype=np.complex128)
    for i, alpha in enumerate(modes):
        for j, beta in enumerate(modes):
            pair = state[i] * state[j].conjugate()
            for k, gamma in enumerate(modes):
                output = positions.get(alpha - beta + gamma)
                if output is not None:
                    result[output] += pair * state[k]
    return result


@np.errstate(over="raise", invalid="raise")
def rhs(t, a, model, *, nonlinear="direct"):
    """Slow-time derivative in the frame tracking the pump and the fixed FSR."""
    scalar(t, "time")
    if nonlinear != "direct":
        raise ValueError(f"unknown nonlinear method: {nonlinear!r}")
    state = complex_state(a, model.mu.size)
    derivative = (-model.kappa / 2 - 1j * (model.detuning + model.dint)) * state
    if model.g0 != 0:
        derivative += 1j * model.g0 * _direct(model.mu.tolist(), state)
    derivative[model.pump_index] += model.drive
    return derivative
