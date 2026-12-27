"""Explore the *other* Xue ring in E07. From a checkout, run

    python -m examples.guide.data.s10 --seed 42 --compare-cuda

Fig. 1a and Supplementary Fig. S10, https://arxiv.org/pdf/1404.2865
See pp. 2, 7, 24 and 29. The effective area, noise distribution, spectral window,
spacing of observations and integration step are assumptions of this check.
"""
import argparse
from dataclasses import replace
import math

import numpy as np
from scipy.constants import c, hbar

from pycme import CME, Perturbation, Project, run_project
from pycme.dark import cw_levels, observe_tail
from pycme.normalized import scales
from pycme.project import CENTER_NOISE
from pycme.segments import Protocol, Segment


def ring(seed, modes=129, step_ps=1.):
    """Use the first ring's own loss and coupling, with a nominal-area estimate of gamma."""
    trip = 1/231.3e9
    length = math.tau*100e-6
    loss, coupling = .0033978, .0053613
    omega = math.tau*c/1549.3e-9
    gamma = 2.4e-19*omega/(c*2e-6*550e-9)
    d1 = math.tau/trip
    # The added phase is -0.815 rad per trip. A positive resonance shift gives this sign.
    shift = .815/(math.tau*trip)
    protocol = Protocol((Segment(0., .03/trip, ((-55, shift), (-54, shift))),
                         Segment(60e-9, .0375/trip)))
    beta2 = 190.7*1e-27  # ps²/km to s²/m
    model = CME(mu=np.arange(modes)-modes//2, omega0=omega, d1=d1,
                d2=-beta2*length*d1**2/trip, kappa0=(2*loss-coupling)/trip,
                kappa_ex=coupling/trip, g0=gamma*length*hbar*omega/trip**2,
                power=.3, detuning=protocol.rows[0].detuning)
    # Preserve the preparation formula used for the paired runs, including rounding.
    rate = loss/trip
    _, scale = scales(model)
    x = abs(model.drive*scale/rate)**2
    background = cw_levels(model.detuning/rate, x)[-1]/scale
    noise = Perturbation(seed=seed, rms=math.sqrt(1.e-12*trip/(hbar*omega)),
                         mu_min=-64, mu_max=64, algorithm=CENTER_NOISE)
    return Project(model, noise, np.linspace(0., 160e-9, 801), protocol=protocol,
                   pump_background=background, method="RK4", step=step_ps*1e-12, nonlinear="fft-split")


def perturb(project):
    """Increment one real component of the actual field by one representable interval."""
    a = project.initial.copy()
    k = project.model.pump_index
    a[k] = complex(np.nextafter(a[k].real, np.inf), a[k].imag)
    return Project(project.model, a, project.requested_time_s, protocol=project.protocol,
                   **project.solver)


def solve(project, backend):
    result = run_project(project, backend=backend)
    if result.status != "completed":
        raise RuntimeError(result.message)
    print(backend, "final hold:", observe_tail(project, result).kind)
    return result


def compare(reference, other):
    np.testing.assert_array_equal(reference.time, other.time)
    error = np.linalg.norm(reference.amplitudes-other.amplitudes, axis=1)
    error /= np.linalg.norm(reference.amplitudes, axis=1)
    failed = np.flatnonzero(error > 1e-6)
    print("Full-field check:", "Failed" if failed.size else "Passed", "maximum", error.max())
    if failed.size:
        print("First sample over 1e-6 (ns):", reference.time[failed[0]]*1e9)
    for j in (0, 100, 200, 300, 800):
        print(f"{reference.time[j]*1e9:6.1f} ns   {error[j]:.5g}")


def branches(project, backend):
    """Use the same pre-switch field in all four controls."""
    first, second = project.protocol.rows
    _, cut, model = project.parts[0]
    before = Project(model, project.initial, project.time_s[:cut+1], **project.solver)
    field = solve(before, backend).amplitudes[-1]
    for increase in (False, True):
        for remove in (False, True):
            row = replace(second, detuning=second.detuning if increase else first.detuning,
                          shifts_hz=() if remove else first.shifts_hz)
            child = Project(row.effective(project.model, "bare"), field, project.time_s[cut:],
                            **project.solver)
            print(f"Increase detuning: {increase}, remove shifts: {remove}")
            solve(child, backend)
    baseline = Protocol((replace(first, shifts_hz=()), second))
    print("No shifts, including before 60 ns")
    solve(Project(project.model, project.initial, project.requested_time_s, protocol=baseline,
                  **project.solver), backend)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--modes", type=int, choices=(129, 257), default=129)
    parser.add_argument("--step-ps", type=float, choices=(1., .5), default=1.)
    parser.add_argument("--compare-cuda", action="store_true")
    parser.add_argument("--branches", action="store_true")
    args = parser.parse_args()
    original = ring(args.seed, args.modes, args.step_ps)
    cpu = solve(original, "cpu")
    device = "cuda" if args.compare_cuda else "cpu"
    if args.compare_cuda:
        nominal = solve(original, device)
        print("CPU versus CUDA")
        compare(cpu, nominal)
    else:
        nominal = cpu
    changed = solve(perturb(original), device)
    print("One representable interval on", device)
    compare(nominal, changed)
    if args.branches:
        branches(original, device)
