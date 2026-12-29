"""Exercise storage, cancellation and replay through real short RK4 trajectories."""
import json

import numpy as np
import pytest

from pycme import run_case_study
from pycme.case_study import load_case_study
from pycme.case_protocols import Point


@pytest.fixture
def short_points(monkeypatch):
    from pycme import case_study
    from pycme.case_protocols import experiments

    def short(name, **kwargs):
        output = []
        for p in experiments(name, **kwargs):
            values = p.values.copy()
            if name == "selection":
                values.update(end=.1, sample=.01)
            elif name == "map-a":
                values.update(finish=.2, modes=7, samples=11)
            else:
                values.update(finish=.2, modes=33, samples=11)
            output.append(Point(p.preset, values, p.parent, p.path))
        return output
    monkeypatch.setattr(case_study, "experiments", short)


def test_seed_only_resume_and_pair_intervals(tmp_path, short_points):
    folder = tmp_path/"复核"
    done = []
    report = run_case_study("selection", seed_start=93, pairs=2, folder=folder,
                            cancelled=lambda: len(done) == 1,
                            completed=lambda i, row: done.append(i))
    assert report.status == "cancelled"
    assert done == [0]
    assert report.statistics["n"] == 2
    assert report.statistics["unfinished"] == 3
    first = load_case_study(folder)
    assert first.rows[0]["status"] == "completed"
    assert first.rows[1]["status"] == "pending"
    assert not first.fields
    with pytest.raises(ValueError, match="match"):
        run_case_study("selection", seed_start=92, pairs=2, folder=folder, resume=True)
    resumed = run_case_study("selection", seed_start=93, pairs=2, folder=folder, resume=True,
                             completed=lambda i, row: done.append(i))
    assert resumed.status == "completed"
    assert done == [0, 1, 2, 3]
    assert resumed.rows[0] == first.rows[0]
    assert not list(folder.glob("*.h5"))
    assert len({row["input"] for row in resumed.rows}) == 4
    p, r = resumed.replay(0)
    assert p.preset == "E10-free-v1" and r.status == "completed"
    assert resumed.statistics["unfinished"] == 0
    assert resumed.statistics["before"]["count"] == 0
    assert resumed.statistics["after"]["count"] == 2
    assert resumed.statistics["transitions"] == {"undetermined": {"8": 2}}
    assert sum(v["count"] for v in resumed.statistics["classes"]["before"].values()) == 2
    path = tmp_path/"统计.csv"
    resumed.export_csv(path)
    assert "seed" in path.read_text("utf-8-sig") and "status" in path.read_text("utf-8-sig")
    with pytest.raises(FileExistsError):
        resumed.export_csv(path)


def test_map_cells_keep_the_full_final_field_and_full_storage_is_opt_in(tmp_path, short_points):
    folder = tmp_path/"map"
    report = run_case_study("map-a", folder=folder)
    opened = load_case_study(folder)
    assert len(opened.fields) == len(report.fields) == 9
    assert not list(folder.glob("*.h5"))
    for i in (0, 4, 8):
        p, r = opened.replay(i)
        assert p.same_calculation(report.project(i))
        np.testing.assert_array_equal(opened.fields[i], r.amplitudes[-1])
        assert "external" in report.rows[i]["metrics"]
        assert report.rows[i]["state"] in ("unsettled", "cw", "single", "multiple", "undetermined")
    with pytest.raises((FileExistsError, ValueError)):
        run_case_study("map-a", folder=folder)
    full = run_case_study("selection", folder=tmp_path/"full", pairs=1, full=True)
    assert len(list(full.folder.glob("*.h5"))) == 2
    assert full.replay(1)[1].status == "completed"


def test_inherited_points_replay_from_the_serialized_parent(tmp_path, short_points):
    folder = tmp_path/"inherit"
    run_case_study("lucas44", folder=folder)
    report = load_case_study(folder)
    assert len(report.rows) == 6
    assert np.array_equal(report.project(5).initial, report.fields[4])
    assert not np.array_equal(report.project(2).initial, report.project(5).initial)
    np.testing.assert_array_equal(report.replay(5)[1].amplitudes[-1], report.fields[5])
    row_path = folder/"point-0005.json"
    data = json.loads(row_path.read_text("utf-8"))
    data["field"][0][0] += 1.
    row_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="record"):
        load_case_study(folder)


