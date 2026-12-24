import numpy as np
import pytest

from pycme import CME, Perturbation, Project


def small(seed, method="RK4"):
    m = CME(mu=np.arange(-2, 3), omega0=100., d1=2, d2=.1, g0=.5, kappa0=.4, kappa_ex=.1)
    noise = Perturbation(seed=seed, rms=.1, mu_min=-1, mu_max=1)
    settings = dict(method=method, step=.013) if method == "RK4" else dict(method=method)
    return Project(m, noise, [0, .071, .105, .203, .28, .33], **settings)


@pytest.mark.parametrize("method", ["RK4", "DOP853"])
def test_retention_never_changes_sampling_or_analysis(tmp_path, method):
    from pycme.ensemble import run_batch, read_record

    jobs = [small(seed, method) for seed in (42, 42, 43)]
    run_batch(tmp_path/"分层", jobs, window_s=.2, keep={1})
    run_batch(tmp_path/"完整", jobs[::-1], window_s=.2, full=True)
    for i, p in enumerate(jobs):
        reference = p.run()
        layered = read_record(tmp_path/"分层", i)
        full = read_record(tmp_path/"完整", 2-i)
        assert layered.status == full.status == "completed"
        assert layered.steps == full.steps == reference.steps
        assert layered.project.to_json() == p.to_json()
        np.testing.assert_array_equal(layered.indices, np.arange(6) if i == 1 else [3, 4, 5])
        np.testing.assert_array_equal(full.fields, reference.amplitudes)
        np.testing.assert_array_equal(layered.fields, full.fields[layered.indices])
        np.testing.assert_array_equal(layered.energy, full.energy)
        np.testing.assert_array_equal(layered.counts, full.counts)


def test_cancelled_prefix_reopens_without_counting_missing_tasks(tmp_path):
    from pycme.ensemble import run_batch, read_record, inventory

    path = tmp_path/"batch"
    stop = False

    def report(index, saved, total):
        nonlocal stop
        stop = index == 1 and saved == 3

    jobs = [small(seed) for seed in (10, 11, 12)]
    run_batch(path, jobs, window_s=.02, cancelled=lambda: stop, progress=report)
    assert inventory(path) == ["completed", "cancelled", "not_run"]
    item = read_record(path, 1)
    assert len(item.energy) == 3
    assert item.indices.tolist() == [2]
    np.testing.assert_array_equal(item.fields[-1], jobs[1].run().amplitudes[2])
    with pytest.raises(FileExistsError):
        run_batch(path, jobs, window_s=.2)
    with pytest.raises(ValueError):
        read_record(path, -1)


def test_corruption_and_storage_checks(tmp_path, monkeypatch):
    import h5py
    import shutil
    from pycme.ensemble import read_record, run_batch, inventory

    path = tmp_path/"batch"
    jobs = [small(42)]
    run_batch(path, jobs, window_s=.2)
    with h5py.File(path/"000000.h5", "r+") as file:
        file["indices"][0] = 7
    with pytest.raises(ValueError, match="indices"):
        read_record(path, 0)
    assert inventory(path) == ["damaged"]
    monkeypatch.setattr(shutil, "disk_usage", lambda path: type("Usage", (), {"free": 0}))
    with pytest.raises(OSError, match="space"):
        run_batch(tmp_path/"full", jobs, window_s=.2)
    assert not (tmp_path/"full").exists()


def test_a_modified_count_and_an_exchanged_input_must_not_enter_distribution(tmp_path):
    import h5py
    from pycme.ensemble import run_batch, inventory

    path = tmp_path/"counts"
    run_batch(path, [small(1), small(2)], window_s=.02)
    with h5py.File(path/"000000.h5", "r+") as f:
        f["counts"][-1] = (f["counts"][-1]+1) % 4
    (path/"000001.json").write_bytes((path/"000000.json").read_bytes())
    assert inventory(path) == ["damaged", "damaged"]


def test_missing_or_unrelated_preparation_is_detected(tmp_path):
    from pycme.ensemble import run_batch, inventory
    from pycme.jaramillo import prepare, jump

    p = prepare(radius=2, step=20e-12)
    start = p.run()
    jobs = [jump(p, start, d, x, times=[2.001e-7, 2.004e-7]) for d,x in [(0, 6.3), (4.8, 10.5)]]
    path = tmp_path/"prep"
    run_batch(path, jobs, window_s=0, preparation=(p, start))
    assert inventory(path) == ["completed"]*2
    (path/"preparation.h5").rename(path/"other.h5")
    assert inventory(path) == ["damaged"]*2


