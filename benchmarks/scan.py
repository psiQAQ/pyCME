"""Independent refinements of the synthetic fixed-power example.

Run python -m benchmarks.scan from the checkout. No alignment, phase fitting
or extra random draws in the extended modes. Values are diagnostics, not an
automatic soliton classification.
"""

import json
import time

import numpy as np

from examples.fixed_power import make_project
from pycme import rhs
from pycme.observables import cavity_energy, pulse_metrics


def measure(n, step):
    p = make_project(n, step)
    start = time.perf_counter()
    result = p.run()
    elapsed = time.perf_counter() - start
    if result.status != "completed":
        raise RuntimeError(result.message)
    a = result.amplitudes
    m = p.model
    t = result.time[-1]
    final = a[-1]
    direct = rhs(t, final, m, nonlinear="direct", scan=p.scan)
    via_fft = rhs(t, final, m, scan=p.scan)
    scale = .5*m.kappa[m.pump_index]*np.linalg.norm(final)
    tail = a[result.time >= .9*t]
    pulses = [pulse_metrics(m, state, 8192) for state in tail]
    energy = cavity_energy(m, tail)
    watts = np.array([pulse.peak_w for pulse in pulses])
    widths = np.array([pulse.fwhm_s for pulse in pulses])
    if any(width is None for width in widths):
        raise ValueError("no isolated peak in the observation interval")
    summary = dict(
        n=n, step=step, steps=result.steps, seconds=elapsed,
        interval_start_s=float(result.time[-len(tail)]), samples=len(tail),
        peak_counts=sorted({peak.count for peak in pulses}),
        peak_w=watts[-1], fwhm_s=widths[-1], energy_j=energy[-1],
        energy_span_j=np.ptp(energy), peak_span_w=np.ptp(watts), fwhm_span_s=np.ptp(widths),
        edge_amplitude_over_pump=np.max(np.abs(final[[0, -1]]))/abs(final[m.pump_index]),
        direct_residual=np.linalg.norm(direct)/scale,
        rhs_difference=np.linalg.norm(direct-via_fft)/scale,
    )
    print(json.dumps(summary, allow_nan=False), flush=True)
    return a


def compare(name, coarse, fine):
    offset = (fine.shape[1] - coarse.shape[1])//2
    reference = fine[:, offset:offset+coarse.shape[1]]
    np.testing.assert_array_equal(coarse[0], reference[0])
    error = np.linalg.norm(reference-coarse, axis=1)/np.linalg.norm(reference, axis=1)
    print(json.dumps(dict(comparison=name, max_relative_l2=error.max(),
                          final_relative_l2=error[-1]), allow_nan=False), flush=True)


def main():
    data = {}
    for n in (65, 97, 129):
        coarse = measure(n, .005)
        fine = measure(n, .0025)
        compare(f"time-{n}", coarse, fine)
        data[n] = fine
    compare("modes-65-129", data[65], data[129])
    compare("modes-97-129", data[97], data[129])


if __name__ == "__main__":
    main()
