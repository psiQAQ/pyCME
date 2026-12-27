"""Herr et al., Fig. 3(a–c). A local scan schedule for the published 101-mode device."""

import numpy as np
from scipy.constants import c, hbar

from .model import CME, Scan
from .project import CENTER_NOISE, Perturbation, Project
from .units import scalar

D2_HZ = 10_000
D3_HZ = -130


def herr(*, seed=42, radius=50, duration=240., rtol=1e-9, algorithm=CENTER_NOISE):
    """Ramp from zeta=-10 to +35. Duration is in units of 2/kappa."""
    if type(radius) is not int or not 50 <= radius <= 16383:
        raise ValueError("need the full initial band ±50 within the project budget")
    duration = scalar(duration, "duration", positive=True)
    omega = 2*np.pi*193e12
    kappa = omega/2e8
    g0 = hbar*omega**2*c*.9e-20/(1.37**2*5.6e-13)
    rows = ["mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv"]
    for mu in range(-radius, radius+1):
        dint = 2*np.pi*(D2_HZ*mu**2/2 + D3_HZ*mu**3/6)
        rows.append(f"{mu},{dint},{kappa/2},{kappa/2}")
    model = CME(mode_table_csv="\n".join(rows), omega0=omega, d1=2*np.pi*35.2e9,
                detuning=-10*kappa/2, power=.1, g0=g0)
    scan = Scan(start_s=0, stop_s=duration*2/kappa, end_rad_s=35*kappa/2)
    times = np.r_[np.linspace(0, duration, 961), duration + np.linspace(.25, 10, 40)]
    noise = Perturbation(seed=seed, rms=np.sqrt(.5), mu_min=-50, mu_max=50, algorithm=algorithm)
    return Project(model, noise, times*2/kappa, scan=scan, preset="E02-ramp-v1",
                   nonlinear="fft-split", rtol=rtol, atol=1e-10)


def herr_rk4(*, seed=42, radius=50, duration=240., normalized_step=.005, algorithm=CENTER_NOISE):
    """Use the same physical ramp and noise band with fixed RK4 steps in T = κt/2."""
    h = scalar(normalized_step, "normalized_step", positive=True)
    reference = herr(seed=seed, radius=radius, duration=duration, algorithm=algorithm)
    model = reference.model
    return Project(model, reference.perturbation, reference.time_s, scan=reference.scan,
                   preset="E02-rk4-v1", nonlinear="fft-split", method="RK4",
                   step=2*h/model.kappa[model.pump_index])
