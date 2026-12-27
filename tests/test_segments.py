"""Independent checks of switching in the common pump frame."""

import numpy as np
import pytest

from pycme import CME, Project, run_project
from pycme.segments import Protocol, Segment


def cavity(**extra):
    settings = dict(mu=[-1, 0, 1], omega0=1.2e15, d1=6e11, kappa0=4.e8,
                    kappa_ex=0., detuning=2.e8)
    return CME(**(settings | extra))


def test_sample_between_outputs_uses_left_dynamics_and_right_readout():
    # At 7 ps the mu=+1 mode jumps by 2e9 rad/s. No instantaneous phase kick.
    protocol = Protocol((Segment(0., 2.e8), Segment(7e-12, 2.e8, ((1, 2.e9/np.pi/2),))))
    p = Project(cavity(), [0, 0, 1+.5j], [0, 10e-12, 20e-12], protocol=protocol,
                method="RK4", step=4e-12)
    r = run_project(p)
    times = np.array([0., 7e-12, 10e-12, 20e-12])
    phase = 2e8 * times + 2e9 * np.maximum(times-7e-12, 0.)
    expected = (1+.5j) * np.exp(-2e8*times - 1j*phase)
    np.testing.assert_array_equal(r.time, times)
    np.testing.assert_allclose(r.amplitudes[:, 2], expected, atol=1e-8, rtol=0.)
    assert r.status == "completed" and r.steps == 6
    assert (r.min_step, r.max_step) == pytest.approx((2e-12, 4e-12), abs=1e-26)
    assert p.model_at(7e-12).dint[2] == pytest.approx(2.e9)
    assert p.model_at(6e-12).dint[2] == 0.
    assert Project.from_json(r.project_json).same_calculation(p)


def test_pump_shift_is_counted_once_in_detuning_and_never_moves_other_modes():
    m = cavity(d2=-6e7)
    rows = (Segment(0, 2e8), Segment(1e-10, 2e8, ((0, -130e6), (1, 230e6))))
    p = Project(m, [1j, 1, .6], [0, 1e-10, 2e-10], protocol=Protocol(rows))
    active = p.model_at(1.e-10)
    assert active.dint[1] == 0
    assert active.pump_omega() == pytest.approx(m.pump_omega(), abs=.5)
    np.testing.assert_allclose(active.omega-m.omega, np.array([0, -130, 230])*2e6*np.pi,
                               rtol=0., atol=.5)
    shifted = Project(m, p.initial, p.time_s, protocol=Protocol(rows, "shifted"))
    assert shifted.detuning_at(1e-10) == m.detuning
    assert not shifted.same_calculation(p)
    assert p.with_model(m).same_calculation(p)


def test_no_shift_reduces_to_same_grid_and_cancellation_keeps_one_switch():
    m = cavity(g0=1.e7)
    u = [.2, 1., .13-.12j]
    grid = [0., 1e-10, 1.5e-10, 2e-10]
    options = dict(method="RK4", step=1.e-12, nonlinear="fft-split")
    protocol = Protocol((Segment(0., 2.e8), Segment(1.e-10, 2.e8, ((1, 0.),))))
    p = Project(m, u, grid, protocol=protocol, **options)
    series = p.run()
    np.testing.assert_array_equal(series.amplitudes, Project(m, u, grid, **options).run().amplitudes)
    progress = []
    r = p.run(cancelled=lambda: bool(progress), progress=lambda k, n: progress.append((k, n)))
    assert progress == [(2, 4)] and r.status == "cancelled" and r.steps == 100
    np.testing.assert_array_equal(r.amplitudes, series.amplitudes[:2])
    assert r.project_json == p.to_json()


def test_two_steps_of_shifted_kerr_follow_direct_cpu_reference():
    m = cavity(g0=2.e8)
    u = [.2, 1., .13-.12j]
    grid = [0., 1.e-10, 2.e-10]
    protocol = Protocol((Segment(0., 2.e8), Segment(1.e-10, -1.e8, ((-1, 5.e7),))))
    a = Project(m, u, grid, protocol=protocol, nonlinear="direct").run()
    b = Project(m, u, grid, protocol=protocol, method="RK4", step=2e-12, nonlinear="fft-split").run()
    assert a.status == b.status == "completed"
    np.testing.assert_allclose(a.amplitudes, b.amplitudes, atol=1e-8, rtol=0.)


def test_segment_preflight_catches_late_failures_and_incompatible_operations():
    from pycme import Scan
    from pycme.normalized import from_device
    m = cavity()
    for row, message in ((Segment(1e-10, 5e12), "segment 2.*unstable"),
                         (Segment(1e-10, 0., ((-2, 0.),)), "segment 2.*window"),
                         (Segment(2e-10, 0.), "before the end")):
        with pytest.raises(ValueError, match=message):
            Project(m, [0, 1, 0], [0, 2e-10], method="RK4", step=1e-11,
                    protocol=Protocol((Segment(0., 0.), row)))
    schedule = Protocol((Segment(0., 0.), Segment(1e-10, 0.)))
    with pytest.raises(ValueError, match="scan"):
        Project(m, [0, 1, 0], [0, 2e-10], protocol=schedule,
                scan=Scan(start_s=0., stop_s=2e-10, end_rad_s=3.))
    with pytest.raises(ValueError, match="segment"):
        from_device(Project(cavity(g0=1.), [0, 1, 0], [0, 2e-10], protocol=schedule))


@pytest.mark.parametrize("options", [dict(method="RK4", step=.005), {}])
def test_linear_ramp_then_jump_uses_terminal_field(options):
    from pycme import Scan
    from pycme.jaramillo import at_switch
    m = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
    p = Project(m, [1+.5j], [0, .25, .5],
                scan=Scan(start_s=0., stop_s=.5, end_rad_s=2.), **options)
    r = p.run()
    continuation = at_switch(p, r, detuning=-1., watts=0., times=[.75, 1.])
    tail = continuation.run()
    np.testing.assert_array_equal(r.amplitudes[-1], tail.amplitudes[0])
    y = np.concatenate([r.amplitudes[:, 0], tail.amplitudes[1:, 0]])
    t = np.linspace(0, 1, 5)
    phase = np.where(t <= .5, t+t*t, .75-(t-.5))
    err = np.max(np.abs(y-(1+.5j)*np.exp(-t-1j*phase)))
    print("NUM-15 switch", options, err)
    assert err <= 1e-8


@pytest.mark.parametrize("t", [np.nan, -1.e-12, 21.e-12, np.inf, -np.inf])
def test_segment_lookup_rejects_invalid_times_and_extrapolation(t):
    p = Project(cavity(), [0, 0, 1], [0, 20e-12],
                protocol=Protocol((Segment(0., 0.), Segment(7e-12, 1.e8))))
    with pytest.raises(ValueError):
        p.model_at(t)
    with pytest.raises(ValueError):
        p.segment_indices([0., t])
