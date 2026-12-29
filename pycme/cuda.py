"""NumPy project inputs, CuPy device arrays and a native double-precision RK4 kernel."""

from contextlib import contextmanager
from dataclasses import replace
from enum import IntEnum
import hashlib
import math
import os
from pathlib import Path
import sys
from types import MappingProxyType

import numpy as np
from scipy.linalg import norm

from .fourier import FFT_METHODS, fft_length
from .project import Project
from .cuda_plan import RADICES, device_bytes, field_order, inputs_for_device, schedule, schedule_layout
from .segments import run_segment_group, segment_project
from .solve import Trajectory
from .version import runtime_info


MAX_STORAGE = 1024 * 2**20
MAX_BATCH = 128
STEPS_PER_LAUNCH = 16
SYNC_STEPS = 256


class Operation(IntEnum):
    EVOLVE = 0
    FIELD = 1
    KERR = 2
    RHS = 3


class CudaError(RuntimeError):
    """The explicitly requested CUDA backend is unavailable."""


def _image():
    if getattr(sys, "frozen", False):
        path = Path(sys._MEIPASS) / "pycme_sm89.cubin"
    else:
        path = Path(os.environ.get("PYCME_CUDA_IMAGE", ""))
    if not path.is_file():
        raise CudaError("CUDA component missing. Use the GPU build or set PYCME_CUDA_IMAGE.")
    return path.resolve()


