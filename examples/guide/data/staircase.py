"""Generate the selected E02 modal snapshots for the linked plots, on request."""

import argparse
import json
import os
from pathlib import Path
import sys

import numpy as np
import scipy

from pycme.herr import herr, herr_rk4
from pycme.observables import cavity_energy, pulse_metrics


def snapshots(project, amplitudes, frames):
    model = project.model
    if amplitudes.shape != (1001, 101) or not np.isfinite(amplitudes).all():
        raise ValueError("Expected a complete, finite 101-mode E02 trajectory")
    kappa = model.kappa[model.pump_index]
    u = amplitudes * np.sqrt(2 * model.g0 / kappa)
    data = {
        "trace": np.sum(np.abs(u)**2, axis=1).round(7).tolist(),
        "energy_pj": (cavity_energy(model, amplitudes) * 1e12).round(8).tolist(),
        "frames": [],
    }
    for frame in frames:
        index = frame - 1
        snapshot = u[index]
        metrics = pulse_metrics(model, amplitudes[index])
        data["frames"].append({
            "sample": frame,
            "detuning": round(2 * project.detuning_at(project.time_s[index]) / kappa, 8),
            "count": int(metrics.count),
            "modes": np.column_stack((snapshot.real, snapshot.imag)).round(11).tolist(),
        })
    return data


def generate(rk4):
    print(f"PID {os.getpid()}", flush=True)
    output = {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__}
    output["algorithm"] = herr().perturbation.algorithm
    frames = [481, 721, 769, 817, 865, 961, 1001]
    if rk4:
        frames[5:5] = [913, 933, 934, 938, 942, 944]
        output.update(seed=42, normalized_step=.005)
    for key in (("cpu", "cuda") if rk4 else ("42", "43")):
        project = herr_rk4() if rk4 else herr(seed=int(key))
        if key == "cuda":
            from pycme import cuda
            result = cuda.run(project)
            output.update(device=result.runtime["device"], cupy=result.runtime["cupy"])
        else:
            result = project.run()
        if result.status != "completed" or (rk4 and result.steps != 50_000):
            raise RuntimeError(result.message)
        run = snapshots(project, result.amplitudes, frames)
        if rk4:
            run["regions_913_961"] = [
                pulse_metrics(project.model, state).count for state in result.amplitudes[912:961]
            ]
        print(key, [(f["sample"], round(run["trace"][f["sample"] - 1], 3),
                      f["count"]) for f in run["frames"]], flush=True)
        output[key] = run
    path = Path(__file__).with_name("staircase-rk4.json" if rk4 else "staircase.json")
    path.write_text(
        json.dumps(output, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rk4", action="store_true", help="Generate the separate CPU and GPU RK4 data")
    generate(parser.parse_args().rk4)
