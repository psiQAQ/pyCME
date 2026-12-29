"""The local sweeps have different scientific controls and explicit dependencies."""
import math

import numpy as np
import pytest

from pycme.case_protocols import experiments, prepare_point
from pycme.normalized import scales
from pycme.shift import controls


def test_selection_preserves_pairing_and_uses_all_requested_seeds():
    short = experiments("selection")
    full = experiments("selection", mode="research")
    assert len(short) == 6 and full[:6] == short and len(full) == 128
    assert full[-1].values["seed"] == 105
    points = experiments("selection", seed_start=17, pairs=7)
    for a, b in zip(points[::2], points[1::2], strict=True):
        assert a.values["seed"] == b.values["seed"]
        p, q = prepare_point(a), prepare_point(b)
        different = p.model.mu[p.initial != q.initial]
        assert different.tolist() == [-8, 8]
        assert p.solver == q.solver and p.model.drive == q.model.drive
    for options in (dict(pairs=0), dict(seed_start=-1), dict(pairs=True), dict(mode="bad")):
        with pytest.raises(ValueError):
            experiments("selection", **options)


def test_lucas_continuation_and_independent_coordinates_match():
    points = experiments("lucas44", mode="research")
    assert len(points) == 46
    assert [p.values["alpha"] for p in points[:23]] == [p.values["alpha"] for p in points[23:]]
    assert points[-1].parent == 44
    start = prepare_point(points[0])
    with pytest.raises(ValueError):
        prepare_point(points[-1])
    p = prepare_point(points[-1], start.initial)
    np.testing.assert_array_equal(p.initial, start.initial)
    assert p.time_s[-1]*scales(p.model)[0] == pytest.approx(15*math.pi)
    fine = experiments("lucas-fine", mode="research", extended=True)
    assert len(fine) == 42
    p = prepare_point(fine[0])
    assert p.time_s[-1]*scales(p.model)[0] == pytest.approx(30*math.pi)
    assert len(experiments("lucas90", mode="research")) == 34


def test_static_shift_axes_use_the_same_reference_field():
    for key in ("map-a", "map-b"):
        cells = experiments(key, mode="research")
        assert len(cells) == 81
        c = controls(prepare_point(cells[40]))
        first, last = prepare_point(cells[0]), prepare_point(cells[-1])
        np.testing.assert_array_equal(first.initial, last.initial)
        assert controls(first).s == pytest.approx(c.s)
        assert controls(first).delta == pytest.approx(c.delta-.2)
        assert controls(last).x == pytest.approx(c.x*1.1)
    points = experiments("shift", mode="research")
    assert len(points) == 22 and points[-1].values["s"] == 0.
    assert points[10].values["s"] == -5.
    assert len(experiments("map-b", grid_size=5)) == 25


def test_other_experiments_use_their_own_model_and_protocol():
    for key, length in (("yu", 4), ("bao", 2), ("branch", 36), ("instability", 9),
                        ("radiation", 11), ("detuning", 6), ("herr", 4)):
        points = experiments(key, mode="research")
        assert len(points) == length
        for i, point in enumerate(points):
            assert point.parent is None or point.parent < i
            if point.parent is None:
                p = prepare_point(point)
                assert p.preset == point.preset
                assert p.normalized and not p.physical
    assert len(experiments("instability", mode="research", extended=True)) == 15
    for point in experiments("bao", mode="research", extended=True):
        p = prepare_point(point)
        assert p.estimated_bytes <= 256*2**20
        assert len(p.time_s) == 4501
    with pytest.raises(ValueError):
        experiments("missing")


def test_qi_alternating_train_starts_stationary_and_gets_one_kick_only():
    from pycme import rhs

    points = experiments("alternating", mode="research")
    assert len(points) == 50 and experiments("alternating") == points[:6]
    first = [p for p in points if p.parent is None]
    assert [(p.values["f"], p.values["kick"]) for p in first] == [
        (2.40, 1.e-6), (2.38, 1.e-6), (2.40, 0.), (2.39, 1.e-6)]
    kicked, control, clean, near = map(prepare_point, first)
    rate, scale = scales(clean.model)
    assert len(clean.initial) == 385 and len(clean.time_s) == 4001
    assert np.max(abs(rhs(0., clean.initial, clean.model)))*scale/rate < 1.e-11
    assert abs(clean.initial[clean.model.mu == 8][0])*scale > .01
    assert np.all(clean.initial[clean.model.mu % 8 != 0] == 0)
    np.testing.assert_allclose((kicked.initial-clean.initial)*scale,
                               1.e-6*(clean.model.mu == 4), rtol=1e-14)
    for p in (control, near):
        assert abs(p.initial[p.model.mu == 4][0])*scale == pytest.approx(1.e-6)
    assert points[1].parent == 0 and points[1].values["elapsed"] == 400.
    repeat = prepare_point(points[1], kicked.initial)
    np.testing.assert_array_equal(repeat.initial, kicked.initial)
    assert len(experiments("alternating", mode="research", extended=True)) == 100


def test_detuning_scan_uses_one_refined_step_across_the_high_detuning_tail():
    for mode, length in (("teaching", 3), ("research", 6)):
        for extended, multiplier in ((False, 1), (True, 2)):
            points = experiments("detuning", mode=mode, extended=extended)
            assert len(points) == length
            for point in points:
                p = prepare_point(point)
                rate, _ = scales(p.model)
                assert p.solver["step"]*rate == pytest.approx(.00015625)
                assert len(p.initial) == 1025
                np.testing.assert_allclose(p.time_s*rate, np.arange(200*multiplier+1)*.1)
    zero = prepare_point(experiments("radiation")[1])
    assert zero.solver["step"]*scales(zero.model)[0] == pytest.approx(.0003125)


@pytest.mark.parametrize("modes", [513, 641])
def test_alternating_width_controls_can_be_prepared_and_continued(modes):
    from pycme import rhs
    from pycme.patterns import qi

    settings = dict(modes=modes, alpha=4., f=2.40, step=.00125, end=200., sample=.05)
    p = qi("alternating", **settings)
    rate, scale = scales(p.model)
    assert len(p.time_s) == 4001
    assert np.max(abs(rhs(0., p.initial, p.model)))*scale/rate < 1.e-11
    kicked = qi("alternating", kick=1.e-6, **settings)
    np.testing.assert_allclose((kicked.initial-p.initial)*scale,
                               (p.model.mu == 4)*1.e-6, rtol=1.e-14)
    continued = qi("alternating", initial=kicked.initial, **settings)
    np.testing.assert_array_equal(continued.initial, kicked.initial)
