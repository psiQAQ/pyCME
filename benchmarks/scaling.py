"""Reproduce Fig. 2(a) samples. python -m benchmarks.scaling"""

import time
import numpy as np
from pycme import Project
from pycme.observables import cavity_energy
from pycme.scaling import FIGURE, coen, measure, stationary_shape


def scaled(project, field, x, size=4096):
    shape = measure(project.model, field, size)
    if shape.count != 1 or shape.width is None:
        raise ValueError(f"expected one pulse, observed {shape.count}")
    return np.array([shape.width*np.sqrt(x), shape.peak/x])


def run_point(project, x):
    run = project.run()
    if run.status != "completed":
        raise ValueError(run.message)
    stationary_shape(project, run)
    tail = run.amplitudes[-51:]
    energy = cavity_energy(project.model, tail)
    span = np.ptp(energy)/np.mean(energy)
    trace = np.stack([scaled(project, field, x) for field in tail])
    return trace[-1], span, np.ptp(trace, axis=0).max(), run.amplitudes[-1]


def verify(x, delta, target):
    p = coen(x, delta)
    start = time.perf_counter()
    val, drift, shape, last = run_point(p, x)
    dense = scaled(p, last, x, 8192)
    fine = coen(x, delta, step=.000625)
    broad = coen(x, delta, radius=56, step=.000625)
    wider = Project(broad.model, np.pad(p.initial, 16), p.time_s, **broad.solver)
    longer = Project(p.model, p.initial, np.arange(451)*.2/p.model.kappa[0], **p.solver)
    compare = []
    for variant in (fine, wider, longer):
        result, energy_span, width_span, _ = run_point(variant, x)
        compare.append(result)
        drift = max(drift, energy_span)
        shape = max(shape, width_span)
    step, window, hold = compare
    changes = np.abs([step-val, window-step, dense-val, hold-val]).max(axis=1)
    errors = val-np.asarray(target)
    approx = np.array([2*np.arccosh(np.sqrt(2))*np.sqrt(x/delta), 2*delta/x])
    raw = val*np.array([1/np.sqrt(x), x])
    print(x, delta, "width, peak", raw, "scaled", val, "fig", errors,
          "relative to approximation", val/approx-1,
          "drift", drift, shape, "refinements", changes,
          "seconds", round(time.perf_counter()-start, 1), flush=True)
    return (drift < 1e-5 and shape <= .0005 and max(changes) <= .0005
            and max(abs(errors)) <= .022)


if __name__ == "__main__":
    checks = []
    for point, target in FIGURE.items():
        try:
            checks.append(verify(*point, target))
        except ValueError as error:
            print(point, error, flush=True)
            checks.append(False)
    if not all(checks):
        raise SystemExit("Review exclusions, numerical convergence and reference deviations")
