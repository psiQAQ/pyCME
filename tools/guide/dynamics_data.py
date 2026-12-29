"""Build the small E09–E12 teaching datasets from double-precision pyCME runs.

Run with python -m tools.guide.dynamics_data OUTPUT. The book build reads only
the resulting JSON. A precomputed set of CPU studies can supply the E11 maps.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from pycme import analyze, example, run_case_study, run_project
from pycme.case_protocols import experiments, prepare_point
from pycme.case_study import angular_readings, load_case_study, measure_point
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


def selection(backend):
    records = {}
    points = experiments("selection", mode="research")
    for start in range(0, len(points), 32):
        chunk = points[start:start+32]
        projects = [prepare_point(point) for point in chunk]
        print("Qi", backend, start+1, start+len(chunk), flush=True)
        if backend == "cuda":
            from pycme.cuda import run_group
            runs = run_group(projects)
        else:
            runs = map(run_project, projects)
        for point, p, result in zip(chunk, projects, runs, strict=True):
            if result.status != "completed":
                raise RuntimeError(result.message)
            m, _ = measure_point("selection", p, result)
            records.setdefault(point.values["seed"], {})[point.values["case"]] = pattern(p, result, m)
    p, r, a = solve("E10-train-v1")
    return dict(backend=backend, seeds=records, train=pattern(p, r, a.metrics))


def probes():
    """The first research arm has ten consecutive 200-unit segments at F=2.40."""
    segments = []
    field = None
    for point in experiments("alternating", mode="research"):
        if point.parent is None and field is not None:
            break
        p = prepare_point(point, field)
        r = run_project(p)
        if r.status != "completed":
            raise RuntimeError(r.message)
        field = r.amplitudes[-1].copy()
        traces = analyze(p, r).traces
        measured = angular_readings(traces)
        total = traces["total"]
        segments.append(dict(end=point.values["elapsed"],
                             span=measured["even_span"], meanSpan=float(np.ptp(total)/np.mean(total)),
                             period=measured["period"], phase=measured["phase_rad"],
                             even=samples(traces["even"][-201:], 8),
                             odd=samples(traces["odd"][-201:], 8), total=samples(total[-201:], 8)))
        print("Qi probes", point.values["elapsed"], flush=True)
    return segments


def efficiency(studies):
    dataset = {}
    for name in ("map-a", "map-b", "shift"):
        print(name, flush=True)
        if studies:
            report = load_case_study(studies/(name+"-cpu-research"))
        else:
            report = run_case_study(name, mode="research")
        if (report.name != name or report.backend != "cpu" or report.status != "completed" or
                report.points != experiments(name, mode="research")):
            raise ValueError("Expected a complete default research study")
        dataset[name] = []
        for index, row in enumerate(report.rows):
            m = row["metrics"]
            fields = ("delta", "x", "s", "delta_p", "internal", "external", "residual_pump",
                      "storage", "balance", "peak_to_mean", "port_residual")
            point = dict(state=row["state"], **{k: m[k] for k in fields})
            if m["external"] > 1:
                p, r = report.replay(index, extend=True)
                if r.status != "completed":
                    raise RuntimeError(r.message)
                extended, _ = measure_point(name, p, r)
                point["extended"] = {k: extended[k] for k in fields}
            dataset[name].append(point)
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
    parser.add_argument("--studies", type=Path, help="Root with map-a, map-b and shift CPU research folders")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file")
    data = dict(breathing={key: breathing(key) for key in ("yu", "bao")},
                selection=selection(args.selection_backend),
                probes=probes(),
                efficiency=efficiency(args.studies),
                radiation={key: radiation(key) for key in ("zero", "plus", "minus")})
    with new_file(args.output) as temp:
        temp.write_text(json.dumps(data, allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