@contextmanager
def _session(expected=None):
    path = _image()
    try:
        import cupy as cp
    except (ImportError, OSError, RuntimeError) as exc:
        raise CudaError(f"Cannot load CuPy and CUDA 12. Check the GPU installation. {exc}") from exc
    try:
        with cp.cuda.Device(0) as device, cp.cuda.Stream(non_blocking=True) as stream:
            arch = "sm_" + device.compute_capability
            if arch != "sm_89":
                raise CudaError(f"CUDA device 0 is {arch}. This build requires sm_89.")
            rt = cp.cuda.runtime
            image = path.read_bytes()
            details = dict(device=rt.getDeviceProperties(0)["name"].decode(), compute=arch,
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
        raise MemoryError(f"CUDA allocation failed. Reduce batch size or output. {exc}") from exc
    except (cp.cuda.runtime.CUDARuntimeError, cp.cuda.driver.CUDADriverError, OSError) as exc:
        raise CudaError(f"CUDA device 0: {exc}") from exc


def info():
    """Probe the device and precompiled module only when explicitly requested."""
    with _session() as (_, _, _, details):
        return details


def _threads(n):
    return (n//64+1)*32


def _kernel_name(n):
    return f"cme_v2_{n}_{math.prod(RADICES[n])}_{_threads(n)}"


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


def _validate_group(projects):
    p = projects[0]
    for q in projects:
        validate(q)
        if (q.model.mu.size != p.model.mu.size or q.solver != p.solver or q.scan != p.scan
                or not np.array_equal(q.time_s, p.time_s)
                or [a for a, _, _ in p.parts] != [a for a, _, _ in q.parts]):
            raise ValueError("CUDA batch requires one common window and integration schedule")
        if p.scan and any(getattr(q.model, k) != getattr(p.model, k)
                          for k in ("detuning", "power", "omega0", "phase", "fixed_x")):
            raise ValueError("CUDA scan requires matching pump parameters")
        if p.scan and q.model.kappa_ex[q.model.pump_index] != p.model.kappa_ex[p.model.pump_index]:
            raise ValueError("CUDA scan requires the same pump coupling")


class _Output:
    """Only verified sample prefixes are visible to callers, including on failure."""

    def __init__(self, project):
        self.project = project
        self.data = np.empty((len(project.time_s), len(project.initial)), np.complex128)
        self.data[0] = project.initial
        self.count = 1
        self.message = ""
        model = project.model
        self.initial = norm(project.initial)
        self.closed = not np.any(model.kappa)
        self.forcing = abs(model.drive)
        if project.scan and not model.fixed_x:
            limit = np.sqrt(model.kappa_ex[model.pump_index])*abs(model.incident_at(project.scan.end_rad_s))
            self.forcing = max(self.forcing, limit)

    def accept(self, stop):
        times = self.project.time_s
        while self.count < stop:
            t = times[self.count]
            bound = self.initial + self.forcing*(t-times[0])
            field = self.data[self.count]
            amplitude = norm(field) if np.isfinite(field).all() else math.inf
            if (not math.isfinite(amplitude) or amplitude > 2*bound
                    or (self.closed and amplitude < self.initial/2)):
                self.message = f"Photon balance or finite check failed at t={t} s"
                break
            self.count += 1

    def result(self, info, rows, steps):
        p = self.project
        low = float(rows[:steps, 0].min()) if steps else 0.
        high = float(rows[:steps, 0].max()) if steps else 0.
        if self.message:
            status, message = "failed", self.message
        elif steps < len(rows):
            status, message = "cancelled", "Stopped at user request"
        else:
            status, message = "completed", ""
        result = Trajectory(p.time_s[:self.count], self.data[:self.count], status, message,
                            steps, low, high, p.to_json())
        runtime = dict(runtime_info(result), backend="cuda", **info)
        return replace(result, runtime=MappingProxyType(runtime))


def _compute(projects, op, cancelled, progress, budget, expected=None):
    p = projects[0]
    n = p.model.mu.size
    m = math.prod(RADICES[n])
    batch = len(projects)
    rows = schedule(p, initial_only=bool(op))
    frames = 1 if op else len(p.time_s)-1
    samples = m if op == Operation.FIELD else n
    required = device_bytes(batch, n, frames, samples, rows.shape)
    with _session(expected) as (cp, module, stream, details):
        available = min(budget, cp.cuda.runtime.memGetInfo()[0])
        if required > available:
            raise MemoryError(f"CUDA buffers require {required} bytes, only {available} allowed. "
                              "Reduce batch size or output count.")
        # Private pool lifetime is one group. Do not flush an embedding application's pool.
        inputs = inputs_for_device(projects, m, rows)
        failed = np.full(batch, len(rows), np.int32)
        pool = cp.cuda.MemoryPool()
        with cp.cuda.using_allocator(pool.malloc):
            buffers = tuple(cp.asarray(a, blocking=True) for a in inputs)
            history = cp.empty((batch, frames, samples), dtype=cp.complex128)
            bad = cp.asarray(failed, blocking=True)
            args = buffers + (history, bad)
            kernel = module.get_function(_kernel_name(n))
            threads = _threads(n)
            ends = np.flatnonzero(rows[:, 1]) + 1
            outputs = [] if op else [_Output(q) for q in projects]
            accepted = [0]*batch
            completed, saved = 0, 1
            mode = tuple(map(np.int32, (frames, rows.shape[1],
                                       p.solver["nonlinear"] == "fft-split", op)))
            while completed < len(rows):
                if not op and cancelled and cancelled():
                    break
                stop = min(len(rows), completed+SYNC_STEPS)
                for step in range(completed, stop, STEPS_PER_LAUNCH):
                    section = np.int32(step), np.int32(min(step+STEPS_PER_LAUNCH, stop))
                    kernel((batch,), (threads,), args+section+mode, stream=stream)
                stream.synchronize()
                completed = stop
                if op:
                    array = history[0, 0].get(stream=stream)
                    if not np.isfinite(array).all():
                        raise FloatingPointError("Non-finite CUDA operator output")
                    return array[field_order(RADICES[n])] if op == Operation.FIELD else array
                bad.get(out=failed, stream=stream)
                for i, output in enumerate(outputs):
                    if output.message:
                        continue
                    steps = min(completed, int(failed[i]))
                    count = int(ends.searchsorted(steps, side="right")) + 1
                    if count > output.count:
                        history[i, output.count-1:count-1].get(
                            out=output.data[output.count:count], stream=stream)
                        output.accept(count)
                    if output.message:
                        accepted[i] = int(ends[output.count-1])
                    else:
                        accepted[i] = steps
                        if failed[i] < completed:
                            output.message = f"Non-finite CUDA RK4 field at step {steps+1}"
                upto = min(out.count for out in outputs)
                if upto > saved and progress:
                    progress(upto, frames+1)
                saved = upto
                if all(out.message for out in outputs):
                    break
            return [out.result(details, rows, steps)
                    for out, steps in zip(outputs, accepted, strict=True)]


def run_group(projects, *, cancelled=None, progress=None, memory_bytes=MAX_STORAGE,
              expected_device=None):
    """Solve independent trajectories. Progress reports the synchronized sample prefix."""
    projects = tuple(projects)
    if not 1 <= len(projects) <= MAX_BATCH:
        raise ValueError(f"CUDA requires 1 to {MAX_BATCH} simultaneous projects")
    if type(memory_bytes) is not int or not 0 < memory_bytes <= MAX_STORAGE:
        raise ValueError("CUDA memory budget must be positive and at most 1 GiB")
    _validate_group(projects)
    # Callback code can edit the caller's project during a synchronized transfer.
    projects = tuple(Project.from_json(p.to_json()) for p in projects)
    if projects[0].protocol is None:
        return _compute(projects, Operation.EVOLVE, cancelled, progress, memory_bytes, expected_device)

    first = projects[0]
    batch, n = len(projects), len(first.initial)
    if batch*len(first.time_s)*n*16 > MAX_STORAGE:
        raise MemoryError("segmented CUDA batch exceeds 1 GiB of host fields")
    # Preflight *every* table and the largest device allocation before segment one.
    for start, end, _ in first.parts:
        _, shape = schedule_layout(first.time_s[start:end+1], None, first.solver["step"])
        required = device_bytes(batch, n, end-start, n, shape)
        if required > memory_bytes:
            raise MemoryError(f"CUDA segment requires {required} bytes, only {memory_bytes} allowed.")

    def evolve(children, *, cancelled, progress):
        nonlocal expected_device
        results = _compute(children, Operation.EVOLVE, cancelled, progress, memory_bytes, expected_device)
        expected_device = results[0].runtime
        return results

    return run_segment_group(projects, evolve, cancelled, progress)


def run(project, **options):
    return run_group([project], **options)[0]


def evaluate(project, operator):
    """Field, de-aliased cubic or complete RHS at the initial time."""
    validate(project)
    if operator not in ("field", "kerr", "rhs"):
        raise ValueError("Expected field, kerr or rhs")
    if project.protocol is not None:
        project = segment_project(project, 0, project.initial)
    return _compute([project], Operation[operator.upper()], None, None, MAX_STORAGE)
