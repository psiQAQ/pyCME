import cmath
import math

import numpy as np
import pytest

from pycme import CME, rhs, solve


def linear_cavity(drive=0j):
    # kappa_ex = 1, omega_p = 100 rad/s. Match F by independent flux conversion.
    return CME(mu=[0], omega0=103, d1=10, kappa0=1, kappa_ex=1, detuning=3,
               power=abs(drive)**2 * 100 * 6.62607015e-34 / math.tau,
               phase=cmath.phase(drive))


def test_free_decay_complex_solution_at_requested_samples():
    t = np.array([0., 0.001, 0.083, 0.19, 0.5])
    model = linear_cavity()
    np.testing.assert_allclose(rhs(0, [1 + 0.5j], model), [0.5 - 3.5j], rtol=0, atol=1e-12)
    result = solve(model, [1 + 0.5j], t, nonlinear="direct")
    expected = (1 + 0.5j) * np.exp((-1 - 3j) * t)
    assert result.status == "completed"
    np.testing.assert_array_equal(result.time, t)
    assert result.amplitudes.shape == (5, 1)
    assert result.amplitudes.dtype == np.complex128
    np.testing.assert_allclose(result.amplitudes[:, 0], expected, rtol=0, atol=1e-8)


def test_driven_linear_solution_and_steady_state():
    drive = 2 - 0.3j
    model = linear_cavity(drive)
    steady = drive / (1 + 3j)
    t = np.linspace(0, 0.5, 21)
    initial = 1 + 0.5j
    np.testing.assert_allclose(rhs(0, [steady], model), 0, rtol=0, atol=1e-12)
    actual = solve(model, [initial], t, nonlinear="direct")
    assert actual.status == "completed"
    np.testing.assert_array_equal(actual.time, t)
    expected = steady + (initial - steady) * np.exp((-1 - 3j) * t)
    np.testing.assert_allclose(actual.amplitudes[:, 0], expected, rtol=0, atol=1e-8)


def test_lossless_kerr_preserves_photons_and_advances_phase():
    model = CME(mu=[0], omega0=100, d1=10, kappa0=0, kappa_ex=0, g0=0.5)
    t = np.linspace(0, 0.5, 21)
    result = solve(model, [1 + 0.5j], t, nonlinear="direct")
    assert result.status == "completed"
    np.testing.assert_array_equal(result.time, t)
    a = result.amplitudes[:, 0]
    expected = (1 + 0.5j) * np.exp(0.625j * t)
    np.testing.assert_allclose(a, expected, rtol=0, atol=1e-8)
    np.testing.assert_allclose(np.angle(a / expected), 0, rtol=0, atol=1e-8)
    np.testing.assert_allclose(abs(a)**2, 1.25, rtol=0, atol=1e-8)


@pytest.mark.parametrize("times", [[], [0], [0, 0.5, 0.4], [0, 0], [0, np.inf], [[0, 1]]])
def test_invalid_sampling_is_rejected(times):
    with pytest.raises(ValueError, match="times"):
        solve(linear_cavity(), [1], times)


def test_solver_rejects_unknown_methods_and_tolerances_below_double_precision():
    for kwargs in ({"method": "unknown"}, {"rtol": 1e-24}, {"atol": -1}):
        with pytest.raises(ValueError):
            solve(linear_cavity(), [1], [0, 1], **kwargs)


def test_overflow_returns_only_valid_output_and_marks_failure():
    model = CME(mu=[0], omega0=100, d1=1, kappa0=0, kappa_ex=0, g0=1)
    failed = solve(model, [1e200], [0, 1])
    assert failed.status == "failed"
    assert failed.message
    np.testing.assert_array_equal(failed.time, [0.0])
    np.testing.assert_array_equal(failed.amplitudes, [[1e200]])


@pytest.mark.parametrize("state, times", [
    ([1, False], [0, 1]),
    (np.ma.array([1, 55], mask=[False, True]), [0, 1]),
    ([1, 0], np.ma.array([0, 1], mask=[True, False])),
    ([1, 0], [0, True]),
])
def test_missing_or_boolean_values_are_not_physical_samples(state, times):
    cavity = CME(mu=[0, 1], omega0=100, d1=1, kappa0=1, kappa_ex=1)
    with pytest.raises(ValueError):
        solve(cavity, state, times)


@pytest.mark.parametrize("rate,step", [(1e12, 1e-14), (1e9, 1e-12)])
def test_rk4_retains_the_tail_of_a_short_interval_with_nonzero_origin(rate, step):
    m = CME(mu=[0], omega0=1e15, d1=1e12, kappa0=2*rate, kappa_ex=0)
    stop = 1 + 1/rate
    duration = stop - 1
    for t in ([0, duration], [1, stop]):
        result = solve(m, [1], t, method="RK4", step=step)
        assert result.status == "completed"
        assert abs(result.amplitudes[-1, 0] - math.exp(-rate*duration)) < 1e-10


@pytest.mark.parametrize("controls", [{"method":"RK4", "step":.0001}, {"method":"DOP853"}])
def test_cancel_between_outputs_and_in_a_dense_interval_preserves_only_valid_samples(controls):
    times = np.linspace(0, 1, 101)
    progress = []
    result = solve(linear_cavity(), [1], times, **controls,
                   progress=lambda n, total: progress.append((n, total)),
                   cancelled=lambda: len(progress) == 1)
    assert result.status == "cancelled" and result.message
    assert progress == [(2, 101)]
    np.testing.assert_array_equal(result.time, times[:2])
    np.testing.assert_allclose(result.amplitudes[:, 0], np.exp((-1-3j)*times[:2]), atol=1e-9)


def test_cancel_inside_a_long_interval_stops_at_a_step_boundary():
    checks = iter([False]*5 + [True])
    result = solve(linear_cavity(), [1], [0, 1], method="RK4",
                   step=.001, cancelled=lambda: next(checks, True))
    assert result.status == "cancelled" and 0 < result.steps <= 5
    np.testing.assert_array_equal(result.time, [0])


def test_multimode_adaptive_start_does_not_overflow_on_fast_weak_modes():
    rate = 3e6
    model = CME(mu=[-1, 0, 1], omega0=1e15, d1=2e9, kappa0=0, kappa_ex=0,
                g0=rate, detuning=rate, d2=70*rate)
    times = np.array([0., .1, 1., 10.])/rate
    initial = np.array([1e-7, 1., 1e-7])
    run = solve(model, initial, times, rtol=1e-9, atol=1e-10)
    assert run.status == "completed", run.message
    reference = solve(model, initial, times, method="RK4", step=.002/rate, nonlinear="direct")
    assert reference.status == "completed"
    np.testing.assert_allclose(run.amplitudes, reference.amplitudes, rtol=0, atol=1e-8)
