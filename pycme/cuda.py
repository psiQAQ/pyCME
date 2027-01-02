"""NumPy project inputs, CuPy device arrays and a native double-precision RK4 kernel."""

from contextlib import contextmanager
from copy import copy
from dataclasses import replace
from enum import IntEnum
import hashlib
import math
import os
from pathlib import Path
import sys
from types import MappingProxyType

import numpy as np

from .fourier import FFT_METHODS, fft_length
from .project import Project
from .cuda_plan import RADICES, device_bytes, field_order, inputs_for_device, path_slots, path_rows
from .solve import SampleSink
from .version import runtime_info


MAX_STORAGE = 1024 * 2**20
STEPS_PER_LAUNCH = 16


class Operation(IntEnum):
    EVOLVE = 0
    FIELD = 1
    KERR = 2
    RHS = 3


class CudaError(RuntimeError):
    """The explicitly requested CUDA backend is unavailable."""


def image_path(arch):
    from .cuda_plan import ARCHITECTURES, image_name

    if arch not in ARCHITECTURES:
        raise CudaError(f"Unsupported CUDA architecture {arch}. Expected one of {ARCHITECTURES}.")
    name = image_name(arch)
    if getattr(sys, "frozen", False):
        path = Path(sys._MEIPASS) / name
    elif "PYCME_CUDA_IMAGE" in os.environ:
        path = Path(os.environ["PYCME_CUDA_IMAGE"])
        if not os.environ["PYCME_CUDA_IMAGE"]:
            raise CudaError("Empty PYCME_CUDA_IMAGE.")
        if path.is_dir():
            path /= name
    else:
        root = Path(__file__).resolve().parents[1]
        paths = [root / folder / name for folder in
                 (".venv/cme-device", "build/gpu/paths-sm89")]
        path = next((p for p in paths if p.is_file()), paths[0])
    if not path.is_file():
        raise CudaError(f"CUDA component missing for {arch}: {path}. "
                        "Check the extracted files or set PYCME_CUDA_IMAGE in a source build.")
    return path.resolve()


def _cupy():
    try:
        import cupy as cp
        return cp
    except (ImportError, OSError, RuntimeError) as exc:
        raise CudaError(f"Cannot load CuPy and CUDA 12. Check the GPU installation. {exc}") from exc


def devices():
    """Enumerate visible GPUs without loading a kernel or changing the selected device."""
    from .cuda_plan import ARCHITECTURES

    cp = _cupy()
    rt = cp.cuda.runtime
    rows = []
    try:
        for index in range(rt.getDeviceCount()):
            props = rt.getDeviceProperties(index)
            arch = f"sm_{props['major']}{props['minor']}"
            rows.append(dict(index=index, device=props["name"].decode(),
                             compute=arch, supported=arch in ARCHITECTURES))
    except rt.CUDARuntimeError as exc:
        raise CudaError(f"Cannot enumerate CUDA devices: {exc}") from exc
    return rows


@contextmanager
def _session(index, expected=None):
    if type(index) is not int or index < 0:
        raise ValueError("CUDA device must be a non-negative integer")
    cp = _cupy()
    try:
        with cp.cuda.Device(index) as device, cp.cuda.Stream(non_blocking=True) as stream:
            arch = "sm_" + device.compute_capability
            path = image_path(arch)
            rt = cp.cuda.runtime
            image = path.read_bytes()
            details = dict(device=rt.getDeviceProperties(index)["name"].decode(), compute=arch,
                           device_index=index,
                           cuda_driver=str(rt.driverGetVersion()), cupy=cp.__version__,
                           cuda_runtime=str(rt.runtimeGetVersion()),
                           kernel=hashlib.sha256(image).hexdigest())
            if expected is not None:
                changed = [key for key, value in details.items() if expected.get(key) != value]
                if changed:
                    raise CudaError("CUDA runtime changed: " + ", ".join(changed))
            # The driver filename API cannot open all Unicode paths on Windows.
            # Load the same bytes as recorded in provenance, including after a rebuild.
            module = cp.cuda.function.Module()
            module.load(image)
            # Probe the actual binary before creating a manifest or starting a job.
            for modes in RADICES:
                try:
                    module.get_function(_kernel_name(modes))
                except cp.cuda.driver.CUDADriverError as exc:
                    raise CudaError(f"CUDA image lacks N={modes}. Rebuild the GPU component.") from exc
            yield cp, module, stream, details
            stream.synchronize()
    except cp.cuda.memory.OutOfMemoryError as exc:
        raise MemoryError(f"CUDA allocation failed. Check free device memory and the selected mode window. {exc}") from exc
    except (cp.cuda.runtime.CUDARuntimeError, cp.cuda.driver.CUDADriverError, OSError) as exc:
        raise CudaError(f"CUDA device {index}: {exc}") from exc


def info(device=0):
    """Probe the device and precompiled module only when explicitly requested."""
    with _session(device) as (_, _, _, details):
        return details


