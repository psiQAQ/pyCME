"""Truncated modal equations. All amplitudes are in sqrt(photons)."""

import numpy as np


def kerr_direct(mu, a):
    """Independent cubic sum over physical modes, discarding out-of-band terms."""
    modes = [int(m) for m in mu]
    positions = {m: index for index, m in enumerate(modes)}
    state = np.asarray(a, dtype=np.complex128)
    result = np.zeros(len(modes), dtype=np.complex128)
    for i, alpha in enumerate(modes):
        for j, beta in enumerate(modes):
            pair = state[i] * state[j].conjugate()
            for k, gamma in enumerate(modes):
                output = positions.get(alpha - beta + gamma)
                if output is not None:
                    result[output] += pair * state[k]
    return result


def rhs(t, a, model):
    """Slow-time derivative in the frame tracking the pump and the fixed FSR."""
    state = np.asarray(a, dtype=np.complex128)
    derivative = (-model.kappa / 2 - 1j * (model.detuning + model.dint)) * state
    if model.g0 != 0:
        derivative += 1j * model.g0 * kerr_direct(model.mu, state)
    derivative[model.pump_index] += model.drive
    return derivative
