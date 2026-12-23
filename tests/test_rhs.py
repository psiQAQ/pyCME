import numpy as np
import pytest

from pycme import CME, kerr_direct, rhs


def test_edge_mixing_does_not_fold_the_two_outer_products_to_the_pump():
    result = kerr_direct([-1, 0, 1], [1, 0, 1j])
    np.testing.assert_array_equal(result, [3, 0, 3j])
    assert result.dtype == np.complex128


def test_rhs_has_signed_kerr_half_linewidth_and_complex_pump_only_at_zero():
    model = CME(mu=[-1, 0, 1], omega0=103, d1=10, d2=2, detuning=3, g0=-0.5,
                kappa0=[2, 0, 4], kappa_ex=[0, 1, 0], phase=np.pi / 2,
                power=6.62607015e-34 * 100 / (2 * np.pi))
    # Linear terms (-1-4i, 0, 4-2i), Kerr (-1.5i, 0, 1.5), drive (0,i,0).
    expected = [-1-5.5j, 1j, 5.5-2j]
    np.testing.assert_allclose(rhs(0.25, [1, 0, 1j], model), expected, rtol=0, atol=1e-12)
