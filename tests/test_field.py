import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME, reconstruct, spectrum, through_port


@pytest.mark.parametrize("mu", [[0], [-1, 0, 1], [-2, -1, 0, 1], [0, 1, 2, 3], [-2, -1, 0]])
def test_complex_field_matches_fourier_sum_parseval_and_roundtrip(mu):
    model = CME(mu=mu, omega0=100, d1=2*np.pi*2, kappa0=0, kappa_ex=0)
    a = np.arange(len(mu)) - 0.5j
    for size in (len(mu), 2*len(mu)-1):
        tau, field = reconstruct(model, a, size)
        angles = 2*np.pi*np.arange(size)/size
        direct = np.exp(1j * np.outer(angles, mu)) @ a
        np.testing.assert_allclose(tau, 0.5*np.arange(size)/size, rtol=1e-12, atol=0)
        np.testing.assert_allclose(field, direct, rtol=0, atol=1e-12)
        assert np.linalg.norm(field-direct)/np.linalg.norm(direct) <= 1e-11
        recovered = np.fft.fft(field, norm="forward")[np.asarray(mu) % size]
        np.testing.assert_allclose(recovered, a, rtol=0, atol=1e-12)
        assert np.mean(abs(field)**2) == pytest.approx(sum(abs(a)**2), rel=1e-12)
    with pytest.raises(ValueError):
        reconstruct(model, a, len(mu)-1)


def test_spectrum_distinguishes_reference_and_cold_frequencies_and_dark_bins():
    model = CME(mu=[-1, 0, 1], omega0=100, d1=10, d2=2, detuning=2, kappa0=1, kappa_ex=1)
    data = spectrum(model, [-1j, 0, 2j])
    np.testing.assert_array_equal(data.photons, [1, 0, 4])
    np.testing.assert_array_equal(data.reference_omega, [88, 98, 108])
    np.testing.assert_array_equal(data.cold_omega, [91, 100, 111])
    np.testing.assert_array_equal(data.phase.mask, [False, True, False])
    np.testing.assert_allclose(data.phase.compressed(), [-np.pi / 2, np.pi / 2])


@pytest.mark.parametrize("detuning", [0, 2])
def test_through_port_uses_coherent_subtraction_only_at_pump(detuning):
    model = CME(mu=[-1, 0], omega0=100, d1=10, kappa0=1, kappa_ex=[4, 1],
                power=4*hbar*(100-detuning), phase=np.pi/2, detuning=detuning)
    # Input is 2i. The linear resonant cavity exactly cancels the pump.
    cavity = [1-1j, 2j/(1+1j*detuning)]
    output = through_port(model, cavity)
    assert abs(output[0])**2 == pytest.approx(8, rel=1e-12)
    expected = 0 if detuning == 0 else -0.8+1.6j
    assert output[1] == pytest.approx(expected, abs=1e-12)


def test_unrepresentable_fast_time_field_raises():
    m = CME(mu=[0, 1], omega0=100, d1=1, kappa0=0, kappa_ex=0)
    with pytest.raises(FloatingPointError):
        reconstruct(m, [1e308, 1e308])
