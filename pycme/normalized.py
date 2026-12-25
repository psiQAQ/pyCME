"""Dimensionless inputs and outputs on the shared SI solver."""

from dataclasses import replace

import numpy as np

from .instability import equivalent_cavity
from .model import Scan
from .project import Perturbation, Project, check_budget
from .units import scalar


def scales(model):
    """Multipliers converting the solver time and field into T and u."""
    rate = float(model.kappa[model.pump_index])/2
    if rate <= 0 or model.g0 <= 0:
        raise ValueError("normalization requires positive pump linewidth and g0")
    factor = float(np.sqrt(model.g0/rate))
    if not 0 < factor < np.inf:
        raise ValueError("amplitude normalization exceeds the numeric range")
    return rate, factor


def normalized_project(*, modes=97, x=3., alpha=-2., d2=.12, end_alpha=3.1,
                       start=0., stop=60., finish=160., step=.005, samples=641,
                       seed=42, rms=1e-6, phase=0.):
    """Solve in T=κt/2, u=√(2g₀/κ)a with X=|f|² held fixed.

    d2 denotes D₂/κ, phase is in radians. The equivalent SI scale is a
    computational convention only. Noise occupies retained modes within ±32.
    Pass end_alpha=None for a constant operating point.
    """
    if type(modes) is not int or modes < 1 or type(samples) is not int or samples < 2:
        raise ValueError("expected positive integer modes and at least two samples")
    check_budget(modes, samples)
    mu = np.arange(modes) - modes//2
    kappa = 2*np.pi*200e6
    beta = -2*scalar(d2, "d2")
    model = replace(equivalent_cavity(mu, alpha, beta, x, kappa), phase=phase, fixed_x=True)
    rate, amplitude_to_u = scales(model)
    noise = Perturbation(seed=seed, rms=scalar(rms, "rms", nonnegative=True)/amplitude_to_u,
                         mu_min=max(-32, int(mu[0])), mu_max=min(32, int(mu[-1])))
    times = np.linspace(0., scalar(finish, "finish", positive=True), samples)/rate
    step_s = scalar(step, "step", positive=True)/rate
    locks = ["power", "detuning", "d2", "kappa0", "kappa_ex", "finish_s", "rms", "step"]
    scan = None
    if end_alpha is not None:
        scan = Scan(start_s=scalar(start, "start")/rate,
                    stop_s=scalar(stop, "stop")/rate,
                    end_rad_s=scalar(end_alpha, "end_alpha")*rate)
        locks.extend(("start_s", "stop_s", "end_rad_s"))
    return Project(model, noise, times, scan=scan, normalized=True, locks=locks,
                   method="RK4", step=step_s, nonlinear="fft-split")
