"""Truncated modal equations. All amplitudes are in sqrt(photons)."""

import numpy as np

from .fourier import _kerr_fft, fft_length
from .model import complex_state, mode_numbers
from .units import scalar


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


def make_rhs(model, nonlinear):
    """Bind run-constant coefficients once. No time or field state is cached."""
    if nonlinear == "fft":
        size = fft_length(None, 2 * model.mu.size - 1)
        bins = model.mu % size
    elif nonlinear == "direct":
        modes = model.mu.tolist()
    else:
        raise ValueError(f"unknown nonlinear method: {nonlinear!r}")
    linear = -model.kappa / 2 - 1j * (model.detuning + model.dint)
    pump, drive = model.pump_index, model.drive

    def evaluate(t, state):
        derivative = linear * state
        if model.g0 != 0:
            cubic = (_direct(modes, state) if nonlinear == "direct"
                     else _kerr_fft(state, bins, size))
            derivative += 1j * model.g0 * cubic
        derivative[pump] += drive
        return derivative

    return evaluate


@np.errstate(over="raise", invalid="raise")
def rhs(t, a, model, *, nonlinear="fft"):
    """Slow-time derivative in the frame tracking the pump and the fixed FSR."""
    return make_rhs(model, nonlinear)(scalar(t, "time"), complex_state(a, model.mu.size))
