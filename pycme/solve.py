"""CPU time integration on an explicit slow-time sampling grid."""

import math
from dataclasses import dataclass, field
from typing import Mapping

import numpy as np
from scipy.integrate import DOP853
from scipy.linalg import norm

from .dynamics import make_rhs
from .fourier import FFT_METHODS
from .model import Scan, complex_state
from .units import numeric_array, scalar


DEFAULT_RTOL = 1e-11
DEFAULT_ATOL = 1e-13


class _Cancelled(Exception):
    pass


@dataclass(frozen=True, eq=False)
class Trajectory:
    """Actual output in seconds and complex amplitudes [sample, mode]."""

    time: np.ndarray
    amplitudes: np.ndarray
    status: str
    message: str = ""
    steps: int = 0
    min_step: float = 0.0
    max_step: float = 0.0
    project_json: str | None = field(default=None, repr=False)
    runtime: Mapping[str, str] | None = None


def sample_times(times):
    raw = numeric_array(times, "times")
    if raw.ndim != 1 or raw.size < 2 or raw.dtype.kind not in "iuf":
        raise ValueError("times must be a vector of at least two real sample times")
    t = raw.astype(float)
    if not np.isfinite(t).all() or np.any(t[:-1] >= t[1:]):
        raise ValueError("times must be finite and strictly increasing")
    return t


def _segments(times, scan):
    """Share exactly the same integration intervals with the stability screen."""
    if scan is None:
        yield times
        return
    start = times[0]
    for stop in (scan.start_s, *(t for t, _ in scan.knots), scan.stop_s, times[-1]):
        if start < stop:
            inner = times[times.searchsorted(start, side="right"):times.searchsorted(stop)]
            yield np.r_[start, inner, stop]
            start = stop


def _check_step(model, times, step, detuning):
    """Screen the linear test equation only. Nonlinear accuracy still needs refinement."""
    h = min(step, np.max(np.diff(times)))
    if h < np.spacing(max(abs(times[0]), abs(times[-1]))):
        raise ValueError("RK4 step is too small to advance the time coordinate")
    with np.errstate(over="ignore", invalid="ignore"):
        z = h * (-model.kappa / 2 - 1j * (detuning + model.dint))
        gain = np.abs(1 + z * (1 + z/2 * (1 + z/3 * (1 + z/4))))
    index = np.argmax(gain)
    if not np.isfinite(gain[index]) or gain[index] > 1 + 64*np.finfo(float).eps:
        raise ValueError(f"RK4 step {h:g} s is linearly unstable for mode {model.mu[index]} "
                         f"(gain {gain[index]:.6g}). Reduce the step.")


def _rk4_intervals(times, step):
    """Count steps between samples of one segment without allocating a step table."""
    for start, stop in zip(times[:-1], times[1:]):
        ratio = (stop - start) / step
        # Absorb grid rounding into the final step, never a substantial remainder.
        rounding = 2 * math.ulp(max(abs(start), abs(stop))) / step
        yield start, stop, max(1, math.ceil(ratio - min(rounding, 1e-10)))


def _rk4(f, state, times, step, record):
    for start, stop, n in _rk4_intervals(times, step):
        duration = stop - start
        for index in range(n):
            t = start + index * step
            # A sub-ulp remainder can vanish in stop - (start + index*step).
            h = step if index < n - 1 else duration - index * step
            k1 = f(t, state)
            k2 = f(t + h/2, state + (h/2)*k1)
            k3 = f(t + h/2, state + (h/2)*k2)
            k4 = f(t + h, state + h*k3)
            state = state + (h/6)*(k1 + 2*k2 + 2*k3 + k4)
            if not np.isfinite(state).all():
                raise FloatingPointError(f"non-finite RK4 field at t={t+h}")
            record(h)
        yield state


def _adaptive(f, state, times, rtol, atol, record, startup_rate):
    # Near a stationary pump, weak fast modes can be invisible to the initial
    # step estimator. Bound only its first trial, including at a scan corner.
    limit = 1/float(startup_rate) if startup_rate > 0 else np.inf
    solver = DOP853(f, times[0], state, times[-1], rtol=rtol, atol=atol, max_step=limit)
    index = 1
    while solver.status == "running":
        message = solver.step()
        solver.max_step = np.inf
        if solver.status == "failed":
            raise FloatingPointError(message)
        record(solver.step_size)
        if solver.t >= times[index]:
            interpolate = solver.dense_output()
            while index < len(times) and times[index] <= solver.t:
                yield interpolate(times[index])
                index += 1


