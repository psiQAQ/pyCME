"""Build the small E09–E12 teaching datasets from double-precision pyCME runs.

Run with python -m tools.guide.dynamics_data OUTPUT. The book build reads only
the resulting JSON. Add --small to check a reduced selection and grid. The
published archive uses --selection-backend cuda. Chaotic paths can differ.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from examples.guide.scripts.dynamics import conversion, trains
from pycme import analyze, example, run_project
from pycme.case_metrics import angular_readings, measure_point
from pycme.normalized import scales
from pycme.oscillations import band_phase
from pycme.output import new_file


def samples(values, digits=6):
    return np.asarray(values).round(digits).tolist()


def pulse(p, a):
    grid = np.zeros(4096, complex)
    grid[p.model.mu % len(grid)] = a*scales(p.model)[1]
    intensity = abs(np.fft.ifft(grid, norm="forward"))**2
    return samples(np.fft.fftshift(intensity)[::16], 5)


def decibels(p, field, limit):
    mu = p.model.mu
    power = abs(field)**2
    ref = power[mu != 0].max()
    selected = power[abs(mu) <= limit]
    # Only the displayed curve has a floor. All peak tests use raw amplitudes.
    return samples(10*np.log10(np.maximum(1.e-12, selected/ref)), 3)


def solve(key):
    print(key, flush=True)
    p = example(key)
    r = run_project(p)
    if r.status != "completed":
        raise RuntimeError(r.message)
    return p, r, analyze(p, r)


def breathing(name):
    p, r, report = solve(f"E09-{name}-v1")
    q = report.traces
    select = np.arange(len(r.time)-161, len(r.time), 2) if name == "bao" else np.arange(len(r.time)-301, len(r.time), 2)
    mu = p.model.mu
    power = abs(r.amplitudes[:, (mu >= -15) & (mu <= -6)]*scales(p.model)[1])**2
    wing = power[report.selection["first"]:].sum(axis=1)
    phase, _ = band_phase(q["time"], q["band_a"], wing, report.metrics["frequency"])
    frames = select-report.selection["first"]
    return dict(preset=p.preset, period=report.metrics["period"], mirror=report.metrics["phase_rad"],
                wing=phase, time=samples(q["time"][frames]), peak=samples(q["peak"][frames]),
                comb=samples(q["comb"][frames]), left=samples(q["band_a"][frames]),
                right=samples(q["band_b"][frames]), outer=samples(wing[frames]),
                wave=[pulse(p, r.amplitudes[i]) for i in select],
                db=[decibels(p, r.amplitudes[i], 50) for i in select])


def pattern(project, r, m):
    p = m["pattern"]
    return dict(wave=pulse(project, r.amplitudes[-1]), db=decibels(project, r.amplitudes[-1], 32),
                k=m["pattern_order"], peaks=p["peak_count"], pair=p["strongest_pair"],
                comb=p["comb_fraction"], harmonic=p["harmonic_ratio"],
                growth=[m.get(f"growth_{i}") for i in (8, 9, 10)])


def calculate(point, backend="cpu", **overrides):
    project = point.prepare(**(point.inputs | overrides)).as_path()
    project.preset = point.preset
    trajectory = run_project(project, backend=backend)
    if trajectory.status != "completed":
        raise RuntimeError(trajectory.message)
    return project, trajectory


def selection(backend, full):
    records = {}
    for point in trains("selection", full):
        seed = point.inputs["seed"]
        print("Qi", backend, seed, point.group, flush=True)
        p, result = calculate(point, backend)
        m, _ = measure_point("selection", p, result)
        records.setdefault(seed, {})[point.group] = pattern(p, result, m)
    p, r, a = solve("E10-train-v1")
    return dict(backend=backend, seeds=records, train=pattern(p, r, a.metrics))


def probes():
    """The first research arm has ten consecutive 200-unit segments at F=2.40."""
    segments = []
    field = None
    for point in trains("alternating", False):
        p, r = calculate(point, initial=field)
        elapsed = (len(segments)+1)*point.inputs["end"]
        field = r.amplitudes[-1].copy()
        traces = analyze(p, r).traces
        measured = angular_readings(traces)
        total = traces["total"]
        segments.append(dict(end=elapsed,
                             span=measured["even_span"], meanSpan=float(np.ptp(total)/np.mean(total)),
                             period=measured["period"], phase=measured["phase_rad"],
                             even=samples(traces["even"][-201:], 8),
                             odd=samples(traces["odd"][-201:], 8), total=samples(total[-201:], 8)))
        print("Qi probes", elapsed, flush=True)
    return segments


def efficiency(full):
    fields = ("delta", "x", "s", "delta_p", "internal", "external", "residual_pump",
              "storage", "balance", "peak_to_mean", "port_residual")
    dataset = {}
    for name in ("map-a", "map-b", "shift"):
        dataset[name] = []
        for index, point in enumerate(conversion(name, full), 1):
            print(name, index, flush=True)
            p, r = calculate(point)
            m, state = measure_point(name, p, r)
            row = dict(state=state, **{k: m[k] for k in fields})
            if m["external"] > 1:
                extended, _ = measure_point(name, *calculate(point, finish=120., samples=1201))
                row["extended"] = {k: extended[k] for k in fields}
            dataset[name].append(row)
    return dataset


def radiation(name):
    p, r, a = solve(f"E12-{name}-v1")
    m = a.metrics
    q = a.traces
    offset = q["angle"][0]
    other = q["peak_angle"]
    return dict(preset=p.preset, time=samples(q["time"]),
                position=samples(q["angle"]-offset, 8), direct=samples(other-other[0], 8),
                db=decibels(p, r.amplitudes[-1], 512),
                left=m["spectrum"]["left"]["mu"], right=m["spectrum"]["right"]["mu"],
                speed=m["speed"], peakSpeed=m["peak_speed"], prediction=m["prediction"],
                firstMoment=m["spectrum"]["moment"], gvd=m["gvd_zero"], r=m["r"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--selection-backend", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--small", action="store_true", help="3 seed pairs and 3 × 3 maps for checks")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file")
    data = dict(breathing={key: breathing(key) for key in ("yu", "bao")},
                selection=selection(args.selection_backend, not args.small),
                probes=probes(),
                efficiency=efficiency(not args.small),
                radiation={key: radiation(key) for key in ("zero", "plus", "minus")})
    with new_file(args.output) as temp:
        temp.write_text(json.dumps(data, allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
