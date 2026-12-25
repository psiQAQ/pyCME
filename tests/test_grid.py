from dataclasses import replace

import numpy as np
import pytest

from pycme import CME, Project
from pycme.grid import GridSpec, run_grid


def example():
    model = CME(mu=np.arange(-3, 4), omega0=2*np.pi*193e12, d1=2*np.pi*100e9,
                kappa0=2e8, kappa_ex=2e8, d2=1e7, g0=2., power=.002)
    return Project(model, np.arange(7)*(.1+.2j), [0., 1e-9], method="RK4", step=1e-11)


def test_power_detuning_grid_matches_four_independent_projects():
    p = example()
    spec = GridSpec([-50., 20.], [1., 3.], duration_s=2e-10, samples=5)
    result = run_grid(p, spec)
    assert result.status == "completed"
    assert len(result.points) == 4
    for point in result.points:
        detuning = 2*np.pi*1e6*spec.detunings[point.col]
        power = .001*spec.powers[point.row]
        direct = Project(replace(p.model, detuning=detuning, power=power),
                         p.initial, np.linspace(0., 2e-10, 5), **p.solver).run()
        assert point.status == "completed"
        np.testing.assert_array_equal(point.field, direct.amplitudes[-1])
        assert point.metrics["energy_j"] > 0
        assert point.candidate == "?"
        assert point.trajectory is None


def test_preflight_checks_the_extreme_points_before_running_and_masks_unscaled_si():
    from pycme.grid import estimate_grid

    p = example()
    base = GridSpec([-50., 20.], [1., 3.], duration_s=2e-10, samples=5)
    estimate = estimate_grid(p, base)
    assert (estimate.points, estimate.steps) == (4, 80)
    assert estimate.working_bytes > 0 and estimate.output_bytes >= 4*7*16
    with pytest.raises(ValueError, match="unstable"):
        run_grid(p, replace(base, detunings=[0., 1e6]))
    with pytest.raises(ValueError):
        replace(base, powers=[1., 1.])
    normalized = Project(p.model, p.initial, p.time_s, normalized=True, **p.solver)
    with pytest.raises(ValueError):
        estimate_grid(normalized, base)
    spec = replace(base, units="normalized")
    point = run_grid(normalized, spec).points[0]
    assert point.alpha == -50 and point.x == pytest.approx(1.)
    assert point.power_mw is point.detuning_mhz is point.metrics["energy_j"] is None
    assert point.metrics["energy_u"] == pytest.approx(1e-8*np.vdot(point.field, point.field).real)


@pytest.mark.parametrize("mode", ["branch", "dwell"])
def test_branches_share_only_preparation_and_each_row_starts_at_original_field(mode):
    p = example()
    spec = GridSpec([1., 3., 5.], [.5, 1.], duration_s=1e-10, samples=6, mode=mode,
                    direction="forward" if mode == "branch" else "roundtrip",
                    pre_s=3e-10 if mode == "branch" else 0., storage="full")
    progress = []
    result = run_grid(p, spec, progress=lambda n, total: progress.append((n, total)))
    assert progress[-1] == (spec.size, spec.size)
    for row in range(2):
        points = [q for q in result.points if q.row == row]
        if mode == "branch":
            expected = Project(p.model, p.initial, np.linspace(0, spec.pre_s, 6), **p.solver).run()
            for point in points:
                np.testing.assert_array_equal(point.trajectory.amplitudes[0], expected.amplitudes[-1])
                assert point.time_s == pytest.approx(4e-10)
        else:
            assert [point.col for point in points] == [0, 1, 2, 2, 1, 0]
            state = p.initial
            for i, point in enumerate(points):
                np.testing.assert_array_equal(point.trajectory.amplitudes[0], state)
                assert point.time_s == pytest.approx((i+1)*spec.duration_s)
                state = point.field
            assert np.linalg.norm(points[0].field-points[-1].field) > 1.


def test_sweep_hits_every_requested_coordinate_and_returns_from_the_turning_field():
    from pycme.model import Scan

    p = example()
    spec = GridSpec([-10., 0., 10.], [1., 2.], mode="scan", direction="roundtrip",
                    duration_s=3e-10, samples=4, storage="full")
    q = run_grid(p, spec)
    assert len(q.points) == 12
    for row in range(2):
        state = p.initial
        for sign, direction in enumerate(("forward", "reverse")):
            model = replace(p.model, detuning=(2*sign-1)*10*2*np.pi*1e6,
                            power=spec.powers[row]*.001)
            scan = Scan(start_s=0, stop_s=3e-10, end_rad_s=-model.detuning)
            direct = Project(model, state, [0., 1e-10, 1.5e-10, 2e-10, 3e-10],
                             scan=scan, **p.solver).run()
            selected = [t for t in q.points if t.row == row and t.direction == direction]
            assert [t.col for t in selected] == ([2, 1, 0] if sign else [0, 1, 2])
            for point, i in zip(selected, [0, 2, 4], strict=True):
                np.testing.assert_allclose(point.field, direct.amplitudes[i], rtol=1e-13)
                assert point.time_s == pytest.approx(direct.time[i]+sign*3e-10, abs=1e-24)
                assert point.candidate is point.metrics["span"] is None
            state = direct.amplitudes[-1]


