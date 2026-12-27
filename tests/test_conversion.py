"""Conversion in Fig. 2 of Xue et al. (2017), including independent power sums."""

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import Project
from pycme.dark import conversion, cw_levels, efficiency
from pycme.device import calibrate
from pycme.normalized import scales
from pycme.observables import through_power, through_port


@pytest.mark.parametrize("bright", [True, False])
def test_conversion_uses_the_two_complex_levels_and_different_rectangles(bright):
    p = conversion(bright)
    m = p.model
    rate, factor = scales(m)
    assert p.normalized and not p.physical and p.postprocess_eta == 1.
    assert m.d2/(2*rate) == pytest.approx((1 if bright else -1)*.00939337694)
    assert m.detuning/rate == pytest.approx(.1/.0061)
    x = abs(m.drive*factor/rate)**2
    assert x == pytest.approx(46.8072821056)
    low, _, high = cw_levels(.1/.0061, x)
    background, center, width = (low, high, .08) if bright else (high, low, .4)
    u = p.initial*factor
    assert u[m.pump_index] == pytest.approx(background*(1-width)+center*width)
    assert u[m.pump_index+2] == pytest.approx((center-background)*np.sin(2*np.pi*width)/(2*np.pi))
    assert Project.from_json(p.to_json(include_analysis=True)).postprocess_eta == 1.


def test_two_denominators_and_coherent_through_pump_change_with_eta_only():
    p = conversion()
    m = p.model
    rate, factor = scales(m)
    u = np.zeros_like(p.initial)
    u[m.pump_index-1:m.pump_index+2] = [.75j, 2+1j, .5]
    drive = m.drive*factor/rate
    for eta in (.5, 1.):
        q = p.with_analysis_eta(eta)
        v = efficiency(q, u/factor)
        assert q.same_calculation(p)
        assert v.internal == pytest.approx(.8125/5.8125)
        assert v.external == pytest.approx(.8125*(2*eta/abs(drive))**2)
        assert v.residual == pytest.approx(abs(1-2*eta*(2+1j)/drive)**2)
        assert v.pump_db == pytest.approx(10*np.log10(v.residual))
    assert efficiency(p.with_analysis_eta(None), p.initial).external is None
    with pytest.raises(ValueError, match="zero"):
        efficiency(p, np.zeros_like(u))


@pytest.mark.parametrize("frequency", [193.5e12, 210e12])
def test_photon_energy_cancels_for_a_symmetric_comb_but_not_for_a_single_sideband(frequency):
    p = conversion()
    omega = 2*np.pi*frequency
    tr = 1.e-11
    q = calibrate(p, omega0=omega+.1/tr, d1=2*np.pi/tr, kappa_ex=.0122/tr,
                  kappa0=0., g0=2*np.pi*231e-6*hbar*omega/tr**2)
    assert q.model.power == pytest.approx(.6)
    rate, factor = scales(q.model)
    for symmetric in (False, True):
        state = p.initial.copy()
        if not symmetric:
            state[p.model.mu < 0] = 0.
        v = efficiency(p, state)
        actual = state*scales(p.model)[1]/factor
        watts = through_power(q, [0.], actual[None]).comb[0]
        output = through_port(q.model, actual)
        flux = abs(output)**2
        flux[q.model.pump_index] = 0.
        assert np.sum(flux)*hbar*omega/.6 == pytest.approx(v.external)
        correction = np.dot(flux, q.model.mu)*q.model.d1*hbar/.6
        assert watts/.6 == pytest.approx(v.external+correction)
        if symmetric:
            assert abs(correction) < 1e-15
        else:
            assert correction > 1e-5


@pytest.mark.parametrize("bright,bins", [(True, 81), (False, 409)])
def test_sampled_control_uses_explicit_1024_point_midpoint_and_preserves_nyquist(bright, bins):
    p = conversion(bright, sampled=True, modes=513, step=.00125)
    m = p.model
    rate, factor = scales(m)
    low, _, high = cw_levels(m.detuning/rate, abs(m.drive*factor/rate)**2)
    inside, outside = (high, low) if bright else (low, high)
    assert p.initial[m.pump_index]*factor == pytest.approx(outside+(inside-outside)*bins/1024)
    for mu in (1, 27, 100, 256):
        expected = (inside-outside)*np.sin(np.pi*mu*bins/1024)/(1024*np.sin(np.pi*mu/1024))
        assert p.initial[m.pump_index+mu]*factor == pytest.approx(expected, abs=1.e-14)
    wide = conversion(bright, sampled=True, modes=1025, step=.000625)
    from pycme.fourier import reconstruct
    _, values = reconstruct(wide.model, wide.initial, 2048)
    target = np.where(abs(np.arange(-512, 512)) <= bins//2, inside, outside)
    np.testing.assert_allclose(values[::2]*factor, np.fft.ifftshift(target), atol=1e-13, rtol=0.)
