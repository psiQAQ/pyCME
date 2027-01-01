"""Analysis runs on stored data, independently of the integrator."""
from dataclasses import replace
import json

import numpy as np
import pytest

from pycme import Trajectory, analyze
from pycme.breathers import yu
from pycme.normalized import scales
from pycme.shift import helgason


def data(*, modulation=.2, speed=.7):
    p = yu(modes=33, finish=10., samples=1001)
    mu = p.model.mu
    rate, factor = scales(p.model)
    t = p.time_s*rate
    carrier = np.exp(-.05*mu**2 - 1j*np.outer(speed*t, mu))
    field = carrier*np.sqrt(1+modulation*np.sin(2*np.pi*t))[:, None]/factor
    return p, Trajectory(p.time_s, field, "completed", project_json=p.to_json())


def test_two_independent_readouts_ranges_and_no_mutation():
    project, result = data()
    original = result.amplitudes.copy()
    a = analyze(project, result, first=10, last=990, size=1024, bands=((-5, 0), (1, 5)))
    m = a.metrics
    assert m["period"] == pytest.approx(1.)
    assert m["comb"]["cycles"] >= 8
    assert m["phase_rad"] == pytest.approx(0., abs=1e-12)
    assert m["correlation"] == pytest.approx(1.)
    assert m["speed"] == pytest.approx(.7)
    assert m["peak_speed"] == pytest.approx(.7, abs=.001)
    assert m["comb_span"] == pytest.approx(.4, abs=.002)
    np.testing.assert_allclose(a.traces["band_a"], a.traces["band_b"])
    assert a.traces["time"].shape == (981,)
    assert a.spectra["frequency"][1] == pytest.approx(1/9.81)
    assert a.selection["frame"] == 990
    assert np.array_equal(original, result.amplitudes)
    assert a.selection["include_pump"] is False
    b = analyze(project, result, first=10, last=990, bands=((-5, 0), (1, 5)), include_pump=True)
    np.testing.assert_allclose(b.traces["band_a"]-a.traces["band_a"],
                               abs(original[10:991, 16]*scales(project.model)[1])**2)


def test_rotation_cannot_by_itself_prove_breathing():
    p, result = data(modulation=0., speed=2.1)
    a = analyze(p, result, size=33)
    assert a.metrics["period"] is None
    assert a.metrics["comb"]["reason"] == "low_signal"
    assert a.metrics["speed"] == pytest.approx(2.1)


def test_single_frame_keeps_spatial_information_and_has_no_time_inference():
    from pycme.analysis import analyze_frame
    p = helgason("B")
    a = analyze_frame(p, p.initial, p.time_s[0])
    assert a.metrics["reason"] == "single_frame"
    assert a.metrics["period"] is a.metrics["speed"] is None
    assert a.metrics["pattern"]["peak_count"] == 1
    assert a.metrics["peak_to_mean"] > 2
    assert a.metrics["internal"] == pytest.approx(a.metrics["pattern"]["comb_fraction"])
    rate, factor = scales(p.model)
    u = p.initial*factor
    assert a.metrics["external"] == pytest.approx(4*np.sum(abs(u[p.model.mu != 0])**2)/.32)
    assert a.metrics["residual_pump"] == pytest.approx(abs(1-2*u[p.model.pump_index]/np.sqrt(.32))**2)
    assert a.metrics["balance"] == pytest.approx(1-a.metrics["external"]-a.metrics["residual_pump"])
    assert not a.spectra


def test_missing_samples_or_missing_budget_do_not_produce_a_period():
    p, r = data()
    ind = np.arange(len(r.time)) != 700
    a = analyze(p, replace(r, time=r.time[ind], amplitudes=r.amplitudes[ind]))
    assert a.metrics["reason"] == "sampling"
    assert not a.spectra
    assert analyze(p, replace(r, status="cancelled")).metrics["period"] is None
    with pytest.raises(ValueError, match="different project"):
        analyze(yu(8., modes=33), r)
    for options in (dict(first=5, last=4), dict(first=-1), dict(size=20), dict(size=1_000_000),
                    dict(bands=((-19, -1), (0, 1))), dict(frame=2001), dict(include_pump=1)):
        with pytest.raises(ValueError):
            analyze(p, r, **options)
    with pytest.raises(InterruptedError):
        analyze(p, r, cancelled=lambda: True)


