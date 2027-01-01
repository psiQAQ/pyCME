import csv
import json
import subprocess
import sys

import h5py
import numpy as np
import pytest

from pycme import Project
from pycme.archive import load_result, save_result


EXAMPLE = "examples/seven_modes.json"


def test_project_and_actual_trajectory_roundtrip_under_unicode_paths(tmp_path):
    project = Project.load(EXAMPLE)
    case = tmp_path / "微腔 项目.json"
    project.save(case)
    assert Project.load(case).to_json() == project.to_json()
    result = project.run()
    path = tmp_path / "微腔 结果.h5"
    save_result(path, project, result)
    saved, actual = load_result(path)
    assert saved.to_json() == project.to_json()
    assert actual.status == "completed" and actual.message == ""
    assert actual.steps == 80 and actual.min_step == result.min_step
    assert actual.amplitudes.dtype == np.complex128
    np.testing.assert_array_equal(actual.time, result.time)
    np.testing.assert_array_equal(actual.amplitudes, result.amplitudes)
    np.testing.assert_array_equal(saved.run().amplitudes, result.amplitudes)
    with h5py.File(path, "r") as f:
        assert f.attrs["format_version"] == 4
        assert f.attrs["backend"] == "cpu" and f.attrs["dtype"] == "complex128"
        assert f.attrs["fft_length"] >= 13 and f.attrs["fft_norm"] == "backward"
        assert f.attrs["samples"] == 81 and f.attrs["pycme"]
        assert f["amplitudes"].attrs["units"] == "sqrt(photon)"
        np.testing.assert_array_equal(f["mu"], project.model.mu)
        np.testing.assert_array_equal(f["initial"], project.initial)
        assert f["pump_detuning"].attrs["units"] == "rad/s"
        assert f["pump_power"].attrs["units"] == "W"
        np.testing.assert_array_equal(saved.model.omega, project.model.omega)
        np.testing.assert_array_equal(f["pump_detuning"][0], project.detuning_at(result.time))
        np.testing.assert_array_equal(f["final_field"], result.final_field)
        assert f["time"].attrs["units"] == "s"


@pytest.mark.parametrize("key,value", [
    ("format_version", 7), ("status", "invalid"), ("dtype", "complex64"),
    ("backend", "cuda"), ("samples", 40), ("steps", -1), ("min_step_s", np.nan),
    ("pycme", ""), ("fft_length", 7),
])
def test_invalid_metadata_fails_cleanly(tmp_path, key, value):
    project = Project.load(EXAMPLE)
    path = tmp_path / "bad.h5"
    save_result(path, project, project.run())
    with h5py.File(path, "r+") as file:
        file.attrs[key] = value
    with pytest.raises(ValueError):
        load_result(path)


def test_missing_metadata_and_wrong_dimensions_are_rejected(tmp_path):
    p = Project.load(EXAMPLE)
    path = tmp_path / "partial.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as f:
        del f["amplitudes"]
        ds = f.create_dataset("amplitudes", data=p.initial)
        ds.attrs["units"] = "sqrt(photon)"
    with pytest.raises(ValueError, match="shape"):
        load_result(path)
    with h5py.File(path, "r+") as f:
        del f.attrs["status"]
    with pytest.raises(ValueError, match="status"):
        load_result(path)
    path.write_bytes(b"damaged archive")
    with pytest.raises((OSError, ValueError)):
        load_result(path)


def test_protect_existing_outputs_and_preserve_actual_failure(tmp_path):
    from dataclasses import replace

    p = Project.load(EXAMPLE)
    path = tmp_path / "existing.h5"
    old = b"previous result"
    path.write_bytes(old)
    for write in (p.save, lambda name: save_result(name, p, p.run())):
        with pytest.raises(FileExistsError):
            write(path)
        assert path.read_bytes() == old
    with pytest.raises(ValueError):
        save_result(tmp_path / "wrong.h5", p, replace(p.run(), time=p.time_s[:-1]))
    assert list(tmp_path.iterdir()) == [path]
    from pycme import CME
    model = CME(mu=[0], omega0=100, d1=1, kappa0=0, kappa_ex=0, g0=2)
    broken = Project(model, [1], [0, 1], method="RK4", step=1)
    result = broken.run()
    partial = tmp_path / "failed.h5"
    save_result(partial, broken, result)
    _, actual = load_result(partial)
    assert actual.status == "failed" and actual.message == result.message
    np.testing.assert_array_equal(actual.amplitudes, [[1]])


def test_cli_hdf5_and_csv_preserve_the_last_spectrum(tmp_path):
    output = tmp_path / "实验 结果.h5"
    csv_path = tmp_path / "频谱 快照.csv"
    cmd = [sys.executable, "-m", "pycme", "run", EXAMPLE, "--output", output, "--csv", csv_path]
    cli = subprocess.run(cmd, capture_output=True)
    assert cli.returncode == 0, cli.stderr
    p, r = load_result(output)
    assert json.loads(cli.stdout)["summary"]["samples"] == 81
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 7
    for mu, a, row in zip(p.model.mu, r.amplitudes[-1], rows):
        assert int(row["mu"]) == mu and float(row["time_s"]) == 1
        assert float(row["photons"]) == pytest.approx(abs(a)**2)
        assert complex(float(row["real_sqrt_photon"]), float(row["imag_sqrt_photon"])) == a
        assert float(row["reference_rad_s"]) == 999.4 + 10*mu
        assert float(row["cold_rad_s"]) == 1000 + 10*mu + 0.1*mu**2
    again = subprocess.run(cmd, capture_output=True)
    assert again.returncode != 0
    assert b"Traceback" not in again.stderr


