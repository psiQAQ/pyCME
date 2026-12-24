import numpy as np
import pytest

from pycme import kerr_direct, kerr_fft


def test_circular_convolution_injects_spurious_pump_but_truncation_does_not():
    mu = np.arange(-1, 2)
    state = np.array([1, 0, 1j])
    field = np.fft.ifft(state[[1, 2, 0]], norm="forward")
    folded = np.fft.fft(abs(field)**2 * field, norm="forward")
    assert folded[0] == pytest.approx(-1-1j, abs=1e-12)
    for m in (None, 5, 6):
        np.testing.assert_allclose(kerr_fft(mu, state, m), [3, 0, 3j], rtol=0, atol=3e-12)
    for m in (2, 3, 4, 5.5, True):
        with pytest.raises(ValueError):
            kerr_fft(mu, state, m)


@pytest.mark.parametrize("lo,hi", [(0, 0), (-2, 2), (-2, 1), (0, 5), (-4, 0)])
def test_cubic_matches_independent_sum_on_each_bin(lo, hi):
    mu = np.arange(lo, hi + 1)
    n = mu.size
    rng = np.random.default_rng(1729)
    edge = np.zeros(n, dtype=complex)
    edge[0], edge[-1] = 1, 1j
    random = rng.uniform(-0.5, 0.5, n) + 1j * rng.uniform(-0.5, 0.5, n)
    for state in (np.zeros(n), np.eye(n)[0], edge, random):
        reference = kerr_direct(mu, state)
        for size in (2*n-1, 2*n+4, None):
            result = kerr_fft(mu, state, size)
            assert result.dtype == np.complex128
            assert np.isfinite(result).all()
            delta = result - reference
            assert max(abs(delta)) <= 1e-12 * max(1, max(abs(reference)))
            if np.linalg.norm(reference):
                assert np.linalg.norm(delta) / np.linalg.norm(reference) <= 1e-11


@pytest.mark.parametrize("mu", [[0, 0], [0, 2], [1], [0, -1]])
def test_invalid_physical_grid_is_rejected_before_fft(mu):
    with pytest.raises(ValueError):
        kerr_fft(mu, np.ones(len(mu)))


def test_default_cme_uses_truncated_mixing_and_allows_explicit_reference():
    from pycme import CME, rhs

    model = CME(mu=[-1, 0, 1], omega0=100, d1=1, g0=1, kappa0=0, kappa_ex=0)
    for options in ({}, {"nonlinear": "fft"}, {"nonlinear": "fft-split"}, {"nonlinear": "direct"}):
        result = rhs(0, [1, 0, 1j], model, **options)
        np.testing.assert_allclose(result, [3j, 0, -3], rtol=0, atol=3e-12)
