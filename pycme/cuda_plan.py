"""Host-side CUDA kernel parameters. All coordinates and timesteps are SI."""

import math

import numpy as np

from .solve import _rk4_intervals, _segments


# Radix order must match the DIF transform compiled into cme.cu.
RADICES = {7: (2, 7), 33: (2, 3, 11), 65: (2, 2, 3, 11), 81: (2, 3, 3, 3, 3),
           97: (2, 2, 7, 7), 101: (2, 3, 5, 7), 129: (2, 2, 2, 3, 11), 193: (5, 7, 11),
           257: (3, 5, 5, 7), 321: (2, 2, 2, 3, 3, 3, 3), 385: (2, 5, 7, 11),
           513: (3, 7, 7, 7), 769: (2, 2, 5, 7, 11), 1025: (2, 3, 7, 7, 7),
           1281: (2, 2, 2, 2, 2, 3, 3, 3, 3)}
MAX_SCHEDULE = 256 * 2**20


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


def device_bytes(n, frames, samples, schedule_shape):
    """One state, linear coefficients, drive, g0, error index, roots and bounded buffers."""
    inputs = 2*n*16 + 16 + 8 + 4
    roots = math.prod(RADICES[n])*16
    return inputs + roots + frames*samples*16 + math.prod(schedule_shape)*8


def inputs_for_device(project, m, schedule):
    model = project.model
    state = np.asarray(project.initial, dtype=np.complex128)
    linear = -model.kappa/2-1j*model.dint
    drive = np.array([model.drive], np.complex128)
    g0 = np.array([model.g0], np.float64)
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


def path_slots(program):
    """Offsets into state, in the same order as the sparse CUDA stage."""
    if not program.shifts and set(program.slots) == {program.model.pump_index}:
        return ()
    return tuple(sorted(set(program.slots) | {
        program.model.pump_index + mu for mu in program.shifts}))


def path_rows(project, start, stop, slots, *, initial_only=False):
    """Use integer global step indices even when the schedule is chunked."""
    grid, path = project.sampling, project.program
    stride = 1+4*len(slots) if slots else 3
    width = 2+3*stride
    if (stop-start)*width*8 > MAX_SCHEDULE:
        raise MemoryError("CUDA schedule chunk exceeds 256 MiB")
    rows = np.zeros((stop-start, width))
    steps = np.arange(start, stop)
    rows[:, 0] = grid.step
    saved = (steps+1) % grid.every == 0
    rows[saved, 1] = np.arange(1, np.count_nonzero(saved)+1)
    for stage, phase in enumerate((0., .5, 1.)):
        t = (steps+phase)*grid.step
        point = rows[:, 2+stage*stride:2+(stage+1)*stride]
        point[:, 0] = path.grid(0, t)
        for k, j in enumerate(slots):
            point[:, 1+4*k] = j
            point[:, 2+4*k] = path.shift(j-project.model.pump_index, t)
        for i, j in enumerate(path.slots):
            drive = path.drive(i, t)
            col = 3+4*slots.index(j) if slots else 1
            point[:, col] += drive.real
            point[:, col+1] += drive.imag
        if initial_only:
            break
    if not np.isfinite(rows).all():
        raise ValueError("nonfinite CUDA pump drive or frequency")
    return rows


def schedule(project, *, initial_only=False):
    """Inspect a bounded schedule on the host. The device solver builds it in chunks."""
    project = project.as_path()
    count = 1 if initial_only else project.sampling.steps
    return path_rows(project, 0, count, path_slots(project.program), initial_only=initial_only)
