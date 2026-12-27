"""E02 power steps and convergence. Run from the repository with python -m benchmarks.herr_rk4."""

import argparse
import json

import numpy as np

from benchmarks.cuda import benchmark_environment, check_run, field_errors, noise_option, run_set
from pycme import Project
from pycme.herr import herr, herr_rk4
from pycme.observables import cavity_energy, pulse_metrics


def plateaus(project, fields):
    """Eleven fixed five-frame windows ending at T=120,132,...,240 on the standard ramp."""
    model = project.model
    rate = model.kappa[model.pump_index]/2
    grid = np.arange(120, 241, 12)
    indices = grid[:, None]*4 + np.arange(-4, 1)
    if (fields.shape != (1001, model.mu.size) or not np.isfinite(fields).all()
            or not np.allclose(project.time_s*rate, np.arange(1001)/4, rtol=0, atol=1e-12)):
        raise ValueError("Expected all 1001 E02 samples on the T=0...250 grid")
    windows = []
    for end, frames in zip(grid, indices, strict=True):
        samples = fields[frames]
        intensity = np.sum(abs(samples)**2, axis=1)*model.g0/rate
        power = cavity_energy(model, samples)*model.d1/(2*np.pi)
        middle = float(np.median(intensity))
        if middle == 0:
            raise ValueError("Cannot normalize the spread of an empty cavity")
        counts = [pulse_metrics(model, a, size=1024).count for a in samples]
        windows.append(dict(T=int(end), intensity=middle, power=float(np.median(power)),
                            span=float(np.ptp(intensity)/middle), peaks=[min(counts), max(counts)]))
    return windows


def intervals(windows, *, threshold=.10, flatness=.05):
    """Select a drop from intensity alone, then check the independent pulse reading."""
    events = []
    for a, b in zip(windows, windows[1:]):
        flat = max(a["span"], b["span"]) <= flatness
        drop = b["intensity"] <= (1-threshold)*a["intensity"] if flat else None
        consistent = all(w["peaks"][0] == w["peaks"][1] for w in (a, b))
        lost = a["peaks"][0] - b["peaks"][0] if flat and consistent else None
        events.append(dict(start=a["T"], end=b["T"], drop=drop, lost=lost,
                           zero=min(a["peaks"][0], b["peaks"][0]) == 0,
                           delta_i=b["intensity"]-a["intensity"], delta_w=b["power"]-a["power"]))
    return events


def summarize(runs, *, threshold=.10, flatness=.05):
    """Keep indeterminate intervals and count each trajectory only once for coverage."""
    drops = dict(fewer=0, same=0, more=0, unresolved=0)
    other = drops.copy()
    nonflat = with_drop = with_loss = drops_with_zero = 0
    for run in runs:
        detected = matched = False
        for event in intervals(run["windows"], threshold=threshold, flatness=flatness):
            if event["drop"] is None:
                nonflat += 1
                continue
            group = drops if event["drop"] else other
            lost = event["lost"]
            if lost is None:
                group["unresolved"] += 1
            elif lost > 0:
                group["fewer"] += 1
            elif lost == 0:
                group["same"] += 1
            else:
                group["more"] += 1
            if event["drop"]:
                detected = True
                drops_with_zero += event["zero"]
                if lost is not None and lost > 0:
                    matched = True
        with_drop += detected
        with_loss += matched
    return dict(threshold=threshold, flatness=flatness, nonflat=nonflat, drops=drops, other=other,
                drops_with_zero=drops_with_zero, trajectories=len(runs), trajectories_with_drop=with_drop,
                trajectories_with_loss=with_loss)


def drop_heights(runs):
    """Group readable drops by sweep interval and signed decrease in half-height regions."""
    groups = {}
    for run in runs:
        for event in intervals(run["windows"]):
            if event["drop"] and event["lost"] is not None:
                key = event["start"], event["end"], event["lost"]
                groups.setdefault(key, []).append(-event["delta_w"])
    return [dict(start=start, end=end, lost=lost, count=len(values),
                 median_drop_w=float(np.median(values)))
            for (start, end, lost), values in sorted(groups.items())]


