import json
from dataclasses import replace
import numpy as np
import pytest

from pycme import Project, Simulation, analyze
from pycme.archive import load_result, save_result
from pycme.pumps import Node, Pump
from pycme.traces import Quantity, read_curves


def project():
    base = Project.load("examples/seven_modes.json").as_path()
    first = base.pumps[0]
    off = replace(first, nodes=(first.nodes[0], Node(.475, power=0., power_mode="step"),
                                Node(1.05, detuning=.9)))
    return base.with_pumps([off, replace(first, mu=-2, key=2), replace(first,mu=-2,key=3)],
                           step=.01, sample_every=12)


def test_summary_uses_terminal_field_even_if_no_frames_requested(tmp_path):
    p = project()
    path = tmp_path / "计算 案例.json"
    p.save(path)
    sim = Simulation.load(path)
    small = sim.run()
    assert small.status == "completed"
    assert small.summary["samples"] == 9 and small.summary["steps"] == 105
    assert small.final_state.time == 1.05
    assert small.trajectory is None
    assert list(tmp_path.iterdir()) == [path]
    result = sim.run(outputs=["trajectory","final_spectrum", "input_power",
                              {"quantity":"through_mode", "mode":-2, "name":"tooth"}])
    assert result.trajectory.time[-1] == pytest.approx(.96)
    assert result.curves["input_power"][-1] == 0
    np.testing.assert_array_equal(result.final_state.amplitudes, small.final_state.amplitudes)
    assert len(result.curves["tooth"]) == 9
    assert len(result.metrics["final_spectrum"]) == 7
    assert json.loads(small.to_json())["status"] == "completed"
    artifact = tmp_path / "run.h5"
    replay = sim.run(output=artifact)
    q,r = load_result(artifact)
    np.testing.assert_array_equal(r.final_field, small.final_state.amplitudes)
    np.testing.assert_array_equal(q.hold(r, duration=.2).initial, r.final_field)
    assert replay.artifacts["hdf5"] == str(artifact)
    assert replay.trajectory is None


def test_total_minus_distinct_pumped_modes_matches_comb():
    p = project()
    r = p.run()
    for location in ("through","cavity"):
        q = [Quantity(location+"_"+k) for k in ("total","pump","comb")]
        q.extend(Quantity(location+"_mode",mode=mu) for mu in (0,-2))
        for dynamic in (False,True):
            y = read_curves(p,r.time,r.amplitudes,q,dynamic=dynamic)
            np.testing.assert_allclose(y[q[0]],y[q[1]]+y[q[2]],rtol=1e-14)
            center = np.where(r.time < .475, y[q[3]], 0.) if dynamic else y[q[3]]
            np.testing.assert_allclose(y[q[1]],center+y[q[4]],rtol=1e-14)


def test_no_new_random_draw_in_a_hold_or_replay(tmp_path):
    p = project()
    p = p.with_pumps([replace(s,phase_mode="random") for s in p.pumps])
    sim = Simulation(p)
    x,y = sim.run(),sim.run()
    assert x.pump_phases != y.pump_phases
    repeated = Simulation(x.project).run()
    np.testing.assert_array_equal(x.final_state.amplitudes, repeated.final_state.amplitudes)
    held = x.hold(duration=.5)
    assert held.pumps[1].phase == x.final_state.pump_phases[1]
    np.testing.assert_array_equal(held.initial, x.final_state.amplitudes)


def test_raw_run_matches_only_its_drawn_phases_in_a_hold_analysis_and_archive(tmp_path):
    template = Project.load("examples/multi_pump.json")
    a, b, c = template.pumps
    p = template.with_pumps([a, replace(b, phase_mode="random"), c])
    r = p.run()
    actual = Project.from_json(r.project_json).with_analysis_eta(p.postprocess_eta)
    assert actual.realized and not p.realized
    held = p.hold(r, duration=p.solver["step"]*20, frame=31)
    assert held.pumps[1].phase == actual.program.angle(1, r.time[31])
    np.testing.assert_array_equal(held.initial, r.amplitudes[31])
    assert analyze(p, r).source == analyze(actual, r).source

    archive = tmp_path / "random.h5"
    save_result(archive, p, r)
    saved, replay = load_result(archive)
    assert saved.to_json() == actual.to_json()
    np.testing.assert_array_equal(saved.run().final_field, replay.final_field)
    changed = p.with_pumps([replace(a, phase=.5), p.pumps[1], c])
    with pytest.raises(ValueError):
        changed.hold(r, duration=p.solver["step"]*20)
    with pytest.raises(ValueError):
        save_result(tmp_path / "wrong.h5", changed, r)


def test_invalid_request_and_cancellation_no_job_leak():
    sim = Simulation(project())
    with pytest.raises(ValueError):
        sim.run(outputs=[{"quantity":"through_mode","mode":10}])
    assert sim.run(cancelled=lambda: True).status == "cancelled"
    r = sim.run()
    sim.config["pumps"][0]["nodes"][0]["power"] *= 2.
    changed = sim.run()
    assert not np.array_equal(r.final_state.amplitudes, changed.final_state.amplitudes)
    sim.config["pumps"][0]["nodes"][0]["power"] *= .5
    np.testing.assert_array_equal(r.final_state.amplitudes, sim.run().final_state.amplitudes)


def test_cli_returns_one_structured_result_without_implicit_files(tmp_path, capsys):
    from pycme.__main__ import main
    source = tmp_path / "多泵.json"
    csvpath = tmp_path / "光谱.csv"
    config = project().to_dict()
    config["outputs"] = ["input_power"]
    source.write_text(json.dumps(config), encoding="utf8")
    assert main(["run", str(source)]) == 0
    body = json.loads(capsys.readouterr().out)
    assert len(body["curves"]["input_power"]) == 9
    assert body["summary"]["last_sample"] == pytest.approx(.96)
    assert body["final_state"]["time"] == 1.05
    assert "trajectory" not in body
    assert list(tmp_path.iterdir()) == [source]
    assert main(["run", str(source), "--csv", str(csvpath), "--outputs", "trajectory"]) == 0
    body = json.loads(capsys.readouterr().out)
    assert "curves" not in body and len(body["trajectory"]["time"]) == 9
    assert float(csvpath.read_text(encoding="utf-8-sig").splitlines()[1].split(",")[1]) == 1.05
    assert main(["run", str(source), "--outputs", "unknown"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "error"
