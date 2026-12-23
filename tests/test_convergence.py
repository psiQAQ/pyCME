"""Synthetic fixtures B and B0. SI times are independent of the RK4 step."""

import math

import numpy as np
import pytest

from pycme import CME, solve


def fixture(n, *, conservative=False):
    mu = np.arange(-(n//2), n//2 + 1)
    y = np.zeros(n, complex)
    y[abs(mu) <= 1] = [0.2+0.1j, 1, 0.13-0.12j]
    loss = 0 if conservative else 0.2
    detuning = 0 if conservative else 0.6
    power = 0 if conservative else 0.2 * 6.62607015e-34 * (1000-detuning) / math.tau
    model = CME(mu=mu, omega0=1000, d1=10, d2=0.2, g0=0.8, kappa0=loss,
                kappa_ex=loss, detuning=detuning, power=power)
    return model, y


def trajectory(n, times, *, conservative=False, **options):
    m, a = fixture(n, conservative=conservative)
    result = solve(m, a, times, **options)
    assert result.status == "completed", result.message
    assert np.isfinite(result.amplitudes).all()
    np.testing.assert_array_equal(result.time, times)
    return result.amplitudes


def test_rk4_conserves_photons_in_closed_cavity_under_step_refinement():
    errors = []
    for steps in (20, 40, 80):
        t = np.linspace(0, 1, steps + 1)
        y = trajectory(7, t, conservative=True, method="RK4", step=1/steps)
        photons = np.sum(abs(y)**2, axis=1)
        errors.append(max(abs(photons - photons[0])))
    print("NUM-09 photon errors", np.array(errors))
    assert errors[1] < errors[0]
    assert errors[2] <= 1e-8


def test_rk4_order_and_short_time_trajectory_against_direct_dop853():
    t = np.linspace(0, 1, 81)
    reference = trajectory(7, t, nonlinear="direct", rtol=1e-12, atol=1e-13)
    errors = []
    for steps in (10, 20, 40):
        y = trajectory(7, [0, 1], method="RK4", step=1/steps)
        errors.append(np.linalg.norm(y[-1]-reference[-1]))
    order = np.log2(np.array(errors[:-1])/errors[1:])
    print("NUM-10 L2", np.array(errors), "orders", order)
    assert np.all((3.5 <= order) & (order <= 4.5))
    fine = trajectory(7, t, method="RK4", step=1/80)
    delta = np.linalg.norm(fine - reference, axis=1)
    print("NUM-11 L2 max, final", max(delta), delta[-1])
    assert max(delta) <= 1e-8


def test_physical_bandwidth_converges_independently_of_time_step():
    fields = {n: trajectory(n, [0, 1], rtol=1e-12, atol=1e-13)[-1]
              for n in (3, 7, 15, 31, 63)}
    errors = []
    for n in (3, 7, 15, 31):
        first = (63 - n) // 2
        errors.append(np.linalg.norm(fields[n] - fields[63][first:first+n]))
    print("NUM-12 common-mode terminal L2", np.array(errors))
    assert errors[0] > errors[1] > errors[2]
    assert errors[2] <= 1e-6
    assert errors[3] <= 1e-8


def test_unstable_dispersion_step_is_rejected_before_propagation():
    model = CME(mu=[-2, -1, 0, 1], omega0=1000, d1=100, d2=20, kappa0=0, kappa_ex=0)
    with pytest.raises(ValueError, match="RK4.*-2"):
        solve(model, [1, 0, 0, 0], [0, 1], method="RK4", step=0.1)


def test_rk4_hits_irregular_times_and_records_overflow_as_failure():
    model = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0)
    times = [0, 0.0301, 0.107, 0.203]
    result = solve(model, [1], times, method="RK4", step=0.005)
    np.testing.assert_array_equal(result.time, times)
    np.testing.assert_allclose(result.amplitudes[:, 0], np.exp(-np.array(times)), rtol=0, atol=1e-8)
    nonlinear = CME(mu=[0], omega0=100, d1=10, g0=1, kappa0=0, kappa_ex=0)
    failed = solve(nonlinear, [1e200], times, method="RK4", step=0.001)
    assert failed.status == "failed"
    np.testing.assert_array_equal(failed.time, [0])


@pytest.mark.parametrize("options", [{"step": 0.1}, {"method": "RK4"}, {"method": "RK4", "step": 1, "rtol": 0.01}])
def test_incompatible_integration_controls_are_rejected(options):
    model, a = fixture(7)
    with pytest.raises(ValueError):
        solve(model, a, [0, 1], **options)


def test_rk4_reports_real_step_count_and_lengths_on_regular_and_irregular_grids():
    m, a = fixture(7)
    regular = solve(m, a, np.linspace(0, 1, 81), method="RK4", step=1/80)
    assert regular.steps == 80
    assert regular.min_step == pytest.approx(1/80, rel=1e-13)
    assert regular.max_step == pytest.approx(1/80, rel=1e-13)
    irregular = solve(m, a, [0, .021, .028], method="RK4", step=.01)
    assert irregular.steps == 4
    assert irregular.min_step == pytest.approx(.001)
    assert irregular.max_step == pytest.approx(.01)


def test_finite_but_divergent_kerr_solution_is_not_reported_as_success():
    model = CME(mu=[0], omega0=100, d1=1, kappa0=0, kappa_ex=0, g0=2)
    bad = solve(model, [1], [0, 1], method="RK4", step=1)
    assert bad.status == "failed"
    assert "photon" in bad.message
    np.testing.assert_array_equal(bad.time, [0])
    good = solve(model, [1], [0, 1], method="RK4", step=.01)
    assert good.status == "completed"
    assert abs(good.amplitudes[-1, 0])**2 == pytest.approx(1., abs=1e-8)
