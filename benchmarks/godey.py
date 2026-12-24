"""Recheck the two E01 protocols. Run from the repository with python -m benchmarks.godey."""

import numpy as np

from pycme.instability import dominant_pairs, first_sidebands, godey, pair_slope
from pycme.observables import cavity_energy


def compare(noise):
    reference = None
    for radius, step in ((48, .01), (48, .005), (64, .005), (96, .005)):
        project = godey(noise=noise, radius=radius, dt=step)
        run = project.run()
        if run.status != "completed":
            raise RuntimeError(run.message)
        fields = run.amplitudes[:, radius-48:radius+49]
        if reference is None:
            reference = fields
        error = np.linalg.norm(fields-reference, axis=1)/np.linalg.norm(reference, axis=1)
        print(project.preset, "N", 2*radius+1, "step", step, "steps", run.steps,
              "max common L2 vs first", error.max())
        if noise:
            last = run.amplitudes[-1]
            scale = 2*project.model.g0/project.model.kappa[radius]
            pairs = dominant_pairs(project.model, last)
            print("first", first_sidebands(project, run), "energy J", cavity_energy(project.model, last),
                  "pairs", pairs, "normalized sum", np.vdot(last, last).real*scale,
                  "normalized +7,+8,+9", abs(last[radius+7:radius+10])**2*scale)
            if pairs != (8, 16, 24):
                raise ValueError("unexpected dominant pairs")
        else:
            slope = pair_slope(project, run, 8)
            print("field slope", slope)
            if abs(slope - .1939849245279439) > 1e-6:
                raise ValueError("gain outside tolerance")


if __name__ == "__main__":
    compare(False)
    compare(True)
