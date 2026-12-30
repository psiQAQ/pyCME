"""Selected E01 spectra, with a shared normalization and no per-frame rescaling."""

import json
import os
from pathlib import Path

import numpy as np

from pycme.instability import dominant_pairs, first_sidebands, gain, godey, pair_slope


def spectrum_frames(noise):
    project = godey(noise=noise)
    result = project.run()
    if result.status != "completed":
        raise RuntimeError(result.message)
    model = project.model
    kappa = model.kappa[model.pump_index]
    t = result.time * kappa / 2
    if noise:
        crossing, modes = first_sidebands(project, result)
        if (abs(crossing - 49) > 1e-10 or modes != (-8, 8)
                or dominant_pairs(model, result.amplitudes[-1]) != (8, 16, 24)):
            raise ValueError("Check the first crossing and last spectrum against E01.")
    else:
        estimate = pair_slope(project, result, 8)
        theory = gain(8, alpha=1, beta=-.04, rho=1.2)
        if abs(estimate - theory) > 1e-9:
            raise ValueError("The eigenmode is inconsistent with the E01 growth rate.")
    u = result.amplitudes * np.sqrt(2 * model.g0 / kappa)
    data = {}
    for time in ((0, 4, 48.5, 49, 100) if noise else (0, 4)):
        index, = np.flatnonzero(abs(t - time) < 1e-10)
        data[str(time)] = [float(f"{p:.10g}") for p in abs(u[index])**2]
    maximum = np.max(abs(u[:, model.mu != 0])**2, axis=1)
    return data, [float(f"{p:.10g}") for p in maximum]


if __name__ == "__main__":
    print(f"PID {os.getpid()}", flush=True)
    pair, _ = spectrum_frames(False)
    noise, maximum = spectrum_frames(True)
    data = {"pair": pair, "noise": noise, "max_nonpump_power": maximum}
    data["algorithm"] = godey(noise=True).perturbation.algorithm
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
