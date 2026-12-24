"""Inspect the same frames in five Herr ramp variants. python -m benchmarks.herr"""

import numpy as np

from pycme.herr import herr
from pycme.observables import pulse_metrics


if __name__ == "__main__":
    for options in ({}, {"seed": 43}, {"rtol": 1e-10}, {"radius": 75}, {"duration": 360.}):
        p = herr(**options)
        m = p.model
        run = p.run()
        if run.status != "completed":
            raise RuntimeError(run.message)
        print(options, run.steps, "steps")
        for width in (41, 21):
            tail = run.amplitudes[-width:]
            counts = [pulse_metrics(m, a).count for a in tail]
            powers = np.sum(abs(tail)**2, axis=1)*2*m.g0/m.kappa[m.pump_index]
            print("tail", width, "range", min(counts), max(counts), "span", np.ptp(powers))
        print("frame, detuning, mean normalized intensity, half-height regions, strongest sideband")
        for i in [*range(480, 961, 48), 980, 1000]:
            state = run.amplitudes[i]
            scale = 2/m.kappa[m.pump_index]
            mean = np.vdot(state, state).real*scale*m.g0
            detuning = p.detuning_at(run.time[i])*scale
            side = m.mu != 0
            print(i+1, detuning, mean, pulse_metrics(m, state).count,
                  m.mu[side][np.argmax(abs(state[side]))], flush=True)
