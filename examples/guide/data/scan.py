"""Fixed-power chapter. Run from the repository root with -m examples.guide.data.scan."""

import json
import os
from pathlib import Path

import numpy as np

from pycme import Project
from pycme.observables import circulating_power, pulse_metrics


def values(x):
    return [float(f"{v:.12g}") for v in x]


def measure():
    project = Project.load("examples/fixed_power.json")
    model = project.model
    result = project.run()
    if (result.status != "completed" or result.steps != 32_000
            or result.amplitudes.shape != (641, 97) or not np.array_equal(result.time, project.time_s)):
        raise RuntimeError(result.message or "The fixed-power teaching protocol has changed")
    t = result.time
    stop, = np.flatnonzero(abs(t - project.scan.stop_s) < 1e-21)
    power = circulating_power(model, result.amplitudes)
    others = model.mu != 0
    scale = np.sqrt(2*model.g0/model.kappa[model.pump_index])
    strongest = abs(result.amplitudes[:, others]).max(axis=1)*scale
    first = int(np.flatnonzero(strongest >= .001)[0])
    peaks = [pulse_metrics(model, row, 1024) for row in result.amplitudes]
    counts = [pulse.count for pulse in peaks]
    last_change = 1 + max(i for i, count in enumerate(counts) if count != 1)
    frames = []
    for i in sorted({0, first-1, first, int(stop), last_change, len(t)-65, len(t)-1}):
        a = result.amplitudes[i]
        pulse = peaks[i]
        frames.append(dict(index=i, ns=t[i]*1e9, mhz=project.detuning_at(t[i])/(2*np.pi*1e6),
                           re=values(a.real), im=values(a.imag), peaks=pulse.count,
                           fs=None if pulse.fwhm_s is None else pulse.fwhm_s*1e15,
                           line=int(model.mu[others][np.argmax(abs(a[others]))]),
                           maximum=strongest[i]))
    print(result.status, result.runtime, project.solver, project.perturbation)
    print(f"{result.steps} steps, {len(t)} frames, {a.dtype}, peak counts after stop {set(counts[stop:])}")
    for row in frames:
        print({k: v for k, v in row.items() if k not in ("re", "im")},
              power.total[row["index"]], power.comb[row["index"]])
    return dict(steps=result.steps, stop=int(stop), first=first, frames=frames,
                watts=values(power.total), comb=values(power.comb), counts=counts,
                round_ps=2*np.pi/model.d1*1e12, scale=scale)


if __name__ == "__main__":
    print(f"PID {os.getpid()}", flush=True)
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(measure(), allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
