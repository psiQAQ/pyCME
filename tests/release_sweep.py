"""Longer numerical checks. Select the CUDA image explicitly for the hardware run."""

from dataclasses import replace
import os

import numpy as np

from pycme import Project, run_project
from pycme.normalized import scales
from pycme.observables import cavity_energy
from pycme.sweep import classify_sweep


def run(project, backend):
    result = run_project(project, backend=backend)
    assert result.status == "completed", result.message
    assert result.runtime["backend"] == backend
    assert np.isfinite(result.amplitudes).all()
    return result


def measure(project, result, size=4096):
    stages = classify_sweep(project, result, size=size)
    assert stages.complete, [(s.name, s.status, s.reason) for s in stages.stages]
    single = stages.stages[3]
    energy = cavity_energy(project.model, result.amplitudes[single.first:single.last+1])
    return np.array([stages.stages[2].metrics["period_T"], single.metrics["peak"],
                     single.metrics["fwhm_turns"], np.mean(energy)])


def field_difference(reference, other):
    # Restrict a wider window to the original modes. No phase or position fitting.
    start = (other.amplitudes.shape[1] - reference.amplitudes.shape[1]) // 2
    assert start >= 0
    np.testing.assert_allclose(other.time, reference.time, rtol=1e-13, atol=0)
    field = other.amplitudes[:, start:start + reference.amplitudes.shape[1]]
    errors = np.linalg.norm(reference.amplitudes - field, axis=1)
    return errors / np.linalg.norm(reference.amplitudes, axis=1)


def wider(model):
    return replace(model, mu=np.arange(-64, 65), kappa0=model.kappa0[0],
                   kappa_ex=model.kappa_ex[0])


def test_default_sweep_resolution_and_short_holds():
    backend = "cuda" if os.environ.get("PYCME_CUDA_IMAGE") else "cpu"
    project = Project.load("examples/soliton_sweep.json")
    step = project.solver["step"]
    rate, _ = scales(project.model)
    base = run(project, backend)
    assert base.steps == 95_200 and base.amplitudes.shape == (4761, 97)
    reference = measure(project, base)
    print(backend, "period, peak, width, energy", reference)
    refined = project.with_pumps(project.pumps, sample_every=40, step=step/2)
    wide = refined.with_model(wider(refined.model))
    dense = project.with_pumps(project.pumps, sample_every=10)
    for name, trial in (("half step", refined), ("129 modes", wide), ("more frames", dense),
                        ("angular grid", project)):
        result = base if trial is project else run(trial, backend)
        values = measure(trial, result, size=8192 if trial is project else 4096)
        delta = np.abs(values / reference - 1)
        print(name, "relative changes", delta)
        assert np.all(delta <= [0.02, 0.01, 0.01, 0.01])
        if trial is dense:
            np.testing.assert_array_equal(base.amplitudes, result.amplitudes[::2])
        elif trial is not project:
            print(name, "long trajectory max relative L2", field_difference(base, result).max())

    for stage in classify_sweep(project, base).stages:
        frame = stage.first if stage.name == "off" else stage.frame
        hold = project.hold(base, frame=frame, duration=0.5/rate)
        fine = hold.with_pumps(hold.pumps, sample_every=40, step=step/2)
        extended = Project(wider(hold.model), np.pad(fine.initial, 16), pumps=fine.pumps,
                           normalized=True, step=step/2, sample_every=40, method="RK4")
        original = run(hold, backend)
        half = run(fine, backend)
        errors = [field_difference(original, half).max(),
                  field_difference(half, run(extended, backend)).max()]
        if backend == "cuda":
            errors.append(field_difference(original, run(hold, "cpu")).max())
        print(stage.name, "short-window relative L2", errors)
        assert np.all(np.array(errors) <= 1e-6)

    if backend == "cuda":
        cpu = run(project, "cpu")
        assert cpu.steps == base.steps and cpu.amplitudes.shape == base.amplitudes.shape
        np.testing.assert_array_equal(cpu.amplitudes[0], base.amplitudes[0])
        cpu_values = measure(project, cpu)
        assert np.all(np.abs(reference/cpu_values-1) <= [0.02, 0.01, 0.01, 0.01])
        errors = field_difference(cpu, base)
        assert np.all(np.isfinite(errors))
        exceeded = np.flatnonzero(errors > 1e-6)
        print("Trajectory sensitivity (diagnostic only), max relative L2", errors.max(),
              "peak T", base.time[errors.argmax()] * rate,
              "first T above 1e-6", base.time[exceeded[0]] * rate if exceeded.size else None)
