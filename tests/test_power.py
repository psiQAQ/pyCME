"""Independent observables for the desktop. Use actual modal indices, including asymmetric windows."""

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME, Project, Scan
from pycme import observables


def test_circulating_power_uses_cold_modes_and_resolves_weak_comb_separately():
    m = CME(mu=[-1, 0, 1, 2], omega0=100, d1=10, d2=2, kappa0=1, kappa_ex=1)
    a = np.array([[1j, 3, 2, 2j], [0, 1e12, 0, 1e-8j]])
    series = observables.circulating_power(m, a)
    # Cold frequencies 91, 100, 111, 124. Units below are hbar * FSR.
    unit = hbar * 10 / (2*np.pi)
    np.testing.assert_allclose(series.total / unit, [91+900+444+496, 1e26], rtol=1e-12)
    np.testing.assert_allclose(series.comb / unit, [91+444+496, 124e-16], rtol=1e-12)
    np.testing.assert_allclose(series.total / (10/(2*np.pi)),
                               observables.cavity_energy(m, a), rtol=1e-12)


@pytest.mark.parametrize("fixed_x", [False, True])
def test_through_power_scans_at_actual_pump_frequency_with_coherent_leakage(fixed_x):
    # Input on resonance is 2i, the cold mode at -1 is 91, the reference is 90.
    m = CME(mu=[-1, 0], omega0=100, d1=10, d2=2, kappa0=1, kappa_ex=[4, 1],
            power=400*hbar, phase=np.pi/2, g0=1)
    times = [0., 1., 2., 3.]
    p = Project(m, [0, 0], times, normalized=fixed_x, calibrated=fixed_x,
                scan=Scan(start_s=0., stop_s=2., end_rad_s=4.))
    a = np.array([[1-1j, 2j], [0, 0], [1e-12, 1j], [0, 0]])
    original = a.copy()
    out = observables.through_power(p, times, a)
    np.testing.assert_allclose(out.comb/hbar, [8*90, 0, 4e-24*86, 0], rtol=1e-12)
    field = 2 if fixed_x else np.sqrt(400/96)
    np.testing.assert_allclose(out.total/hbar,
                               [8*90, 392 if fixed_x else 400, (field-1)**2*96,
                                384 if fixed_x else 400], rtol=1e-12)
    np.testing.assert_array_equal(original, a)
    resonant = observables.through_power(p, times[:1], [[0, 2j]])
    assert resonant.total[0] / m.power < 1e-28
    assert resonant.comb[0] == 0


def test_nonpositive_reference_is_unavailable_even_with_positive_cold_modes():
    m = CME(mu=[-1, 0], omega0=100, d1=90, detuning=11, kappa0=1, kappa_ex=1)
    p = Project(m, [0, 0], [0, 1])
    with pytest.raises(ValueError, match="reference"):
        observables.through_power(p, [0], [[1, 1]])


def test_relative_flux_uses_the_complex_drive_and_only_scales_the_analysis():
    # κ=2, g0=1, X=4 and F=2i, so u=a. At η=.5 the first pump cancels.
    m = CME(mu=[0, 1], omega0=100, d1=10, kappa0=1, kappa_ex=1, g0=1,
            power=400*hbar, phase=np.pi/2)
    p = Project(m, [0, 0], [0, 1], normalized=True)
    field = np.array([[2j, 1+1j], [-2j, 0]])
    original = field.copy()
    intensity = observables.mean_intensity(p.model, field)
    np.testing.assert_allclose(intensity.total, [6., 4.], rtol=1e-12)
    np.testing.assert_allclose(intensity.comb, [2., 0.], rtol=1e-12)
    a = observables.relative_output(p, field, .25)
    b = observables.relative_output(p, field, .5)
    np.testing.assert_allclose(a.total, [.375, 2.25], rtol=1e-12)
    np.testing.assert_allclose(b.total, [.5, 4.], rtol=1e-12)
    np.testing.assert_allclose(b.comb, 4*a.comb, rtol=1e-12)
    np.testing.assert_array_equal(field, original)
    with pytest.raises(ValueError, match="calibrated"):
        observables.through_power(p, p.time_s, field)


def test_undefined_relative_flux_is_never_presented_as_zero_output():
    from pycme.normalized import normalized_project
    p = normalized_project(modes=3)
    for value in (None, True, 0., 1.1, "0.1", np.nan, np.inf):
        with pytest.raises(ValueError, match="eta"):
            observables.relative_output(p, p.initial, value)
    zero = normalized_project(modes=3, x=0.)
    with pytest.raises(ValueError, match="drive"):
        observables.relative_output(zero, zero.initial, .5)
    for rates in ([1., 2.], [1., 0.]):
        m = CME(mu=[0, 1], omega0=100, d1=10, kappa0=[1., 2.-rates[1]],
                kappa_ex=rates, g0=1, power=400*hbar)
        q = Project(m, [0, 0], [0, 1], normalized=True)
        with pytest.raises(ValueError, match="uniform"):
            observables.relative_output(q, q.initial, .5)


def test_waveform_values_have_a_common_fourier_reference_and_keep_peak_height():
    # Ω0=100, FSR=2 Hz, 2g0/κ=0.25. Off-centre window with one sideband.
    m = CME(mu=[0, 1], omega0=100, d1=4*np.pi, kappa0=1, kappa_ex=3, g0=.5)
    p = Project(m, [1, 1j], [0, 1])
    pulse = observables.pulse_metrics(m, p.initial, size=4)
    np.testing.assert_allclose(pulse.time_s, [0., .125, .25, .375], atol=1e-14)
    envelope = np.array([2., 0., 2., 4.])
    for name, scale in (("normalized", .25), ("envelope", 1.), ("watts", 200*hbar)):
        trace = observables.waveform(p, pulse, name)
        np.testing.assert_allclose(trace/scale, envelope, rtol=1e-12, atol=1e-14)
        doubled = observables.pulse_metrics(m, p.initial*2, size=4)
        np.testing.assert_allclose(observables.waveform(p, doubled, name)/scale, 4*envelope,
                                   rtol=1e-12, atol=1e-14)
    assert pulse.peak_w/(200*hbar) == pytest.approx(4., rel=1e-12)
    q = Project(m, p.initial, [0, 1], normalized=True)
    for name in ("envelope", "watts"):
        with pytest.raises(ValueError, match="calibrated"):
            observables.waveform(q, pulse, name)
