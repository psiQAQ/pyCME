"""Time-accessible, prepared single pulses for Coen & Erkintalo, Fig. 2."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from .instability import equivalent_cavity
from .observables import cavity_energy, pulse_metrics
from .project import Project
from .units import scalar


@dataclass(frozen=True)
class Shape:
    count: int
    peak: float
    width: float | None


def measure(model, state, size=4096):
    """Peak intensity Y and strongest FWHM in Coen's normalized fast time."""
    kappa = model.kappa[model.pump_index]
    if model.d2 is None or any((model.d3, model.d4, model.d5)):
        raise ValueError("the reference scaling assumes purely quadratic dispersion")
    if kappa <= 0 or model.d2 <= 0 or model.g0 <= 0:
        raise ValueError("scaling needs positive linewidth, D2 and Kerr coefficient")
    pulse = pulse_metrics(model, state, size)
    width = pulse.fwhm_s
    if width is not None:
        width *= model.d1/np.sqrt(model.d2/kappa)
    return Shape(pulse.count, float(pulse.intensity.max()*2*model.g0/kappa), width)


def coen(x, delta, *, d2=1., radius=40, step=.00125, end=30., kappa=2*np.pi*200e6):
    """Prepare a periodic sech plus the lower CW branch. d2 denotes D2/kappa."""
    x = scalar(x, "X", positive=True)
    delta = scalar(delta, "delta", positive=True)
    d2 = scalar(d2, "d2", positive=True)
    step = scalar(step, "step", positive=True)
    end = scalar(end, "end", positive=True)
    if type(radius) is not int or not 1 <= radius <= 16383:
        raise ValueError("invalid mode radius")
    if delta <= np.sqrt(3) or 8*delta > np.pi**2*x:
        raise ValueError("outside the prepared-pulse approximation")
    turn = (2*delta - np.sqrt(delta**2-3))/3
    if turn*(1+(delta-turn)**2) <= x:
        raise ValueError("no distinct lower CW branch")
    background = brentq(lambda y: y*(1+(delta-y)**2)-x, 0, turn)
    phase = np.arccos(np.sqrt(8*delta/(np.pi**2*x)))
    mu = np.arange(-radius, radius+1)
    model = equivalent_cavity(mu, delta, -2*d2, x, kappa)
    # Fourier coefficients of the periodic sum, with pulse centre at the seam.
    arg = np.pi/2*abs(mu)*np.sqrt(d2/delta)
    z = np.exp(-arg)
    u = np.exp(1j*phase)*np.sqrt(d2/2)*2*z/(1+z*z)
    u[radius] += np.sqrt(x)/(1+1j*(delta-background))
    preset = None
    if (x, delta) in FIGURE:
        preset = f"E05-x{int(x)}d{int(delta)}-v1"
    return Project(model, u*np.sqrt(kappa/(2*model.g0)), np.linspace(0, end, 301)*2/kappa,
                   method="RK4", step=step*2/kappa, preset=preset)


# Estimated scaled width and peak from Fig. 2(a), not author-supplied samples.
FIGURE = {(10, 8): (1.831, 1.770), (10, 10): (1.695, 2.110), (10, 11): (1.640, 2.277),
          (30, 24): (1.917, 1.662), (30, 30): (1.740, 2.041), (30, 33): (1.666, 2.231)}


def stationary_shape(project, result):
    """Restrict the scaling comparison to a quiescent single peak over the last T=5."""
    m = project.model
    kappa = m.kappa[m.pump_index]
    if (project.scan is not None or result.status != "completed"
            or not np.all(m.kappa == kappa) or kappa <= 0 or m.g0 <= 0
            or m.detuning <= 0 or not m.drive):
        raise ValueError("需要恒驱动、统一损耗与正失谐的完整轨迹")
    elapsed = (result.time[-1]-result.time)*kappa/2
    tail = result.amplitudes[elapsed <= 5+1e-12]
    if (len(tail) < 51 or elapsed[-len(tail)] < 5-1e-12
            or np.max(abs(np.diff(elapsed[-len(tail):]))) > .101):
        raise ValueError("判读窗口不足或采样过疏")
    energy = cavity_energy(m, tail)
    if np.ptp(energy) >= 1e-5*np.mean(energy):
        raise ValueError("尾窗能量波动过大")
    shapes = [measure(m, field) for field in tail]
    if any(s.count != 1 or s.width is None for s in shapes):
        raise ValueError("尾窗未持续保持单峰")
    x = 8*m.g0*abs(m.drive)**2/kappa**3
    scaled = np.array([(s.width*np.sqrt(x), s.peak/x) for s in shapes])
    if np.ptp(scaled, axis=0).max() > .0005:
        raise ValueError("尾窗峰值或半高宽未稳定")
    return shapes[-1], scaled[-1]