def test_hold_single_and_batch_use_the_selected_moving_fields_and_leave_map_untouched():
    from pycme.grid import estimate_hold, hold_points

    p = example()
    spec = GridSpec([-10., 0., 10.], [1., 2.], mode="scan", direction="roundtrip",
                    duration_s=2e-10, samples=7, storage="full")
    source = run_grid(p, spec)
    before = [point.field.copy() for point in source.points]
    options = dict(duration_s=6e-11, samples=4)
    assert estimate_hold(source, [10, 1], **options).points == 2
    result = hold_points(source, [10, 1], **options)
    assert result.kind == "hold"
    for point, index in zip(result.points, (10, 1), strict=True):
        original = source.points[index]
        assert point.source_index == index and point.direction == original.direction
        task = Project(replace(p.model, power=original.power*.001,
                               detuning=original.detuning*2*np.pi*1e6),
                       before[index], np.linspace(0, 6e-11, 4), **p.solver)
        np.testing.assert_array_equal(point.trajectory.amplitudes, task.run().amplitudes)
        assert point.metrics["span"] is not None and original.metrics["span"] is None
        np.testing.assert_array_equal(point.field, hold_points(source, [index], **options).points[0].field)
    for point, state in zip(source.points, before, strict=True):
        np.testing.assert_array_equal(point.field, state)
        assert point.candidate is None
    with pytest.raises(ValueError):
        hold_points(source, [1, 1], **options)


@pytest.mark.parametrize("storage", ["fields", "light", "full"])
def test_reopen_scan_label_and_hold_without_resolving(tmp_path, storage):
    from pycme.grid import hold_points, save_grid, load_grid

    p = example()
    spec = GridSpec([-10., 0., 10.], [1., 2.], mode="scan", direction="roundtrip",
                    duration_s=2e-10, samples=7, storage=storage)
    source = run_grid(p, spec)
    source.points[1].label = "?"
    path = tmp_path/"原扫描.h5"
    save_grid(path, source)
    with pytest.raises(FileExistsError):
        save_grid(path, source)
    reopened = load_grid(path)
    assert reopened.spec == spec and reopened.project.to_dict() == p.to_dict()
    assert reopened.runtime["numpy"] == np.__version__
    for a, b in zip(source.points, reopened.points, strict=True):
        assert a.label == b.label and a.metrics == b.metrics
        if storage == "light":
            assert b.field is None
        else:
            np.testing.assert_array_equal(a.field, b.field)
        if storage == "full":
            np.testing.assert_array_equal(a.trajectory.amplitudes, b.trajectory.amplitudes)
        else:
            assert b.trajectory is None
    if storage == "light":
        with pytest.raises(ValueError, match="replay"):
            hold_points(reopened, [3], duration_s=1e-10, samples=5)
        return
    resumed = hold_points(reopened, [3], duration_s=1e-10, samples=5)
    separate = tmp_path/"延续.h5"
    save_grid(separate, resumed)
    opened = load_grid(separate)
    assert opened.kind == "hold" and opened.points[0].source_index == 3
    np.testing.assert_array_equal(opened.hold_inputs[0], source.points[3].field)
    np.testing.assert_array_equal(opened.points[0].field, resumed.points[0].field)


def test_parallel_rows_and_cancelled_work_remain_isolated():
    p = example()
    spec = GridSpec([-5., 0., 5.], [1., 2., 3.], mode="dwell", direction="roundtrip",
                    duration_s=2e-10, samples=9, workers=2, storage="full")
    parallel = run_grid(p, spec)
    serial = run_grid(p, replace(spec, workers=1))
    assert "worker_pid" in parallel.points[0].trajectory.runtime
    for a, b in zip(parallel.points, serial.points, strict=True):
        np.testing.assert_array_equal(a.field, b.field)
    seen = []
    stopped = run_grid(p, spec, cancelled=lambda: len(seen) > 0,
                       progress=lambda n, total: seen.append(n))
    assert stopped.status == "cancelled"
    assert [q.status for q in stopped.points].count("completed") == 2
    assert all(q.status == "cancelled" and q.field is None for q in stopped.points if not q.metrics)


