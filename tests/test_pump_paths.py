from dataclasses import replace
import math
import numpy as np
import pytest

from pycme import CME
from pycme.pumps import Node, Pump, Program
from pycme.sampling import Sampling, snap_times


def model():
    return CME(mu=[-1, 0, 1], omega0=1e6, d1=100, d2=4, kappa0=1, kappa_ex=[1, 1, 3], g0=1)


def test_independent_interpolation_steps_and_holds():
    p = Pump((Node(0, -1, 4), Node(1, power=0, power_mode="step"),
              Node(2, 3), Node(3, -2, 5, detuning_mode="step")))
    q = Pump((Node(0, 5, 1), Node(6, 0)), mu=1)
    plan = Program(model(), [p, q])
    assert plan.end == 6
    assert plan.detuning(0, 1) == 1
    assert plan.power(0, .999) == 4
    assert plan.power(0, 1) == 0
    assert plan.power(0, 2) == 2.5
    assert plan.detuning(0, 2.999) == 3
    assert plan.detuning(0, 6) == -2
    assert plan.power(0, 6) == 5
    assert plan.detuning(1, 0, "grid") == 3
    assert plan.local_alpha(1, 0) == 2.5
    assert plan.indices(.1, dynamic=True) == (1, 2)
    assert plan.indices(1, dynamic=True) == (2,)
    assert plan.indices(1) == (1, 2)


def test_integral_of_a_chirp_and_relative_phase():
    a = Pump((Node(0, 0, 1), Node(2, 0)))
    b = Pump((Node(0, 2, 1), Node(1, power=0), Node(2, 6, 1)), mu=1, phase=.2)
    path = Program(model(), [a, b])
    t = np.array([0, .5, 1, 1.5, 2])
    np.testing.assert_allclose(path.angle(1, t), .2 + t**2, atol=1e-14)
    assert path.angle(1, 2.) == pytest.approx(4.2)
    assert path.grid(1, .5) == 1
    assert path.detuning(1, .5) == 3


def test_lock_and_display_are_independent():
    source = Pump((Node(0, 2, 1), Node(1, 8)), mu=1)
    original = Program(model(), [source])
    locked = original.relock(0, "laser")
    device = replace(model(), d2=6, omega0=2e6)
    moved = Program(device, [replace(locked, reference="grid")])
    for t in [0, .5, 1]:
        assert original.omega(0, t) == moved.omega(0, t)
        assert Program(device, [source]).detuning(0, t) == original.detuning(0, t)
    with pytest.raises(ValueError):
        Program(replace(device, fixed_x=True), [locked])


def test_shift_is_counted_once_and_never_interpolated():
    pump = Pump((Node(0, 500, 1, shifts_hz=((0, -130/math.tau),)),
                 Node(45, 500, shifts_hz=((0, -100/math.tau),)),
                 Node(105, 500, shifts_hz=((0, -80/math.tau),))), lock="laser", anchor=1e6)
    path = Program(model(), [pump])
    np.testing.assert_allclose(path.detuning(0, np.array([0., 22.5, 45., 105.])), [370,370,400,420])
    np.testing.assert_allclose(path.grid(0, np.array([0., 22.5, 45., 105.])), 500)
    cold = Program(model(), [path.relock(0, "cold")])
    np.testing.assert_allclose(cold.grid(0, np.array([0., 22.5, 45., 105.])), 500)


def test_invalid_paths():
    for nodes in [(Node(0, 1),), (Node(2, 1, 1),), (Node(0, 0, 1), Node(0, 4))]:
        with pytest.raises(ValueError):
            Pump(nodes)
    for kwargs in ({}, {"power":-1}, {"detuning":np.nan}):
        with pytest.raises(ValueError):
            Node(1, **kwargs)
    with pytest.raises(ValueError):
        Program(model(), [Pump((Node(0, 1, 1), Node(2, 0)), mu=2)])


def test_sampling_grid_and_conflict_handling():
    g = Sampling(1.05, step=.1, every=4)
    assert g.steps == 10 and g.finish == 1.
    np.testing.assert_allclose(g.times, [0,.4,.8])
    assert g.frequency == 2.5
    assert [g.alignment(t).color for t in (.13,.2,.4)] == ["red","blue","green"]
    assert g.alignment(.27).sample == .4
    assert g.alignment(.27).step == pytest.approx(.3)
    assert Sampling(.3, step=.1, every=3).steps == 3
    assert Sampling(1, step=.1, every=11).count == 1
    assert Sampling(1, interval=.25).alignment(.22).color == "blue"
    times, errors = snap_times([0.,.27,.32,.76],g)
    assert times == [0., .27,.32,.8] and errors == {1,2}
    assert snap_times([0.,1.05],g)[0][-1] == pytest.approx(1.2)


def test_calibration_exchange_and_source_conversion_keep_each_pump(tmp_path):
    from dataclasses import replace
    from pycme import Project, Pump, Node, save_parameters, load_parameters
    from pycme.device import calibrate
    from pycme.normalized import from_device
    src = Project.load("examples/seven_modes.json")
    p = src.with_pumps([src.pumps[0], Pump((Node(0, .1, 2.e-32), Node(.32, power=0.),
                  Node(.66, detuning=.9)), mu=1, phase=.8, key=3)])
    p = p.with_pumps([p.pumps[0], p.program.relock(1, "laser")]).with_reference(-1)
    q = from_device(p)
    assert q.pumps[1].lock == "grid" and q.pumps[1].nodes[1].detuning is None
    file = tmp_path/"双泵.json"
    save_parameters(q, file)
    normalized = load_parameters(file, normalized=True)
    assert normalized.model.reference_mu == -1 and normalized.pumps[1].key == 3
    real = calibrate(normalized, omega0=3e14, d1=4e10, g0=10., kappa0=1e7, kappa_ex=1e7)
    assert real.pumps[1].lock == "laser" and real.pumps[1].phase == .8
    assert real.sampling.every == normalized.sampling.every
    for target in (normalized,real):
        times = np.array([.1, .32, .56, .98])
        actual = times*q.program.rate/target.program.rate
        np.testing.assert_allclose(q.program.grid(1,times)/q.program.rate,
                                   target.program.grid(1,actual)/target.program.rate,rtol=2e-12)
        np.testing.assert_allclose(q.program.power(1,times),target.program.power(1,actual))
