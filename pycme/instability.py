"""Continuous-wave stability, in the normalization of Godey et al. (2014)."""

import numpy as np
from scipy.constants import hbar

from .model import CME, complex_state
from .project import CENTER_NOISE, Perturbation, Project
from .units import numeric_array, scalar


def drive_squared(alpha, rho):
    """Normalized pump power F² for intracavity CW intensity rho."""
    rho = scalar(rho, "rho", nonnegative=True)
    return rho * (1 + (rho - scalar(alpha, "alpha"))**2)


def gain(mu, *, alpha, beta, rho):
    """Leading field growth rate per normalized slow time, not a power slope."""
    rho = scalar(rho, "rho", nonnegative=True)
    index = numeric_array(mu, "mu")
    if index.dtype.kind not in "iuf" or not np.isfinite(index).all():
        raise ValueError("mu must be real and finite")
    mismatch = scalar(alpha, "alpha") - 2*rho - scalar(beta, "beta") * index.astype(float)**2 / 2
    # A negative real radicand gives purely imaginary splitting.
    return np.sqrt(np.maximum(0., rho**2 - mismatch**2)) - 1


def equivalent_cavity(mu, alpha, beta, f2, kappa):
    """A choice of SI units for dimensionless LLE data; not a measured device."""
    kappa = scalar(kappa, "kappa", positive=True)
    alpha = scalar(alpha, "alpha")
    beta = scalar(beta, "beta")
    f2 = scalar(f2, "f2", nonnegative=True)
    omega0, g0 = 2*np.pi*193.5e12, 2*np.pi
    detuning = alpha*kappa/2
    power = f2*kappa**2*hbar*(omega0-detuning)/(4*g0)
    return CME(mu=mu, omega0=omega0, d1=2*np.pi*100e9, g0=g0,
               d2=-beta*kappa/2, kappa0=kappa/2, kappa_ex=kappa/2,
               detuning=detuning, power=power)


def godey(*, rho=1.2, beta=-.04, kappa=2*np.pi*200e6, radius=48, dt=.01, noise=False,
          seed=42, algorithm=CENTER_NOISE):
    """E01: controlled eigenmode experiment or the noise protocol of Fig. 8."""
    if type(noise) is not bool:
        raise ValueError("noise must be boolean")
    dt = scalar(dt, "dt", positive=True)
    if type(radius) is not int or not 32 <= radius <= 16383:
        raise ValueError("radius must include the fixed noise band ±32")
    f2 = drive_squared(1, rho)
    modes = np.arange(-radius, radius+1)
    model = equivalent_cavity(modes, 1, beta, f2, kappa)
    scale = np.sqrt(kappa/(2*model.g0))
    if noise:
        initial = Perturbation(seed=seed, rms=1e-6*scale, mu_min=-32, mu_max=32, algorithm=algorithm)
        times = np.linspace(0, 100, 201)
    else:
        pump = np.sqrt(f2)/(1 + 1j*(1-rho))
        rates = gain(modes[radius+1:], alpha=1, beta=beta, rho=rho)
        line = int(np.argmax(rates)) + 1
        if rates.max() <= -1:
            raise ValueError("no real split eigenvalue in this mode window")
        diagonal = -1 - 1j*(1 - 2*rho - beta*line**2/2)
        # Pair coordinates are (u_+l, conjugate(u_-l)).
        mirror = (rates.max() - diagonal)/(1j*pump**2)
        initial = np.zeros(len(modes), complex)
        initial[radius] = pump*scale
        initial[radius+line] = 1e-6*scale
        initial[radius-line] = mirror.conjugate()*1e-6*scale
        times = np.linspace(0, 4, 41)
    preset = "E01-noise-v1" if noise else "E01-pair-v1"
    return Project(model, initial, times*2/kappa, method="RK4", preset=preset,
                   step=dt*2/kappa, nonlinear="fft-split")


def dominant_pairs(model, state):
    """Match the strongest lines by rank on the two sides of the pump."""
    field = complex_state(state, len(model.mu))
    p = model.pump_index
    left, right = abs(field[:p][::-1]), abs(field[p+1:])
    pairs = []
    for i, j in zip(np.argsort(-left)[:3], np.argsort(-right)[:3]):
        if i != j or left[i] == 0 or right[j] == 0:
            break
        pairs.append(int(i+1))
    return tuple(pairs)


def first_sidebands(project, result):
    """First saved frame crossing normalized field amplitude 0.001, including ties."""
    model = project.model
    kappa = model.kappa[model.pump_index]
    if result.project_json != project.to_json() or kappa <= 0 or model.g0 <= 0:
        raise ValueError("need matching result and positive Kerr coefficient and linewidth")
    threshold = .001*np.sqrt(kappa/(2*model.g0))
    for time, field in zip(result.time, result.amplitudes):
        modes = model.mu[(model.mu != 0) & (abs(field) >= threshold)]
        if modes.size:
            return float(time*kappa/2), tuple(int(mu) for mu in modes)
    return None


def pair_slope(project, result, mu):
    """Fit the logarithm of the RMS amplitude of the ±mu pair over the supplied run."""
    m = project.model
    if (result.status != "completed" or result.project_json != project.to_json()
            or not 0 < mu <= min(-m.mu[0], m.mu[-1])):
        raise ValueError("need a complete matching result and a retained pair")
    pair = result.amplitudes[:, [m.pump_index-mu, m.pump_index+mu]]
    amplitude = np.linalg.norm(pair, axis=1)
    tau = result.time * m.kappa[m.pump_index]/2
    if np.any(amplitude == 0) or tau[-1] <= tau[0]:
        raise ValueError("undefined logarithmic slope")
    return float(np.polyfit(tau, np.log(amplitude), 1)[0])
