"""Offline validation of the evidence used for a Windows candidate."""

import hashlib
import json
from zipfile import ZipFile

import numpy as np
import pytest

from pycme.version import __version__


def test_archive_identity_checks_extracted_files_and_runtime(tmp_path):
    from pycme.gpu_check import check_installation

    folder = tmp_path / "安装 路径" / "pyCME"
    folder.mkdir(parents=True)
    runtime = dict(pycme=__version__, compute="sm_89", kernel="b"*64)
    info = dict(version=__version__, application_revision="a"*40,
                architecture="Windows x64", default_backend="cpu",
                cuda=dict(kernels={"sm_89": runtime["kernel"]}))
    (folder / "BUILD.json").write_text(json.dumps(info), encoding="utf-8")
    program = folder / "pyCME.exe"
    program.write_bytes(b"first")
    path = tmp_path / "windows.zip"
    with ZipFile(path, "w") as archive:
        for item in folder.iterdir():
            archive.write(item, "pyCME/" + item.name)
    result = check_installation(folder, path, runtime)
    assert result["zip_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert result["revision"] == "a"*40
    with pytest.raises(ValueError, match="kernel"):
        check_installation(folder, path, dict(runtime, kernel="c"*64))
    program.write_bytes(b"other")
    with pytest.raises(ValueError, match="pyCME.exe"):
        check_installation(folder, path, runtime)


def test_error_csv_and_curve_keep_unaligned_trajectory_and_first_crossing(tmp_path):
    from pycme.gpu_check import save_errors

    errors = np.array([0., 1e-10, 2e-6, 1.5, 1e-5])
    times = np.arange(len(errors), dtype=float)
    info = save_errors(tmp_path, times, 2., errors)
    assert info["first_above_1e_6_T"] == 4 and info["max_relative_l2"] == 1.5
    assert not info["within_1e_6"]
    assert info["role"] == "trajectory_sensitivity" and info["peak_T"] == 6.
    trace = np.loadtxt(tmp_path / "trajectory.csv", delimiter=",", skiprows=1)
    np.testing.assert_array_equal(trace.T, [times, 2*times, errors])
    assert "<polyline" in (tmp_path / "trajectory.svg").read_text(encoding="utf-8")
    equal = save_errors(tmp_path, times, 2., np.array([0., 1e-6, 0., 0., 0.]))
    assert equal["within_1e_6"] and equal["first_above_1e_6_T"] is None and equal["peak_T"] == 2.
    with pytest.raises(ValueError, match="finite"):
        save_errors(tmp_path, times, 1., errors*np.nan)


def test_summary_separates_backend_step_and_window_errors(tmp_path):
    from pycme.gpu_check import write_summary

    holds = {
        "mi": dict(cpu=1e-16, half_step=1.5e-8, wider=1e-12),
        "breather": dict(cpu=4e-15, half_step=9e-9, wider=1.7e-8),
    }
    sweep = dict(steps=95200, frames=4761, stages=list(holds), holds=holds,
                 metrics=["period_T", "peak", "fwhm_turns", "energy_J"],
                 cpu_values=[1., 16., .06, 1e-11], values=[1.001, 16., .06, 1e-11],
                 refinement={"half_step": [1.e-4]*4})
    long = dict(max_relative_l2=1.597, peak_T=90.25, within_1e_6=False, first_above_1e_6_T=51.15)
    write_summary(tmp_path, dict(status="passed", frozen=False, os="Windows", windows=[],
                                 sweep=sweep, sweep_seconds=2., long_trajectory=long))
    lines = (tmp_path / "summary.md").read_text(encoding="utf-8").splitlines()
    assert any("CPU versus GPU" in s and "4e-15" in s for s in lines)
    assert any("Half step" in s and "1.5e-08" in s for s in lines)
    assert any("129 modes" in s and "1.7e-08" in s for s in lines)
    text = "\n".join(lines)
    checks, diagnosis = text.split("## Trajectory sensitivity")
    assert "period_T" in checks and "0.1%" in checks and "1.597" not in checks
    assert "diagnostic only" in diagnosis and "failed" not in diagnosis.lower()
    assert all(x in diagnosis for x in ("1.597", "90.25", "51.15", "trajectory.csv", "trajectory.svg"))


def test_missing_sweep_stage_retains_the_completed_pair_as_a_diagnostic(tmp_path, monkeypatch):
    from pycme import gpu_check
    from pycme.solve import Trajectory

    # Controlled negative example: complete output grids with a stationary field
    # cannot pass a five-stage sweep. The GPU field separates after the initial sample.
    def stationary(project, device=None):
        fields = np.tile(project.initial, (len(project.time_s), 1))
        if device is not None:
            fields[1:] *= -1
        return Trajectory(project.time_s, fields, "completed", steps=95200)

    runtime = dict(backend="cuda", device_index=0, pycme=__version__, device="test")
    report = dict(status="failed", os="Windows", frozen=False, requested_device=0, runtime=runtime)
    monkeypatch.setattr(gpu_check, "RADICES", ())
    monkeypatch.setattr(gpu_check, "_run", stationary)
    with pytest.raises(ValueError, match="Missing sweep stages") as error:
        gpu_check.examine(tmp_path, "examples/soliton_sweep.json", report)
    report["error"] = str(error.value)
    gpu_check.write_summary(tmp_path, report)
    text = (tmp_path/"summary.md").read_text(encoding="utf-8")
    assert "**FAILED**" in text and "Missing sweep stages" in text
    assert "Trajectory sensitivity" in text and "trajectory.svg" in text
    assert len((tmp_path/"trajectory.csv").read_text().splitlines()) == 4762
    assert report["long_trajectory"]["max_relative_l2"] == pytest.approx(2.)


def test_hosted_gpu_rejection_recognizes_missing_driver_only(tmp_path, monkeypatch):
    from contextlib import nullcontext
    from pathlib import Path
    from types import SimpleNamespace

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import check_windows_release as release

    message = ('CUDA cuInit: "cuda" is an NVIDIA driver library and can only be found via '
               'system search. Ensure the NVIDIA display driver is installed.')
    report = dict(status="failed", frozen=True, worker_stopped=True, error=message)

    def launch(command, **kwargs):
        folder = command[2]
        folder.mkdir()
        if partial:
            (folder / "unexpected.h5").touch()
        (folder / "report.json").write_text(json.dumps(report), encoding="utf-8")
        return nullcontext(SimpleNamespace(pid=1, wait=lambda timeout: 1))

    monkeypatch.setattr(release.subprocess, "Popen", launch)
    partial = False
    release.run_check(tmp_path, "--self-test", 30, gpu=True)
    invalid = [('CUDA cuInit: missing cuda.bindings.driver', False), ('CUDA cuInit: kernel mismatch', False),
               (message.replace('"cuda"', '"nvml"'), False), (message, True)]
    for number, (failure, partial) in enumerate(invalid):
        work = tmp_path / str(number)
        work.mkdir()
        report["error"] = failure
        with pytest.raises(RuntimeError):
            release.run_check(work, "--self-test", 30, gpu=True)


@pytest.fixture
def windows_candidate(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import check_windows_release as release
    from pycme.cuda_plan import RADICES

    modes = [dict(modes=n, method=method, trajectory=1e-12, field=1e-13, kerr=1e-13, rhs=1e-13)
             for n in RADICES for method in ("fft", "fft-split")]
    stages = ["primary", "mi", "breather", "single", "off"]
    sweep = dict(steps=95200, frames=4761, stages=stages,
                 metrics=["period_T", "peak", "fwhm_turns", "energy_J"],
                 cpu_values=[1., 16., .06, 1e-11], values=[1.019, 16., .06, 1e-11],
                 holds={s: dict(half_step=1e-8, wider=1e-8, cpu=1e-9) for s in stages},
                 refinement={s: [1e-4]*4 for s in ("half_step", "129_modes", "double_samples",
                                                    "double_angular_grid")})
    kernels = {f"sm_{n}": hashlib.sha256(n.encode()).hexdigest() for n in ("75", "86", "89", "120")}
    info = dict(application_revision="1"*40, cuda=dict(kernels=kernels))
    outputs = []
    for arch, model, system in (("sm_75", "2060", "Windows-10"), ("sm_89", "4070 Ti SUPER", "Windows-11")):
        runtime = dict(backend="cuda", device_index=1, compute=arch, cuda_bindings="12.9.11",
                       pycme=__version__, device=f"NVIDIA GeForce RTX {model}", kernel=kernels[arch],
                       cuda_driver="12080", dtype="complex128")
        report = dict(status="passed", frozen=True, worker_stopped=True, os=system, runtime=runtime,
                      requested_device=1, candidate=dict(zip_sha256="2"*64, revision="1"*40),
                      panel=dict(runtime=runtime, steps=2407, samples=241, hold_steps=10),
                      samples=81, steps=80, scan_steps=32000, scan_samples=641, cancelled_samples=2,
                      max_reference_error=1e-9, windows=modes, sweep=sweep,
                      long_trajectory=dict(role="trajectory_sensitivity", peak_T=90.,
                                           max_relative_l2=1.55, within_1e_6=False, first_above_1e_6_T=50.))
        file = tmp_path / (arch + ".json")
        file.write_text(json.dumps(report), encoding="utf-8")
        outputs.append(file)
    return release, info, outputs


def test_windows_acceptance_requires_both_cards_on_the_same_zip(windows_candidate):
    release, info, outputs = windows_candidate
    release.verify_hardware(outputs, info, "2"*64)
    release.verify_hardware(outputs[::-1], info, "2"*64)
    for paths in (outputs[:1], outputs[:1]*2, outputs + outputs[:1]):
        with pytest.raises(ValueError, match="RTX 2060.*RTX 4070 Ti SUPER"):
            release.verify_hardware(paths, info, "2"*64)
    with pytest.raises(ValueError, match="ZIP"):
        release.verify_hardware(outputs, info, "3"*64)
    report = json.loads(outputs[0].read_text(encoding="utf-8"))
    for change in (dict(zip_sha256="3"*64), dict(revision="0"*40)):
        candidate = dict(report["candidate"], **change)
        outputs[0].write_text(json.dumps(dict(report, candidate=candidate)), encoding="utf-8")
        with pytest.raises(ValueError, match="ZIP"):
            release.verify_hardware(outputs, info, "2"*64)


@pytest.mark.parametrize("index, arch, model", [
    (0, "sm_75", "2060 SUPER"),
    (0, "sm_86", "3080"),
    (1, "sm_89", "4070 Ti"),
    (1, "sm_89", "4080"),
    (1, "sm_120", "5090"),
    (1, "sm_89", "2060"),
])
def test_other_cards_cannot_replace_the_selected_windows_devices(windows_candidate, index, arch, model):
    release, info, outputs = windows_candidate
    path = outputs[index]
    report = json.loads(path.read_text(encoding="utf-8"))
    report["runtime"].update(device=f"NVIDIA GeForce RTX {model}", compute=arch,
                             kernel=info["cuda"]["kernels"][arch])
    report["panel"]["runtime"] = report["runtime"]
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="RTX 2060.*RTX 4070 Ti SUPER"):
        release.verify_hardware(outputs, info, "2"*64)


def test_windows_reports_require_packaged_numerics_with_a_separate_diagnostic(windows_candidate):
    release, info, outputs = windows_candidate
    file = outputs[1]
    report = json.loads(file.read_text(encoding="utf-8"))
    sweep = report["sweep"]
    stages = sweep["stages"]
    modes = report["windows"]
    diagnostic = report["long_trajectory"]
    quiet = dict(diagnostic, peak_T=2., max_relative_l2=1e-8, within_1e_6=True, first_above_1e_6_T=None)
    file.write_text(json.dumps(dict(report, long_trajectory=quiet)), encoding="utf-8")
    release.verify_hardware(outputs, info, "2"*64)
    for change in (dict(os="Linux"), dict(long_trajectory=dict(diagnostic, peak_T=42.)),
                   dict(long_trajectory=dict(diagnostic, max_relative_l2=float("inf"))),
                   dict(long_trajectory=dict(quiet, first_above_1e_6_T=2.)),
                   dict(sweep=dict(sweep, values=[1.021, 16., .06, 1e-11])),
                   dict(sweep=dict(sweep, values=[1., 16.2, .06, 1e-11])),
                   dict(sweep=dict(sweep, cpu_values=[1., 16., .06, 0.])),
                   dict(sweep=dict(sweep, cpu_values=[1., 16., .06])),
                   dict(sweep=dict(sweep, stages=stages[:-1])),
                   dict(sweep=dict(sweep, holds=dict(sweep["holds"], mi=dict(cpu=1.1e-6, half_step=0., wider=0.)))),
                   dict(frozen=False), dict(requested_device=0), dict(candidate=None),
                   dict(windows=modes[:-1]), dict(status="failed"),
                   dict(runtime=dict(report["runtime"], kernel=info["cuda"]["kernels"]["sm_86"]))):
        file.write_text(json.dumps(dict(report, **change)), encoding="utf-8")
        with pytest.raises(ValueError):
            release.verify_hardware(outputs, info, "2"*64)
