"""Chapters 24 and 31. Compare restarts, step size, Kerr evaluation and sampling.

Run from the source root, with examples/fixed_power.json available. By default
print the readings as JSON. Add --out FILE to include the chart traces in a new
file. Use --legacy for ascending-mode draws instead of center-out draws.
Use --restart for the independent error of each hold interval at half step.
"""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import platform
import sys

here = Path(__file__).resolve().parent
if here.parts[-3:] == ("examples", "guide", "scripts"):
    sys.path.insert(0, str(here.parents[2]))

import numpy as np
import scipy

from pycme import Project, kerr_direct, kerr_fft
from pycme.observables import cavity_energy, pulse_metrics
from pycme.project import LEGACY_NOISE


def trial(base, initial, solver, every):
    project = Project(base.model, initial, pumps=base.pumps, sample_every=every, **solver)
    run = project.run()
    if run.status != "completed" or not np.array_equal(run.time, project.time_s):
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
    k = base.sampling.every
    reference = trial(base, initial, solver, k)
    fields = reference.amplitudes
    # Isolate padding from trajectory separation on a single common input.
    snapshot = fields[240]
    direct = kerr_direct(model.mu, snapshot)
    padding = {m: float(relative(kerr_fft(model.mu, snapshot, m), direct))
               for m in (193, 196, 256)}
    tests = {"baseline": reference}
    # Halve the step and double K together to keep observation times fixed.
    tests["half-step"] = trial(base, initial, solver | {"step": solver["step"]/2}, 2*k)
    tests["split"] = trial(base, initial, solver | {"nonlinear": "fft-split"}, k)
    tests["sparse"] = trial(base, initial, solver, 2*k)
    records = []
    for name, run in tests.items():
        stride = 2 if name == "sparse" else 1
        ref = fields[::stride]
        np.testing.assert_array_equal(run.time, reference.time[::stride])
        np.testing.assert_array_equal(run.amplitudes[0], initial)
        delta = relative(run.amplitudes, ref)
        last = run.amplitudes[-1]
        metrics = [pulse_metrics(model, last, size=n) for n in (1024, 16384)]
        records.append({
            "name": name, "steps": run.steps, "frames": len(run.time),
            "K": 2*k if name in ("half-step", "sparse") else k,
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


def restart():
    """Compare local and accumulated errors during the same fixed-frequency hold."""
    source = Project.load("examples/fixed_power.json")
    reference = source.run()
    if reference.status != "completed":
        raise RuntimeError(reference.message)
    stop = int(np.argmin(abs(reference.time - source.scan.stop_s)))
    times = reference.time[stop:]
    fields = reference.amplitudes[stop:]
    grid = source.sampling

    def evaluate(frame, duration, *, refine):
        hold = source.hold(reference, frame=frame, duration=duration)
        if refine:
            # Keep the observation clock fixed when halving the integration step.
            hold = hold.with_pumps(hold.pumps, step=grid.step/2, sample_every=2*grid.every)
        result = hold.run()
        if result.status != "completed":
            raise RuntimeError(result.message)
        return result

    duration = (len(fields)-1)*grid.interval
    coarse = evaluate(stop, duration, refine=False)
    np.testing.assert_array_equal(coarse.amplitudes, fields)
    fine = evaluate(stop, duration, refine=True)
    np.testing.assert_array_equal(fine.time, coarse.time)
    local = np.empty_like(fields)
    local[0] = fields[0]
    for i in range(1, len(fields)):
        # Reset to the PREVIOUS coarse field every time. Do not carry a fine error forward.
        local[i] = evaluate(stop+i-1, grid.interval, refine=True).final_field
    side = source.model.mu != 0
    data = dict(first=stop+1, times=(times*1.e9).tolist(),
                step_ps=grid.step*1.e12, steps=[coarse.steps, fine.steps],
                local=relative(local, fields).tolist(),
                full=relative(fine.amplitudes, fields).tolist(),
                side=relative(fine.amplitudes[:, side], fields[:, side]).tolist())
    for key, states in (("base", fields), ("fine", fine.amplitudes)):
        data[key] = [pulse_metrics(source.model, state, 1024).count for state in states]
    return data


def comparison(*, legacy=False, traces=False):
    return {
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
        "platform": platform.system(), "backend": "CPU complex128",
        "data": [measure(seed, legacy=legacy, traces=traces) for seed in (42, 64)],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--legacy", action="store_true")
    mode.add_argument("--restart", action="store_true")
    parser.add_argument("--out", type=Path, help="New JSON file with chart data")
    args = parser.parse_args()
    if args.out and (args.out.exists() or not args.out.parent.is_dir()):
        parser.error("choose a new JSON file in an existing directory")
    result = restart() if args.restart else comparison(legacy=args.legacy, traces=args.out is not None)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, allow_nan=False, separators=(",", ":"))
            stream.write("\n")
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
