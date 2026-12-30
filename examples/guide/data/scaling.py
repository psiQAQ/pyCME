"""Print the six E05 profiles. Supply an unused path to keep the reviewed JSON."""
import json
from pathlib import Path
import sys

import numpy as np

from pycme.literature import SCALING, example
from pycme.scaling import FIGURE, stationary_shape


def profiles():
    rows = []
    for preset, (x, delta) in SCALING.items():
        project = example(preset)
        result = project.run()
        model = project.model
        _, (width, height) = stationary_shape(project, result)
        # A direct Fourier sum on the central arc, separate from the 4096-point width measurement.
        angles = np.linspace(-1., 1., 401)
        field = np.exp(1j * np.outer(angles, model.mu)) @ result.amplitudes[-1]
        power = abs(field)**2 * (2 * model.g0 / model.kappa[model.pump_index])
        rows.append(dict(preset=preset, x=x, delta=delta, estimate=FIGURE[x, delta],
                         width=round(float(width), 8), height=round(float(height), 8),
                         profile=power.round(7).tolist()))
    return {"theta": [-1, 1], "rows": rows}


if __name__ == "__main__":
    contents = json.dumps(profiles(), allow_nan=False, separators=(",", ":"))
    if len(sys.argv) == 1:
        print(contents)
    else:
        with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as output:
            output.write(contents + "\n")
