"""Xue et al., Nature Photonics 9 (2015), Fig. 5 and Methods."""

import numpy as np
import pytest

from pycme import Project
from pycme.xue import excitation


@pytest.mark.parametrize("spacing,reference,t_ns,delta,shifted", [
    (2, "bare", [0, 200], [718.407729, 792.090573], (1, 2)),
    (1, "bare", [0, 45, 105], [312.10, 415.78, 601.57], (0, 1)),
    (1, "shifted", [0, 45, 105], [442.10, 515.78, 681.57], (0, 1))
])
def test_fig5_resonances_and_stored_cw_plus_noise(spacing, reference, t_ns, delta, shifted):
    p = excitation(spacing, reference=reference, seed=55)
    assert p.model.d2/(2*np.pi) == pytest.approx(-9.15203764e6)
    assert p.model.kappa[0]/(2*np.pi) == pytest.approx(228.416816e6)
    assert p.model.power == (.4 if spacing == 1 else .3)
    assert len(p.time_s) == (901 if spacing == 1 else 1501)
    for i, row in enumerate(p.protocol.rows):
        assert row.start_s*1e9 == pytest.approx(t_ns[i])
        assert tuple(mu for mu, hz in row.shifts_hz) == shifted
        assert np.count_nonzero(p.time_s == row.start_s) == 1
        m = p.model_at(row.start_s)
        assert m.dint[m.pump_index] == 0
        assert m.detuning/(2e6*np.pi) == pytest.approx(delta[i], abs=.006)
        expected = dict(row.shifts_hz)
        np.testing.assert_allclose((m.omega-p.model.omega)/(2*np.pi),
                                   [expected.get(int(k), 0.) for k in m.mu], rtol=0., atol=.1)
    q = Project.from_json(p.to_json())
    assert q.to_json() == p.to_json() and q.perturbation.seed == 55
    initial = q.perturbation.field(p.model.mu)
    initial[p.model.pump_index] += q.pump_background
    np.testing.assert_array_equal(initial, q.initial)
    updated = q.with_noise(seed=56, rms=q.perturbation.rms)
    np.testing.assert_array_equal(updated.initial, excitation(spacing, seed=56, reference=reference).initial)
    # The macroscopic carrier is a CW solution, not a pure photon noise sample.
    m = p.model_at(0.)
    a = p.pump_background
    residual = (m.linear[m.pump_index] + 1j*m.g0*abs(a)**2)*a + m.drive
    assert abs(residual) < abs(m.drive)*1e-12


@pytest.mark.parametrize("spacing,reference,gain", [
    (2, "bare", .22548), (1, "bare", 1.11601), (1, "shifted", 1.72441)
])
def test_linear_probe_resolves_reference_independently_of_unlocking(spacing, reference, gain):
    from pycme.instability import pair_slope
    from pycme.xue import pair_probe, no_shifts
    p = excitation(spacing, reference=reference)
    test, expected = pair_probe(p, spacing)
    result = test.run()
    slope = pair_slope(test, result, spacing)
    print(spacing, reference, expected, slope)
    assert expected == pytest.approx(gain, abs=2e-4)
    assert slope == pytest.approx(expected, rel=1e-4)
    control = no_shifts(p)
    np.testing.assert_array_equal(control.initial, p.initial)
    for row in p.protocol.rows:
        a = control.model_at(row.start_s)
        assert a.pump_omega() == pytest.approx(p.model_at(row.start_s).pump_omega(), abs=.5)
        np.testing.assert_array_equal(a.dint, p.model.dint)


@pytest.mark.parametrize("reference", ["bare", "shifted"])
def test_two_unshifted_controls_preserve_only_the_chosen_quantity(reference):
    from pycme.xue import no_shifts
    p = excitation(1, reference=reference)
    control = no_shifts(p, hold="detuning")
    assert not control.same_calculation(no_shifts(p))
    for row in p.protocol.rows:
        t = row.start_s
        assert control.detuning_at(t) == p.detuning_at(t)
        assert control.model_at(t).pump_omega() != p.model_at(t).pump_omega()
    np.testing.assert_array_equal(control.initial, p.initial)


