"""Figure 5 of Xue et al. (2015). One field with externally prescribed shifts."""

from copy import copy
from dataclasses import dataclass, replace
import math

import numpy as np
from scipy.constants import hbar

from .dark import _grid, cw_levels
from .model import CME, complex_state
from .normalized import scales
from .project import CENTER_NOISE, Perturbation, Project
from .segments import Protocol, Segment
from .units import scalar

ROUND_TRIP = 4.32e-12
# Published detuning is a phase per round trip. Mode numbers here are lab j=1,2.
_PATH = {
    2: ((0, .0195, -130, 230), (200, .0215, -80, 50)),
    1: ((0, .012, -130, 230), (45, .014, -100, 100), (105, .0185, -80, 50)),
}


def excitation(spacing=2, *, reference="bare", seed=42, modes=129, step=2e-12,
               samples=None, finish_ns=None, noise_radius=64, algorithm=CENTER_NOISE):
    """Build a constant-watt excitation with an initial CW plus ~1 pW/mode noise.

    'bare' adds the pump-mode shift to the table detuning. 'shifted' treats the
    table as already referred to the displaced pump. No secondary field evolves.
    """
    if type(spacing) is not int or spacing not in _PATH:
        raise ValueError("expected 1 or 2 FSR")
    pump = 2 - spacing
    rows = tuple(Segment(ns*1e-9, phase/ROUND_TRIP,
                         ((1-pump, b1*1e6), (2-pump, b2*1e6)))
                 for ns, phase, b1, b2 in _PATH[spacing])
    protocol = Protocol(rows, reference)
    if finish_ns is None:
        finish_ns = 180 if spacing == 1 else 300
    if samples is None:
        samples = 901 if spacing == 1 else 1501
    mu = _grid(modes, samples)
    times = np.linspace(0., scalar(finish_ns, "finish", positive=True), samples)*1e-9
    length = math.tau*100e-6
    d1 = math.tau/ROUND_TRIP
    omega0 = math.tau*195e12
    # kappa0 includes loss to all channels other than the driven bus.
    model = CME(mu=mu, omega0=omega0, d1=d1, d2=-186.9e-27*length*d1**2/ROUND_TRIP,
                kappa0=(2*.00310-.00193)/ROUND_TRIP, kappa_ex=.00193/ROUND_TRIP,
                g0=.89*length*hbar*omega0/ROUND_TRIP**2, power=.4 if spacing == 1 else .3,
                detuning=rows[0].detuning)
    active = rows[0].effective(model, reference)
    rate, scale = scales(active)
    x = abs(active.drive*scale/rate)**2
    background = cw_levels(active.detuning/rate, x)[-1]/scale
    if type(noise_radius) is not int or not 0 <= noise_radius <= modes//2:
        raise ValueError("noise band must fit the retained mode window")
    noise = Perturbation(seed=seed, rms=math.sqrt(1.e-12*ROUND_TRIP/(hbar*omega0)),
                         mu_min=-noise_radius, mu_max=noise_radius, algorithm=algorithm)
    return Project(model, noise, times, protocol=protocol, pump_background=background,
                   method="RK4", nonlinear="fft-split", step=step)


def with_protocol(project, protocol):
    """Change the path while retaining the actual (possibly nonstationary) initial field."""
    if project.protocol is None or not isinstance(protocol, Protocol):
        raise ValueError("expected a segmented project")
    draft = copy(project)
    draft.protocol = protocol
    return draft.with_model(replace(project.model, detuning=protocol.rows[0].detuning))