def errors(actual, reference):
    """Maximum per-sample relative L2 errors without fitting any phase or position."""
    _, rel = field_errors(actual, reference)
    side = np.arange(actual.shape[1]) != actual.shape[1]//2
    _, side_rel = field_errors(actual[:41, side], reference[:41, side])
    return dict(short=float(max(rel[:41])), side=float(max(side_rel)),
                full=float(max(rel)), final=float(rel[-1]))


def describe(project, result):
    windows = plateaus(project, result.amplitudes)
    return dict(seed=project.perturbation.seed, steps=result.steps, windows=windows,
                intervals=intervals(windows), final=pulse_metrics(
                    project.model, result.amplitudes[-1], size=1024).count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--count", type=int, default=1, help="Consecutive seeds, up to 32")
    parser.add_argument("--workers", type=int, choices=(1, 2, 4), default=1, help="CPU workers")
    parser.add_argument("--compare-cpu", action="store_true",
                        help="After the GPU run, compare each trajectory to CPU RK4 outside the timer")
    parser.add_argument("--once", action="store_true", help="Omit timing and repetitions")
    parser.add_argument("--radius", type=int, choices=(50, 64, 96, 128, 256), default=50,
                        help="Window half-width. Use --steps .00125 for the 513-mode comparison.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dop853", action="store_true", help="Original CPU preset")
    group.add_argument("--steps", type=float, nargs="+", help="Normalized RK4 step sizes")
    noise_option(parser)
    args = parser.parse_args()
    if not 1 <= args.count <= 32 or args.workers > args.count:
        parser.error("Choose 1 to 32 projects and no more workers than projects")
    if args.compare_cpu and args.backend != "cuda":
        parser.error("--compare-cpu requires --backend cuda")
    if args.backend == "cuda" and (args.dop853 or (args.workers != 1 and not args.compare_cpu)):
        parser.error("CUDA requires RK4. Use --workers only with CPU or --compare-cpu.")

    environment = benchmark_environment(require_single_thread=not args.once)
    reference = previous = None
    rows = []
    for h in ([None] if args.dop853 else args.steps or [.005]):
        projects = [herr(seed=i, radius=args.radius, algorithm=args.algorithm) if h is None else
                    herr_rk4(seed=i, radius=args.radius, normalized_step=h, algorithm=args.algorithm)
                    for i in range(args.seed, args.seed + args.count)]
        workers = 1 if args.backend == "cuda" else args.workers
        results, timing = run_set(projects, args.backend, workers, measure=not args.once)
        row = dict(h=h, time_ms=timing, runtime=dict(results[0].runtime),
                   runs=[describe(p, r) for p, r in zip(projects, results, strict=True)])
        row["summary"] = summarize(row["runs"])
        row["drop_heights"] = drop_heights(row["runs"])
        row["sensitivity"] = [summarize(row["runs"], threshold=x) for x in (.05, .15)]
        if args.compare_cpu:
            cpu, _ = run_set(projects, "cpu", args.workers, measure=False)
            for run, p, a, b in zip(row["runs"], projects, results, cpu, strict=True):
                run["vs_cpu"] = errors(a.amplitudes, b.amplitudes)
                run["cpu_final"] = pulse_metrics(p.model, b.amplitudes[-1], size=1024).count
            row["full_field_passed"] = sum(run["vs_cpu"]["full"] < 1e-6 for run in row["runs"])
            row["same_final_count"] = sum(run["cpu_final"] == run["final"] for run in row["runs"])
        if (args.steps or args.dop853) and args.count == 1:
            p = projects[0]
            if reference is None:
                ref = Project(p.model, p.initial, p.time_s, scan=p.scan,
                              nonlinear="fft-split", rtol=1e-13, atol=1e-15).run()
                check_run(ref, p, None)
                reference = ref.amplitudes
            row["vs_tight_dop853"] = errors(results[0].amplitudes, reference)
            if previous is not None:
                row["vs_previous"] = errors(previous, results[0].amplitudes)
            previous = results[0].amplitudes
        rows.append(row)
    print(json.dumps(dict(**environment, options=vars(args), rows=rows), allow_nan=False))


if __name__ == "__main__":
    main()
