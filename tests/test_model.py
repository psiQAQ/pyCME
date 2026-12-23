import numpy as np
import pytest

from pycme import CME, units


def test_si_conversions_at_reference_scales():
    linewidth = units.rad_per_second(2e6)
    resonance = units.rad_per_second(193.5e12)
    assert units.rad_per_second(1e6) == pytest.approx(6283185.307179586, rel=1e-12)
    assert units.hertz(linewidth) == pytest.approx(2e6, rel=1e-12)
    assert units.quality_factor(resonance, linewidth) == pytest.approx(9.675e7, rel=1e-12)
    assert units.linewidth(resonance, 9.675e7) == pytest.approx(linewidth, rel=1e-12)
    assert units.dbm(0.001) == 0.0
    assert units.watts(0.0) == pytest.approx(0.001, rel=1e-12)
    assert units.dbm(0) == -np.inf
    assert units.quality_factor(resonance, 0) == np.inf
    assert units.coupling_fraction(0, 0) is None
    assert units.coupling_fraction(3, 1) == 0.25


def test_asymmetric_modes_and_pump_use_physical_indices():
    model = CME(mu=[-2, -1, 0, 1], omega0=103, d1=10, d2=2, detuning=3,
                kappa0=2, kappa_ex=[1, 2, 4, 3], power=6.62607015e-34, phase=np.pi / 2)
    assert model.pump_index == 2
    np.testing.assert_array_equal(model.dint, [4, 1, 0, 1])
    np.testing.assert_array_equal(model.kappa, [3, 4, 6, 5])
    np.testing.assert_array_equal(model.omega, [87, 94, 103, 114])
    # Photon flux at omega_p = 100 rad/s is h / (100 hbar) = 2 pi / 100.
    expected = 0.5013256549262001j
    assert model.drive == pytest.approx(expected, rel=1e-12)
    assert model.pump_power(model.drive) == pytest.approx(6.62607015e-34, rel=1e-12, abs=0)


@pytest.mark.parametrize("invalid", [
    {"mu": []}, {"mu": [[0]]}, {"mu": [0, 0]}, {"mu": [-1, 1]}, {"mu": [1]},
    {"mu": [0, 2]}, {"mu": [0, -1]}, {"mu": [0.0, 1.0]}, {"mu": [False]},
    {"kappa0": [1]}, {"kappa_ex": [[1, 2]]}, {"kappa0": -1}, {"kappa_ex": 1j},
    {"omega0": 0}, {"d1": 0}, {"d2": -22}, {"power": -1}, {"phase": np.nan},
    {"g0": np.inf}, {"kappa_ex": np.nan}, {"d2": 2j}, {"detuning": 100},
])
def test_invalid_physics_and_grids_are_rejected(invalid):
    inputs = dict(mu=[0, 1], omega0=100, d1=10, kappa0=2, kappa_ex=1)
    with pytest.raises(ValueError):
        CME(**(inputs | invalid))


def test_uncoupled_cavity_has_no_invertible_pump():
    model = CME(mu=[0], omega0=100, d1=1, kappa0=0, kappa_ex=0, power=0.001, g0=-2)
    assert model.drive == 0
    with pytest.raises(ValueError):
        model.pump_power(0)


@pytest.mark.parametrize("field, values", [
    ("mu", [-1, False, 1]),
    ("mu", np.ma.array([-1, 0, 1], mask=[False, True, False])),
    ("kappa0", [0, True, 2]),
    ("kappa_ex", np.ma.array([0, 1, 2], mask=[True, False, False])),
])
def test_no_mode_or_loss_values_are_inferred_from_flags(field, values):
    inputs = dict(mu=[-1, 0, 1], omega0=100, d1=10, kappa0=2, kappa_ex=1)
    with pytest.raises(ValueError):
        CME(**(inputs | {field: values}))


def test_total_loss_overflow_cannot_turn_critical_coupling_into_zero():
    with pytest.raises(ValueError):
        units.coupling_fraction(1e308, 1e308)
