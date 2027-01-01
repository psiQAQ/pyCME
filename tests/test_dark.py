"""Literature checks for normal dispersion, using analytic reference data."""

import numpy as np
import pytest

from pycme import Project
from pycme.dark import fronts
from pycme.normalized import scales


def test_rectangular_initial_state_is_complex_and_projected_before_truncation():
    p = fronts(width=6)
    m = p.model
    rate, factor = scales(m)
    k = m.pump_index
    assert p.normalized and p.scan is None
    assert m.d2/(2*rate) == pytest.approx(-(np.pi/16)**2)
    # Integrate each piece directly, independent of the FFT or sinc formula.
    from scipy.integrate import quad
    low = 2.55/(1+1j*(5-.2792514312084895))
    high = 2.55/(1+1j*(5-5.441555095046326))
    for mode in (-8, 0, 1, 5, 16):
        def integrand(x):
            return (low if abs(x) < 3 else high)*np.exp(-2j*np.pi*mode*x/32)
        expected = quad(integrand, -16, 16, points=[-3,3], complex_func=True)[0]/32
        assert p.initial[k+mode]*factor == pytest.approx(expected, rel=0., abs=1e-12)
    large = fronts(width=6, modes=257, step=.001)
    np.testing.assert_array_equal(large.initial[64:-64], p.initial)


@pytest.mark.parametrize("change,alpha,x", [("detune", 5.5, 6.5025), ("drive", 5., 6.0025)])
def test_front_intervention_preserves_the_first_trajectory_and_changes_one_input(change, alpha, x):
    args = dict(modes=33, width=2, step=.02, finish=34., samples=69)
    p = fronts(**args, change=change)
    q = Project.from_json(p.to_json())
    rate, factor = scales(p.model)
    r = q.run()
    assert r.status == "completed"
    assert len(r.time) == 69
    control = fronts(**args).run()
    np.testing.assert_array_equal(control.amplitudes[:67], r.amplitudes[:67])
    stage = q.model_at(r.time[66])
    assert stage.detuning/rate == pytest.approx(alpha)
    assert abs(stage.drive*factor/rate)**2 == pytest.approx(x)
    assert not np.array_equal(r.amplitudes[-1], control.amplitudes[-1])


@pytest.mark.parametrize("floor", [3., 6.])
def test_dark_width_tracks_the_low_plateau_even_above_half_the_global_peak(floor):
    from pycme.dark import notches
    x = np.full(1000, 10.)
    x[:200] = floor
    for shift in (0, 7, -100):
        measured = notches(np.roll(x, shift))
        assert measured.count == 1
        assert measured.widths == pytest.approx([.2], abs=.002)
    x[500:700] = floor
    x[540:620] += .2*np.sin(np.arange(80))
    assert notches(x).widths == pytest.approx([.2, .2], abs=.002)
    assert notches(np.full(128, 10.)).kind == "cw"
    assert notches(12.-x[:500]).count == 0
    with pytest.raises(ValueError):
        notches([np.nan]*128)


def test_tail_uses_multiple_cycles_and_never_labels_a_flat_cw_as_a_stable_dip():
    from pycme.dark import classify_tail
    t = np.linspace(0., 10., 201)
    widths = np.broadcast_to([.18, .19], (len(t), 2))
    trough = np.full_like(t, .1)
    power = np.ones_like(t)
    assert classify_tail(t, widths, trough, power).kind == "steady"
    assert classify_tail(t, widths[:, :0], trough, power*0).kind == "cw"
    wave = .06*np.sin(2*np.pi*t)
    r = classify_tail(t, widths, trough-wave, power+wave)
    assert r.kind == "breathing" and r.period == pytest.approx(1.)
    assert classify_tail(t, widths, trough, power+wave).kind == "undetermined"
    assert classify_tail(t[:24], widths[:24], trough[:24]-wave[:24],
                         power[:24]+wave[:24]).kind == "undetermined"


def test_one_observation_window_never_straddles_a_change_or_uses_a_cancelled_tail():
    from pycme.dark import observe_tail
    p = fronts(2, change="drive", modes=33, step=.02, finish=34., samples=69)
    r = p.run()
    assert observe_tail(p, r).kind == "undetermined"  # only two saved frames after the jump
    stop = p.run(cancelled=lambda: True)
    with pytest.raises(ValueError, match="complete"):
        observe_tail(p, stop)
    with pytest.raises(ValueError):
        observe_tail(fronts(), r)


def test_motion_that_stops_midway_does_not_establish_breathing():
    from pycme.dark import classify_tail

    time = np.arange(121.)
    wave = np.sin(2*np.pi*time/16)
    wave[64:] = 0.
    outcome = classify_tail(time, (.2+.01*wave)[:, None], np.zeros_like(wave), 1+.1*wave)
    assert outcome.kind == "undetermined"


def test_cancel_during_a_complete_tail_readout():
    from pycme.dark import fronts, observe_tail

    p = fronts(finish=.1, samples=41)
    r = p.run()
    assert r.status == "completed"
    assert observe_tail(p, r, cancelled=lambda: True) is None


def test_node_path_tail_excludes_all_frames_before_the_last_jump():
    from pycme.dark import observe_tail
    p = fronts(2, change="drive", modes=33, step=.02, finish=34., samples=69).as_path()
    result = p.run()
    # Only two observations in the second half of the last hold. There is no
    # complete observation window to reconstruct or cancel.
    assert observe_tail(p, result, cancelled=lambda: True).kind == "undetermined"
