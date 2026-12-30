"""Compare equal-field restarts in Chapter 24. Run as -m examples.guide.data.restart."""

from dataclasses import replace
import json
import os
from pathlib import Path

import numpy as np

from pycme import Project
from pycme.observables import pulse_metrics

from .controlled import relative, trial


def measure():
    source = Project.load("examples/fixed_power.json")
    grid, options = source.time_s, dict(source.solver)
    stop, = np.flatnonzero(grid == source.scan.stop_s)
    reference = trial(source.model, source.initial, grid, source.scan, options)
    model = replace(source.model, detuning=source.scan.end_rad_s)
    times = grid[stop:]
    fields = reference.amplitudes[stop:]
    fine = options | {"step": options["step"] / 2}
    held = trial(model, fields[0], times, None, options)
    # A restart at the stop must reproduce the entire held segment before any change.
    np.testing.assert_array_equal(held.amplitudes, fields)
    half = trial(model, fields[0], times, None, fine)
    np.testing.assert_array_equal(half.amplitudes[0], fields[0])
    local = np.zeros_like(fields)
    local[0] = fields[0]
    for i, field in enumerate(fields[:-1]):
        step = trial(model, field, times[i:i+2], None, fine)
        local[i+1] = step.amplitudes[-1]
    nonpump = model.mu != 0
    result = dict(first=int(stop)+1, times=(times*1e9).tolist(),
                  step_ps=options["step"]*1e12, steps=[held.steps, half.steps],
                  local=relative(local, fields).tolist(),
                  full=relative(half.amplitudes, fields).tolist(),
                  side=relative(half.amplitudes[:, nonpump], fields[:, nonpump]).tolist())
    for label, states in (("base", fields), ("fine", half.amplitudes)):
        result[label] = [pulse_metrics(model, state, size=1024).count for state in states]
    print(held.runtime, "sample", result["first"], "steps", result["steps"], flush=True)
    for kind in ("full", "side", "local"):
        trace = result[kind]
        print(kind, "max", max(trace), "at", result["first"]+int(np.argmax(trace)), "end", trace[-1])
    return result


if __name__ == "__main__":
    print("PID", os.getpid(), flush=True)
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(measure(), allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n"
    )
