"""NumPy inputs and a double-precision RK4 kernel using the CUDA driver API."""

import atexit
from contextlib import ExitStack, contextmanager
import ctypes
from copy import copy
from dataclasses import replace
from enum import IntEnum
from functools import cache
import hashlib
import math
import os
from pathlib import Path
import sys
from threading import Lock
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

    def __init__(self, message, *, code=None):
        super().__init__(message)
        self.code = code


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


def _check(call, *args):
    """CUDA Python returns a status followed by zero, one or more outputs."""
    try:
        status, *values = call(*args)
    except (OSError, RuntimeError, ImportError) as exc:
        raise CudaError(f"CUDA {call.__name__}: {exc}") from exc
    if status:
        if status.name == "CUDA_ERROR_OUT_OF_MEMORY":
            raise MemoryError("CUDA allocation failed. Check free device memory and the mode window.")
        raise CudaError(f"CUDA {call.__name__}: {status.name}", code=status.name)
    if len(values) == 1:
        return values[0]
    if values:
        return values


_init_lock = Lock()


@cache
def _initialize(driver):
    # On Windows driver 531.79, retrying cuInit after NO_DEVICE can terminate
    # the process. Remember that outcome without retaining exception frames.
    try:
        _check(driver.cuInit, 0)
    except CudaError as error:
        if error.code != "CUDA_ERROR_NO_DEVICE":
            raise
        return str(error)
    return None


def _driver():
    # CPU runs and archive readers must work without NVIDIA software.
    try:
        import cuda.bindings as bindings
        from cuda.bindings import driver
    except (ImportError, OSError, RuntimeError) as exc:
        raise CudaError(f"Cannot load CUDA bindings. Check the GPU installation. {exc}") from exc
    # The GUI and solver can request the first initialization concurrently.
    with _init_lock:
        error = _initialize(driver)
    if error is not None:
        raise CudaError(error, code="CUDA_ERROR_NO_DEVICE")
    return driver, bindings.__version__


def _device(driver, index):
    dev = _check(driver.cuDeviceGet, index)
    attr = driver.CUdevice_attribute
    major = _check(driver.cuDeviceGetAttribute, attr.CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR, dev)
    minor = _check(driver.cuDeviceGetAttribute, attr.CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MINOR, dev)
    name = _check(driver.cuDeviceGetName, 256, dev).split(b"\0", 1)[0].decode()
    return dev, name, f"sm_{major}{minor}"


def devices():
    """List visible devices without opening a context or loading a kernel."""
    from .cuda_plan import ARCHITECTURES

    driver, _ = _driver()
    rows = []
    for index in range(_check(driver.cuDeviceGetCount)):
        _, name, arch = _device(driver, index)
        rows.append(dict(index=index, device=name, compute=arch, supported=arch in ARCHITECTURES))
    return rows


_contexts = {}
_context_lock = Lock()


def _primary_context(driver, dev):
    # Retain once per device. Releasing the last reference after every short
    # simulation would tear down the context each time. Never reset a shared GPU.
    with _context_lock:
        key = int(dev)
        if key not in _contexts:
            _contexts[key] = _check(driver.cuDevicePrimaryCtxRetain, dev)
            atexit.register(_check, driver.cuDevicePrimaryCtxRelease, dev)
        return _contexts[key]


@contextmanager
def _session(index, expected=None):
    if type(index) is not int or index < 0:
        raise ValueError("CUDA device must be a non-negative integer")
    driver, version = _driver()
    count = _check(driver.cuDeviceGetCount)
    if index >= count:
        raise CudaError(f"CUDA device {index} unavailable. Visible device count: {count}.")
    dev, name, arch = _device(driver, index)
    path = image_path(arch)
    try:
        image = path.read_bytes()
    except OSError as exc:
        raise CudaError(f"Cannot read CUDA kernel for device {index}: {exc}") from exc
    if not image:
        raise CudaError(f"Empty CUDA kernel for device {index}.")
    details = dict(device=name, compute=arch, device_index=index, cuda_bindings=version,
                   cuda_driver=str(_check(driver.cuDriverGetVersion)),
                   kernel=hashlib.sha256(image).hexdigest())
    if expected is not None:
        changed = [key for key, value in details.items() if expected.get(key) != value]
        if changed:
            raise CudaError("CUDA runtime changed: " + ", ".join(changed))
    with ExitStack() as cleanup:
        _check(driver.cuCtxPushCurrent, _primary_context(driver, dev))
        cleanup.callback(_check, driver.cuCtxPopCurrent)
        # Load the exact bytes recorded above, including from Unicode paths.
        module = _check(driver.cuModuleLoadData, image)
        cleanup.callback(_check, driver.cuModuleUnload, module)
        kernels = {}
        for modes in RADICES:
            kernel = _check(driver.cuModuleGetFunction, module, _kernel_name(modes).encode())
            attr = driver.CUfunction_attribute.CU_FUNC_ATTRIBUTE_BINARY_VERSION
            target = _check(driver.cuFuncGetAttribute, attr, kernel)
            if f"sm_{target}" != arch:
                raise CudaError(f"CUDA image for N={modes} targets sm_{target}, expected {arch}.")
            kernels[modes] = kernel
        yield driver, kernels, details


