"""Host-side CUDA kernel parameters. All coordinates and timesteps are SI."""

import math

import numpy as np
from scipy.constants import hbar

from .solve import _rk4_intervals, _segments


# Radix order must match the DIF transform compiled into cme.cu.
RADICES = {7: (2, 7), 33: (2, 3, 11), 65: (2, 2, 3, 11), 81: (2, 3, 3, 3, 3),
           97: (2, 2, 7, 7), 101: (2, 3, 5, 7), 129: (2, 2, 2, 3, 11), 193: (5, 7, 11),
           257: (3, 5, 5, 7), 321: (2, 2, 2, 3, 3, 3, 3), 385: (2, 5, 7, 11),
           513: (3, 7, 7, 7), 769: (2, 2, 5, 7, 11), 1025: (2, 3, 7, 7, 7),
           1281: (2, 2, 2, 2, 2, 3, 3, 3, 3)}
MAX_SCHEDULE = 256 * 2**20


def _scan_points(project, times, columns):
    model, scan = project.model, project.scan
    # The scheduler splits at every knot, so the entire RK stage block
    # belongs to one interval (possibly starting or ending at a corner).
    if scan.knots:
        delta = np.array([scan.at(t, model.detuning) for t in times])
    else:
        frac = np.clip((times - scan.start_s)/(scan.stop_s - scan.start_s), 0., 1.)
        delta = (1-frac)*model.detuning + frac*scan.end_rad_s
    columns[:, 0] = delta
    if model.fixed_x:
        drive = model.drive
        columns[:, 1] = drive.real
        columns[:, 2] = drive.imag
        return
    flux = model.power / (hbar*(model.omega0-delta))
    magnitude = np.sqrt(flux)
    coupling = math.sqrt(model.kappa_ex[model.pump_index])
    columns[:, 1] = coupling*(magnitude*math.cos(model.phase))
    columns[:, 2] = coupling*(magnitude*math.sin(model.phase))


def schedule_layout(times, scan, step):
    """Preflight exact step-table shape before allocating or writing a run manifest."""
    width = 11 if scan else 2
    intervals = []
    total = 0
    for grid in _segments(times, scan):
        for start, stop, count in _rk4_intervals(grid, step):
            total += count
            if total*width*8 > MAX_SCHEDULE:
                raise MemoryError("CUDA step schedule exceeds 256 MiB. Use a shorter interval.")
            intervals.append((start, stop, count))
    return intervals, (total, width)


def schedule(p, *, initial_only=False):
    """Mirror the CPU interval remainders and scan corners, including sub-ulp tails."""
    if p.protocol is not None:
        raise ValueError("build one CUDA schedule per segment")
    if initial_only:
        rows = np.zeros((1, 11 if p.scan else 2))
        if p.scan:
            _scan_points(p, p.time_s[:1], rows[:, 2:5])
        return rows
    step = p.solver["step"]
    intervals, shape = schedule_layout(p.time_s, p.scan, step)
    rows = np.zeros(shape, np.float64)
    rows[:, 0] = step
    cursor, frame = 0, 1
    for start, stop, count in intervals:
        block = rows[cursor:cursor+count]
        block[-1, 0] = (stop-start) - (count-1)*step
        if stop == p.time_s[frame]:
            block[-1, 1] = frame
            frame += 1
        if p.scan:
            t = start + np.arange(count)*step
            for pos, times in zip((2, 5, 8), (t, t+block[:, 0]/2, t+block[:, 0])):
                _scan_points(p, times, block[:, pos:pos+3])
        cursor += count
    if frame != len(p.time_s) or np.any(rows[:, 0] <= 0) or not np.isfinite(rows).all():
        raise ValueError("Invalid CUDA integration schedule")
    return rows


def device_bytes(batch, n, frames, samples, schedule_shape):
    """Device arrays for one launch group, excluding CUDA context and allocator overhead."""
    # Two complex modal arrays, one complex drive, one real g0 and a failure index.
    inputs = batch*(2*n*16 + 16 + 8 + 4)
    roots = math.prod(RADICES[n])*16
    history = batch*frames*samples*16
    return inputs + roots + history + math.prod(schedule_shape)*8


def inputs_for_device(projects, m, schedule):
    first = projects[0]
    models = [p.model for p in projects]
    state = np.array([p.initial for p in projects], np.complex128)
    if first.scan:
        linear = [-q.kappa/2-1j*q.dint for q in models]
    else:
        linear = [q.linear for q in models]
    linear = np.array(linear, np.complex128)
    if state.shape != (len(projects), first.model.mu.size) or state.shape != linear.shape:
        raise ValueError("Invalid CUDA input array shape")
    drive = np.array([q.drive for q in models], np.complex128)
    g0 = np.array([q.g0 for q in models], np.float64)
    roots = np.exp((2j*np.pi/m)*np.arange(m))
    return state, linear, drive, g0, roots, schedule


def field_order(radices):
    # Invert the mixed-radix digit reversal for a standalone field diagnostic.
    index = np.arange(math.prod(radices))
    position = np.zeros_like(index)
    for radix in radices:
        position = position*radix + index % radix
        index //= radix
    return position
