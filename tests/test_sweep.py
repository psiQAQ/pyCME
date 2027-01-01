"""Continuous frequency sweeps with changes of speed and internal holds."""

import json

import numpy as np
import pytest

from pycme import CME, Project, Scan
from pycme.archive import load_result, save_result
from pycme.cuda_plan import schedule
from pycme.normalized import normalized_project, scales
from pycme.parameters import exchange_coordinates


def test_bundled_sweep_is_a_portable_input_snapshot():
    from pycme.sweep import soliton_sweep
    saved = Project.load("examples/soliton_sweep.json")
    source = soliton_sweep()
    assert saved.same_calculation(source)
    assert saved.perturbation.seed == 5
    assert saved.time_s.size == 4761 and len(saved.pumps[0].nodes) == 11


def linear_project(**solver):
    model = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
    scan = Scan(start_s=0., stop_s=1., end_rad_s=0.,
                knots=((.25, 3.), (.625, 3.), (.75, 2.)))
    return Project(model, [1+.5j], [0., .125, .5, .625, .75, .9, 1., 1.2], scan=scan, **solver)


@pytest.mark.parametrize("solver", [{}, {"method": "RK4", "step": .0007}])
def test_integrated_phase_including_unobserved_corner_hold_and_change_of_slope(tmp_path, solver):
    project = linear_project(**solver)
    t = project.time_s
    # Integrate 1+8t up to 1/4, then 3 up to 5/8, then 3-8(t-5/8).
    phase = t + 4*t**2 - 4*np.maximum(t-.25, 0)**2 - 4*np.maximum(t-.625, 0)**2
    phase += 4*np.maximum(t-1, 0)**2
    expected = (1+.5j)*np.exp(-t-1j*phase)
    result = project.run()
    assert result.status == "completed"
    np.testing.assert_array_equal(result.time, t)
    err = np.max(abs(result.amplitudes[:, 0]-expected))
    print(solver, "piecewise analytic", err)
    assert err <= 1e-8
    save_result(tmp_path/"r.h5", project, result)
    loaded, trajectory = load_result(tmp_path/"r.h5")
    assert loaded.scan == project.scan
    np.testing.assert_array_equal(trajectory.amplitudes, result.amplitudes)
    assert [loaded.detuning_at(x) for x in (.125, .25, .5, .625, .75, 1.1)] == [2,3,3,3,2,0]


def test_all_cuda_rk4_stages_use_physical_schedule_and_cover_each_sample_once():
    source = linear_project(method="RK4", step=.03)
    project = source.with_pumps(source.pumps, sample_every=4)
    rows = schedule(project)
    t = np.cumsum(rows[:, 0])-rows[:, 0]
    for index, fraction in enumerate((0., .5, 1.)):
        expected = np.interp(t+fraction*rows[:, 0], [0., .25, .625, 1.], [1., 3., 3., 0.])
        np.testing.assert_allclose(rows[:, 2+index*3], expected, atol=1e-12)
    np.testing.assert_array_equal(rows[rows[:, 1] != 0, 1], np.arange(1, len(project.time_s)))


def test_seven_mode_continuous_ramp_against_direct_sum_and_adaptive_steps():
    base = normalized_project(modes=7, alpha=-1., step=.001, x=3., end_alpha=None,
                              finish=2., samples=31, rms=.02)
    rate, _ = scales(base.model)
    scan = Scan(start_s=0., stop_s=1.9/rate, end_rad_s=2.*rate,
                knots=((.35/rate, rate), (.73/rate, rate), (1.17/rate, 1.4*rate)))
    inputs = base.model, base.initial, base.time_s
    ref = Project(*inputs, scan=scan, normalized=True, method="DOP853", nonlinear="direct",
                  rtol=1e-12, atol=1e-13).run()
    trial = Project(*inputs, scan=scan, normalized=True, method="RK4", nonlinear="fft",
                    step=.001/rate).run()
    assert ref.status == trial.status == "completed"
    err = np.linalg.norm(trial.amplitudes-ref.amplitudes, axis=1)/np.linalg.norm(ref.amplitudes, axis=1)
    print("seven-mode direct vs FFT", err.max())
    assert err.max() <= 1e-8


def test_normalized_parameters_keep_intermediate_detunings_and_legacy_json():
    base = normalized_project()
    assert set(json.loads(base.to_json())["scan"]) == {"start_s", "stop_s", "end_rad_s"}
    rate, _ = scales(base.model)
    scan = Scan(start_s=0., stop_s=60/rate, end_rad_s=3.1*rate,
                knots=((20/rate, rate), (35/rate, rate)))
    source = Project(base.model, base.perturbation, base.time_s, normalized=True, scan=scan, **base.solver)
    loaded = Project.from_json(source.to_json())
    assert loaded.to_dict() == source.to_dict()
    other = exchange_coordinates(loaded)
    assert other.detuning_at(26.) == pytest.approx(1.)
    assert other.detuning_at(47.5) == pytest.approx(2.05)


@pytest.mark.parametrize("knots", [None, "points", [(1.,)], [(0., 1.)], [(1., 1.)],
                                   [(.75, 2.), (.5, 2.)], [(.5, 2.), (.5, 1.)],
                                   [(.2, float("nan"))], [(.5, True)], [(.5, 100.)], [(.5, 80.)]])
def test_refuse_malformed_or_unstable_interior_nodes(knots):
    with pytest.raises(ValueError):
        model = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
        Project(model, [1], [0, 1], scan=Scan(start_s=0., stop_s=1., end_rad_s=0., knots=knots),
                method="RK4", step=.1)