def info(device=0):
    """Probe the device and precompiled module only when explicitly requested."""
    with _session(device) as (_, _, details):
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
    with _session(device, expected) as (driver, kernels, info), ExitStack() as memory:
        free, _ = _check(driver.cuMemGetInfo)
        available = min(budget, free)
        if required > available:
            raise MemoryError(f"CUDA buffers require {required} bytes, only {available} allowed.")

        def allocate(size_bytes):
            address = _check(driver.cuMemAlloc, size_bytes)
            memory.callback(_check, driver.cuMemFree, address)
            return address

        def upload(address, data):
            data = np.ascontiguousarray(data)
            _check(driver.cuMemcpyHtoD, address, data.ctypes.data, data.nbytes)

        def download(address, shape, dtype=np.complex128):
            out = np.empty(shape, dtype=dtype)
            _check(driver.cuMemcpyDtoH, out.ctypes.data, address, out.nbytes)
            return out

        inputs = inputs_for_device(project, m, np.empty((chunk, width)))
        pointers = tuple(allocate(x.nbytes) for x in inputs)
        state, table = pointers[0], pointers[-1]
        # The pump schedule is filled chunk by chunk below.
        for address, data in zip(pointers[:-1], inputs[:-1]):
            upload(address, data)
        history = allocate(frames*size*16)
        bad = allocate(4)
        # Blocking streams respect the ordering of synchronous host copies.
        stream = _check(driver.cuStreamCreate, 0)
        memory.callback(_check, driver.cuStreamDestroy, stream)
        memory.callback(_check, driver.cuStreamSynchronize, stream)
        kernel = kernels[n]
        mode = (frames, width, int(project.solver["nonlinear"] == "fft-split"), int(op))
        types = (None,)*8 + (ctypes.c_int,)*6
        while completed < steps:
            if cancelled and cancelled():
                status, reason = "cancelled", "Stopped at user request"
                break
            end = min(steps, completed+chunk)
            rows = path_rows(project, completed, end, slots, initial_only=bool(op))
            upload(table, rows)
            upload(bad, np.array([len(rows)], dtype=np.int32))
            for first in range(0, len(rows), STEPS_PER_LAUNCH):
                stop = min(first+STEPS_PER_LAUNCH, len(rows))
                args = pointers + (history, bad, first, stop) + mode
                _check(driver.cuLaunchKernel, kernel, 1, 1, 1, _threads(n), 1, 1,
                       0, stream, (args, types), 0)
            _check(driver.cuStreamSynchronize, stream)
            if op:
                output = download(history, size)
                if not np.isfinite(output).all():
                    raise FloatingPointError("Non-finite CUDA operator output")
                return output[field_order(RADICES[n])] if op == Operation.FIELD else output
            failure = int(download(bad, 1, np.int32)[0])
            # The kernel reports the first failing step within the chunk.
            # Deliver its valid prefix only. A stop in a progress callback
            # also leaves the terminal field at the last delivered sample.
            valid_end = completed + failure
            count = valid_end//grid.every - completed//grid.every
            try:
                if count:
                    block = download(history, (count, size))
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
                    candidate = download(state, n)
                    sink.check(end*grid.step, candidate)
                    field, completed = candidate, end
            except FloatingPointError as exc:
                status, reason = "failed", str(exc)
                break
    result = sink.result(completed*grid.step, field, completed, grid.step, grid.step,
                         status, reason)
    runtime = dict(runtime_info(result), backend="cuda", **info)
    return replace(result, project_json=snapshot, runtime=MappingProxyType(runtime))
