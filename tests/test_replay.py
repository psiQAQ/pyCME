import json

import numpy as np
import pytest

from pycme.jaramillo import fixed_power
from pycme.study import Study


def test_thousand_seed_batch_is_one_recipe_without_numerical_results(tmp_path):
    from pycme.replay import SeedBatch

    path = tmp_path/"试验 1"
    job = Study(seed=10000, count=1000, workers=4)
    SeedBatch.create(path, job)
    assert list(path.iterdir()) == [path/"seeds.json"]
    text = (path/"seeds.json").read_text(encoding="utf-8")
    assert len(text.encode()) < 8192
    assert '"real"' not in text and '"amplitudes"' not in text
    meta = json.loads(text)
    assert meta["environment"]["numpy"] == np.__version__
    assert meta["environment"]["dtype"] == "complex128"
    assert meta["protocol"]["fft_length"] == 1029
    assert meta["protocol"]["rng"] == "PCG64-center-out-v2"
    reopened = SeedBatch.open(path)
    assert reopened.study == job
    assert reopened.report().distribution is None
    assert reopened.record(0) is None
    assert reopened.report().rows[-1].seed == 10999
    assert reopened.report().rows[-1].status == "not_run"
    with pytest.raises(FileExistsError):
        SeedBatch.create(path, Study())
    assert SeedBatch.open(path).study == job


def test_pre_migration_seed_manifest_keeps_its_draw_order(tmp_path):
    from pycme.replay import SeedBatch

    path = tmp_path/"legacy"
    SeedBatch.create(path, Study(seed=42, count=1), radius=3, step=2.5e-10)
    file = path/"seeds.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    data["protocol"]["rng"] = "PCG64-normal-pairs-v1"
    file.write_text(json.dumps(data), encoding="utf-8")
    legacy = SeedBatch.open(path)
    legacy.run()
    noise = legacy.record(0).project.perturbation
    draws = np.random.Generator(np.random.PCG64(42)).standard_normal((7, 2))
    expected = noise.rms*(draws[:, 0]+1j*draws[:, 1])/np.sqrt(2)
    np.testing.assert_array_equal(legacy.record(0).fields[0], expected)
    data["environment"]["implementation"] = "source:old"
    file.write_text(json.dumps(data), encoding="utf-8")
    readonly = SeedBatch.open(path)
    with pytest.raises(ValueError, match="implementation"):
        readonly.run()


def test_e03_replay_reconstructs_selected_seed_in_memory_only(tmp_path):
    from pycme.replay import SeedBatch

    path = tmp_path/"my batch"
    study = Study(seed=43, count=3)
    batch = SeedBatch.create(path, study, radius=3, step=2.5e-10)
    raw = (path/"seeds.json").read_bytes()
    batch.run(index=1)
    assert [r.status for r in batch.report().rows] == ["not_run", "completed", "not_run"]
    assert batch.report().distribution.samples == 1
    assert batch.report().rows[1].stored == 0
    expected = fixed_power(44, radius=3, step=2.5e-10)
    result = expected.run()
    for run in (batch, SeedBatch.open(path)):
        if run is not batch:
            assert run.record(1) is None
            run.run(index=1)
        replay = run.record(1)
        assert replay.project.to_json() == expected.to_json()
        np.testing.assert_array_equal(replay.time, result.time)
        np.testing.assert_array_equal(replay.fields, result.amplitudes)
        assert run.report().rows[1].diagnosis.peaks == replay.counts[-1]
    assert list(path.iterdir()) == [path/"seeds.json"]
    assert raw == (path/"seeds.json").read_bytes()


