"""Synthetic short-time regression, not a measured device or a soliton claim.

Run from the checkout with python -m examples.seven_modes.
The first row of the complex trajectory is the complete initial state.
Compare frames 1, 41 and 81 in guide/chapters/03.md, section 3.3.
The matching reader bookmark is #run-seven_modes in either offline book.
"""

import json

from pathlib import Path

from pycme import Project
from pycme.version import runtime_info


def main():
    project = Project.load(Path(__file__).with_suffix(".json"))
    result = project.run()
    if result.status != "completed":
        raise RuntimeError(result.message)
    # The general project stores the drive in its pump table. Include the
    # equivalent constant CME as a separate input for direct-sum verification.
    model = project.model
    print(json.dumps({
        "synthetic": True,
        "project": project.to_dict(),
        "model_si": dict(project.to_dict()["model_si"], detuning=model.detuning,
                         power=model.power, phase=model.phase),
        "solver": dict(project.solver),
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
