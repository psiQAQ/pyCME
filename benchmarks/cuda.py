"""Synchronized, host-to-host Windows CPU and optional CuPy benchmarks.

Run each subcommand in a fresh single-threaded interpreter. The FFT microbenchmark
requires cuFFT from the development toolkit. The application kernel does not.
No trajectories or per-seed outputs are written.
"""

import argparse
import json
import os
from statistics import mean, median, stdev
from time import perf_counter_ns
import tracemalloc

import numpy as np
from scipy.fft import fft, get_workers

from benchmarks.cpu import synthetic
from pycme import Project, cuda, kerr_fft, rhs, solve, run_project
from pycme.fourier import fft_length
from pycme.project import CENTER_NOISE, LEGACY_NOISE
from pycme.version import host_info


def noise_option(parser):
    parser.add_argument("--legacy", dest="algorithm", action="store_const",
                        const=LEGACY_NOISE, default=CENTER_NOISE,
                        help="Reproduce the earlier ascending-order noise assignment")


def benchmark_environment(*, require_single_thread=True):
    threads = {k: os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")}
    if require_single_thread and (set(threads.values()) != {"1"} or get_workers() != 1):
        raise SystemExit("Set OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS to 1")
    system, processor, _ = host_info()
    return dict(pid=os.getpid(), os=system, processor=processor,
                dtype="complex128", threads=threads, fft_workers=get_workers(),
                logical_cpus=os.cpu_count())


def process_memory(pid=None):
    """Read a live Windows process. Peak working sets need not occur together."""
    from ctypes import Structure, byref, c_size_t, c_uint32, c_void_p, sizeof, windll

    class Counters(Structure):
        _fields_ = [("cb", c_uint32), ("PageFaultCount", c_uint32),
                    ("PeakWorkingSetSize", c_size_t), ("WorkingSetSize", c_size_t),
                    ("quotas_and_pagefile", c_size_t * 6)]

    values = Counters()
    values.cb = sizeof(values)
    if pid is None:
        handle = c_void_p(-1)
    else:
        open_process = windll.kernel32.OpenProcess
        open_process.restype = c_void_p
        handle = c_void_p(open_process(0x0400 | 0x0010, False, pid))  # query and read
        if not handle:
            raise OSError(f"Cannot open benchmark worker {pid}")
    try:
        if not windll.psapi.GetProcessMemoryInfo(handle, byref(values), sizeof(values)):
            raise OSError("Cannot read process memory counters")
    finally:
        if pid is not None:
            windll.kernel32.CloseHandle(handle)
    return dict(rss_bytes=values.WorkingSetSize, peak_rss_bytes=values.PeakWorkingSetSize)


def timed(call, *, count=1, repeats=3, sync=None, validate=None):
    """Wall time per call, not including validation or output formatting."""
    def elapsed(repetitions=count):
        if sync:
            sync()
        start = perf_counter_ns()
        for _ in range(repetitions):
            result = call()
        if sync:
            sync()
        duration = (perf_counter_ns()-start)/repetitions/1e6
        if validate:
            validate(result)
        return duration, result

    first, _ = elapsed(1)
    warmup, _ = elapsed()
    samples = [elapsed()[0] for _ in range(repeats-1)]
    while True:
        duration, result = elapsed()
        samples.append(duration)
        cv = stdev(samples)/mean(samples)
        if len(samples) >= 7 or cv <= .05:
            break
    return result, dict(first_ms=first, warmup_ms=warmup, samples_ms=samples, cv=cv,
                        median_ms=median(samples), mean_ms=mean(samples), stdev_ms=stdev(samples),
                        range_ms=[min(samples), max(samples)], calls_per_sample=count)


def check_run(result, project, steps):
    if result.status != "completed" or (steps is not None and result.steps != steps):
        raise AssertionError(f"Incomplete trajectory: {result.status}, {result.steps} steps")
    if result.amplitudes.shape != (len(project.time_s), len(project.initial)):
        raise AssertionError("Incomplete output grid")
    if not np.array_equal(result.time, project.time_s):
        raise AssertionError("Unexpected output times")
    if not np.array_equal(result.amplitudes[0], project.initial):
        raise AssertionError("Unexpected initial state")


def run_set(projects, backend, *, measure=True):
    """Time consecutive, independent single-project launches on the requested device."""
    projects = [p.as_path() for p in projects]
    if not projects:
        raise ValueError("Expected at least one project")

    def launch():
        return [run_project(p, backend=backend) for p in projects]

    def verify(results):
        for p, r in zip(projects, results, strict=True):
            check_run(r, p, p.sampling.steps)
            if (r.steps <= 0 or r.runtime["backend"] != backend
                    or r.amplitudes.dtype != np.complex128 or not np.isfinite(r.amplitudes).all()):
                raise ValueError("Invalid run, backend or precision")

    if measure:
        return timed(launch, validate=verify)
    results = launch()
    verify(results)
    return results, None


def trajectory_memory(p, cp, steps):
    """Measure device use on one independent synthetic trajectory."""
    from pycme.cuda_plan import device_bytes

    n = len(p.initial)
    buffers = device_bytes(n, len(p.time_s)-1, n, (steps, 11))
    free, total = cp.cuda.runtime.memGetInfo()
    deltas = []

    def measure(done, frames):
        deltas.append(free - cp.cuda.runtime.memGetInfo()[0])

    tracemalloc.start()
    try:
        result = cuda.run(p, progress=measure)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if not deltas:
        raise AssertionError("Memory trial returned no synchronized samples")
    check_run(result, p, steps)
    return dict(**process_memory(), vram_total_bytes=total, vram_free_before_bytes=free,
                max_device_delta_bytes=max(deltas), device_buffers_bytes=buffers,
                gpu_host_peak_traced_bytes=peak, output_bytes=result.amplitudes.nbytes)


def field_errors(x, y):
    if x.shape != y.shape or x.dtype != y.dtype or x.dtype != np.complex128:
        raise AssertionError("Shape or precision differs")
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise AssertionError("Non-finite field")
    diff = x - y
    norm = np.linalg.norm(y, axis=-1)
    absolute = np.max(np.abs(diff), axis=-1)
    if np.any((norm == 0) & (absolute > 1e-12)):
        raise AssertionError("Absolute limit exceeded for zero reference")
    rel = np.divide(np.linalg.norm(diff, axis=-1), norm,
                    out=np.zeros_like(norm), where=norm != 0)
    if not np.isfinite(rel).all():
        raise AssertionError("Non-finite field error")
    return float(np.max(absolute)), rel


def compare(x, y, limit):
    absolute, rel = field_errors(x, y)
    if not np.all(rel <= limit):
        raise AssertionError(f"Relative L2 limit exceeded: {np.max(rel)}")
    if y.ndim == 1 and absolute > 1e-12*max(1., np.max(np.abs(y))):
        raise AssertionError("Operator absolute limit exceeded")
    return dict(max_abs=absolute, max_relative_l2=float(np.max(rel)))


def fft_trials(cp, array):
    stream = cp.cuda.get_current_stream()
    on_gpu = cp.asarray(array, blocking=True)
    cpu, host = timed(lambda: fft(array), count=256, repeats=10)
    end, transfer = timed(lambda: cp.fft.fft(cp.asarray(array, blocking=True)).get(),
                          count=128, repeats=10, sync=stream.synchronize)
    device, resident = timed(lambda: cp.fft.fft(on_gpu), count=256, repeats=10,
                             sync=stream.synchronize)
    events = []
    for _ in range(10):
        begin, finish = cp.cuda.Event(), cp.cuda.Event()
        begin.record()
        for _ in range(256):
            last = cp.fft.fft(on_gpu)
        finish.record()
        finish.synchronize()
        events.append(cp.cuda.get_elapsed_time(begin, finish)/256)
    checks = [compare(a, cpu, 1e-11) for a in (end, device.get(), last.get())]
    checks.append(compare(cp.fft.ifft(device).get(), array, 1e-11))
    return dict(cpu=host, cuda_host=transfer, cuda_resident=resident, stream_ms=events,
                checks=checks, cufft=cp.cuda.cufft.getVersion())


def synthetic_trial(n):
    model, state, grid, _ = synthetic(n)
    p = Project(model, state, grid, method="RK4", step=1/32).as_path()
    def validate(result):
        check_run(result, p, 32)

    cpu, ct = timed(p.run, validate=validate)
    cpu_memory = process_memory()
    actual, gt = timed(lambda: cuda.run(p), validate=validate)
    import cupy as cp

    reference = solve(model, state, grid, rtol=1e-12, atol=1e-13)
    if reference.status != "completed":
        raise AssertionError("DOP853 check incomplete")
    for r in (actual, cpu):
        np.testing.assert_array_equal(r.time, reference.time)
    check = compare(actual.amplitudes, cpu.amplitudes, 1e-8)
    for name, r in (("cpu", cpu), ("cuda", actual)):
        error = np.linalg.norm(r.amplitudes-reference.amplitudes, axis=1).max()
        if not error <= 1e-8:
            raise AssertionError("Reference tolerance exceeded")
        check[name+"_vs_dop853_abs_l2"] = float(error)
    tracemalloc.start()
    try:
        memory_result = p.run()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    validate(memory_result)
    data = dict(n=n, m=fft_length(None, 2*n-1), steps=32, backend=dict(actual.runtime),
                samples=len(grid), solver=dict(p.solver), cpu_parent_memory=cpu_memory,
                cpu_step_s=[cpu.min_step, cpu.max_step], cuda_step_s=[actual.min_step, actual.max_step],
                trajectory=dict(cpu=ct, cuda_host=gt, checks=check),
                memory=dict(cpu_peak_traced_bytes=peak, **trajectory_memory(p, cp, 32)))
    operators = {"rhs": lambda: rhs(0, state, model), "kerr": lambda: kerr_fft(model.mu, state)}
    for op, call in operators.items():
        y, baseline = timed(call, count=40)
        x, gpu = timed(lambda: cuda.evaluate(p, op), count=8)
        data[op] = dict(cpu=baseline, cuda_host=gpu, checks=compare(x, y, 1e-11))
    padded = np.zeros(data["m"], dtype=np.complex128)
    padded[model.mu % data["m"]] = state
    data["fft_n"] = fft_trials(cp, state)
    data["fft_m"] = fft_trials(cp, padded)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modes", choices=(33, 257, 1025), type=int, required=True)
    args = parser.parse_args()
    environment = benchmark_environment()
    result = synthetic_trial(args.modes)
    result.update(device=0, **environment)
    print(json.dumps(result, allow_nan=False), flush=True)
