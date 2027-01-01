"""Chapter 32. Compare two scan durations with matched fields and hold clocks.

Run python -m examples.guide.data.scanrate from the checkout root. The only
output file is the adjacent scanrate.json, updated once all runs complete.
"""

from dataclasses import replace
import json
import os
from pathlib import Path
import platform

import numpy as np
import scipy

from pycme import Project
from pycme.fourier import fft_length
from pycme.observables import pulse_metrics
from pycme.version import __version__

from examples.guide.scripts.controlled import relative


def prepare(seed, duration, resolution="base"):
    if duration not in (1, 2) or resolution not in ("base", "half", "window"):
        raise ValueError("Use scan duration 1 or 2 and resolution base, half or window")
    source = Project.load("examples/fixed_power.json")
    model = source.model
    scan = replace(source.scan, stop_s=duration * source.scan.stop_s)
    # The ramp retains its original output spacing. Both holds last 400 ns.
    ramp = np.linspace(0, scan.stop_s, 240 * duration + 1)
    times = np.concatenate((ramp, scan.stop_s + np.arange(1, 801) * 0.5e-9))
    options = dict(source.solver)
    if resolution != "base":
        options["step"] /= 2
    if resolution == "window":
        if np.ptp(model.kappa0) or np.ptp(model.kappa_ex) or model.dint_rad_s is not None:
            raise ValueError("Window comparison requires uniform linewidths and polynomial dispersion")
        model = replace(model, mu=np.arange(-64, 65), kappa0=model.kappa0[0], kappa_ex=model.kappa_ex[0])
    noise = replace(source.perturbation, seed=seed)
    return Project(model, noise.field(model.mu), times, scan=scan, **options)


def single_region(counts):
    """Include both endpoints of [50, 400] ns after the stop."""
    if len(counts) != 801:
        raise ValueError("Incomplete or incompatible hold grid")
    return all(count == 1 for count in counts[100:])


def measure(seed, duration, resolution, previous=None):
    project = prepare(seed, duration, resolution)
    result = project.run()
    print(seed, duration, resolution, result.status, result.steps, flush=True)
    if result.status != "completed":
        raise RuntimeError(f"{seed}, {duration}, {resolution}: {result.message}")
    np.testing.assert_array_equal(result.time, project.time_s)
    np.testing.assert_array_equal(result.amplitudes[0], project.initial)
    fields = result.amplitudes
    model = project.model
    counts = [pulse_metrics(model, field, 1024).count for field in fields[-801:]]
    dense = [pulse_metrics(model, field, 2048).count for field in fields[-801:]]
    row = dict(resolution=resolution, modes=len(model.mu), fft=fft_length(None, 2*len(model.mu)-1),
               steps=result.steps, step_ps=project.solver["step"]*1e12, stop_ns=project.scan.stop_s*1e9,
               frames=len(fields), status=result.status, counts=counts, success=single_region(counts),
               dense_success=single_region(dense), dense_changes=sum(a != b for a, b in zip(counts, dense, strict=True)))
    if previous is not None:
        padding = (fields.shape[1] - previous.shape[1])//2
        reference = np.pad(previous, ((0, 0), (padding, padding)))
        np.testing.assert_array_equal(reference[0], fields[0])
        error = relative(fields, reference)
        row.update(max_l2=float(error.max()), frame=int(error.argmax())+1)
    return row, fields


def study():
    # Exploratory pairs are kept apart from the eight illustration pairs.
    records = []
    for seed in (42, 64, *range(32_000, 32_008)):
        checks = seed in (42, 64)
        settings = ("base", "half", "window") if checks else ("base",)
        pair = {"seed": seed, "pilot": checks}
        for name, duration in (("A", 1), ("B", 2)):
            previous = None
            pair[name] = []
            for resolution in settings:
                row, previous = measure(seed, duration, resolution, previous)
                pair[name].append(row)
            if name == "A":
                initial = previous[0].copy()
            else:
                np.testing.assert_array_equal(initial, previous[0])
        records.append(pair)
    return dict(pycme=__version__, python=platform.python_version(), numpy=np.__version__,
                scipy=scipy.__version__, system=platform.system(), backend="CPU complex128",
                pairs=records)


if __name__ == "__main__":
    print("PID", os.getpid(), flush=True)
    data = study()
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
