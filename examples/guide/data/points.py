"""Collect anonymous E04 waveform, spectrum and energy records for offline reading.

Run from the source root as python -m examples.guide.data.points with a configured
pyCME CUDA image. Only the four representative holds are run, not the full map.
"""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path

import numpy as np

from pycme import Node, Project, Pump, Simulation, example
from pycme.normalized import scales
from pycme.observables import cavity_energy, centered_waveform, pulse_metrics
from pycme.research import diagnose


def check(project, result):
    if (result.status != "completed" or not np.array_equal(result.time, project.time_s)
            or not np.isfinite(result.amplitudes).all()):
        raise RuntimeError(result.message or "E04 run is incomplete")
    np.testing.assert_array_equal(result.amplitudes[0], project.initial)


def sample(project, result, delta, intensity):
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


def holds(targets, backend, *, seed=42):
    """The same switch time, pump phase and physical power as scripts/sweeps.py."""
    prep = example("E04-prep-v1")
    prep = prep.with_noise(seed=seed, rms=prep.perturbation.rms)
    initial = Simulation(prep).run(backend=backend)
    if initial.status != "completed":
        raise RuntimeError(initial.message)
    state = initial.final_state
    rate = scales(prep.model)[0]
    for delta, x in targets:
        watts = prep.program.power(0, 0.)*(x/6.3)*(1-delta*rate/prep.model.omega0)
        pump = Pump((Node(0., delta*rate, watts), Node(2e-6-state.time, power=watts)),
                    phase=state.pump_phases[0])
        project = Project(prep.model, state.amplitudes, pumps=[pump],
                          sample_every=prep.sampling.every, **prep.solver)
        output = Simulation(project).run(backend=backend, outputs=["trajectory"])
        if output.status != "completed":
            raise RuntimeError(f"delta={delta}, X={x}: {output.message}")
        check(project, output.trajectory)
        yield project, output.trajectory, delta, x


def measure(backend):
    targets = [(0., 6.3), (3.9, 10.5), (4.8, 10.5), (4.8, 6.3)]
    return [sample(*record) for record in holds(targets, backend)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--out", type=Path, default=Path("points-current.json"))
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output file")
    print("PID", os.getpid(), flush=True)
    points = measure(args.backend)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(points, out, allow_nan=False, separators=(",", ":"))
        out.write("\n")
