"""GPU-01. Run explicitly on real hardware with pytest tests/cuda_cases.py."""

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import cuda
from pycme.dynamics import kerr_direct, rhs
from pycme.model import CME
from pycme.project import Project


def fixture_b(n=7, *, nonlinear="fft-split", step=1/80):
    mu = np.arange(n) - n//2
    model = CME(mu=mu, omega0=1e10, d1=1e4, d2=.2, kappa0=.2, kappa_ex=.2,
                detuning=.6, g0=.8, power=.2*hbar*(1e10-.6))
    state = np.zeros(n, complex)
    state[abs(mu) <= 1] = [.2+.1j, 1, .13-.12j]
    return Project(model, state, np.linspace(0, 1, 11), method="RK4",
                   nonlinear=nonlinear, step=step).as_path()


def check_operator(actual, reference):
    assert np.isfinite(actual).all() and np.isfinite(reference).all()
    assert np.max(abs(actual-reference)) <= 1e-12*max(1, np.max(abs(reference)))
    if np.any(reference):
        assert np.linalg.norm(actual-reference) <= 1e-11*np.linalg.norm(reference)


@pytest.mark.parametrize("method", ["fft", "fft-split"])
@pytest.mark.parametrize("n, size", [(7, 14), (101, 210)])
def test_direct_sum_and_fourier(method, n, size):
    p = fixture_b(n, nonlinear=method, step=1e-5)
    m = p.model
    rng = np.random.default_rng(1729)
    a = rng.uniform(-.5, .5, n) + 1j*rng.uniform(-.5, .5, n)
    q = Project(m, a, p.time_s, **p.solver)
    grid = np.arange(size)*2*np.pi/size
    check_operator(cuda.evaluate(q, "field"), np.exp(1j*np.outer(grid, m.mu)) @ a)
    check_operator(cuda.evaluate(q, "kerr"), kerr_direct(m.mu, a))
    check_operator(cuda.evaluate(q, "rhs"), rhs(0, a, m, nonlinear="direct"))


@pytest.mark.parametrize("method", ["fft", "fft-split"])
def test_seven_mode_trajectory(method):
    p = fixture_b(nonlinear=method)
    result = cuda.run(p)
    assert result.status == "completed" and result.steps == 80
    assert result.runtime["backend"] == "cuda"
    assert result.amplitudes.dtype == np.complex128
    np.testing.assert_array_equal(result.time, p.time_s)
    for ref in (p.run(), Project(p.model, p.initial, p.time_s, method="DOP853", nonlinear="direct",
                                rtol=1e-12, atol=1e-13).run()):
        assert np.max(np.linalg.norm(result.amplitudes-ref.amplitudes, axis=1)) <= 1e-8


def test_high_order_and_asymmetric_integrated_offsets_on_device():
    from pycme import Dispersion, configure_modes

    initial = fixture_b(step=.001)
    mu = initial.model.mu
    offsets = np.array([.1,.3,.2,0.,.1,.04,.7])
    for p in (configure_modes(initial, coefficients=(.2,-.04,.004,-.00012)),
              configure_modes(initial, curve=Dispersion(mu, offsets/(2*np.pi)))):
        check_operator(cuda.evaluate(p, "rhs"), rhs(0, p.initial, p.model, nonlinear="direct"))
        check_operator(cuda.run(p).amplitudes, p.run().amplitudes)


def check_literature_trajectory(project, actual):
    reference = project.as_path().run()
    assert actual.status == reference.status == "completed"
    assert actual.runtime["backend"] == "cuda"
    assert actual.amplitudes.dtype == np.complex128
    assert actual.steps == reference.steps
    np.testing.assert_array_equal(actual.time, reference.time)
    np.testing.assert_array_equal(actual.amplitudes[0], reference.amplitudes[0])
    difference = np.linalg.norm(actual.amplitudes - reference.amplitudes, axis=1)
    largest = np.max(difference / np.linalg.norm(reference.amplitudes, axis=1))
    print(project.preset, actual.steps, "max relative L2", largest)
    assert largest <= 1e-6
    return reference