def test_normalized_archive_declares_internal_scale_and_rejects_inconsistent_units(tmp_path):
    import h5py
    from pycme.grid import load_grid, save_grid
    from pycme.normalized import scales

    p = example()
    q = Project(p.model, p.initial, p.time_s, normalized=True, **p.solver)
    spec = GridSpec([-1., 0., 1.], [.1, .2], mode="branch", units="normalized",
                    duration_s=1e-10, pre_s=1e-10, samples=11, storage="full")
    path = tmp_path/"normalized.h5"
    result = run_grid(q, spec)
    save_grid(path, result)
    loaded = load_grid(path)
    np.testing.assert_array_equal(loaded.prepared, result.prepared)
    assert loaded.points[0].metrics["energy_j"] is None
    with h5py.File(path, "r+") as f:
        assert f["fields"].attrs["units"] == "internal_field"
        assert f["prepared"].attrs["units"] == "internal_field"
        assert (f.attrs["time_to_T"], f.attrs["amplitude_to_u"]) == scales(q.model)
        f.attrs["amplitude_to_u"] *= 2
    with pytest.raises(ValueError, match="scale"):
        load_grid(path)


def test_device_estimate_counts_buffers_for_compatible_groups_and_single_sweep():
    from pycme.grid import estimate_grid

    p = example()
    spec = GridSpec([-1., 0., 1.], [1., 2.], duration_s=1e-10, samples=11,
                    backend="cuda", batch=4)
    info = estimate_grid(p, spec)
    # Ten integration rows, two columns; states, linear, drive, g0, roots and flags.
    assert info.device_bytes == 10*2*8 + 4*(7*2*16 + 16 + 8 + 4 + 10*7*16) + 14*16
    sweep = replace(spec, mode="scan")
    assert estimate_grid(p, sweep).device_bytes == estimate_grid(p, replace(sweep, batch=1)).device_bytes
    assert estimate_grid(p, replace(spec, backend="cpu")).device_bytes == 0


def test_light_replay_restores_original_and_held_points_and_reports_changed_measurements(tmp_path):
    from pycme.grid import hold_points, save_grid, load_grid, replay_grid

    p = example()
    spec = GridSpec([-1., 0., 1.], [1., 2.], duration_s=1e-10, samples=5,
                    mode="scan", storage="light", direction="reverse")
    source = run_grid(p, spec)
    held = hold_points(source, [1, 3], duration_s=3e-10, samples=11)
    for result in (source, held):
        result.points[0].label = "CW"
        path = tmp_path/(result.kind+".h5")
        save_grid(path, result)
        loaded = load_grid(path)
        assert loaded.points[0].field is None
        replayed = replay_grid(loaded)
        assert replayed.points[0].label == "CW" and not replayed.differences
        assert replayed.points[0].source_index == result.points[0].source_index
        np.testing.assert_array_equal(replayed.points[0].field, result.points[0].field)
        loaded.points[1].metrics["peaks"] += 1
        assert replay_grid(loaded).differences == [1]


def test_estimate_rejects_a_gigabyte_history_before_starting_and_supports_adaptive():
    from pycme.grid import estimate_grid

    p = example()
    large = GridSpec(np.arange(100), np.arange(100), duration_s=1e-10, samples=2001, storage="full")
    with pytest.raises(ValueError, match="1 GiB"):
        estimate_grid(p, large)
    small = replace(large, detunings=[0.], powers=[1.], samples=12)
    adaptive = Project(p.model, p.initial, p.time_s)
    assert estimate_grid(adaptive, small).steps is None
    assert run_grid(adaptive, small).status == "completed"
    with pytest.raises(ValueError, match="RK4"):
        estimate_grid(adaptive, replace(small, backend="cuda"))


def test_immediate_stop_keeps_cancelled_states_and_requested_backend_metadata(tmp_path):
    from pycme.grid import load_grid, save_grid

    spec = GridSpec([-1., 1.], [1.], mode="scan", duration_s=2e-10, samples=8)
    result = run_grid(example(), spec, cancelled=lambda: True)
    assert result.status == "cancelled"
    assert all(p.status == "cancelled" and p.field is None for p in result.points)
    path = tmp_path/"cancelled.h5"
    save_grid(path, result)
    saved = load_grid(path)
    assert saved.runtime["backend"] == "cpu" and saved.runtime["numpy"] == np.__version__
    assert all(p.field is None for p in saved.points)


def test_full_archive_rejects_field_and_trajectory_disagreement(tmp_path):
    import h5py
    from pycme.grid import load_grid, save_grid

    spec = GridSpec([-1., 0., 1.], [1.], mode="scan", duration_s=2e-10,
                    samples=8, storage="full")
    path = tmp_path/"mixed.h5"
    save_grid(path, run_grid(example(), spec))
    with h5py.File(path, "r+") as f:
        f["fields"][1, 1] += 1
    with pytest.raises(ValueError, match="trajectory"):
        load_grid(path)
