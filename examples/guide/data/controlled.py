"""Chapter 31. Print comparisons or use --write-traces to refresh the offline chart."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import platform

import numpy as np
import scipy

from pycme import Project, kerr_direct, kerr_fft
from pycme.observables import cavity_energy, pulse_metrics
from pycme.project import LEGACY_NOISE


def trial(model, initial, sample_times, scan, solver):
    run = Project(model, initial, sample_times, scan=scan, **solver).run()
    if run.status != "completed" or not np.array_equal(run.time, sample_times):
        raise RuntimeError((run.status, run.message))
    return run


def relative(actual, reference):
    norm = np.linalg.norm(reference, axis=-1)
    if np.any(norm == 0):
        raise ValueError("The chosen reference must have a nonzero field")
    return np.linalg.norm(actual - reference, axis=-1) / norm


def measure(seed, *, legacy=False, traces=False):
    base = Project.load("examples/fixed_power.json")
    model, solver = base.model, dict(base.solver)
    noise = replace(base.perturbation, seed=seed)
    if legacy:
        noise = replace(noise, algorithm=LEGACY_NOISE)
    initial = noise.field(model.mu)
    if seed == 42 and not legacy:
        np.testing.assert_array_equal(initial, base.initial)
    reference = trial(model, initial, base.time_s, base.scan, solver)
    fields = reference.amplitudes
    # Isolate padding from trajectory separation on a single common input.
    snapshot = fields[240]
    direct = kerr_direct(model.mu, snapshot)
    padding = {m: float(relative(kerr_fft(model.mu, snapshot, m), direct))
               for m in (193, 196, 256)}
    tests = {"baseline": reference}
    for tag, changes in (("half-step", {"step": solver["step"] / 2}),
                         ("split", {"nonlinear": "fft-split"})):
        tests[tag] = trial(model, initial, base.time_s, base.scan, solver | changes)
    tests["sparse"] = trial(model, initial, base.time_s[::2], base.scan, solver)
    records = []
    for name, run in tests.items():
        ref = fields[::2] if name == "sparse" else fields
        np.testing.assert_array_equal(run.amplitudes[0], initial)
        delta = relative(run.amplitudes, ref)
        last = run.amplitudes[-1]
        metrics = [pulse_metrics(model, last, size=n) for n in (1024, 16384)]
        records.append({
            "name": name, "steps": run.steps, "frames": len(run.time),
            "max_l2": float(delta.max()), "last_l2": float(delta[-1]),
            "spectrum_l2": float(relative(abs(last)**2, abs(ref[-1])**2)),
            "energy_pj": float(cavity_energy(model, last) * 1e12),
            "peaks": [m.count for m in metrics],
            "width_fs": [None if m.fwhm_s is None else m.fwhm_s * 1e15 for m in metrics],
        })
        if traces:
            records[-1]["counts"] = [pulse_metrics(model, a, size=1024).count for a in run.amplitudes]
            if name != "baseline":
                records[-1]["errors"] = [float(f"{value:.10g}") for value in delta]
    return {"seed": seed, "algorithm": noise.algorithm, "padding_l2": padding, "runs": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--legacy", action="store_true", help="Repeat the earlier negative-to-positive assignment")
    mode.add_argument("--write-traces", action="store_true", help="Replace the adjacent controlled.json")
    args = parser.parse_args()
    report = {
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
        "platform": platform.system(), "backend": "CPU complex128",
        "data": [measure(seed, legacy=args.legacy, traces=args.write_traces) for seed in (42, 64)],
    }
    if args.write_traces:
        Path(__file__).with_suffix(".json").write_text(
            json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
        )
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