def solver_options(model, t, *, method="DOP853", nonlinear="fft", rtol=None,
                   atol=None, step=None, scan=None):
    """Validate controls and resolve defaults before any integration starts."""
    if nonlinear not in FFT_METHODS and nonlinear != "direct":
        raise ValueError(f"unknown nonlinear method: {nonlinear!r}")
    if scan is not None:
        if not isinstance(scan, Scan) or not t[0] <= scan.start_s < scan.stop_s <= t[-1]:
            raise ValueError("scan start_s and stop_s must be within time_s")
        for _, delta in scan.points(model.detuning):
            if not np.isfinite(model.incident_at(delta)):
                raise ValueError("scan detuning exceeds drive range")
    if method == "DOP853":
        if step is not None:
            raise ValueError("DOP853 uses tolerances, not a fixed step")
        rtol = scalar(DEFAULT_RTOL if rtol is None else rtol, "rtol", positive=True)
        atol = scalar(DEFAULT_ATOL if atol is None else atol, "atol", positive=True)
        if rtol < 100 * np.finfo(float).eps:
            raise ValueError("rtol is below the DOP853 double precision floor")
        return dict(method=method, nonlinear=nonlinear, rtol=rtol, atol=atol)
    elif method == "RK4":
        if rtol is not None or atol is not None:
            raise ValueError("RK4 uses a fixed step, not adaptive tolerances")
        step = scalar(step, "step", positive=True)
        for grid in _segments(t, scan):
            if scan is None:
                _check_step(model, grid, step, model.detuning)
            else:
                for endpoint in (grid[0], grid[-1]):
                    _check_step(model, grid, step, scan.at(endpoint, model.detuning))
        return dict(method=method, nonlinear=nonlinear, step=step)
    else:
        raise ValueError(f"unknown integration method: {method!r}")


def solve(model, initial, times, *, method="DOP853", nonlinear="fft", scan=None,
          rtol=None, atol=None, step=None, cancelled=None, progress=None):
    """Sample at increasing times in seconds, with the initial state at times[0].

    RK4 shortens the last step of each sampling interval to hit the exact time.
    DOP853 samples its interpolant without resetting the adaptive controller.
    cancelled() requests a cooperative stop. progress(saved, total) runs after
    each output beyond the initial sample, independently of accepted steps.
    """
    t = sample_times(times)
    a = complex_state(initial, model.mu.size).copy()
    options = solver_options(model, t, method=method, nonlinear=nonlinear, scan=scan,
                             rtol=rtol, atol=atol, step=step)

    def check_stop():
        if cancelled is not None and cancelled():
            raise _Cancelled

    derivative = make_rhs(model, nonlinear, check_stop if cancelled is not None else None, scan)
    steps = 0
    shortest = math.inf
    longest = 0.

    def record(h):
        nonlocal steps, shortest, longest
        steps += 1
        shortest = min(shortest, h)
        longest = max(longest, h)

    def integrate():
        # End real integration steps at ramp corners, even between output times.
        state = a
        for grid in _segments(t, scan):
            if options["method"] == "DOP853":
                detuning = model.detuning if scan is None else scan.at(grid[0], model.detuning)
                rate = np.max(np.abs(-model.kappa/2 - 1j*(detuning+model.dint)))
                samples = _adaptive(derivative, state, grid, options["rtol"], options["atol"],
                                    record, rate)
            else:
                samples = _rk4(derivative, state, grid, options["step"], record)
            for point, state in zip(grid[1:], samples, strict=True):
                if point == t[count]:
                    yield state

    output = np.empty((len(t), a.size), dtype=np.complex128)
    output[0] = a
    count = 1

    def finish(status, message=""):
        return Trajectory(t[:count], output[:count], status, message, steps,
                          shortest if steps else 0., longest)

    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            initial_norm = norm(a)
            drive = abs(model.drive)
            if scan is not None and not model.fixed_x:
                drive = max(drive, np.sqrt(model.kappa_ex[model.pump_index])
                            * abs(model.incident_at(scan.maximum)))
            closed = not np.any(model.kappa)
            for sample in integrate():
                check_stop()
                if not np.isfinite(sample).all():
                    raise FloatingPointError("non-finite sampled field")
                # Kerr and detuning preserve ||a||. Loss can only lower it.
                # A factor of two is a gross divergence alarm, not an accuracy test.
                bound = initial_norm + drive * (t[count] - t[0])
                amplitude = norm(sample)
                if amplitude > 2*bound or (closed and amplitude < initial_norm/2):
                    raise FloatingPointError(
                        f"photon balance violated at t={t[count]:g} s. "
                        "Refine the time step or tolerances.")
                output[count] = sample
                count += 1
                if progress is not None:
                    progress(count, len(t))
    except _Cancelled:
        return finish("cancelled", "Stopped at user request")
    except (FloatingPointError, OverflowError) as error:
        return finish("failed", str(error))
    if count != len(t):
        return finish("failed", "missing output samples")
    return finish("completed")