def _threads(n):
    return (n//64+1)*32


def _kernel_name(n):
    return f"cme_v3_{n}_{math.prod(RADICES[n])}_{_threads(n)}"


def validate(project):
    if not isinstance(project, Project):
        raise TypeError("CUDA requires a Project")
    n = project.model.mu.size
    if project.solver["method"] != "RK4" or project.solver["nonlinear"] not in FFT_METHODS:
        raise ValueError("CUDA requires RK4 and fft or fft-split. Select CPU for other solvers.")
    if n not in RADICES or project.model.pump_index != n//2:
        raise ValueError(f"CUDA requires centered modes, N in {tuple(RADICES)}")
    if math.prod(RADICES[n]) != fft_length(None, 2*n-1):
        raise CudaError("The CUDA image and CPU default de-aliasing lengths disagree")


def run(project, *, device=0, cancelled=None, progress=None, memory_bytes=MAX_STORAGE,
        expected_device=None, retain=True, observe=None):
    validate(project)
    return _run_path(project.as_path().resolve_phases(), Operation.EVOLVE, cancelled, progress,
                     memory_bytes, expected_device, retain, observe, device)


def evaluate(project, operator, *, device=0):
    """Field, de-aliased cubic or complete RHS at the initial time."""
    validate(project)
    if operator not in ("field", "kerr", "rhs"):
        raise ValueError("Expected field, kerr or rhs")
    return _run_path(project.as_path().resolve_phases(), Operation[operator.upper()], None, None,
                     MAX_STORAGE, None, False, None, device)


def _run_path(project, op, cancelled, progress, budget, expected, retain, observe, device):
    """One project, bounded drive/observation buffers, one continuous GPU state."""
    project = copy(project)
    if type(budget) is not int or not 0 < budget <= MAX_STORAGE:
        raise ValueError("CUDA memory budget must be positive and at most 1 GiB")
    n = len(project.initial)
    m = math.prod(RADICES[n])
    grid = project.sampling
    slots = path_slots(project.program)
    width = 5+12*len(slots) if slots else 11
    steps = 1 if op else grid.steps
    chunk = min(max(steps, 1), 4096, max(1, (8*2**20)//(width*8)))
    frames = 1 if op else max(1, math.ceil(chunk/grid.every))
    size = m if op == Operation.FIELD else n
    required = device_bytes(n, frames, size, (chunk, width))
    snapshot = project.to_json()
    sink = None if op else SampleSink(project, retain, observe, progress)
    field = project.initial
    completed = 0
    status, reason = "completed", ""
    with _session(device, expected) as (cp, module, stream, info):
        available = min(budget, cp.cuda.runtime.memGetInfo()[0])
        if required > available:
            raise MemoryError(f"CUDA buffers require {required} bytes, only {available} allowed.")
        kernel = module.get_function(_kernel_name(n))
        pool = cp.cuda.MemoryPool()
        with cp.cuda.using_allocator(pool.malloc):
            inputs = inputs_for_device(project, m, np.zeros((chunk, width)))
            state, linear, drive, g0, roots, table = (
                cp.asarray(x, blocking=True) for x in inputs)
            history = cp.empty((frames, size), dtype=cp.complex128)
            bad = cp.empty(1, dtype=cp.int32)
            args = (state, linear, drive, g0, roots, table, history, bad)
            mode = tuple(map(np.int32, (frames, width, project.solver["nonlinear"] == "fft-split", op)))
            while completed < steps:
                if cancelled and cancelled():
                    status, reason = "cancelled", "Stopped at user request"
                    break
                end = min(steps, completed+chunk)
                rows = path_rows(project, completed, end, slots, initial_only=bool(op))
                table[:len(rows)].set(rows, stream=stream)
                bad.set(np.array([len(rows)], dtype=np.int32), stream=stream)
                for first in range(0, len(rows), STEPS_PER_LAUNCH):
                    section = np.int32(first), np.int32(min(first+STEPS_PER_LAUNCH, len(rows)))
                    kernel((1,), (_threads(n),), args+section+mode, stream=stream)
                stream.synchronize()
                if op:
                    output = history[0].get(stream=stream)
                    if not np.isfinite(output).all():
                        raise FloatingPointError("Non-finite CUDA operator output")
                    return output[field_order(RADICES[n])] if op == Operation.FIELD else output
                failure = int(bad.get(stream=stream)[0])
                # The kernel reports the first failing step within the chunk.
                # Deliver its valid prefix only. A stop in a progress callback
                # also leaves the terminal field at the last delivered sample.
                valid_end = completed + failure
                count = valid_end//grid.every - completed//grid.every
                try:
                    if count:
                        block = history[:count].get(stream=stream)
                        for sample in block:
                            step = sink.count*grid.every
                            if not np.isfinite(sample).all():
                                raise FloatingPointError(f"nonfinite CUDA output at step {step}")
                            if step == end:
                                sink.check(end*grid.step, sample)
                            sink.sample(sample)
                            field, completed = sample, step
                            if step < steps and cancelled and cancelled():
                                status, reason = "cancelled", "Stopped at user request"
                                break
                        if status == "cancelled":
                            break
                    if valid_end < end:
                        raise FloatingPointError(f"Non-finite CUDA RK4 field at step {valid_end+1}")
                    if completed < end:
                        candidate = state.get(stream=stream)
                        sink.check(end*grid.step, candidate)
                        field, completed = candidate, end
                except FloatingPointError as exc:
                    status, reason = "failed", str(exc)
                    break
    result = sink.result(completed*grid.step, field, completed, grid.step, grid.step,
                         status, reason)
    runtime = dict(runtime_info(result), backend="cuda", **info)
    return replace(result, project_json=snapshot, runtime=MappingProxyType(runtime))
