"""Synchronized, host-to-host Windows CPU and optional CuPy benchmarks.

Run each subcommand in a fresh single-threaded interpreter. The FFT microbenchmark
requires cuFFT from the development toolkit. The application kernel does not.
No trajectories or per-seed outputs are written.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from statistics import mean, median, stdev
from time import perf_counter_ns
import tracemalloc

import numpy as np
from scipy.fft import fft, get_workers

from benchmarks.cpu import synthetic
from pycme import Project, cuda, kerr_fft, rhs, solve
from pycme.batch_workers import SolverPool
from pycme.fourier import fft_length
from pycme.jaramillo import fixed_power
from pycme.project import CENTER_NOISE, LEGACY_NOISE
from pycme.solve import _rk4_intervals, _segments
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


def run_set(projects, backend, workers=1, *, measure=True):
    """Return full host fields in seed order. The optional CPU pool lives through all repeats."""
    if not projects or backend not in ("cpu", "cuda") or workers not in (1, 2, 4):
        raise ValueError("Expected projects, cpu or cuda, and 1, 2 or 4 workers")
    if backend == "cuda" and workers != 1:
        raise ValueError("CUDA uses one host process")
    expected = []
    for p in projects:
        step = p.solver.get("step")
        expected.append(None if step is None else sum(
            n for grid in _segments(p.time_s, p.scan) for _, _, n in _rk4_intervals(grid, step)))
    pool = SolverPool(workers, len(projects))

    def solve():
        if backend == "cuda":
            return cuda.run_group(projects)
        if workers == 1:
            return [p.run() for p in projects]
        return pool.run(list(enumerate(projects)), None, None)

    def verify(results):
        for p, r, steps in zip(projects, results, expected, strict=True):
            check_run(r, p, steps)
            if (r.steps <= 0 or r.runtime["backend"] != backend
                    or r.amplitudes.dtype != np.complex128 or not np.isfinite(r.amplitudes).all()):
                raise ValueError("Invalid run, backend or precision")

    try:
        if measure:
            return timed(solve, validate=verify)
        results = solve()
        verify(results)
        return results, None
    finally:
        pool.close()


def trajectory_memory(projects, cp, steps):
    """Sample a separate run while the group still owns its output buffers."""
    from pycme.cuda_plan import inputs_for_device, schedule

    p = projects[0]
    n = len(p.initial)
    state_bytes = 16*len(projects)*(len(p.time_s)-1)*n
    arrays = inputs_for_device(projects, fft_length(None, 2*n-1), schedule(p))
    buffers = state_bytes + sum(a.nbytes for a in arrays) + 4*len(projects)
    del arrays
    free, total = cp.cuda.runtime.memGetInfo()
    deltas = []

    def measure(done, frames):
        deltas.append(free - cp.cuda.runtime.memGetInfo()[0])

    tracemalloc.start()
    try:
        group = cuda.run_group(projects, progress=measure)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if not deltas:
        raise AssertionError("Memory trial returned no synchronized samples")
    for result, project in zip(group, projects, strict=True):
        check_run(result, project, steps)
    return dict(**process_memory(), vram_total_bytes=total, vram_free_before_bytes=free,
                max_device_delta_bytes=max(deltas), device_buffers_bytes=buffers,
                gpu_host_peak_traced_bytes=peak, output_bytes=sum(r.amplitudes.nbytes for r in group))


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
    p = Project(model, state, grid, method="RK4", step=1/32)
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
                memory=dict(cpu_peak_traced_bytes=peak, **trajectory_memory([p], cp, 32)))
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


def cpu_task(request):
    text, steps = request
    project = Project.from_json(text)
    result = project.run()
    check_run(result, project, steps)
    return os.getpid(), result.amplitudes, (result.min_step, result.max_step)


def scan_errors(projects, actual, reference):
    from pycme.observables import cavity_energy, pulse_metrics

    absolute, relative = field_errors(actual, reference)
    peak_changes = []
    energy_errors = []
    power_errors = []
    for p, gpu, cpu in zip(projects, actual[:, -1], reference[:, -1], strict=True):
        a, b = (pulse_metrics(p.model, x, 8192) for x in (gpu, cpu))
        peak_changes.append(a.count != b.count)
        e_gpu, e_cpu = cavity_energy(p.model, np.stack([gpu, cpu]))
        energy_errors.append(abs(e_gpu-e_cpu)/e_cpu)
        power_errors.append(abs(a.peak_w-b.peak_w)/b.peak_w)
    maximum = relative.max(axis=1)
    return dict(max_abs=absolute, max_relative_l2=float(maximum.max()),
                median_relative_l2=float(np.median(maximum)),
                passed_at_1e_minus_6=int((maximum <= 1e-6).sum()), max_last_l2=float(relative[:, -1].max()),
                same_peak_count=len(projects)-int(sum(peak_changes)),
                max_energy_error=float(max(energy_errors)), max_peak_power_error=float(max(power_errors)))


def batch_trial(width, *, scan, algorithm=CENTER_NOISE):
    from examples.fixed_power import make_project

    projects = []
    for seed in range(42, 42+width):
        if scan:
            projects.append(make_project(seed=seed, algorithm=algorithm))
        else:
            p = fixed_power(seed, algorithm=algorithm)
            projects.append(Project(p.model, p.initial, p.time_s[:2], **p.solver))
    steps = 32000 if scan else 1000
    n = projects[0].model.mu.size
    requests = [(p.to_json(), steps) for p in projects]
    data = dict(n=n, m=fft_length(None, 2*n-1), steps=steps, tasks=width,
                seed_start=42, algorithm=algorithm, samples=len(projects[0].time_s),
                solver=dict(projects[0].solver))
    reference = None
    step_ranges = set()
    workers = set()

    def observe_cpu(records):
        if len(records) != width:
            raise AssertionError("Missing CPU result")
        for pid, _, step_range in records:
            if pid != os.getpid():
                workers.add(pid)
            step_ranges.add(step_range)

    # The 32 full ramps use the parallel CPU reference only. Never extrapolate serial cost.
    if not scan or width == 1:
        serial, data["cpu"] = timed(lambda: [cpu_task(request) for request in requests],
                                    validate=observe_cpu)
        reference = np.stack([a for _, a, _ in serial])
    if width >= 4:
        start = perf_counter_ns()
        with ProcessPoolExecutor(max_workers=4) as pool:
            creation = (perf_counter_ns()-start)/1e6
            parallel, measurement = timed(lambda: list(pool.map(cpu_task, requests)),
                                          validate=observe_cpu)
            memory = {pid: process_memory(pid) for pid in sorted(workers)}
        from_pool = np.stack([a for _, a, _ in parallel])
        if reference is None:
            reference = from_pool
        else:
            np.testing.assert_array_equal(from_pool, reference)
        if len(workers) != 4:
            raise AssertionError("Pool did not use four workers")
        data["processes"] = dict(**measurement, workers=sorted(workers), construction_ms=creation,
                                 worker_memory=memory)
    if len(step_ranges) != 1:
        raise AssertionError("Inconsistent CPU step ranges")
    data["cpu_step_s"] = step_ranges.pop()
    data["cpu_parent_memory"] = process_memory()

    def run_gpu():
        group = cuda.run_group([Project.from_json(t) for t, _ in requests])
        for result, project in zip(group, projects, strict=True):
            check_run(result, project, steps)
        return group

    results, data["cuda_host"] = timed(run_gpu)
    data["cuda_step_s"] = [results[0].min_step, results[0].max_step]
    actual = np.stack([r.amplitudes for r in results])
    if scan:
        data["checks"] = scan_errors(projects, actual, reference)
    else:
        off_pump = projects[0].model.mu != 0
        data["checks"] = compare(actual, reference, 1e-8)
        data["side"] = compare(actual[:, -1, off_pump], reference[:, -1, off_pump], 1e-8)
    import cupy as cp

    data.update(backend=dict(results[0].runtime), memory=trajectory_memory(projects, cp, steps))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cases = parser.add_mutually_exclusive_group(required=True)
    cases.add_argument("--modes", choices=(33, 257, 1025), type=int)
    cases.add_argument("--batch", choices=(1, 4, 16, 64), type=int)
    cases.add_argument("--scan", choices=(1, 32), type=int)
    noise_option(parser)
    args = parser.parse_args()
    if args.modes and args.algorithm == LEGACY_NOISE:
        parser.error("--legacy applies only to --batch and --scan")
    environment = benchmark_environment()
    if args.modes:
        result = synthetic_trial(args.modes)
    else:
        result = batch_trial(args.batch or args.scan, scan=args.scan is not None,
                             algorithm=args.algorithm)
    result.update(device=0, **environment)
    print(json.dumps(result, allow_nan=False), flush=True)
