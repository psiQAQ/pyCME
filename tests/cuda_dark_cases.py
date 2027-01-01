"""Explicit real-device tests for prescribed shifts and dark-comb preparations."""

from dataclasses import replace

import numpy as np
import pytest

from pycme import Project, cuda
from pycme.dark import conversion, fronts
from pycme.dynamics import kerr_direct, rhs
from pycme.segments import Protocol, Segment
from pycme.xue import excitation


def short_case(n=7, seed=42, spacing=1):
    p = excitation(spacing, modes=n, seed=seed, noise_radius=min(64, n//2), step=.5e-12)
    rows = tuple(replace(row, start_s=row.start_s/1000) for row in p.protocol.rows)
    return Project(p.model, p.initial, np.linspace(0, 191.e-12 if spacing == 1 else 301.e-12, 11),
                   protocol=replace(p.protocol, rows=rows), **p.solver).as_path()


@pytest.mark.parametrize("n", [7, 129, 257])
@pytest.mark.parametrize("spacing", [1, 2])
def test_cut_frames_agree_with_cpu_and_high_accuracy_steps(n, spacing):
    p = short_case(n, spacing=spacing)
    actual = cuda.run(p)
    cpu = p.run()
    ref = p.with_pumps(p.pumps, method="DOP853", output_interval=p.sampling.interval,
                       nonlinear="direct" if n == 7 else "fft", rtol=1.e-12, atol=1.e-13).run()
    assert actual.status == cpu.status == ref.status == "completed"
    assert actual.project_json == p.to_json() and actual.steps == cpu.steps
    assert actual.runtime["backend"] == "cuda" and actual.amplitudes.dtype == np.complex128
    np.testing.assert_array_equal(actual.time, p.time_s)
    def relative(r):
        return np.linalg.norm(r.amplitudes-ref.amplitudes,axis=1)/np.linalg.norm(ref.amplitudes,axis=1)
    rel = np.linalg.norm(actual.amplitudes-cpu.amplitudes,axis=1)/np.linalg.norm(cpu.amplitudes,axis=1)
    print("cut", n, spacing, "max CPU/CUDA error", rel.max())
    assert rel.max() <= 1e-8
    # The last RK stage reads the new control at a jump. Convergence
    # across jumps is separate from backend agreement on the same lattice.
    refined = p.with_pumps(p.pumps, step=p.sampling.step/4, sample_every=p.sampling.every*4)
    finer = cuda.run(refined)
    assert finer.status == "completed"
    print("step refinement against DOP853", relative(actual).max(), relative(finer).max())
    assert relative(finer).max() < relative(actual).max()
    if n == 7:
        # Check the nonlinear contribution itself. The net derivative of the seeded
        # CW is a cancellation of terms millions of times larger (see E07).
        reference = kerr_direct(p.model.mu, p.initial)
        delta = cuda.evaluate(p, "kerr")-reference
        assert np.max(abs(delta)) <= 1e-12*max(1, np.max(abs(reference)))
        assert np.linalg.norm(delta) <= 1e-11*np.linalg.norm(reference)


def test_shifted_pump_full_rhs_and_trajectory_on_fixture_b():
    from scipy.constants import hbar
    from pycme import CME
    m = CME(mu=np.arange(-3, 4), omega0=1e10, d1=1e4, d2=.2, kappa0=.2, kappa_ex=.2,
            detuning=.6, g0=.8, power=.2*hbar*(1e10-.6))
    protocol = Protocol((Segment(0., .6, ((0, -.01), (1, .02))),
                         Segment(.43, .7, ((0, -.02), (1, .01)))))
    a = np.array([0, 0, .2+.1j, 1, .13-.12j, 0, 0])
    p = Project(m, a, np.linspace(0, 1, 11), method="RK4", step=1/80, protocol=protocol,
                nonlinear="fft-split")
    reference = rhs(0., a, p.model_at(0.), nonlinear="direct")
    delta = cuda.evaluate(p, "rhs")-reference
    assert np.max(abs(delta)) <= 1e-12*max(1, np.max(abs(reference)))
    assert np.linalg.norm(delta) <= 1e-11*np.linalg.norm(reference)
    p = p.as_path()
    ref = p.with_pumps(p.pumps, nonlinear="direct").run()
    actual = cuda.run(p)
    assert np.max(np.linalg.norm(actual.amplitudes-ref.amplitudes, axis=1)) < 1.e-8


def test_duplicate_reordered_and_independent_members_and_cancel_at_switch():
    p, q = short_case(129), short_case(129, 43)
    a, b = cuda.run(p), cuda.run(q)
    results = [cuda.run(case) for case in (q, p, q)]
    for actual, expected in zip(results, [b, a, b], strict=True):
        np.testing.assert_array_equal(actual.amplitudes, expected.amplitudes)
        assert actual.project_json == expected.project_json
    progress = []
    r = cuda.run(p, cancelled=lambda: bool(progress), progress=lambda k, n: progress.append((k, n)))
    assert r.status == "cancelled"
    assert progress == [(2, len(p.time_s))]
    np.testing.assert_array_equal(r.amplitudes, a.amplitudes[:len(r.time)])
    np.testing.assert_array_equal(cuda.run(p).amplitudes, a.amplitudes)


def test_all_cuts_and_memory_checked_before_starting():
    p = short_case(129)
    with pytest.raises(ValueError, match="RK4"):
        cuda.run(p.with_pumps(p.pumps, method="DOP853", output_interval=p.sampling.interval))
    progress = []
    with pytest.raises(MemoryError):
        cuda.run(p, memory_bytes=1, progress=lambda *args: progress.append(args))
    assert not progress


@pytest.mark.parametrize("bright", [True, False])
@pytest.mark.parametrize("n", [257, 513])
def test_conversion_twins_short_trajectory(bright, n):
    p = conversion(bright, modes=n, step=.000625, finish=.1, samples=11).as_path()
    r = cuda.run(p)
    reference = p.run()
    err = np.linalg.norm(r.amplitudes-reference.amplitudes, axis=1)
    assert np.max(err/np.linalg.norm(reference.amplitudes, axis=1)) < 1.e-10


def test_normalized_drive_step_with_two_independent_trajectories():
    p, q = [fronts(2, change=c, modes=129, finish=34., samples=341) for c in ("drive", "detune")]
    results = [cuda.run(p), cuda.run(q)]
    assert all(r.status == "completed" for r in results)
    # At the switch itself, RK stage four already reads the new drive.
    np.testing.assert_array_equal(results[0].amplitudes[:330], results[1].amplitudes[:330])
    for source, result in zip((p, q), results, strict=True):
        np.testing.assert_allclose(result.amplitudes[330], source.as_path().run().amplitudes[330],
                                   rtol=1e-8, atol=1e-8)
    assert not np.array_equal(results[0].amplitudes[-1], results[1].amplitudes[-1])
