"""Physical readouts for the plots, checked without Qt or a solver."""

import numpy as np
import pytest

from pycme import CME, spectrum
from pycme.observables import spectrum_readout


def test_pump_reference_survives_hiding_its_phase_marker():
    m = CME(mu=[-1, 0, 1], omega0=100, d1=10, kappa0=1, kappa_ex=1, g0=4)
    a = np.array([2, .5j, -1j])
    spec = spectrum(m, a)
    db, phase = spectrum_readout(m, spec)
    six = 6.020599913279624
    np.testing.assert_allclose(db, [six, -six, 0], atol=1e-12, rtol=0)
    np.testing.assert_array_equal(phase, [0, .25, -.25])
    db, phase = spectrum_readout(m, spec, scale="pump", relative=True, threshold=-10)
    np.testing.assert_allclose(db, [2*six, 0, six], atol=1e-12, rtol=0)
    np.testing.assert_array_equal(phase.mask, [False, True, False])
    np.testing.assert_array_equal(phase.compressed(), [-.25, -.5])
    db, _ = spectrum_readout(m, spec, scale="peak", normalized=True)
    np.testing.assert_allclose(db, [0, -2*six, -six], atol=1e-12, rtol=0)
    linear, _ = spectrum_readout(m, spec, normalized=True, scale="linear")
    np.testing.assert_array_equal(linear, [16, 1, 4])
    np.testing.assert_array_equal(a, [2, .5j, -1j])


def test_db_remains_finite_when_nonzero_amplitudes_underflow_after_squaring():
    m = CME(mu=[-1, 0, 1], omega0=100, d1=10, kappa0=1, kappa_ex=1)
    spec = spectrum(m, [0, 1e-200j, 1e-201])
    np.testing.assert_array_equal(spec.photons, [0, 0, 0])
    np.testing.assert_array_equal(spec.db.mask, [True, False, False])
    np.testing.assert_allclose(spec.db.compressed(), [-4000, -4020], rtol=0, atol=1e-12)
    db, turns = spectrum_readout(m, spec, scale="pump", relative=True, threshold=-20)
    np.testing.assert_allclose(db.compressed(), [0, -20], rtol=0, atol=1e-12)
    np.testing.assert_array_equal(turns.compressed(), [0, -.25])


def test_zero_or_weak_reference_and_asymmetric_window():
    m = CME(mu=[0, 1, 2], omega0=100, d1=10, kappa0=1, kappa_ex=1)
    spec = spectrum(m, [0, 1j, 1e-20])
    db, phase = spectrum_readout(m, spec, scale="pump")
    assert db.count() == 0
    np.testing.assert_array_equal(phase.compressed(), [.25, 0])
    db, phase = spectrum_readout(m, spec, relative=True)
    assert phase.count() == 0
    np.testing.assert_array_equal(db.compressed(), [0, -400])
    _, phase = spectrum_readout(m, spec, threshold=-400)
    np.testing.assert_array_equal(phase.mask, [True, False, False])
    dark = spectrum(m, [0, 0, 0])
    db, phase = spectrum_readout(m, dark, scale="peak", relative=True, threshold=0)
    assert db.count() == phase.count() == 0
    for bad in (float("inf"), np.nan, .001):
        with pytest.raises(ValueError):
            spectrum_readout(m, spec, threshold=bad)


@pytest.mark.parametrize("size", [7, 8])
def test_centered_wave_uses_one_fixed_origin_and_preserves_the_seam(size):
    from pycme import Project
    from pycme.observables import centered_waveform, pulse_metrics

    m = CME(mu=[-1, 0, 1], omega0=100, d1=10, kappa0=1, kappa_ex=1, g0=4)
    # A(x) = 1 - cos(2πx), one peak spanning the cut at half a turn.
    a = np.array([-.5, 1, -.5], dtype=complex)
    project = Project(m, a, [0, .01])
    pulse = pulse_metrics(m, a, size)
    original = pulse.intensity.copy()
    x, y = centered_waveform(project, pulse, "normalized")
    assert x[size//2] == 0 and x[-1] < .5
    assert x[0] == pytest.approx(-(size//2)/size)
    np.testing.assert_allclose(np.diff(x), 1/size, atol=1e-15)
    np.testing.assert_allclose(y, 4*(1-np.cos(2*np.pi*x))**2, atol=1e-13, rtol=1e-13)
    assert pulse.count == 1 and pulse.fwhm_s is not None
    assert y.mean() == pytest.approx(6)
    ps, envelope = centered_waveform(project, pulse, "envelope", ps=True)
    np.testing.assert_allclose(ps, x*(2*np.pi/10)*1e12, rtol=1e-13)
    np.testing.assert_array_equal(y, 4*envelope)
    np.testing.assert_array_equal(original, pulse.intensity)
