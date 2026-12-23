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
    value = rhs(0.25, [1, 0, 1j], model, nonlinear="direct")
    np.testing.assert_allclose(value, expected, rtol=0, atol=1e-12)
    assert np.linalg.norm(value - expected) / np.linalg.norm(expected) <= 1e-11


def test_asymmetric_grid_drives_the_edge_instead_of_the_middle():
    model = CME(mu=[0, 1], omega0=100, d1=10, kappa0=1, kappa_ex=1, g0=0.5,
                power=6.62607015e-34 * 100 / (2 * np.pi), phase=np.pi / 2)
    # C=(3,3i). The out-of-window products at -1 and 2 must be discarded.
    expected = np.array([-1 + 2.5j, -1.5 - 1j])
    value = rhs(0, [1, 1j], model, nonlinear="direct")
    np.testing.assert_allclose(value, expected, rtol=0, atol=1e-12)
    assert np.linalg.norm(value - expected) / np.linalg.norm(expected) <= 1e-11


@pytest.mark.parametrize("bad", [[1], [[1, 2]], [np.inf, 0], [0, np.nan], ["a", "b"]])
def test_rhs_rejects_invalid_state_even_when_kerr_is_disabled(bad):
    model = CME(mu=[0, 1], omega0=100, d1=1, kappa0=1, kappa_ex=0)
    with pytest.raises(ValueError):
        rhs(0, bad, model)


def test_direct_sum_rejects_invalid_physical_modes_and_shapes():
    with pytest.raises(ValueError):
        kerr_direct([0, 0], [0, 1])
    with pytest.raises(ValueError):
        kerr_direct([0, 1], [0])
    with pytest.raises(FloatingPointError):
        kerr_direct([0], [1e200])


def test_unknown_physics_and_backend_never_silently_fall_back():
    model = CME(mu=[0], omega0=100, d1=1, kappa0=0, kappa_ex=0)
    with pytest.raises(ValueError, match="nonlinear"):
        rhs(0, [1], model, nonlinear="unsupported")
    with pytest.raises(TypeError):
        rhs(0, [1], model, backend="cuda")
    with pytest.raises(TypeError):
        rhs(0, [1], model, thermal=True)


def test_zero_limits_and_repeated_calls_are_independent_of_input_mutation():
    from dataclasses import replace

    loss = np.array([2., 4.])
    model = CME(mu=[-1, 0], omega0=100, d1=1, kappa0=loss, kappa_ex=0)
    loss[:] = 0
    state = np.array([1+1j, 2j])
    state.flags.writeable = False
    first = rhs(0, state, model)
    assert first.dtype == np.complex128
    np.testing.assert_array_equal(first, [-1-1j, -4j])
    assert not np.shares_memory(first, state)
    conservative = replace(model, kappa0=0, g0=1)
    expected = [-10+10j, -16]
    np.testing.assert_array_equal(rhs(0, state, conservative, nonlinear="direct"), expected)
    actual = rhs(0, state, conservative, nonlinear="fft")
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)
    assert np.linalg.norm(actual - expected) / np.linalg.norm(expected) <= 1e-11
    np.testing.assert_array_equal(rhs(0, state, conservative), actual)
    np.testing.assert_array_equal(rhs(0, state, model), first)
    np.testing.assert_array_equal(state, [1+1j, 2j])