def test_no_drive_or_missing_external_coupling_and_controlled_cubic_prediction():
    from pycme.analysis import analyze_frame
    from pycme.radiation import cherenkov
    project = cherenkov()
    a = analyze_frame(project, project.initial, 0.)
    assert a.metrics["external"] is None
    assert a.metrics["prediction"]["center"] == pytest.approx(-404.91595)
    assert a.metrics["gvd_zero"] == pytest.approx(-1/.0075)
    assert a.metrics["roots"] == pytest.approx([-400])
    assert a.metrics["spectrum"]["left"]["visible"] is False
    p = yu()
    a = analyze_frame(p, p.initial, 0.)
    assert a.metrics["prediction"] is None
    assert a.metrics["spectrum"]["left"]["visible"] is None
    assert a.metrics["balance"] is None


def test_export_and_replay_exact_selection(tmp_path):
    from pycme.analysis import replay_analysis
    p, r = data()
    target = tmp_path/"复核.json"
    a = analyze(p, r, first=1, last=600, frame=96, include_pump=True, threshold_db=-24., order=8)
    a.save(target)
    decoded = json.loads(target.read_text(encoding="utf8"))
    assert decoded["version"] == 1 and decoded["format"] == "pycme-analysis"
    assert decoded["metrics"]["period"] == pytest.approx(1.)
    with pytest.raises(FileExistsError):
        a.save(target)
    replayed = replay_analysis(p, r, target)
    assert replayed.selection == a.selection
    assert replayed.metrics == a.metrics
    a.export_csv(tmp_path/"分析.csv")
    text = (tmp_path/"分析.csv").read_text(encoding="utf-8-sig")
    assert "phase_rad" in text and "rad" in text and "threshold_db" in text
    assert "frequency" in text and "band_a" in text
    with pytest.raises(ValueError, match="different"):
        replay_analysis(p, replace(r, amplitudes=r.amplitudes*2), target)


def test_unsteady_output_includes_stored_power_and_intrinsic_loss():
    from pycme.analysis import analyze_frame
    p = helgason("B", modes=7)
    u = np.zeros(7, complex)
    u[1] = 1
    for eta in (1., .5):
        a = analyze_frame(p.with_analysis_eta(eta), u/scales(p.model)[1], 0.)
        m = a.metrics
        assert m["external"] == pytest.approx(4*eta**2/.32)
        assert m["balance"] < 0
        assert m["storage"] == pytest.approx(-4*eta/.32)
        assert m["loss"] == pytest.approx(4*eta*(1-eta)/.32)
        assert m["port_residual"] == pytest.approx(0., abs=1e-12)