def test_sum_of_outputs_can_exceed_a_single_run_budget(tmp_path):
    from pycme.ensemble import Plan, budget, inventory, run_batch
    from pycme.project import MAX_RUN_BYTES
    from pycme.jaramillo import fixed_power

    p = fixed_power()
    jobs = [Project(p.model, p.initial, np.linspace(0, 800e-12, 801), **p.solver)]*11
    assert sum(item.estimated_bytes for item in jobs) > MAX_RUN_BYTES
    ram, disk = budget(jobs, Plan(11, 0, (), False))
    assert ram < MAX_RUN_BYTES and disk < 4*2**20
    run_batch(tmp_path/"chunk", jobs, window_s=0)
    assert inventory(tmp_path/"chunk") == ["completed"]*11


def test_snapshot_and_interruption_are_visible_on_reopen(tmp_path):
    from pycme.ensemble import run_batch, inventory, read_record

    jobs = [small(1), small(2)]
    folder = tmp_path/"snapshot"

    def change_next(index, status):
        jobs[1].preset = "E01-pair-v1"

    run_batch(folder, jobs, window_s=0, completed=change_next)
    assert read_record(folder, 1).project.preset is None

    def interrupt(index, n, total):
        if index == 1:
            assert inventory(other) == ["completed", "running", "not_run"]
            raise RuntimeError("interrupted")

    other = tmp_path/"interrupted"
    with pytest.raises(RuntimeError, match="interrupted"):
        run_batch(other, jobs+[small(3)], window_s=0, progress=interrupt)
    assert inventory(other) == ["completed", "interrupted", "not_run"]


def test_grid_order_does_not_carry_forward_the_previous_solution(tmp_path):
    from pycme.ensemble import run_batch, read_record
    from pycme.jaramillo import prepare, jump, TARGETS

    p = prepare(radius=5, step=20e-12)
    start = p.run()
    times = [2.0007e-7, 2.002e-7, 2.006e-7]
    jobs = [jump(p, start, d, x, times=times) for d, x in TARGETS]
    for index, sequence in enumerate((jobs, jobs[::-1])):
        folder = tmp_path/str(index)
        run_batch(folder, sequence, window_s=0, keep=range(4), preparation=(p, start))
        for i, (d, x) in enumerate(TARGETS):
            separate = jump(p, start, d, x, times=times).run()
            loaded = read_record(folder, 3-i if index else i)
            np.testing.assert_array_equal(loaded.fields, separate.amplitudes)
            np.testing.assert_array_equal(loaded.fields[0], start.amplitudes[-1])


@pytest.mark.parametrize("workers", [2, 4])
def test_spawn_reuses_frozen_inputs_for_reordered_jobs_and_a_short_last_chunk(tmp_path, workers):
    import multiprocessing as mp
    from pycme.ensemble import run_batch, read_record, load_plan

    jobs = [small(i) for i in [42, 43, 42, 44, 45]]
    folder = tmp_path/"多进程"
    active = {p.pid for p in mp.active_children()}
    completed = []
    run_batch(folder, jobs, window_s=.21, workers=workers,
              completed=lambda i, status: completed.append((i, status)))
    assert load_plan(folder).workers == workers
    assert completed == [(i, "completed") for i in range(5)]
    for i, p in enumerate(jobs):
        r = read_record(folder, i)
        expected = p.run()
        assert r.steps == expected.steps
        np.testing.assert_array_equal(r.fields, expected.amplitudes[r.indices])
    assert not {p.pid for p in mp.active_children()}-active


def test_spawn_cancel_stops_dispatch_and_releases_children(tmp_path):
    import multiprocessing as mp
    from pycme.ensemble import run_batch, inventory, read_record
    from pycme.jaramillo import fixed_power

    folder = tmp_path/"cancel"
    prior = {p.pid for p in mp.active_children()}
    jobs = [fixed_power(s) for s in [42, 43, 44]]
    cancel = False

    def notify(i, n, total):
        nonlocal cancel
        if n >= 2:
            cancel = True

    run_batch(folder, jobs, window_s=0, workers=2,
              cancelled=lambda: cancel, progress=notify)
    assert inventory(folder) == ["cancelled", "cancelled", "not_run"]
    assert max(len(read_record(folder, i).time) for i in range(2)) >= 2
    assert not {p.pid for p in mp.active_children()}-prior