def test_cannot_mislabel_a_trajectory_with_another_project(tmp_path):
    from pycme.archive import export_spectrum

    p = Project.load(EXAMPLE)
    changed = p.to_dict()
    changed["pumps"][0]["nodes"][0]["power"] = 0
    other = Project.from_json(json.dumps(changed))
    result = p.run()
    assert np.max(np.abs(result.amplitudes - other.run().amplitudes)) > .1
    for write in (save_result, export_spectrum):
        with pytest.raises(ValueError, match="project"):
            write(tmp_path / "mixed", other, result)
        assert not (tmp_path / "mixed").exists()


def test_reexport_preserves_original_cpu_and_library_information(tmp_path):
    p = Project.load(EXAMPLE)
    path, copy = tmp_path / "x.h5", tmp_path / "copy.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as f:
        f.attrs["numpy"] = "1.23.4"
    save_result(copy, *load_result(path))
    with h5py.File(copy) as f:
        assert f.attrs["numpy"] == "1.23.4"


def test_impossible_step_history_and_unrecognized_state_are_rejected(tmp_path):
    p = Project.load(EXAMPLE)
    path = tmp_path / "results.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as f:
        f.attrs["steps"] = 1
    with pytest.raises(ValueError, match="step"):
        load_result(path)
    with h5py.File(path, "r+") as f:
        f.attrs["steps"] = 80
        f["thermal"] = np.zeros(81)
    with pytest.raises(ValueError, match="dataset"):
        load_result(path)


def test_analysis_eta_survives_cli_and_reexport_without_changing_the_origin(tmp_path):
    from pycme.normalized import normalized_project
    from pycme.observables import hold_statistics

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6).as_path()
    source, output = tmp_path / "假设 η.json", tmp_path / "复场 数据.h5"
    p.with_analysis_eta(.25).save(source)
    cmd = [sys.executable, "-m", "pycme", "run", source, "--output", output]
    cli = subprocess.run(cmd, capture_output=True)
    assert cli.returncode == 0, cli.stderr
    q, result = load_result(output)
    assert q.postprocess_eta == .25
    assert hold_statistics(q, result).samples == 3
    original = p.run()
    assert result.project_json == p.to_json() == original.project_json
    for value in (.5, None):
        path = tmp_path / f"再次导出 {value}.h5"
        save_result(path, q.with_analysis_eta(value), result)
        with h5py.File(path) as f:
            assert ("postprocess_eta" in f.attrs) == (value is not None)
            assert f["project_json"][()].tobytes().decode() == original.project_json
        restored, r = load_result(path)
        assert restored.postprocess_eta == value
        np.testing.assert_array_equal(r.amplitudes, original.amplitudes)
        np.testing.assert_array_equal(r.time, original.time)
        assert r.runtime == result.runtime and r.steps == original.steps
    with pytest.raises(FileExistsError):
        save_result(output, q.with_analysis_eta(.5), result)


def test_analysis_attributes_reject_malformed_and_conflicting_data(tmp_path):
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6).as_path()
    path = tmp_path / "missing.h5"
    save_result(path, p, p.run())
    for invalid in (0, True, -1., 1.01, np.nan, np.inf, "0.5", np.array([.5])):
        with h5py.File(path, "r+") as f:
            f.attrs["postprocess_eta"] = invalid
        with pytest.raises(ValueError, match="eta"):
            load_result(path)
    with h5py.File(path, "r+") as f:
        del f.attrs["postprocess_eta"]
        del f["project_json"]
        text = p.with_analysis_eta(.5).to_json(include_analysis=True)
        f.create_dataset("project_json", data=np.frombuffer(text.encode(), dtype="u1"))
        f["project_json"].attrs["units"] = "UTF-8"
    with pytest.raises(ValueError, match="postprocess"):
        load_result(path)
    physical = Project.load(EXAMPLE)
    device = tmp_path / "device.h5"
    save_result(device, physical, physical.run())
    with h5py.File(device, "r+") as f:
        f.attrs["postprocess_eta"] = .5
    with pytest.raises(ValueError, match="uncalibrated"):
        load_result(device)


def test_valid_prefix_keeps_analysis_metadata_and_status(tmp_path):
    from dataclasses import replace
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6).as_path()
    cancelled = p.run(cancelled=lambda: True)
    assert cancelled.status == "cancelled" and len(cancelled.time) == 1
    for prefix in (cancelled, replace(cancelled, status="failed", message="test failure")):
        path = tmp_path / f"{prefix.status}.h5"
        save_result(path, p.with_analysis_eta(1.), prefix)
        q, result = load_result(path)
        assert q.postprocess_eta == 1.
        assert result.status == prefix.status and result.message == prefix.message
        assert result.steps == prefix.steps and result.project_json == prefix.project_json
        np.testing.assert_array_equal(result.amplitudes, prefix.amplitudes)
        np.testing.assert_array_equal(result.time, prefix.time)
