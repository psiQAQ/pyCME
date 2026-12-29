"""E11. Static pump-mode shifts in the ideal-bus mean-field limit."""
from dataclasses import dataclass
import math

import numpy as np

from .dark import _grid
from .instability import equivalent_cavity
from .normalized import scales
from .project import Project
from .scaling import coen
from .segments import Segment
from .units import scalar

KAPPA = .00628/10e-12
B = 20*1.4313e-6*(math.tau/10)**2/.00628  # |β₂| L (2π/τ_R)² / θ in ps and km
PRESETS = {
    "E11-a-v1": ("A · 未移频", "A · Unshifted"),
    "E11-b-v1": ("B · 泵模移频", "B · Shifted pump"),
    "E11-off-v1": ("B · 关闭移频", "B · Shift removed"),
    "E11-s49-v1": ("B · s = −4.9", "B · s = −4.9"),
    "E11-s51-v1": ("B · s = −5.1", "B · s = −5.1"),
}
POINTS = {"A": (2.24, 2.52, 0.), "B": (5.32, .32, -5.)}


def helgason(reference="B", *, delta=None, x=None, s=None, modes=513, step=.005,
             finish=60., samples=601):
    """Choose the initial field by reference; vary Δc, X, s independently of it.

    The model's detuning is Δp in solver units. A static bare-cavity shift of
    s half-linewidths changes both the pump reference and the tabulated D_int.
    """
    if reference not in POINTS:
        raise ValueError("choose preparation A or B")
    mu = _grid(modes, samples)
    detuning, power, shift = POINTS[reference]
    delta = detuning if delta is None else scalar(delta, "Δc")
    x = power if x is None else scalar(x, "X", positive=True)
    s = shift if s is None else scalar(s, "s")
    step = scalar(step, "step", positive=True)
    finish = scalar(finish, "finish", positive=True)
    bare = equivalent_cavity(mu, delta, -2*B, x, KAPPA)
    rate, factor = scales(bare)
    model = bare
    if s:
        offset = Segment(0., bare.detuning, ((0, s*rate/math.tau),))
        model = offset.effective(bare, "bare")
    # A conventional bright-pulse seed at auxiliary drive F0. For B, rotate
    # F0 + i*s0*u_0 onto the real axis once, before varying the actual drive.
    auxiliary = power if reference == "A" else detuning
    seed = coen(auxiliary, detuning, d2=B, radius=modes//2, step=step, end=finish,
                kappa=KAPPA).initial
    if reference == "B":
        phase = np.angle(math.sqrt(auxiliary)+1j*shift*seed[modes//2]*factor)
        seed = seed*np.exp(-1j*phase)
    project = Project(model, seed, np.linspace(0., finish, samples)/rate, normalized=True,
                      preset=f"E11-{reference.lower()}-v1", method="RK4",
                      step=step/rate, nonlinear="fft-split")
    return project.with_analysis_eta(1.)


@dataclass(frozen=True)
class Controls:
    delta: float
    x: float
    s: float
    delta_p: float
    bare: np.ndarray
    effective: np.ndarray


def controls(project):
    """Recover the static shift only if the entire curve follows the E11 law."""
    model = project.model
    rate, factor = scales(model)
    bare, effective = B*model.mu**2, model.dint/rate
    side = model.mu != 0
    if not project.normalized or not side.any() or project.scan or project.protocol:
        raise ValueError("expected a constant E11 working point")
    shift = float((bare-effective)[np.argmin(np.where(side, abs(model.mu), np.inf))])
    if not np.allclose(effective, bare-shift*side, rtol=1e-12, atol=1e-12):
        raise ValueError("dispersion differs from the E11 pump-shift model")
    delta_p = model.detuning/rate
    return Controls(delta_p-shift, float(abs(model.drive*factor/rate)**2), shift, delta_p,
                    bare, effective)


def example(preset, *, modes=513, step=.005):
    if preset not in PRESETS:
        raise ValueError("unknown E11 preset")
    shift = {"E11-off-v1": 0., "E11-s49-v1": -4.9, "E11-s51-v1": -5.1}
    project = helgason("A" if preset == "E11-a-v1" else "B", s=shift.get(preset),
                       modes=modes, step=step)
    project.preset = preset
    return project
