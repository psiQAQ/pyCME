"""Synthetic short-time regression, not a measured device or a soliton claim.

Run from the checkout with python -m examples.seven_modes.
The first row of the complex trajectory is the complete initial state.
"""

import json

import numpy as np
from scipy.constants import hbar

from pycme import CME, solve
from pycme.version import runtime_info


def main():
    model_si = dict(mu=list(range(-3, 4)), omega0=1000, d1=10, d2=0.2, g0=0.8,
                    kappa0=0.2, kappa_ex=0.2, detuning=0.6, phase=0,
                    power=0.2*hbar*(1000-0.6))
    model = CME(**model_si)
    initial = [0, 0, 0.2+0.1j, 1, 0.13-0.12j, 0, 0]
    solver = dict(method="RK4", step=1/80, nonlinear="fft")
    result = solve(model, initial, np.linspace(0, 1, 81), **solver)
    if result.status != "completed":
        raise RuntimeError(result.message)
    print(json.dumps({
        "synthetic": True,
        "model_si": model_si,
        "solver": solver,
        "status": result.status,
        "runtime": runtime_info(result),
        "steps": result.steps,
        "min_step_s": result.min_step,
        "max_step_s": result.max_step,
        "time_s": result.time.tolist(),
        "real": result.amplitudes.real.tolist(),
        "imag": result.amplitudes.imag.tolist(),
    }, allow_nan=False))


if __name__ == "__main__":
    main()