def test_physical_port_uses_modal_output_frequencies_and_accounts_for_storage():
    from scipy.constants import hbar
    from pycme import Project
    from pycme.analysis import analyze_frame

    p = Project.load("examples/fixed_power.json")
    # A single nonpump mode has no Kerr contribution to its own photon rate.
    field = np.zeros_like(p.initial)
    field[-1] = 1.e4j
    time = p.time_s[len(p.time_s)//4]
    m = p.model
    a = analyze_frame(p, field, time)
    weight = hbar*(m.pump_omega(p.detuning_at(time))+m.d1*m.mu[-1])/p.power_at(time)
    assert a.metrics["external"] == pytest.approx(1.e8*weight*m.kappa_ex[-1])
    assert a.metrics["loss"] == pytest.approx(1.e8*weight*m.kappa0[-1])
    assert a.metrics["storage"] == pytest.approx(-1.e8*weight*m.kappa[-1])
    assert a.metrics["port_residual"] == pytest.approx(0., abs=1.e-12)


def test_sparse_fields_never_imply_a_resolved_period_or_motion():
    p, result = data()
    sparse = replace(result, status="sparse", time=result.time[::2], amplitudes=result.amplitudes[::2])
    a = analyze(p, sparse, first=0)
    assert a.metrics["speed"] is None and a.metrics["period"] is None
    assert a.metrics["reason"] == "sparse" and a.metrics["phase_rad"] is None
    assert not a.spectra and "angle" not in a.traces
    assert a.metrics["pattern"]["peak_count"] == 1


def test_imported_selection_uses_trajectory_completeness_as_part_of_its_identity(tmp_path):
    from pycme.analysis import replay_analysis
    p, r = data()
    path = tmp_path/"analysis.json"
    analyze(p, r).save(path)
    with pytest.raises(ValueError, match="different"):
        replay_analysis(p, replace(r, status="sparse"), path)


def test_eight_angular_probes_pick_up_opposite_pulsations_hidden_in_the_mean():
    p = yu(modes=33, finish=10., samples=1001)
    rate, factor = scales(p.model)
    field = np.zeros((len(p.time_s), len(p.initial)), complex)
    field[:, p.model.mu == 0] = 1.
    modulation = .05*np.sin(2*np.pi*p.time_s*rate)
    field[:, p.model.mu == 4] = modulation[:, None]
    r = Trajectory(p.time_s, field/factor, "completed", project_json=p.to_json())
    a = analyze(p, r, order=8, first=0, size=128)
    np.testing.assert_allclose(a.traces["even"], (1+modulation)**2)
    np.testing.assert_allclose(a.traces["odd"], (1-modulation)**2)
    assert "even" not in analyze(p, r, order=7, size=128).traces
    from pycme.case_metrics import angular_readings
    m = angular_readings(a.traces)
    assert m["period"] == pytest.approx(1.)
    assert abs(m["phase_rad"]) == pytest.approx(np.pi, abs=.001)
    assert m["even_span"] > .19 and m["odd_span"] > .19
    # The maximum switches between the two positions twice per local cycle.
    assert np.ptp(a.traces["total"]) < .003
    assert a.metrics["period"] == pytest.approx(.5)


def test_lucas_frequency_and_bao_same_side_band_are_independent_of_mirror_phase():
    from pycme import Trajectory
    from pycme.analysis import reading_unit
    from pycme.breathers import bao, lucas
    from pycme.case_metrics import measure_point
    from pycme.normalized import scales

    for name, project in [("lucas44", lucas(4.4, 6.4, modes=33, finish=12., samples=1201)),
                          ("bao", bao(modes=33, samples=3001))]:
        rate, scale = scales(project.model)
        mu = project.model.mu
        time = project.time_s*rate
        y = .2*np.cos(2*np.pi*time)
        field = np.zeros((len(time), len(mu)), complex)
        field[:, abs(mu) == 1] = np.sqrt(1+y[:, None])
        field[:, abs(mu) == 10] = .1*np.sqrt(1-y[:, None])
        result = Trajectory(project.time_s, field/scale, "completed")
        m, _ = measure_point(name, project, result)
        assert m["phase_rad"] == pytest.approx(0., abs=1.e-12)
        if name == "bao":
            assert abs(m["wing_phase_rad"]) == pytest.approx(np.pi, abs=1.e-9)
            assert reading_unit("metrics.wing_phase_rad") == "rad"
        else:
            assert m["frequency_hz"] == pytest.approx(np.pi*250000)


def test_two_beams_on_one_tooth_use_the_coherent_input_for_port_balance():
    from examples.multi_pump import make_project
    from pycme.analysis import analyze_frame
    from pycme.traces import Quantity, read_curves

    project = make_project()
    t = 4/project.program.rate
    field = np.linspace(.1, .5, len(project.initial))*np.exp(.4j)/scales(project.model)[1]
    metrics = analyze_frame(project, field, t).metrics
    # X1 is still ramping, auxiliary sources have a fixed quarter-turn difference.
    x = 2.4+.6*4/4.25+.36+.09
    assert metrics["x"] == pytest.approx(x)
    mask = ~np.isin(project.model.mu, [0, 2])
    assert metrics["internal"] == pytest.approx(np.sum(abs(field[mask])**2)/np.sum(abs(field)**2))
    keys = [Quantity("through_comb"), Quantity("through_pump")]
    curves = read_curves(project, [t], field[None, :], keys)
    assert metrics["external"] == pytest.approx(curves[keys[0]][0]/x)
    assert metrics["residual_pump"] == pytest.approx(curves[keys[1]][0]/x)
    assert metrics["port_residual"] == pytest.approx(0., abs=1.e-12)
    assert metrics["prediction"] is None


@pytest.mark.parametrize("physical", [True, False])
def test_zero_coherent_input_has_no_conversion_ratio(physical):
    from pycme import Node, Project, Pump
    from pycme.analysis import analyze_frame
    from pycme.observables import relative_output

    p = Project.load("examples/seven_modes.json" if physical else "examples/multi_pump.json")
    nodes = (Node(0., 0., 1.e-32 if physical else 1.), Node(p.sampling.end, 0.))
    q = p.with_pumps((Pump(nodes, mu=-1), Pump(nodes, mu=-1, phase=np.pi)))
    m = analyze_frame(q, q.initial, 0.).metrics
    assert m["port_reason"] == "no_pump"
    assert m["balance"] is None and m["external"] is None
    if not physical:
        out = relative_output(q, q.initial[None, :], .5, times=[0.])
        assert np.isnan(out.total[0]) and np.isnan(out.comb[0])


def test_physical_balance_uses_the_whole_reference_grid_for_offset_drives():
    from pycme import Node, Pump, Project
    from pycme.analysis import analyze_frame

    p = Project.load("examples/seven_modes.json")
    a = Pump([Node(0., .2, 1.3e-32), Node(1., .5)], mu=2)
    b = Pump([Node(0., .7, .6e-32), Node(1., .6)], mu=-1)
    q = p.with_pumps((a,b))
    m = analyze_frame(q, q.initial, .3).metrics
    assert m["external"] > 0
    assert m["port_residual"] == pytest.approx(0., abs=1.e-12)