def test_spacing_requires_a_resolved_comb_and_three_paired_harmonics():
    from pycme.xue import comb_spacing
    p = excitation()
    assert comb_spacing(p.model, p.initial).fsr is None
    for spacing in (1, 2):
        field = np.zeros_like(p.initial)
        field[64] = 100
        for n in (1, 2):
            field[64-n*spacing] = field[64+n*spacing] = 1.
        assert comb_spacing(p.model, field).fsr is None
        field[64-3*spacing] = field[64+3*spacing] = 1.
        for level in (-25., -30., -35.):
            spectrum = comb_spacing(p.model, field, threshold_db=level)
            assert spectrum.fsr == spacing
            assert spectrum.odd_fraction == pytest.approx(2/3 if spacing == 1 else 0.)
            assert sorted(spectrum.lines) == [i*spacing for i in (-3, -2, -1, 1, 2, 3)]
    field[63] = .04
    assert comb_spacing(p.model, field, threshold_db=-25).fsr == 2
    assert comb_spacing(p.model, field, threshold_db=-30).fsr is None


def test_weak_off_resonant_probe_decays_and_direct_reference_agrees():
    from pycme.instability import pair_slope
    from pycme.xue import pair_probe
    p = excitation(2, modes=7, noise_radius=3)
    for mode in (1, 2, 3):
        probe, gain = pair_probe(p, mode, amplitude=1e-6, duration=.6)
        direct = Project(probe.model, probe.initial, probe.time_s, nonlinear="direct",
                         method="RK4", step=1.e-12)
        assert gain == pytest.approx(.22546427 if mode == 2 else -1., abs=1.e-6)
        assert pair_slope(direct, direct.run(), mode) == pytest.approx(gain, rel=.0001)


def test_noise_on_initial_cw_is_not_counted_as_dozens_of_dark_pulses():
    from pycme.dark import notches
    from pycme.fourier import reconstruct
    p = excitation(1)
    measurement = notches(abs(reconstruct(p.model, p.initial, 4096)[1])**2)
    assert measurement.kind == "unresolved"
    assert measurement.count == 0


def test_one_frame_for_a_unit_conversion_ulp_but_no_rounding_of_an_actual_cut():
    from dataclasses import replace
    from pycme.xue import with_protocol
    p = excitation(1)
    for steps, size in [(1, 901), (128, 902)]:
        cut = p.time_s[525] + steps*np.spacing(p.time_s[525])
        rows = p.protocol.rows[:2] + (replace(p.protocol.rows[-1], start_s=cut),)
        altered = with_protocol(p, replace(p.protocol, rows=rows))
        assert len(altered.time_s) == size
        assert altered.time_s[altered.parts[-1][0]] == cut
        np.testing.assert_array_equal(altered.requested_time_s, p.requested_time_s)
        assert Project.from_json(altered.to_json()).same_calculation(altered)


def test_no_shift_controls_cannot_remove_a_drive_step_or_use_a_nonstationary_probe():
    from pycme.dark import fronts
    from pycme.xue import no_shifts, pair_probe

    with pytest.raises(ValueError, match="physical"):
        no_shifts(fronts(2, change="drive"))
    p = excitation(1)
    with pytest.raises(ValueError, match="stationary"):
        pair_probe(no_shifts(p), 1)
    # At fixed watts the changed pump frequency also changes photon flux.
    with pytest.raises(ValueError, match="stationary"):
        pair_probe(no_shifts(p, hold="detuning"), 1)
    pair_probe(no_shifts(excitation(2), hold="detuning"), 2)


@pytest.mark.parametrize("reference", ["bare", "shifted"])
def test_node_controls_and_active_segment_match_the_physical_protocol(reference):
    from pycme.xue import no_shifts
    original = excitation(1, reference=reference)
    path = original.as_path()
    t = np.array([0, 44.8, 45, 104.8, 105, 119.8, 179.8, 180])*1e-9
    np.testing.assert_array_equal(path.segment_indices(path.time_s[[0,224,225,524,525,599,899,900]]),
                                  [0,0,1,1,2,2,2,2])
    for hold in ("laser", "detuning"):
        control = no_shifts(path, hold=hold)
        expected = no_shifts(original, hold=hold)
        np.testing.assert_array_equal(control.initial, path.initial)
        for instant in t:
            model = control.model_at(float(instant))
            wanted = expected.model_at(min(float(instant), original.time_s[-1]))
            assert model.pump_omega() == pytest.approx(wanted.pump_omega(), rel=0, abs=.5)
            assert model.detuning == pytest.approx(wanted.detuning, rel=1e-12)
            np.testing.assert_array_equal(model.dint, path.model.dint)
