"""Fourier-sum convention A(theta) = sum_mu a_mu exp(i mu theta)."""

from numbers import Integral

import numpy as np
from scipy.fft import fft, ifft, next_fast_len

from .model import complex_state, mode_numbers


def fft_length(size, minimum):
    if size is None:
        return next_fast_len(minimum)
    if isinstance(size, bool) or not isinstance(size, Integral) or size < minimum:
        raise ValueError(f"FFT length must be an integer >= {minimum}")
    return int(size)


def _field(state, bins, size):
    padded = np.zeros(size, dtype=np.complex128)
    padded[bins] = state
    with np.errstate(over="raise", invalid="raise"):
        field = size * ifft(padded)
    if not np.isfinite(field).all():
        raise FloatingPointError("non-finite reconstructed field")
    return field


def _kerr_fft(state, bins, size):
    field = _field(state, bins, size)
    return fft(field * np.abs(field)**2)[bins] / size


@np.errstate(over="raise", invalid="raise")
def kerr_fft(mu, a, size=None):
    """Return only retained cubic coefficients, with no wrap onto those modes."""
    modes = mode_numbers(mu)
    state = complex_state(a, modes.size)
    size = fft_length(size, 2 * modes.size - 1)
    return _kerr_fft(state, modes % size, size)


def reconstruct(model, amplitudes, size=None):
    """Periodic envelope at positive angles. Fast time runs from 0 to < 2π/D1."""
    modes = model.mu
    size = fft_length(modes.size if size is None else size, modes.size)
    field = _field(complex_state(amplitudes, modes.size), modes % size, size)
    fast_time = (2 * np.pi / model.d1) * (np.arange(size) / size)
    return fast_time, field
