"""CPU complex128 kernel and trajectory benchmark, one fresh process per size."""

from itertools import product
import json
import os
from statistics import median
import subprocess
import sys
from time import perf_counter_ns
import tracemalloc

import numpy as np
from scipy.fft import fft, get_workers

from pycme import CME, kerr_fft, rhs, solve
from pycme.version import host_info, runtime_info


def timing(operation, batch):
    def elapsed(count):
        start = perf_counter_ns()
        for _ in range(count):
            operation()
        return (perf_counter_ns() - start) / (count * 1e6)

    first = elapsed(1)
    elapsed(batch)
    repeats = [elapsed(batch) for _ in range(3)]
    return dict(first_ms=first, samples_ms=repeats, median_ms=median(repeats),
                range_ms=[min(repeats), max(repeats)], batch=batch)


def synthetic(n):
    mu = np.arange(n) - n//2
    sparse = {-2: .02j, 0: .1, 1: .013 - .007j}
    state = np.array([sparse.get(int(k), 0j) for k in mu], np.complex128)
    model = CME(mu=mu, omega0=1e6, d1=10, kappa0=.2, kappa_ex=.2, g0=.8, detuning=.6)
    grid = np.linspace(0, 1, 33)
    return model, state, grid, sparse


def run(n):
    model, state, grid, sparse = synthetic(n)
    mu = model.mu

    def trajectory():
        return solve(model, state, grid, method="RK4", step=1/32)

    timings = dict(fft=timing(lambda: fft(state), 100),
                   kerr=timing(lambda: kerr_fft(mu, state), 30),
                   rhs=timing(lambda: rhs(0, state, model), 30),
                   trajectory=timing(trajectory, 1))
    tracemalloc.start()
    actual = trajectory()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    reference = solve(model, state, grid, rtol=1e-12, atol=1e-13)
    if actual.status != "completed" or reference.status != "completed" or actual.steps != 32:
        raise AssertionError("incomplete CPU run")
    np.testing.assert_array_equal(actual.time, reference.time)
    expected = np.zeros_like(state)
    for i, j, k in product(sparse, repeat=3):
        expected[n//2 + i - j + k] += sparse[i]*sparse[j].conjugate()*sparse[k]
    delta = kerr_fft(mu, state) - expected
    relative = np.linalg.norm(delta) / np.linalg.norm(expected)
    err = np.linalg.norm(actual.amplitudes - reference.amplitudes, axis=1).max()
    if not (np.max(np.abs(delta)) <= 1e-12 and relative <= 1e-11 and err <= 1e-8):
        raise AssertionError("reference tolerance exceeded")
    threads = {key: os.getenv(key) for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                               "MKL_NUM_THREADS")}
    threads.update(fft_workers=get_workers(), logical_cpus=os.cpu_count())
    system, processor, _ = host_info()
    return dict(n=n, cpu=processor, os=system, threads=threads,
                pid=os.getpid(), runtime=runtime_info(actual), timings=timings,
                trajectory_peak_traced_bytes=peak, output_bytes=actual.amplitudes.nbytes,
                kerr_max_abs=np.max(np.abs(delta)), kerr_relative_l2=relative,
                max_trajectory_l2=err)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for size in (33, 257, 1025):
            subprocess.run([sys.executable, "-B", "-m", "benchmarks.cpu", str(size)], check=True)
    else:
        print(json.dumps(run(int(sys.argv[1])), allow_nan=False), flush=True)