def test_study_rejects_unknown_options_before_running(tmp_path):
    for kwargs in ({"backend": "auto"}, {"backend": "cuda", "workers": 2}, {"workers": 0},
                   {"pairs": 0}, {"full": True}, {"resume": True}):
        with pytest.raises(ValueError):
            run_case_study("selection", **kwargs)


def test_cli_runs_and_reopens_a_specific_task(tmp_path, capsys, short_points):
    from pycme.__main__ import main
    from pycme.archive import load_result

    folder = tmp_path/"配对"
    csv = tmp_path/"统计.csv"
    output = tmp_path/"单次结果.h5"
    args = ["case-study", "selection", str(folder), "--lang", "zh-CN"]
    assert main(args+["--pairs", "1", "--seed-start", "61", "--csv", str(csv)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["statistics"]["n"] == 1
    assert report["tasks"] == 2 and report["status"] == "completed"
    assert main(args+["--task", "2", "--output", str(output)]) == 0
    p, r = load_result(output)
    assert p.preset == "E10-roll-v1"
    assert r.status == "completed"
    assert main(args+["--task", "0", "--output", str(tmp_path/"other.h5")]) == 2
    assert main(args+["--inspect", "--csv", str(csv)]) == 2


def test_parallel_full_results_validate_the_record_and_original_input(tmp_path, short_points):
    from pycme.archive import load_result
    import h5py

    folder = tmp_path/"多进程"
    run_case_study("selection", folder=folder, pairs=2, full=True, workers=2)
    archived = load_case_study(folder)
    p, r = archived.replay(0)
    assert r.status == "completed"
    assert p.same_calculation(archived.project(0))
    with h5py.File(folder/"result-0001.h5", "r+") as h5:
        h5["amplitudes"][-1, -1] += 100.
    assert load_result(folder/"result-0001.h5")[1].status == "completed"
    with pytest.raises(ValueError, match="match"):
        archived.replay(0)


def test_seed_only_replay_rejects_changed_fields(tmp_path, short_points, monkeypatch):
    from dataclasses import replace
    import pycme

    report = run_case_study("selection", pairs=1, folder=tmp_path/"seeds")
    run = pycme.run_project

    def different(*a, **kw):
        result = run(*a, **kw)
        values = result.amplitudes.copy()
        values[-1, 20] += 100.
        return replace(result, amplitudes=values)
    monkeypatch.setattr(pycme, "run_project", different)
    with pytest.raises(ValueError, match="differ"):
        report.replay(0)


def test_lucas_frequency_and_bao_same_side_band_are_independent_of_mirror_phase():
    from pycme import Trajectory
    from pycme.analysis import reading_unit
    from pycme.breathers import bao, lucas
    from pycme.case_study import measure_point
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


@pytest.mark.parametrize("name,batch", [("selection", 128), ("map-b", 52), ("alternating", 4)])
def test_study_budget_counts_simultaneous_fields_and_one_shared_schedule(name, batch):
    from pycme.case_protocols import experiments, prepare_point
    from pycme.case_study import study_budget
    from pycme.cuda_plan import schedule, device_bytes

    points = experiments(name, mode="research")
    p = prepare_point(points[0])
    host, disk, device = study_budget(points, backend="cuda")
    rows = schedule(p)
    n = len(p.initial)
    assert host == batch*p.estimated_bytes + rows.nbytes
    assert device == device_bytes(batch, n, len(p.time_s)-1, n, rows.shape)
    assert max(host, device) <= 2**30
    assert study_budget(points) == (p.estimated_bytes, disk, 0)
    assert study_budget(points, full=True, backend="cuda")[1] > disk


def test_resume_only_adopts_complete_matching_orphan_trajectories(tmp_path, short_points):
    import h5py
    from shutil import copyfile

    source = tmp_path/"full"
    run_case_study("selection", pairs=1, folder=source, full=True)
    for status in ("completed", "cancelled"):
        folder = tmp_path/status
        folder.mkdir()
        for name in ("case-study.json", "result-0001.h5"):
            copyfile(source/name, folder/name)
        if status == "cancelled":
            with h5py.File(folder/"result-0001.h5", "r+") as data:
                data.attrs["status"] = status
            with pytest.raises(ValueError, match="another result"):
                run_case_study("selection", pairs=1, folder=folder, full=True, resume=True)
            assert not (folder/"point-0001.json").exists()
        else:
            reopened = run_case_study("selection", pairs=1, folder=folder, full=True, resume=True)
            assert reopened.replay(0)[1].status == "completed"
