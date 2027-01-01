"""Validate CUDA launch inputs against the CPU integrator without a device."""

from dataclasses import replace

import numpy as np
import pytest

from pycme import Project, Scan
from pycme.cuda_plan import schedule
from pycme.jaramillo import fixed_power


def test_every_stage_and_remainder_matches_the_scalar_protocol():
    base = fixed_power()
    model = replace(base.model, detuning=-1e8, phase=.73)
    scan = Scan(start_s=2.01e-10, stop_s=4.382e-10, end_rad_s=9e8)
    p = Project(model, base.initial, np.linspace(0, 6e-10, 9), scan=scan, **base.solver)
    rows = schedule(p)
    expected = []
    for step in range(240):
        for stage in (0, .5, 1):
            t = (step+stage)*p.solver["step"]
            d = p.detuning_at(t)
            drive = np.sqrt(model.kappa_ex[model.pump_index])*model.incident_at(d)
            expected.append([d, drive.real, drive.imag])
    np.testing.assert_array_equal(rows[:, 0], p.solver["step"])
    np.testing.assert_allclose(rows[:, 2:], np.array(expected).reshape(-1, 9), rtol=2e-14)
    np.testing.assert_array_equal(np.flatnonzero(rows[:, 1])+1, np.arange(30, 241, 30))
    np.testing.assert_array_equal(rows[rows[:, 1] > 0, 1], np.arange(1, len(p.time_s)))


def test_preflight_bounds_schedule_before_allocation():
    p = fixed_power(step=1e-14)
    with pytest.raises(MemoryError, match="schedule"):
        schedule(p)
    from pycme.cuda_plan import path_rows
    standard = fixed_power().as_path()
    assert standard.sampling.steps == 800000
    end = path_rows(standard, 798000, 800000, ())
    assert end.shape == (2000, 11)
    np.testing.assert_array_equal(end[:, 0], 2.5e-12)
    assert end[-1, 1] == 2


def test_cpu_benchmark_counts_steps_independently_of_cuda_table_budget(monkeypatch):
    from benchmarks.cuda import run_set
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, samples=3, step=.006, stop=.013, finish=.02)
    monkeypatch.setattr("pycme.cuda_plan.MAX_SCHEDULE", 1)
    with pytest.raises(MemoryError, match="schedule"):
        schedule(p)
    results, _ = run_set([p], "cpu", measure=False)
    # The unsampled turn does not split an integral step.
    assert results[0].steps == 3


def test_mode_window_convergence_series():
    from pycme.cuda_plan import RADICES
    from scipy.fft import next_fast_len
    import math

    for n in (65, 97, 101, 129, 193, 257, 321, 385, 513, 769, 1025, 1281):
        assert math.prod(RADICES[n]) == next_fast_len(2*n-1)


def test_mode_cost_comparison_changes_only_the_window():
    from benchmarks.mode_cost import trial
    from pycme.project import CENTER_NOISE, LEGACY_NOISE
    from pycme.cuda import validate
    from pycme.cuda_plan import RADICES

    small = trial(7, 42)
    assert small.time_s.size == 33
    assert small.perturbation.algorithm == CENTER_NOISE
    legacy = trial(7, 42, algorithm=LEGACY_NOISE)
    assert not np.array_equal(small.initial, legacy.initial)
    np.testing.assert_array_equal(legacy.initial, trial(33, 42, algorithm=LEGACY_NOISE).initial[13:20])
    assert not np.array_equal(small.initial, trial(7, 43).initial)
    for n in RADICES:
        p = trial(n, 42)
        validate(p)
        assert p.scan == small.scan and p.solver == small.solver
        np.testing.assert_array_equal(p.time_s, small.time_s)
        np.testing.assert_array_equal(p.initial[abs(p.model.mu) <= 3], small.initial)
        assert not np.any(p.initial[abs(p.model.mu) > 3])
        assert schedule(p).shape == (16384, 11)
    assert schedule(trial(1025, 42, steps=8192)).shape == (8192, 11)
    with pytest.raises(ValueError, match="linearly unstable"):
        trial(1281, 42, steps=8192)


@pytest.mark.parametrize("operation", ["run", "field", "rhs"])
@pytest.mark.parametrize("scan", [False, True])
def test_preflight_counts_the_exact_buffers_used_by_each_cuda_call(operation, scan):
    from math import prod
    from pycme.cuda_plan import RADICES, device_bytes, inputs_for_device
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, samples=3, step=.006, stop=.013, finish=.02)
    if not scan:
        p = Project(p.model, p.initial, p.time_s, normalized=True, **p.solver)
    n = len(p.initial)
    m = prod(RADICES[n])
    p = p.as_path()
    rows = schedule(p, initial_only=operation != "run")
    frames = int(np.ceil(p.sampling.steps/p.sampling.every)) if operation == "run" else 1
    samples = m if operation == "field" else n
    arrays = inputs_for_device(p, m, rows)
    history = np.empty((frames, samples), np.complex128)
    failed = np.empty(1, np.int32)
    assert device_bytes(n, frames, samples, rows.shape) == sum(
        a.nbytes for a in (*arrays, history, failed))