def test_cuda_sideband_gain_and_growth_from_noise():
    from pycme.instability import dominant_pairs, first_sidebands, pair_slope
    from pycme.literature import PAIR_GAIN
    from pycme import example

    pair = example("E01-pair-v1")
    growth = cuda.run(pair)
    check_literature_trajectory(pair, growth)
    slope = pair_slope(pair, growth, 8)
    print("Measured and predicted growth", slope, PAIR_GAIN)
    assert abs(slope - PAIR_GAIN) <= 1e-6

    for algorithm, crossing in (("PCG64-normal-pairs-v1", 51.), ("PCG64-center-out-v2", 49.)):
        noise = example("E01-noise-v1", algorithm=algorithm)
        comb = cuda.run(noise)
        check_literature_trajectory(noise, comb)
        when, modes = first_sidebands(noise, comb)
        assert when == pytest.approx(crossing, abs=1e-13) and modes == (-8, 8)
        assert dominant_pairs(noise.model, comb.amplitudes[-1]) == (8, 16, 24)


def test_cuda_scaling_sweep_preserves_stationary_single_pulses():
    from pycme.literature import SCALING
    from pycme import example
    from pycme.scaling import FIGURE, stationary_shape

    projects = [example(name) for name in SCALING]
    results = [cuda.run(p) for p in projects]
    for project, actual in zip(projects, results, strict=True):
        reference = check_literature_trajectory(project, actual)
        _, measured = stationary_shape(project, actual)
        _, baseline = stationary_shape(project, reference)
        target = FIGURE[SCALING[project.preset]]
        print("Scaled width and peak", *measured, "max CPU delta", max(abs(measured - baseline)))
        np.testing.assert_allclose(measured, baseline, rtol=0, atol=.0005)
        np.testing.assert_allclose(measured, target, rtol=0, atol=.02)


def test_herr_short_sweep_matches_cpu_for_reordered_and_repeated_seeds():
    from pycme.herr import herr_rk4
    from pycme.model import Scan

    def short(seed):
        p = herr_rk4(seed=seed)
        stop = p.time_s[40]
        ramp = Scan(start_s=0., stop_s=stop, end_rad_s=p.detuning_at(stop))
        return Project(p.model, p.initial, p.time_s[:41], scan=ramp, **p.solver)

    a, b = short(42), short(43)
    first, second, repeated = [cuda.run(source) for source in (a, b, a)]
    reverse = [cuda.run(source) for source in (b, a)]
    for p, actual, other in ((a, first, reverse[1]), (b, second, reverse[0])):
        check_literature_trajectory(p, actual)
        np.testing.assert_array_equal(actual.amplitudes, other.amplitudes)
    np.testing.assert_array_equal(first.amplitudes, repeated.amplitudes)
    assert not np.array_equal(first.amplitudes, second.amplitudes)


@pytest.mark.parametrize("n", list(cuda.RADICES))
def test_centered_windows(n):
    from pycme.fourier import kerr_fft
    from scipy.fft import ifft, next_fast_len

    p = fixture_b(n, step=1e-5)
    rng = np.random.default_rng(1729)
    state = rng.uniform(-.5, .5, n) + 1j*rng.uniform(-.5, .5, n)
    m = p.model
    times = np.linspace(0., .0008, 9)
    q = Project(m, state, times, **p.solver).as_path()
    size = next_fast_len(2*n-1)
    padded = np.zeros(size, complex)
    padded[m.mu % size] = state
    check_operator(cuda.evaluate(q, "field"), size*ifft(padded))
    check_operator(cuda.evaluate(q, "kerr"), kerr_fft(m.mu, state))
    check_operator(cuda.evaluate(q, "rhs"), rhs(0, state, m, nonlinear="fft-split"))
    result, ref = cuda.run(q), q.run()
    assert result.status == ref.status == "completed"
    assert (result.steps, result.min_step, result.max_step) == (ref.steps, ref.min_step, ref.max_step)
    err = np.linalg.norm(result.amplitudes-ref.amplitudes, axis=1)
    rel = np.max(err/np.linalg.norm(ref.amplitudes, axis=1))
    print(n, "max relative L2", rel)
    assert rel <= 1e-8
    check_operator(abs(result.amplitudes)**2, abs(ref.amplitudes)**2)
    from pycme.observables import cavity_energy
    check_operator(cavity_energy(m, result.amplitudes), cavity_energy(m, ref.amplitudes))


