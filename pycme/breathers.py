"""E09. Bright-pulse preparations in the single-family, instantaneous Kerr model."""

from dataclasses import replace
import math

import numpy as np

from .dark import _grid, cw_levels
from .instability import equivalent_cavity
from .normalized import scales
from .project import Project, check_budget
from .segments import Protocol, Segment
from .units import scalar


def _sech(mu, alpha, d2):
    """Fourier coefficients of the periodized pulse, without a CW background."""
    arg = np.pi/2 * abs(mu)*np.sqrt(d2/alpha)
    z = np.exp(-arg)
    return np.sqrt(2*d2)*z/(1+z*z)


def _project(model, initial, step, finish, samples, protocol=None):
    rate, _ = scales(model)
    times = np.linspace(0., scalar(finish, "finish", positive=True), samples)/rate
    return Project(model, initial, times, normalized=True, protocol=protocol, method="RK4",
                   step=scalar(step, "step", positive=True)/rate, nonlinear="fft")


def yu(alpha=4.5, *, source="printed", modes=257, step=.00125, finish=40., samples=4001):
    """Yu et al. Fig. 1(a,b). Select printed normalized inputs or convert their SI data.

    The authors' c_j multiply (i∂τ)^j in the normalized fast-time coordinate.
    With exp(-iμbτ), pyCME uses 2 D_int/κ = -Σ c_j (μ b)^j.
    """
    mu = _grid(modes, samples)
    alpha = scalar(alpha, "alpha", positive=True)
    loss, round_trip, length = .0018, 5e-12, .63e-3
    kappa = 2*loss/round_trip
    t0 = math.sqrt(202e-27*length/(2*loss))
    b = math.tau*t0/round_trip
    if source == "printed":
        x, c3, c4 = 8.7, .003, 9e-6
    elif source == "si":
        x = .9*length*.0005*.170/loss**3
        c3 = .034e-39*length/(6*loss*t0**3)
        c4 = 7.7e-4*1e-51*length/(24*loss*t0**4)
    else:
        raise ValueError("expected 'printed' or 'si' for Yu's parameters")
    model = equivalent_cavity(mu, alpha, -2*b**2, x, kappa)
    model = replace(model, d1=math.tau/round_trip,
                    d3=-3*c3*b**3*kappa, d4=-12*c4*b**4*kappa)
    initial = _sech(mu, alpha, b**2)/scales(model)[1]
    return _project(model, initial, step, finish, samples)


def bao(*, modes=385, step=.00125, switch=30., finish=60., samples=6001):
    """Bao et al. Fig. 4(d), with Raman disabled and only quadratic dispersion.

    A prepared pulse evolves at 220 mW before the simultaneous step in pump and
    phase detuning. The two hold durations are choices for this experiment.
    """
    mu = _grid(modes, samples)
    switch = scalar(switch, "switch", positive=True)
    loss = (.0024+.0004)/2
    length, round_trip = math.tau*100e-6, 4.5e-12
    rate = loss/round_trip
    d1 = math.tau/round_trip
    d2 = 81e-27*length*d1**2/(2*loss)
    x_per_watt = .9*length*.0004/loss**3
    alpha, x = .022/loss, .220*x_per_watt
    model = replace(equivalent_cavity(mu, alpha, -2*d2, x, 2*rate), d1=d1)
    # The preparation uses a sech pulse on the lower stationary CW branch.
    phase = math.acos(math.sqrt(8*alpha/(math.pi**2*x)))
    seed = np.exp(1j*phase)*_sech(mu, alpha, d2)
    seed[model.pump_index] += cw_levels(alpha, x)[0]
    protocol = Protocol((Segment(0., model.detuning, drive_x=x),
                         Segment(switch/rate, .014/round_trip, drive_x=.360*x_per_watt)))
    return _project(model, seed/scales(model)[1], step, finish, samples, protocol)


def lucas_grid(f, *, fine=False):
    """Increasing detunings for the two teaching slices of Lucas et al. Fig. 6."""
    f = scalar(f, "f", positive=True)
    if type(fine) is not bool:
        raise ValueError("fine must be boolean")
    if f == 4.4:
        points = range(560, 661, 5) if fine else range(520, 961, 20)
    elif f == 9. and not fine:
        points = range(1280, 1681, 25)
    else:
        raise ValueError("expected f=4.4 or 9, with refinement only at 4.4")
    return tuple(point/100 for point in points)


def lucas(f, alpha, *, initial=None, modes=1025, step=math.pi/3200,
          finish=15*math.pi, samples=1501):
    """One constant Lucas point, using Eq. (3) or a previous run's amplitudes[-1].

    f is the drive amplitude. Use the same mode window for continuation. The
    1024-mode CPU comparison keeps μ = -512,…,511 and drops the +512 endpoint.
    """
    f = scalar(f, "f", positive=True)
    alpha = scalar(alpha, "alpha", positive=True)
    if type(modes) is int and modes == 1024:
        if type(samples) is not int or samples < 2:
            raise ValueError("expected at least two samples")
        check_budget(modes, samples)
        mu = np.arange(-512, 512)
    else:
        mu = _grid(modes, samples)
    d2 = 1960./250e3
    model = equivalent_cavity(mu, alpha, -2*d2, f**2, math.tau*250e3)
    model = replace(model, d1=math.tau*14.094e9)
    if initial is None:
        cosine = 2*math.sqrt(2*alpha)/(math.pi*f)
        if cosine > 1:
            raise ValueError("outside the Lucas single-pulse approximation")
        seed = np.exp(1j*math.acos(cosine))*_sech(mu, alpha, d2)
        seed[model.pump_index] -= 1j*f/alpha
        initial = seed/scales(model)[1]
    return _project(model, initial, step, finish, samples)


PRESETS = {
    "E09-yu-v1": ("Yu · 论文归一化值", "Yu · Published normalized inputs"),
    "E09-yusi-v1": ("Yu · 器件参数换算", "Yu · Converted device parameters"),
    "E09-yustable-v1": ("Yu · 平稳对照 Δ = 8", "Yu · Steady control at Δ = 8"),
    "E09-yufine-v1": ("Yu · 321 模复核", "Yu · 321-mode check"),
    "E09-lucas44-v1": ("Lucas · f = 4.4，Δ = 6.4", "Lucas · f = 4.4, Δ = 6.4"),
    "E09-lucas90-v1": ("Lucas · f = 9，Δ = 14.8", "Lucas · f = 9, Δ = 14.8"),
    "E09-bao-v1": ("Bao · 无拉曼谱片对照", "Bao · Spectral slices without Raman"),
}


def example(preset):
    """Build one reproducible E09 experiment without running the solver."""
    if preset == "E09-yu-v1":
        p = yu()
    elif preset == "E09-yusi-v1":
        p = yu(source="si")
    elif preset == "E09-yustable-v1":
        p = yu(8.)
    elif preset == "E09-yufine-v1":
        p = yu(modes=321, step=.000625)
    elif preset == "E09-lucas44-v1":
        p = lucas(4.4, 6.4)
    elif preset == "E09-lucas90-v1":
        p = lucas(9., 14.8)
    elif preset == "E09-bao-v1":
        p = bao()
    else:
        raise ValueError("unknown E09 preset")
    p.preset = preset
    return p
