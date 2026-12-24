import numpy as np
import pytest


def test_paper_power_and_noise_are_in_si_not_normalized_units():
    from pycme.jaramillo import fixed_power

    p = fixed_power(42)
    m = p.model
    assert m.mu.size == 513
    np.testing.assert_allclose(m.kappa, 727720000, rtol=1e-12)
    assert m.d2 == pytest.approx(13457450.171834908, rel=1e-12)
    assert m.power == .18
    assert p.perturbation.rms == pytest.approx(5.875804113031833e-6, rel=1e-12, abs=0)
    assert 8*m.g0*abs(m.drive)**2/m.kappa[0]**3 == pytest.approx(18.9051974370268, rel=1e-12)
    assert 2*p.detuning_at(1.3e-6)/m.kappa[0] == pytest.approx(12.42, rel=1e-12)
    assert p.time_s[-1] == 2e-6
    assert p.time_s[520] == p.scan.stop_s
    np.testing.assert_array_equal(fixed_power(42, radius=384).initial[128:-128], p.initial)
    np.testing.assert_array_equal(fixed_power(42, end=10.).initial, p.initial)
    assert not np.array_equal(fixed_power(43).initial, p.initial)


@pytest.mark.parametrize("delta,x", [(0, 6.3), (0, 10.5), (4.8, 6.3), (4.8, 10.5)])
@pytest.mark.parametrize("node_in_grid", [True, False])
def test_exact_node_and_piecewise_linear_drive(delta, x, node_in_grid):
    from dataclasses import replace
    from pycme import Project
    from pycme.jaramillo import prepare, jump
    from pycme.observables import hold_statistics

    p = prepare(radius=2)
    node = p.time_s[-1]
    # Check a linear cavity on a deliberately non-commensurate grid.
    requested = np.linspace(0, 2e-6, 21 if node_in_grid else 22)
    times = np.append(requested[requested < node], node)
    before = Project(replace(p.model, g0=0), p.initial, times, method="DOP853",
                     rtol=1e-11, atol=1e-13)
    start = before.run()
    after = jump(before, start, delta, x, times=requested[requested > node])
    assert after.model.phase == before.model.phase
    np.testing.assert_array_equal(after.initial, start.amplitudes[-1])
    assert after.time_s[0] == node
    result = after.run()
    assert result.status == "completed"
    assert hold_statistics(after, result, start_s=node).samples == len(after.time_s)

    def analytic(m, a, t):
        rate = -.5*m.kappa-1j*(m.dint+m.detuning)
        b = a*np.exp(t[:, None]*rate)
        b[:, m.pump_index] += m.drive*np.expm1(rate[m.pump_index]*t)/rate[m.pump_index]
        return b

    expected = analytic(before.model, before.initial, before.time_s)
    second = analytic(after.model, expected[-1], after.time_s-node)
    np.testing.assert_allclose(start.amplitudes, expected, rtol=1e-9, atol=1e-8)
    np.testing.assert_allclose(result.amplitudes, second, rtol=1e-9, atol=1e-8)
    assert after.model.detuning == pytest.approx(delta*363860000., rel=1e-12, abs=0)
    assert after.model.power*105.02887465014888/(1-delta/(2*1.67e6)) == pytest.approx(x, rel=1e-12)
    if delta == 0 and x == 6.3:
        assert after.model.power == before.model.power


def test_phase_integral_before_and_after_discontinuous_detuning():
    from pycme import CME, Scan, Project
    from pycme.jaramillo import at_switch, jump

    m = CME(mu=[0], omega0=50., d1=2., kappa0=2., kappa_ex=0., detuning=1.)
    ramp = Scan(start_s=0., stop_s=.5, end_rad_s=2.)
    initial = 1+.5j
    p = Project(m, [initial], [0., .25, .5], scan=ramp, rtol=1e-11, atol=1e-13)
    before = p.run()
    with pytest.raises(ValueError, match="resonator"):
        jump(p, before, 4.8, 10.5)
    after = at_switch(p, before, detuning=-1., watts=0., times=[.75, 1.]).run()
    t = np.linspace(0., 1., 5)
    phase = np.where(t <= .5, t+t*t, .75-(t-.5))
    measured = np.r_[before.amplitudes[:-1, 0], after.amplitudes[:, 0]]
    np.testing.assert_allclose(measured, initial*np.exp(-t-1j*phase), atol=1e-8, rtol=0)
