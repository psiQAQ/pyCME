"""CPU time integration on an explicit slow-time sampling grid."""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import DOP853

from .dynamics import make_rhs
from .model import complex_state
from .units import numeric_array, scalar


@dataclass(frozen=True, eq=False)
class Trajectory:
    """Actual output in seconds and complex amplitudes [sample, mode]."""

    time: np.ndarray
    amplitudes: np.ndarray
    status: str
    message: str = ""


def sample_times(times):
    raw = numeric_array(times, "times")
    if raw.ndim != 1 or raw.size < 2 or raw.dtype.kind not in "iuf":
        raise ValueError("times must be a vector of at least two real sample times")
    t = raw.astype(float)
    if not np.isfinite(t).all() or np.any(t[:-1] >= t[1:]):
        raise ValueError("times must be finite and strictly increasing")
    return t


def solve(model, initial, times, *, method="DOP853", nonlinear="fft", rtol=1e-11, atol=1e-13):
    """Advance from the state at times[0], sampling the adaptive solution."""
    t = sample_times(times)
    if method != "DOP853":
        raise ValueError(f"unknown integration method: {method!r}")
    rtol = scalar(rtol, "rtol", positive=True)
    atol = scalar(atol, "atol", positive=True)
    if rtol < 100 * np.finfo(float).eps:
        raise ValueError("rtol is below the DOP853 double precision floor")
    a = complex_state(initial, model.mu.size).copy()
    derivative = make_rhs(model, nonlinear)
    output = np.empty((len(t), a.size), dtype=np.complex128)
    output[0] = a
    count = 1
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            solver = DOP853(derivative, t[0], a, t[-1], rtol=rtol, atol=atol)
            while solver.status == "running":
                message = solver.step()
                if solver.status == "failed":
                    raise FloatingPointError(message)
                end = t.searchsorted(solver.t, side="right")
                if end > count:
                    output[count:end] = solver.dense_output()(t[count:end]).T
                    if not np.isfinite(output[count:end]).all():
                        raise FloatingPointError("non-finite sampled field")
                    count = end
    except (FloatingPointError, OverflowError) as error:
        return Trajectory(t[:count], output[:count], "failed", str(error))
    return Trajectory(t, output, "completed")
