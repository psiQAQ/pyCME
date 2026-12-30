"""Collect anonymous E04 waveform, spectrum and energy records for offline reading.

Run from the source root as python -m examples.guide.data.points with a configured
pyCME CUDA image. Only the four representative holds are run, not the full map.
"""

from dataclasses import asdict
import json
import os
from pathlib import Path

import numpy as np

from pycme import cuda
from pycme.jaramillo import jump, prepare
from pycme.observables import cavity_energy, centered_waveform, pulse_metrics
from pycme.research import diagnose


def check(project, result):
    if (result.status != "completed" or not np.array_equal(result.time, project.time_s)
            or not np.isfinite(result.amplitudes).all()):
        raise RuntimeError(result.message or "E04 run is incomplete")
    np.testing.assert_array_equal(result.amplitudes[0], project.initial)


def sample(project, result, delta, intensity):
    check(project, result)
    model = project.model
    power = cavity_energy(model, result.amplitudes)
    field = result.amplitudes[-1]
    diag = diagnose(model, result.time, power, field, recommend=False)
    _, wave = centered_waveform(project, pulse_metrics(model, field), unit="normalized")
    photons = abs(field)**2
    db = 10*np.log10(np.maximum(photons/photons.max(), 1e-12))
    tail = result.time[-141:]
    np.testing.assert_allclose((tail-tail[0])*1e9, np.arange(141)*2.5, rtol=0, atol=1e-10)
    counts = [pulse_metrics(model, a).count for a in result.amplitudes[-141:]]
    print(delta, intensity, result.steps, asdict(diag), "tail counts", sorted(set(counts)), flush=True)
    return dict(delta=delta, x=intensity, wave=wave.round(9).tolist(),
                db=db.round(6).tolist(), energy=(1e12*power[-141:]).tolist(),
                counts=counts, contrast=diag.contrast, span=diag.span,
                periodicity=diag.periodicity, side=diag.side_fraction,
                comb=diag.comb_fraction, bandwidth=diag.bandwidth_hz/1e9)


def measure():
    device = cuda.info()
    print({k: device[k] for k in ("device", "cupy", "cuda_runtime")}, flush=True)
    source = prepare(42)
    prepared = cuda.run(source, expected_device=device)
    check(source, prepared)
    print("Prepared", prepared.steps, source.perturbation, flush=True)
    points = [(0., 6.3), (3.9, 10.5), (4.8, 10.5), (4.8, 6.3)]
    projects = [jump(source, prepared, delta, x) for delta, x in points]
    runs = cuda.run_group(projects, expected_device=device)
    return [sample(p, r, *point) for p, r, point in zip(projects, runs, points, strict=True)]


if __name__ == "__main__":
    print("PID", os.getpid(), flush=True)
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(measure(), allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n"
    )
