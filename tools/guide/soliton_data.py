"""Build the paired offline experiments from the default CPU and CUDA studies.

Run python -m tools.guide.soliton_data OUTPUT --compute to run both backends.
Alternatively pass --records DIRECTORY with cpu/ and cuda/ subdirectories.
In each, use sweeps.py with --full for sweep-stability and sweep-initial, and
--count 8 for sweep-capture. The default sweep is recomputed for the maps.
Only display arrays are quantized. Decisions come from the original fields.
"""

import argparse
from base64 import b64encode
import csv
from itertools import groupby
import json
from pathlib import Path

import numpy as np

from examples.guide.scripts import sweeps
from pycme.evolution import evolution
from pycme.normalized import scales
from pycme.output import new_file
from pycme.sweep import CRITERIA, STAGES, soliton_sweep


def inputs(backend, records):
    if records is None:
        return (sweeps.stability(backend, full=True), sweeps.initial(backend, full=True),
                sweeps.capture(backend, 8))

    def table(name):
        with (records/backend/f"sweep-{name}.csv").open(encoding="utf8", newline="") as stream:
            yield from csv.DictReader(stream)

    return table("stability"), table("initial"), table("capture")


def profiles(rows, backend, seed, frame):
    for (kind, e), series in groupby(rows, key=lambda r: (r["direction"], float(r["kick"]))):
        points = list(series)
        if (len(points) != 601 or any(r["backend"] != backend or int(r["frame"]) != frame
                or int(r["seed"]) != seed or int(r["K"]) != 20 or int(r["steps"]) != 12000
                or abs(float(r["T"])-i*.05) > 1e-10 for i, r in enumerate(points))):
            raise ValueError("unexpected fixed-drive experiment")
        raw = [float(r["raw"]) for r in points]
        aligned = [float(r["aligned"]) for r in points]
        yield dict(kind=kind, e=e, raw=trace(raw[::4]), aligned=trace(aligned[::4]),
                   rawMax=max(raw[-201:]), alignedMax=max(aligned[-201:]),
                   shift=float(points[-1]["shift_rad"]), outcome=points[-1]["recovery"])


def trial(row, backend):
    if (row["backend"] != backend or int(row["steps"]) != 95200 or int(row["K"]) != 20
            or int(row["modes"]) != 97 or float(row["h"]) != .0025):
        raise ValueError("unexpected sweep")
    stages = [row[name] for name in STAGES]
    complete = next((v for v in ("absent", "unresolved") if v in stages), "detected")
    return dict(kind=row.get("direction", "seed"), seed=None if "kick" in row else int(row["seed"]),
                e=float(row.get("kick", 0.)), stages=stages, reason=row["reasons"].replace(" | ", ", "),
                capture=row["single"], complete=complete)


def packed(values):
    return b64encode(np.rint(values*255).astype("uint8").T.tobytes()).decode("ascii")


def trace(values):
    return [float(f"{v:.6g}") for v in values]


def content(backend, records):
    run = sweeps.calculate(soliton_sweep(), backend)
    project, result = run.project, run.trajectory
    recovery, initial, capture = inputs(backend, records)
    data = evolution(project, result)
    if not data.report.complete:
        raise ValueError("default sweep did not pass all five observation windows")
    total = (abs(result.amplitudes)**2).sum(axis=1)
    side = (abs(result.amplitudes[:, project.model.mu != 0])**2).sum(axis=1)
    factor = scales(project.model)[1]**2
    # One byte per display sample. Square-root encoding preserves the low background.
    top = int(np.ceil(data.intensity.max()))
    stages = [dict(name=s.name, first=s.first, last=s.last, frame=s.frame, metrics=s.metrics)
              for s in data.report.stages]
    matched = list(profiles(recovery, backend, data.seed, data.preferred))
    trials = [dict(kind="control", seed=None, e=0., stages=[s.status for s in data.report.stages],
                   reason="", capture="detected", complete="detected")]
    for row in initial:
        if int(row["seed"]) != data.seed:
            raise ValueError("initial perturbation must use the same noise seed")
        trials.append(trial(row, backend))
    trials.extend(trial(r, backend) for r in capture)
    directions = {(kind, e) for kind, e, _ in sweeps.kicks(project, True)}
    for group in (matched, trials[1:19]):
        if len(group) != 18 or {(r["kind"], r["e"]) for r in group} != directions:
            raise ValueError("missing or repeated perturbation")
    if [r["seed"] for r in trials[19:]] != list(range(1000, 1008)):
        raise ValueError("noise sample does not match the chapter")
    return dict(total=trace(factor*total), side=trace(factor*side), alpha=trace(data.alpha),
                steps=result.steps, stages=stages, target=data.preferred, top=top,
                intensity=packed(np.sqrt(data.intensity[::4]/top)),
                spectrum=packed((data.spectrum+80.)/80.), profiles=matched, trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--records", type=Path)
    mode.add_argument("--compute", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output file")
    records = dict(criteria=CRITERIA, seed=soliton_sweep().perturbation.seed, dt=.05, angles=128, modes=97)
    for backend in ("cpu", "cuda"):
        print(backend, flush=True)
        records[backend] = content(backend, args.records)
    def keys(run):
        return [(t["kind"], t["seed"], t["e"]) for t in run["trials"]]
    if keys(records["cpu"]) != keys(records["cuda"]):
        raise ValueError("backend pairs out of order")
    with new_file(args.output) as temp:
        text = json.dumps(records, allow_nan=False, separators=(",", ":"))
        temp.write_text(text+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
