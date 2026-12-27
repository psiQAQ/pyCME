"""Single-pump protocols of Jaramillo-Villegas et al., Opt. Express 23, 9618."""

from dataclasses import replace

import numpy as np
from scipy.constants import hbar

from .model import CME, Scan
from .project import CENTER_NOISE, Perturbation, Project
from .solve import solver_options
from .units import scalar


ROUND_TRIP = 1/226e9
LENGTH = 2*np.pi*100e-6
HALF_LOSS = .00161
KAPPA = 2*HALF_LOSS/ROUND_TRIP
COUPLING = .00064/ROUND_TRIP
OMEGA = 1.67e6*KAPPA
G0 = 1.09*LENGTH*hbar*OMEGA/ROUND_TRIP**2
D1 = 2*np.pi/ROUND_TRIP
D2 = 4.7e-26*LENGTH*D1**2/ROUND_TRIP
TARGETS = {(0., 6.3): "SMI", (3.9, 10.5): "UMI", (4.8, 10.5): "UCS", (4.8, 6.3): "SCS"}


def cavity(radius, detuning, watts):
    if type(radius) is not int or not 1 <= radius <= 16383:
        raise ValueError("invalid mode radius")
    return CME(mu=np.arange(-radius, radius+1), omega0=OMEGA, d1=D1, d2=D2, g0=G0,
               kappa0=KAPPA-COUPLING, kappa_ex=COUPLING,
               detuning=detuning*KAPPA/2, power=watts)


def noise(seed, radius, algorithm=CENTER_NOISE):
    """Mean per mode -150 dBm, converted to RMS in sqrt(photons)."""
    return Perturbation(seed=seed, algorithm=algorithm, rms=1e-9*np.sqrt(ROUND_TRIP/(hbar*OMEGA)),
                        mu_min=-radius, mu_max=radius)


def fixed_power(seed=42, *, end=12.42, radius=256, step=2.5e-12, algorithm=CENTER_NOISE):
    """Fig. 1: fixed watts. The 0.7 µs final hold is a local assumption."""
    model = cavity(radius, 0., .18)
    ramp = Scan(start_s=1e-6, stop_s=1.3e-6, end_rad_s=scalar(end, "end")*KAPPA/2)
    times = np.linspace(0, 2e-6, 801)
    times[400], times[520] = ramp.start_s, ramp.stop_s
    return Project(model, noise(seed, min(radius, 256), algorithm), times, scan=ramp,
                   method="RK4", step=step, nonlinear="fft-split", preset="E03-ramp-v1")


def _watts(delta, x):
    """Fig. 2 fixes normalized intensity even at a detuned photon energy."""
    return x*KAPPA**3*hbar*(OMEGA-delta*KAPPA/2)/(8*G0*COUPLING)


def prepare(seed=42, *, radius=256, step=2.5e-12, algorithm=CENTER_NOISE):
    model = cavity(radius, 0., _watts(0., 6.3))
    return Project(model, noise(seed, min(radius, 256), algorithm), np.linspace(0, 2e-7, 81),
                   method="RK4", step=step, nonlinear="fft-split", preset="E04-prep-v1")


def at_switch(preparation, result, *, detuning, watts, times, preset=None):
    """Continue a completed preparation at fixed phase with a new constant drive.

    times contains only requested samples strictly after the switch. Always
    record the node itself to preserve the exact handoff across both solves.
    """
    if preparation.protocol is not None:
        raise ValueError("cannot apply a single hold to a segmented preparation")
    if result.status != "completed" or result.project_json != preparation.to_json():
        raise ValueError("requires the matching completed preparation")
    model = replace(preparation.model, power=watts, detuning=detuning)
    grid = np.concatenate(([result.time[-1]], times))
    return Project(model, result.amplitudes[-1], grid, preset=preset, **preparation.solver)


def _jump_parameters(delta, x):
    delta = scalar(delta, "delta")
    x = scalar(x, "X", nonnegative=True)
    return delta*KAPPA/2, _watts(delta, x)


def _hold_grid(node):
    return np.linspace(node, 2e-6, 721)


def validate_targets(preparation, targets):
    """Preflight the same default holds as jump(), before integrating the common state."""
    grid = _hold_grid(preparation.time_s[-1])
    for delta, x in targets:
        detuning, watts = _jump_parameters(delta, x)
        model = replace(preparation.model, detuning=detuning, power=watts)
        solver_options(model, grid, **preparation.solver)
    return grid


def jump(preparation, result, delta, x, *, times=None):
    """Fig. 2, including a zero-Kerr control at the same physical drive."""
    m = preparation.model
    if (preparation.scan is not None or not np.all(m.kappa == KAPPA)
            or not np.all(m.kappa_ex == COUPLING) or m.omega0 != OMEGA
            or m.g0 not in (0, G0) or m.d1 != D1 or m.d2 != D2 or any((m.d3, m.d4, m.d5))):
        raise ValueError("Fig. 2 requires the reference resonator")
    detuning, watts = _jump_parameters(delta, x)
    if times is None:
        times = _hold_grid(result.time[-1])[1:]
    return at_switch(preparation, result, detuning=detuning, watts=watts,
                     times=times, preset="E04-hold-v1")
