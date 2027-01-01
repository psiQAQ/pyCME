"""Analytic drives, exact step counts and frame invariance on the public path API."""
from dataclasses import replace
import math

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME, Project, run_project
from pycme.path_io import load_paths, save_paths
from pycme.pumps import Node, Pump


def linear():
    return CME(mu=[-1, 0, 1], omega0=1000., d1=10., kappa0=1., kappa_ex=1., d2=2.)


def test_sparse_sampling_and_crossed_jumps_do_not_change_steps_or_terminal():
    pump = Pump((Node(0, 1, 0), Node(.237, -1), Node(.48, 0, detuning_mode="step"),
                 Node(1.05, 1)))
    p = Project(linear(), [0, 1, 0], pumps=[pump], step=.1, method="RK4", sample_every=1)
    dense = p.run()
    for stride in (1,4,6,11):
        r = p.with_pumps([pump], sample_every=stride).run()
        assert r.steps == 10
        assert r.final_time == 1.
        np.testing.assert_array_equal(r.final_field, dense.amplitudes[-1])
        np.testing.assert_array_equal(r.amplitudes, dense.amplitudes[::stride])
        np.testing.assert_array_equal(r.time, dense.time[::stride])


@pytest.mark.parametrize("method", ["RK4", "DOP853"])
def test_coherent_sources_match_independent_linear_solution(method):
    m = linear()
    # The first laser sets the grid and drives only the upper tooth.
    def light(mu, det, phase):
        grid = det - m.dint[mu+1]
        watts = hbar*(m.omega0+mu*m.d1-grid)
        return Pump((Node(0, det, watts), Node(1.05, det)), mu=mu, phase=phase)
    pumps = [light(1, 1., 0.), light(1, 3., .7), light(-1, 2., -.3)]
    options = dict(step=.002, sample_every=100) if method == "RK4" else dict(output_interval=.2)
    p = Project(m, np.zeros(3), pumps=pumps, method=method, **options)
    result = run_project(p)
    def reference(t, freq, phase):
        return np.exp(1j*phase)*(np.exp(1j*freq*t)-np.exp((-1-1j)*t))/(1+1j*(1+freq))
    assert result.status == "completed" and len(result.time) == 6
    for t, a in [*zip(result.time, result.amplitudes), (result.final_time, result.final_field)]:
        target = [reference(t, 1, -.3), 0., reference(t, 0, 0)+reference(t, 2, .7)]
        np.testing.assert_allclose(a, target, rtol=0, atol=1.e-8)
    assert result.final_time == pytest.approx(1.05)


@pytest.mark.parametrize("difference,expected", [(0,4.), (.25,2.), (.5,0.), (.75,2.)])
def test_equal_sources_same_tooth(difference,expected):
    a = Pump((Node(0, 0, hbar*1000), Node(1, 0)))
    b = replace(a, phase=math.tau*difference)
    p = Project(linear(), [0,0,0], pumps=[a,b], sample_every=10, method="RK4", step=.01)
    r = p.run()
    assert abs(r.final_field[1]/(1-math.exp(-1)))**2 == pytest.approx(expected, abs=1e-8)
    np.testing.assert_array_equal(r.amplitudes[:, [0, 2]], 0.)


@pytest.mark.parametrize("suffix", [".json",".csv"])
def test_files_preserve_sparse_nodes_and_modes(tmp_path, suffix):
    src = Pump((Node(0., .5, .2), Node(.3, power=0, power_mode="step"), Node(.8, -2.)))
    p = Project(linear(), [0,0,0], pumps=(src,replace(src,mu=-1,phase_mode="random")),
                sample_every=4, method="RK4", step=.01)
    dest = tmp_path / ("多路 input"+suffix)
    save_paths(dest,p.program)
    assert load_paths(dest,p.model) == p.pumps
    q = Project.from_json(p.to_json())
    assert q.pumps == p.pumps and q.sampling == p.sampling


def test_seeded_noise_and_laser_phases_are_independent():
    p = Project.load("examples/soliton_sweep.json").as_path()
    p = p.with_pumps([replace(p.pumps[0],phase_mode="random")])
    a,b = p.resolve_phases(),p.resolve_phases()
    assert a.pumps[0].phase != b.pumps[0].phase
    assert Project.from_json(a.to_json()).resolve_phases().pumps == a.pumps
    np.testing.assert_array_equal(a.initial,b.initial)


def test_adaptive_start_accounts_for_shifted_cold_mode_at_rest():
    # At exact rest error control alone cannot see an unexcited fast mode.
    m = replace(linear(), omega0=1.e15)
    shifted = Pump((Node(0, 0, 0, shifts_hz=((1, 1.e8),)), Node(1.e-5, 0)))
    p = Project(m, np.zeros(3), pumps=[shifted], method="DOP853", output_interval=2.e-6)
    run = p.run()
    assert run.status == "completed"
    assert 0. < run.min_step <= 1 / math.hypot(1., 1. + math.tau*1.e8)
    np.testing.assert_array_equal(run.amplitudes, 0.)
