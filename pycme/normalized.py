"""Dimensionless inputs and outputs on the shared SI solver."""

from dataclasses import replace

import numpy as np
from scipy.constants import hbar

from .dispersion import Dispersion, SOURCE_FIELDS
from .instability import equivalent_cavity
from .model import Scan
from .project import Perturbation, Project, check_budget
from .units import scalar


def scales(model):
    """Multipliers converting the solver time and field into T and u."""
    rate = float(model.kappa[model.reference_index])/2
    if rate <= 0 or model.g0 <= 0:
        raise ValueError("normalization requires positive reference linewidth and g0")
    factor = float(np.sqrt(model.g0/rate))
    if not 0 < factor < np.inf:
        raise ValueError("amplitude normalization exceeds the numeric range")
    return rate, factor


def uncalibrated_pumps(project):
    """Preserve grid offsets when the absolute carrier reference is removed."""
    path = project.program
    if any(n.shifts_hz is not None for p in path.pumps for n in p.nodes):
        raise ValueError("device resonance shifts require the calibrated project")
    pumps = []
    for i,p in enumerate(path.pumps):
        if p.lock == "laser":
            shift = path.base[i]-p.anchor
            nodes = tuple(replace(n, detuning=n.detuning+shift) if n.detuning is not None else n
                          for n in p.nodes)
            p = replace(p, nodes=nodes, anchor=None, lock="grid")
        if not project.normalized:
            j = path.slots[i]
            gain = project.model.g0*project.model.kappa_ex[j]/(hbar*path.rate**3)
            nodes = tuple(replace(n, power=n.power*gain/path.omega(i,n.time))
                          if n.power is not None else n for n in p.nodes)
            p = replace(p, nodes=nodes)
        pumps.append(p)
    return tuple(pumps)


def from_device(project):
    """Convert explicit power knots to X and interpolate X between them."""
    if project.protocol is not None:
        raise ValueError("save the complete segmented project instead")
    if project.normalized:
        raise ValueError("conversion requires a fixed-power device project")
    m = project.model
    rate, _ = scales(m)
    timing = (dict(time_s=project.time_s, scan=project.scan) if project.program is None else
              dict(pumps=uncalibrated_pumps(project), realized=project.realized, **project.path_options()))
    result = Project(m, project.initial, normalized=True, preset=project.preset, **timing, **project.solver)
    result.initial_mu, result.initial_full = project.initial_mu, project.initial_full
    result.perturbation = project.perturbation
    result.pump_background = project.pump_background
    result.scaled_noise = project.scaled_noise
    data = project.modal_data
    if data is not None:
        if data.curve is not None:
            c = data.curve
            meta = {k: v for k, v in c.metadata.items() if k in SOURCE_FIELDS}
            meta["source"] = "converted"
            offsets = data.offsets(m)
            offsets.flags.writeable = False
            curve = Dispersion(c.mu, offsets/rate, True, c.active_window, meta)
            data = replace(data, curve=curve, original_offsets=offsets)
        data.validate(result)
        result.modal_data = data
    if m.kappa_ex[0] > 0 and np.all(m.kappa == m.kappa[0]) and np.all(m.kappa_ex == m.kappa_ex[0]):
        result = result.with_analysis_eta(m.kappa_ex[0]/m.kappa[0])
    return result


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