@pytest.mark.parametrize("n", [321, 385, 1281])
@pytest.mark.parametrize("nonlinear", ["fft", "fft-split"])
def test_new_windows_against_linear_convolution_and_independent_restarts(n, nonlinear):
    """Independent linear convolutions keep all edge products before projection."""
    p = fixture_b(n, nonlinear=nonlinear, step=1e-5)
    rng = np.random.default_rng(n)
    v = (rng.normal(size=n) + 1j*rng.normal(size=n)) / np.sqrt(n)
    v[n//2] += 2
    m = p.model
    q = Project(m, v, np.linspace(0., .0002, 3), **p.solver).as_path()
    z = np.convolve(np.convolve(v, v), v[::-1].conj())[n-1:2*n-1]
    check_operator(cuda.evaluate(q, "kerr"), z)
    linear = m.linear*v
    linear[n//2] += m.drive
    check_operator(cuda.evaluate(q, "rhs"), linear + 1j*m.g0*z)
    other = Project(m, v[::-1], q.time_s, **q.solver)
    a, b, c = [cuda.run(source) for source in (q, other, q)]
    d, e = [cuda.run(source) for source in (other, q)]
    for result in (a, b, c, d, e):
        assert result.status == "completed"
    for result in (c, e, cuda.run(q)):
        np.testing.assert_array_equal(result.amplitudes, a.amplitudes)
    np.testing.assert_array_equal(d.amplitudes, b.amplitudes)
    check_operator(a.amplitudes, q.run().amplitudes)


def test_scan_corners_remainders_and_task_isolation():
    from pycme.jaramillo import fixed_power
    from pycme.model import Scan

    def project(seed):
        p = fixed_power(seed)
        scan = Scan(start_s=1.83e-9, stop_s=4.356e-9, end_rad_s=p.scan.end_rad_s)
        return Project(p.model, p.initial, np.linspace(0., 6e-9, 5), scan=scan, **p.solver).as_path()

    p, q = project(10000), project(10001)
    a, b, c = [cuda.run(source) for source in (p, q, p)]
    d, e = [cuda.run(source) for source in (q, p)]
    assert all(r.status == "completed" for r in [a, b, c, d, e])
    np.testing.assert_array_equal(a.amplitudes, c.amplitudes)
    np.testing.assert_array_equal(a.amplitudes, e.amplitudes)
    np.testing.assert_array_equal(b.amplitudes, d.amplitudes)
    assert not np.array_equal(a.amplitudes, b.amplitudes)
    for result, reference in [(a, p.run()), (b, q.run())]:
        np.testing.assert_array_equal(result.time, reference.time)
        assert (result.steps, result.min_step, result.max_step) == (
            reference.steps, reference.min_step, reference.max_step)
        rel = np.linalg.norm(result.amplitudes-reference.amplitudes, axis=1)
        assert np.max(rel/np.linalg.norm(reference.amplitudes, axis=1)) < 1e-8


def test_resource_failure_cancel_and_recovery():
    p = fixture_b(step=.00025)
    with pytest.raises(MemoryError, match="buffers"):
        cuda.run(p, memory_bytes=1)
    progress = []
    result = cuda.run(p, progress=lambda n, _: progress.append(n), cancelled=lambda: bool(progress))
    assert result.status == "cancelled"
    assert 1 < len(result.time) == progress[-1] < len(p.time_s)
    reference = p.run()
    np.testing.assert_allclose(result.amplitudes, reference.amplitudes[:len(result.time)],
                               atol=1e-12, rtol=0)
    invalid = Project(p.model, p.initial*1e150, p.time_s, **p.solver)
    bad, good = [cuda.run(source) for source in (invalid, p)]
    assert bad.status == "failed" and bad.steps == 0 and len(bad.time) == 1
    assert good.status == "completed"
    np.testing.assert_allclose(good.amplitudes, reference.amplitudes, atol=1e-12, rtol=0)
    np.testing.assert_array_equal(good.amplitudes, cuda.run(p).amplitudes)

def test_bad_step_never_reports_completion():
    p = fixture_b()
    q = Project(p.model, p.initial*1e150, p.time_s, **p.solver).as_path()
    seen = []
    r = cuda.run(q, progress=lambda n, _: seen.append(n))
    assert r.status == "failed" and len(r.time) == 1
    assert max(seen, default=1) == 1


def test_snapshot_survives_progress_edits():
    p = fixture_b()
    initial, snapshot = p.initial, p.to_json()
    def edit(*_):
        p.initial = p.initial*2
    r = cuda.run(p, progress=edit)
    assert r.project_json == snapshot
    np.testing.assert_array_equal(r.amplitudes[0], initial)


def test_explicit_cuda_rejection(monkeypatch):
    p = fixture_b()
    with pytest.raises(ValueError, match="RK4"):
        cuda.run(Project(p.model, p.initial, p.time_s))
    with pytest.raises(ValueError, match="centered"):
        cuda.run(fixture_b(9))
    monkeypatch.setenv("PYCME_CUDA_IMAGE", "missing-image.cubin")
    with pytest.raises(cuda.CudaError, match="missing"):
        cuda.run(p)

def test_photon_violation_preserves_valid_progress():
    model = CME(mu=np.arange(-3, 4), omega0=1e10, d1=1e4, d2=0., kappa0=0.,
                kappa_ex=0., detuning=2.5)
    p = Project(model, (model.mu == 0).astype(complex), [0., 1., 2.],
                method="RK4", nonlinear="fft", step=1.).as_path()
    seen = []
    result = cuda.run(p, progress=lambda n, _: seen.append(n))
    assert result.status == "failed" and len(result.time) == 2
    assert max(seen, default=1) == 2
    np.testing.assert_array_equal(result.amplitudes, p.run().amplitudes)


def test_weak_and_absent_sidebands():
    p = fixture_b()
    m = p.model
    for amplitude in (0., 1e-16):
        a = np.zeros(7, complex)
        a[3] = 1-.3j
        a[2], a[4] = amplitude, 2j*amplitude
        q = Project(m, a, p.time_s, **p.solver)
        ref = kerr_direct(m.mu, a)
        actual = cuda.evaluate(q, "kerr")
        check_operator(actual, ref)
        check_operator(actual[m.mu != 0], ref[m.mu != 0])
        assert np.max(abs(actual[ref == 0]), initial=0) <= 1e-28


def test_actual_device_archive(tmp_path):
    from pycme.archive import load_result, save_result
    import h5py
    p = fixture_b()
    r = cuda.run(p)
    path = tmp_path / "计算 结果.h5"
    save_result(path, p, r)
    saved, result = load_result(path)
    assert saved.to_json() == p.to_json()
    assert result.runtime == r.runtime
    np.testing.assert_array_equal(r.amplitudes, result.amplitudes)
    with h5py.File(path, "r+") as f:
        f.attrs["backend"] = "cpu"
    with pytest.raises(ValueError, match="backend"):
        load_result(path)
    with h5py.File(path, "r+") as f:
        f.attrs["backend"] = "cuda"
        del f.attrs["kernel"]
    with pytest.raises(ValueError, match="kernel"):
        load_result(path)

def test_cli_device_and_runtime(capsys):
    import json
    from pycme.__main__ import main
    assert main(["cuda-info"]) == 0
    info = json.loads(capsys.readouterr().out)
    card = cuda.devices()[0]
    assert info["compute"] == card["compute"] and card["supported"]
    assert info["device"] == card["device"] and info["device_index"] == 0
    path = "examples/seven_modes.json"
    assert main(["run", path, "--backend", "cuda", "--outputs", "trajectory"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["runtime"]["backend"] == "cuda"
    assert data["summary"]["runtime"]["device_index"] == 0
    assert data["summary"]["runtime"]["kernel"] == info["kernel"]
    p = Project.load(path)
    fields = np.array(data["trajectory"]["real"]) + 1j*np.array(data["trajectory"]["imag"])
    np.testing.assert_array_equal(fields, cuda.run(p).amplitudes)

def test_unicode_kernel_and_missing_entry(tmp_path, monkeypatch):
    from pathlib import Path
    import os

    # Loading through a narrow Windows filename fails for many valid portable paths.
    data = Path(os.environ["PYCME_CUDA_IMAGE"]).read_bytes()
    target = tmp_path / "计算 设备.cubin"
    target.write_bytes(data)
    monkeypatch.setenv("PYCME_CUDA_IMAGE", str(target))
    p = fixture_b()
    assert cuda.run(p).status == "completed"
    target.write_bytes(b"not a compiled CUDA module")
    with pytest.raises(cuda.CudaError):
        cuda.info()

def test_initial_operators_on_an_active_scan():
    from pycme.jaramillo import fixed_power
    from pycme.fourier import kerr_fft

    p = fixed_power()
    check_operator(cuda.evaluate(p, "rhs"), rhs(p.time_s[0], p.initial, p.model,
                                                nonlinear="fft-split", scan=p.scan))
    check_operator(cuda.evaluate(p, "kerr"), kerr_fft(p.model.mu, p.initial))
    padded = np.zeros(1029, complex)
    padded[p.model.mu % 1029] = p.initial
    check_operator(cuda.evaluate(p, "field"), 1029*np.fft.ifft(padded))

def test_invalid_backend_metadata_and_failed_prefix(tmp_path):
    import h5py
    from pycme.archive import load_result, save_result

    p = fixture_b()
    q = Project(p.model, p.initial*1e150, p.time_s, **p.solver).as_path()
    failed = cuda.run(q)
    file = tmp_path/"failed.h5"
    save_result(file, q, failed)
    record = load_result(file)[1]
    assert record.status == "failed" and len(record.time) == 1
    assert record.runtime == failed.runtime

    other = tmp_path/"other.h5"
    dop = Project(p.model, p.initial, p.time_s)
    save_result(other, dop, dop.run())
    with h5py.File(other, "r+") as f:
        f.attrs.update(failed.runtime)
    with pytest.raises(ValueError, match="RK4"):
        load_result(other)


def test_driver_runs_without_cupy_and_restores_thread_context(monkeypatch):
    import sys
    from cuda.bindings import driver

    monkeypatch.setitem(sys.modules, "cupy", None)
    assert driver.cuInit(0) == (driver.CUresult.CUDA_SUCCESS,)
    before = driver.cuCtxGetCurrent()
    runtime = cuda.info(0)
    assert runtime["cuda_bindings"] and "cupy" not in runtime and "cuda_runtime" not in runtime
    with pytest.raises(cuda.CudaError, match="device"):
        cuda.info(len(cuda.devices()))
    with pytest.raises(cuda.CudaError, match="changed"):
        cuda.run(fixture_b(), expected_device=dict(runtime, device_index=99))
    result = cuda.run(fixture_b(), expected_device=runtime)
    assert result.status == "completed" and result.runtime["cuda_bindings"] == runtime["cuda_bindings"]
    assert driver.cuCtxGetCurrent() == before