def no_shifts(project, *, hold="laser"):
    """Remove shifts while preserving the laser path or the effective detuning."""
    if project.program is not None:
        if project.normalized or len(project.pumps) != 1 or hold not in ("laser", "detuning"):
            raise ValueError("expected one physical pump and a laser or detuning control")
        path = project.program.relock(0, "laser" if hold == "laser" else "cold")
        nodes = tuple(replace(n, shifts_hz=tuple((mu, 0.) for mu, _ in n.shifts_hz))
                      if n.shifts_hz is not None else n for n in path.nodes)
        return project.with_pumps([replace(path, nodes=nodes)])
    if project.normalized or project.protocol is None or hold not in ("laser", "detuning"):
        raise ValueError("expected a segmented physical path and a laser or detuning control")
    rows = []
    for row in project.protocol.rows:
        delta = row.detuning
        if hold == "detuning":
            delta = project.detuning_at(row.start_s)
        elif project.protocol.reference == "shifted":
            delta -= math.tau*dict(row.shifts_hz).get(0, 0.)
        rows.append(Segment(row.start_s, delta, tuple((mu, 0.) for mu, _ in row.shifts_hz)))
    return with_protocol(project, Protocol(tuple(rows), project.protocol.reference))


def pair_probe(project, mode, *, amplitude=1e-7, duration=2.):
    """Linearized pair in the first segment. Return a noiseless trajectory input and gain."""
    model = project.model_at(project.time_s[0])
    k = model.pump_index
    if (type(mode) is not int or not 1 <= mode <= min(k, len(model.mu)-1-k)
            or project.pump_background is None or not np.all(model.kappa == model.kappa[k])):
        raise ValueError("expected a retained pair and a uniform linewidth CW background")
    rate, factor = scales(model)
    pump = project.pump_background*factor
    drive = model.drive*factor/rate
    balance = (1+1j*(model.detuning/rate-abs(pump)**2))*pump
    if not np.isclose(balance, drive, rtol=1.e-11, atol=1.e-12):
        raise ValueError("the first segment requires a stationary CW background")
    mismatch = (model.detuning + model.dint[[k+mode, k-mode]])/rate - 2*abs(pump)**2
    matrix = np.array([[-1-1j*mismatch[0], 1j*pump**2],
                       [-1j*pump.conjugate()**2, -1+1j*mismatch[1]]])
    eigenvalues, vectors = np.linalg.eig(matrix)
    best = eigenvalues.real.argmax()
    right, conjugate_left = vectors[:, best]*scalar(amplitude, "amplitude", positive=True)
    initial = np.zeros(len(model.mu), complex)
    initial[k] = project.pump_background
    initial[k+mode] = right/factor
    initial[k-mode] = conjugate_left.conjugate()/factor
    times = np.linspace(0., scalar(duration, "duration", positive=True), 41)/rate
    return Project(model, initial, times, **project.solver), float(eigenvalues[best].real)


@dataclass(frozen=True)
class CombSpacing:
    """Spectral evidence only. Check the full round-trip waveform separately."""

    fsr: int | None
    odd_fraction: float | None
    lines: tuple[int, ...]


def comb_spacing(model, state, *, threshold_db=-30.):
    """Require three consecutive resolved pairs and no off-grid principal line.

    Ignore non-pump fractions below 1e-8, well above the Fig. 5 noise floor.
    The dB threshold is relative to the strongest non-pump line.
    """
    threshold_db = scalar(threshold_db, "threshold")
    if threshold_db >= 0:
        raise ValueError("expected a negative dB threshold")
    power = abs(complex_state(state, model.mu.size))**2
    total = power.sum()
    power[model.pump_index] = 0.
    comb = power.sum()
    if comb <= 1e-8*total:
        return CombSpacing(None, None, ())
    odd = float(power[model.mu % 2 != 0].sum()/comb)
    lines = tuple(int(k) for k in model.mu[power >= power.max()*10**(threshold_db/10)] if k)
    pairs = {k for k in lines if k > 0} & {-k for k in lines if k < 0}
    step = 1 if any(k % 2 for k in lines) else 2
    complete = any(k+step in pairs and k+2*step in pairs for k in pairs)
    return CombSpacing(step if complete else None, odd, lines)
