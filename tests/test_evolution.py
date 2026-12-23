import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME
from pycme.observables import cavity_energy, pulse_metrics


def test_linear_mode_energy_is_weighted_by_cold_frequency():
    m = CME(mu=[-1,0,1], omega0=100, d1=10, d2=2, kappa0=0, kappa_ex=0)
    a = np.array([[2,1,0],[0,1,2j]], complex)
    np.testing.assert_allclose(cavity_energy(m, a), hbar*np.array([464,544]), rtol=1e-14)


@pytest.mark.parametrize("mode", [1,2])
def test_periodic_interpolated_half_maximum_counts_peaks_across_zero(mode):
    # |1 + exp(i m theta)|² has m peaks, each of width T_R/(2m).
    m = CME(mu=np.arange(3), omega0=100, d1=2*np.pi, kappa0=0, kappa_ex=0)
    a = np.zeros(3, complex)
    a[[0, mode]] = 1
    peak = pulse_metrics(m, a, size=2049)
    assert peak.count == mode
    assert peak.fwhm_s == pytest.approx(.5/mode, abs=1e-8)
    assert peak.peak_w == pytest.approx(400*hbar, abs=1e-45)
    flat = pulse_metrics(m, [1, 0, 0])
    assert flat.count == 0 and flat.fwhm_s is None