def test_grid_replays_the_shared_preparation_and_keeps_blind_review_separate(tmp_path):
    from pycme.jaramillo import jump, prepare
    from pycme.replay import SeedBatch

    path = tmp_path/"work points"
    s = Study(seed=47, targets=((4.8, 6.3), (0., 6.3)))
    batch = SeedBatch.create(path, s, radius=3, step=2.5e-10)
    assert [r.delta for r in batch.report().rows] == [4.8, 0.]
    batch.run()
    prepared = prepare(47, radius=3, step=2.5e-10)
    start = prepared.run()
    assert batch.report().distribution is None
    for i, (d, x) in enumerate(s.targets):
        expected = jump(prepared, start, d, x).run()
        np.testing.assert_array_equal(batch.record(i).fields, expected.amplitudes)
        assert batch.report(recommend=False).rows[i].paper is None
        assert batch.report(recommend=False).rows[i].diagnosis.candidate is None
    assert batch.report().rows[0].paper == "SCS"
    assert batch.report().rows[0].diagnosis.candidate is not None
    assert list(path.iterdir()) == [path/"seeds.json"]
    batch.review(1, "SMI")
    replay = SeedBatch.open(path)
    assert replay.report(recommend=False).rows[1].human == "SMI"
    with pytest.raises(ValueError):
        replay.review(0, "SCS")
    replay.run(1)
    np.testing.assert_array_equal(replay.record(1).fields, batch.record(1).fields)
    assert replay.record(0) is None


def test_environment_drift_and_invalid_protocol_never_run_silently(tmp_path):
    from pycme.replay import SeedBatch

    path = tmp_path/"drift"
    batch = SeedBatch.create(path, Study(count=1), radius=2, step=2.5e-10)
    file = path/"seeds.json"
    original = file.read_text(encoding="utf-8")
    data = json.loads(original)
    data["environment"]["numpy"] = "other"
    file.write_text(json.dumps(data), encoding="utf-8")
    reopened = SeedBatch.open(path)
    assert "numpy" in reopened.differences()
    with pytest.raises(ValueError, match="numpy"):
        reopened.run()
    assert not reopened.record(0)
    with pytest.raises(ValueError, match="记录"):
        batch.run()
    for change in (dict(unknown=1), dict(seed=True), dict(targets=[["abc", 6.3]]),
                   dict(protocol={}), dict(count=10001), dict(environment=[])):
        file.write_text(json.dumps({**json.loads(original), **change}), encoding="utf-8")
        with pytest.raises(ValueError):
            SeedBatch.open(path)
    data = json.loads(original)
    data["protocol"]["noise_mu"][1] = 0
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        SeedBatch.open(path)
    file.write_text('{"seed":1,"seed":2}', encoding="utf-8")
    with pytest.raises(ValueError):
        SeedBatch.open(path)


def test_parallel_job_keeps_a_bounded_live_view_and_never_duplicates_samples(tmp_path):
    import multiprocessing as mp
    from pycme.replay import SeedBatch

    path = tmp_path/"small"
    job = Study(seed=43, count=5, workers=2)
    batch = SeedBatch.create(path, job, radius=3, step=5e-10)
    prior = {p.pid for p in mp.active_children()}
    seen = []
    batch.run(completed=lambda i,status: seen.append((i,status)))
    assert seen == [(i,"completed") for i in range(5)]
    assert batch.record(0) is None
    assert all(batch.record(i) is not None for i in range(1,5))
    assert batch.report().distribution.samples == 5
    np.testing.assert_array_equal(batch.record(4).fields,
                                  fixed_power(47,radius=3,step=5e-10).run().amplitudes)
    batch.run(0)
    assert batch.report().distribution.samples == 5
    assert batch.record(0) is not None
    assert not {p.pid for p in mp.active_children()}-prior
    assert len(list(path.iterdir())) == 1
    ram, disk = SeedBatch.estimate(job)
    assert (path/"seeds.json").stat().st_size <= disk < 65536
    assert ram < 1024**3


