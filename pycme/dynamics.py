"""Truncated modal equations. All amplitudes are in sqrt(photons)."""

import numpy as np

from .fourier import FFT_METHODS, _kerr_fft, _split_kerr, fft_length
from .model import complex_state, mode_numbers
from .units import scalar


@np.errstate(over="raise", invalid="raise")
def kerr_direct(mu, a):
    """Independent cubic sum over physical modes, discarding out-of-band terms."""
    modes = mode_numbers(mu).tolist()
    return _direct(modes, complex_state(a, len(modes)))


def _direct(modes, state, check_stop=None):
    positions = {m: index for index, m in enumerate(modes)}
    result = np.zeros(len(modes), dtype=np.complex128)
    for i, alpha in enumerate(modes):
        for j, beta in enumerate(modes):
            if check_stop is not None:
                check_stop()
            pair = state[i] * state[j].conjugate()
            for k, gamma in enumerate(modes):
                output = positions.get(alpha - beta + gamma)
                if output is not None:
                    result[output] += pair * state[k]
    return result


def make_rhs(model, nonlinear, check_stop=None, scan=None, *, program=None):
    """Bind run-constant coefficients once. No time or field state is cached."""
    if nonlinear in FFT_METHODS:
        size = fft_length(None, 2 * model.mu.size - 1)
        bins = model.mu % size
    elif nonlinear == "direct":
        modes = model.mu.tolist()
    else:
        raise ValueError(f"unknown nonlinear method: {nonlinear!r}")
    linear = model.linear
    pump, drive = model.pump_index, model.drive
    if program is not None:
        linear = -model.kappa/2 - 1j*model.dint
        shifts = [(pump + mu, curve) for mu, curve in program.shifts.items()]
        slots = program.slots
    elif scan is not None:
        coupling = np.sqrt(model.kappa_ex[pump])
        linear = -model.kappa / 2 - 1j * model.dint

    def evaluate(t, state):
        if check_stop is not None:
            check_stop()
        if program is not None:
            derivative = (linear - 1j*program.grid(0, t)) * state
            for j, curve in shifts:
                derivative[j] -= 1j*curve.at(t)*state[j]
        elif scan is None:
            derivative = linear * state
            forcing = drive
        else:
            detuning = scan.at(t, model.detuning)
            derivative = (linear - 1j*detuning) * state
            forcing = drive if model.fixed_x else coupling * model.incident_at(detuning)
        if model.g0 != 0:
            if nonlinear == "direct":
                cubic = _direct(modes, state, check_stop)
            elif nonlinear == "fft-split":
                cubic = _split_kerr(state, bins, size, pump)
            else:
                cubic = _kerr_fft(state, bins, size)
            derivative += 1j * model.g0 * cubic
        if program is not None:
            for i, j in enumerate(slots):
                derivative[j] += program.drive(i, t)
        else:
            derivative[pump] += forcing
        return derivative

    return evaluate


@np.errstate(over="raise", invalid="raise")
def rhs(t, a, model, *, nonlinear="fft", scan=None):
    """Slow-time derivative in the frame tracking the pump and the fixed FSR."""
    evaluate = make_rhs(model, nonlinear, scan=scan)
    return evaluate(scalar(t, "time"), complex_state(a, model.mu.size))
