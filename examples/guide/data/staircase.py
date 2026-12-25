"""Generate the selected E02 modal snapshots for the linked plots, on request."""

import json
import os
from pathlib import Path
import sys

import numpy as np
import scipy

from pycme.herr import herr
from pycme.observables import cavity_energy, pulse_metrics


def series(seed):
    project = herr(seed=seed)
    result = project.run()
    if result.status != "completed" or len(result.time) != 1001:
        raise RuntimeError(result.message)
    model = project.model
    kappa = model.kappa[model.pump_index]
    u = result.amplitudes * np.sqrt(2 * model.g0 / kappa)
    data = {
        "trace": np.sum(np.abs(u)**2, axis=1).round(7).tolist(),
        "energy_pj": (cavity_energy(model, result.amplitudes) * 1e12).round(8).tolist(),
        "frames": [],
    }
    for frame in (481, 721, 769, 817, 865, 961, 1001):
        index = frame - 1
        snapshot = u[index]
        metrics = pulse_metrics(model, result.amplitudes[index])
        data["frames"].append({
            "sample": frame,
            "detuning": round(2 * project.detuning_at(result.time[index]) / kappa, 8),
            "count": int(metrics.count),
            "modes": np.column_stack((snapshot.real, snapshot.imag)).round(11).tolist(),
        })
    return data


if __name__ == "__main__":
    print(f"PID {os.getpid()}", flush=True)
    output = {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__}
    for seed in (42, 43):
        run = series(seed)
        print(seed, [(f["sample"], round(run["trace"][f["sample"] - 1], 3),
                      f["count"]) for f in run["frames"]], flush=True)
        output[str(seed)] = run
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(output, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