def test_cancellation_never_mixes_prior_completions_into_a_new_attempt(tmp_path):
    from pycme.replay import SeedBatch

    path = tmp_path/"cancel"
    b = SeedBatch.create(path, Study(count=2), radius=3, step=5e-10)
    b.run(1)
    assert b.report().distribution.samples == 1
    calls = []
    b.run(progress=lambda i,n,total: calls.append(i), cancelled=lambda: bool(calls))
    report = b.report()
    assert [r.status for r in report.rows] == ["cancelled", "not_run"]
    assert b.record(1) is None and report.distribution is None
    assert b.record(0).status == "cancelled"
    assert len(b.record(0).time) < 801
    assert [r.status for r in SeedBatch.open(path).report().rows] == ["not_run"]*2
    assert [p.name for p in path.iterdir()] == ["seeds.json"]
    for invalid in (-1, 2, True, .1):
        with pytest.raises(ValueError):
            b.run(invalid)


def test_cli_inspects_before_replay_and_uses_one_based_task_numbers(tmp_path, capsys):
    from pycme.__main__ import main
    from pycme.replay import SeedBatch

    path = tmp_path/"配方"
    SeedBatch.create(path, Study(count=3), radius=3, step=5e-10)
    assert main(["replay",str(path)]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert preview["tasks"] == 3 and preview["differences"] == []
    assert preview["status"] == "inputs_only"
    csv_path = tmp_path/"输出.csv"
    assert main(["replay",str(path),"--task","2","--csv",str(csv_path)]) == 0
    response = json.loads(capsys.readouterr().out)
    assert response["completed"] == 1 and response["seed"] == 43
    assert response["steps"] == 4000 and response["samples"] == 801
    assert response["end_s"] == 2e-6 and response["peak_w"] > 0
    assert response["scan_end_delta"] == 12.42
    assert response["initial_x"] == pytest.approx(18.905197437, abs=1e-9)
    assert "x" not in response
    assert response["energy_j"] > 0 and response["width_s"] is None
    assert "2,completed,,43," in csv_path.read_text(encoding="utf-8-sig")
    assert main(["replay",str(path),"--task","0"]) == 2
    assert "task" in capsys.readouterr().err
    assert main(["replay",str(path),"--all","--csv",str(csv_path)]) == 2
    assert "exists" in capsys.readouterr().err
    assert main(["replay", str(path), "--all"]) == 0
    all_rows = json.loads(capsys.readouterr().out)
    assert all_rows["completed"] == sum(all_rows["peak_counts"]) == 3
    assert all_rows["failed"] == []
    assert all_rows["status"] == "completed"
    assert all_rows["peak_mode"] == [0] and all_rows["peak_cdf"] == [1.]*9
    assert all_rows["single_ci_95"] == pytest.approx([0., 1-.025**(1/3)])
    assert all_rows["figure_cdf_distance"] == pytest.approx(.994)
    assert [p.name for p in path.iterdir()] == ["seeds.json"]


def test_cli_exposes_environment_drift_and_keeps_unblinded_labels_out_of_stdout(tmp_path, capsys):
    from pycme.__main__ import main
    from pycme.replay import SeedBatch

    folder = tmp_path/"点"
    SeedBatch.create(folder, Study(targets=((0., 6.3),)), radius=3, step=5e-10)
    assert main(["replay", str(folder), "--task", "1"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["delta"] == 0 and info["x"] == 6.3
    assert info["samples"] == 721 and info["end_s"] == 2.e-6
    assert "candidate" not in info and "paper" not in info
    manifest = folder/"seeds.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["environment"]["numpy"] = "another version"
    manifest.write_text(json.dumps(data), encoding="utf-8")
    assert main(["replay", str(folder)]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert preview["differences"] == ["numpy"]
    assert preview["current_values"] == {"numpy": np.__version__}
    assert main(["replay", str(folder), "--all"]) == 2
    assert [p.name for p in folder.iterdir()] == ["seeds.json"]


def test_opened_snapshot_cannot_be_relabelled_or_reviewed_by_a_noninteger_index(tmp_path):
    from pycme.replay import SeedBatch

    batch = SeedBatch.create(tmp_path/"snapshot", Study(), radius=3, step=5e-10)
    for key, value in [("study", Study(seed=111)), ("step", 1e-10), ("radius", 5)]:
        with pytest.raises(AttributeError):
            setattr(batch, key, value)
    for bad in (True, 1.0, -1, 2):
        with pytest.raises(ValueError):
            batch.record(bad)
        with pytest.raises(ValueError):
            batch.review(bad, "SMI")
    file = batch.folder/"seeds.json"
    original = file.read_text(encoding="utf-8")
    for key, val in (("fft_workers", True), ("extra", None), ("settings", {"env":1})):
        data = json.loads(original)
        data["environment"][key] = val
        file.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(ValueError):
            SeedBatch.open(batch.folder)


def test_preflight_rejects_an_unstable_hold_before_writing_or_preparing(tmp_path):
    from pycme.replay import SeedBatch

    s = Study(targets=((0., 6.3), (30., 6.3)))
    path = tmp_path/"unstable"
    with pytest.raises(ValueError, match="unstable"):
        SeedBatch.create(path, s, radius=3, step=5e-10)
    assert not path.exists()
    with pytest.raises(ValueError, match="unstable"):
        s.preparation(None, None, radius=3, step=5e-10)


def test_replay_distinguishes_preparation_cancellation_from_interrupt(tmp_path):
    from pycme.replay import SeedBatch

    batch = SeedBatch.create(tmp_path/"grid", Study(targets=((0.,6.3),)),
                             radius=3, step=5e-10)
    seen = []
    batch.run(cancelled=lambda: bool(seen), progress=lambda i,n,total: seen.append(i))
    assert seen == [-1]
    assert batch.last_status == "cancelled"
    assert batch.report().rows[0].status == "not_run"
    assert batch.record(0) is None

    def interrupt(i, n, total):
        if i == 0:
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        batch.run(progress=interrupt)
    assert batch.last_status == batch.report().rows[0].status == "interrupted"
    batch.run()
    assert batch.last_status == batch.report().rows[0].status == "completed"
    assert SeedBatch.open(batch.folder).last_status == "inputs_only"


def test_seed_reviews_stay_bound_to_the_original_input_and_export(tmp_path):
    from pycme.replay import SeedBatch
    from pycme.study import export_chart_data

    path = tmp_path/"reviews"
    study = Study(targets=((0., 6.3),))
    batch = SeedBatch.create(path, study, radius=3, step=5e-10)
    batch.run()
    batch.review(0, "SMI")
    batch.review(0, "?")
    hidden = SeedBatch.open(path).report(recommend=False)
    assert hidden.rows[0].human == "?"
    export_chart_data(path, path/"chart", batch.report(recommend=False), "human")
    info = json.loads((path/"chart"/"protocol.json").read_text(encoding="utf-8"))
    assert info["input_file"] == "../seeds.json"
    assert "preparation.h5" not in str(info)
    assert not info["agreements"] and not info["disagreements"]
    file = path/"seeds.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    data["seed"] += 1
    file.write_text(json.dumps(data), encoding="utf-8")
    assert SeedBatch.open(path).report().rows[0].human is None
    with pytest.raises(ValueError, match="原种子记录"):
        export_chart_data(path, path/"wrong", batch.report(), "human")
    assert not (path/"wrong").exists()
    (path/"batch.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        SeedBatch.open(path)


def test_windows_runtime_and_study_metadata_do_not_query_wmi(monkeypatch):
    import os
    import platform
    import sys
    from types import SimpleNamespace

    from pycme.replay import environment
    from pycme.version import runtime_info

    if sys.platform != "win32":
        pytest.skip("Windows host metadata")
    expected_machine = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ["PROCESSOR_ARCHITECTURE"]

    def forbidden():
        pytest.fail("A worker requested system information through Windows WMI")

    with monkeypatch.context() as guard:
        for name in ("machine", "processor", "platform", "system", "release"):
            guard.setattr(platform, name, forbidden)
        runtime = runtime_info(SimpleNamespace(amplitudes=np.zeros(3, dtype=complex)))
        study = environment()
    assert study["machine"] == runtime["device"] == expected_machine
    assert study["processor"] == os.environ["PROCESSOR_IDENTIFIER"]
    assert str(sys.getwindowsversion().build) in study["system"]
