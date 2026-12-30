"""Build the paired offline experiments from the default CPU and CUDA studies.

Run python -m tools.guide.soliton_data OUTPUT --compute to calculate both
backends. To reuse desktop records, replace --compute with --records DIRECTORY.
Supply sweep-{cpu,cuda}.h5 and {stability,capture}-{cpu,cuda}.json there.
Only display arrays are quantized. Decisions come from the original fields.
"""

import argparse
from base64 import b64encode
import json
from pathlib import Path

import numpy as np

from pycme import run_project
from pycme.archive import load_result
from pycme.evolution import evolution
from pycme.normalized import scales
from pycme.output import new_file
from pycme.sweep import CRITERIA, soliton_sweep
from pycme.sweep_study import StudyResult, capture_plan, compare_capture, run_study, stability_plan


def inputs(backend, records):
    if records:
        project, result = load_result(records/f"sweep-{backend}.h5")
        recovery = StudyResult.load(records/f"stability-{backend}.json")
        capture = StudyResult.load(records/f"capture-{backend}.json")
    else:
        project = soliton_sweep()
        result = run_project(project, backend=backend)
        recovery = run_study(stability_plan(project, result), backend=backend, workers=4)
        capture = run_study(capture_plan(project), backend=backend, workers=4)
    if not project.same_calculation(soliton_sweep()) or result.runtime["backend"] != backend:
        raise ValueError("unexpected source project or backend")
    for run, reference in ((recovery, stability_plan(project, result)), (capture, capture_plan(project))):
        if (run.backend != backend or run.status != "completed" or run.plan.cases != reference.cases
                or not reference.source.same_calculation(run.plan.source)
                or not reference.base.same_calculation(run.plan.base) or run.plan.frame != reference.frame):
            raise ValueError("study does not match the measured sweep")
        if any(not np.array_equal(row.initial, reference.project(i).initial) or row.status != "completed"
               for i, row in enumerate(run.rows)):
            raise ValueError("unexpected trial input or incomplete trajectory")
    return project, result, recovery, capture


def packed(values):
    return b64encode(np.rint(values*255).astype("uint8").T.tobytes()).decode("ascii")


def trace(values):
    return [float(f"{v:.6g}") for v in values]


def content(project, result, recovery, capture):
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
    profiles = [dict(kind=c.kind, e=c.level*c.sign, raw=trace(r.raw[::4]), aligned=trace(r.aligned[::4]),
                     rawMax=float(max(r.raw[-201:])), alignedMax=float(max(r.aligned[-201:])),
                     shift=float(r.shift[-1]), outcome=r.complete)
                for c, r in zip(recovery.plan.cases[1:], recovery.rows[1:], strict=True)]
    trials = [dict(kind=c.kind, seed=c.seed, e=c.level*c.sign, stages=r.checks,
                   reason=r.reason, capture=r.captured, complete=r.complete)
              for c, r in zip(capture.plan.cases, capture.rows, strict=True)]
    return dict(total=trace(factor*total), side=trace(factor*side), alpha=trace(data.alpha),
                steps=result.steps, stages=stages, target=data.preferred, top=top,
                intensity=packed(np.sqrt(data.intensity[::4]/top)),
                spectrum=packed((data.spectrum+80.)/80.), profiles=profiles, trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--records", type=Path)
    mode.add_argument("--compute", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new output file")
    records = dict(criteria=CRITERIA, seed=54, dt=.05, angles=128, modes=97)
    runs = []
    for backend in ("cpu", "cuda"):
        print(backend, flush=True)
        p, r, recovery, capture = inputs(backend, args.records)
        records[backend] = content(p, r, recovery, capture)
        runs.append(capture)
    for outcome in ("captured", "complete"):
        print(outcome, compare_capture(*runs, outcome))
    with new_file(args.output) as temp:
        text = json.dumps(records, allow_nan=False, separators=(",", ":"))
        temp.write_text(text+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
