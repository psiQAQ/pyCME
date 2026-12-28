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
