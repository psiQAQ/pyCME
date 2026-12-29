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
