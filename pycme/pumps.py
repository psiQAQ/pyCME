"""Coherent sources in the common frame following the first laser.

Controls use seconds and angular detuning. Power means incident watts for a
device, X for a normalized drive. A missing value is not a control point.
"""
from bisect import bisect_right
import cmath
from dataclasses import dataclass, replace
import math
import secrets

import numpy as np
from scipy.constants import hbar

from .sampling import same_tick
from .units import scalar


@dataclass(frozen=True)
class Node:
    time: float
    detuning: float | None = None
    power: float | None = None
    detuning_mode: str = "linear"
    power_mode: str = "linear"
    shifts_hz: tuple[tuple[int, float], ...] | None = None

    def __post_init__(self):
        object.__setattr__(self, "time", scalar(self.time, "time", nonnegative=True))
        if self.detuning is None and self.power is None:
            raise ValueError("each node needs detuning or power")
        for name in ("detuning", "power"):
            x = getattr(self, name)
            if x is not None:
                x = scalar(x, name, nonnegative=name == "power")
                object.__setattr__(self, name, x)
            if getattr(self, name + "_mode") not in ("linear", "step"):
                raise ValueError(f"{name}_mode must be linear or step")
        if self.shifts_hz is not None:
            shifts = {}
            if not isinstance(self.shifts_hz, (list, tuple)):
                raise ValueError("expected a list of mode shifts")
            for pair in self.shifts_hz:
                if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                    raise ValueError("expected a mode number and shift in Hz")
                mu, hz = pair
                if type(mu) is not int or mu in shifts:
                    raise ValueError("invalid mode index for a resonance shift")
                shifts[mu] = scalar(hz, "shift in Hz")
            object.__setattr__(self, "shifts_hz", tuple(sorted(shifts.items())))


@dataclass(frozen=True)
class Pump:
    """A laser lock stores its frequency relative to a frozen grid anchor."""
    nodes: tuple[Node, ...]
    mu: int = 0
    phase: float = 0.
    phase_mode: str = "fixed"
    reference: str = "cold"
    lock: str = "cold"
    anchor: float | None = None
    key: int = 0
    offsets: tuple[tuple[float, float], ...] = ()

    def __post_init__(self):
        if type(self.mu) is not int or type(self.key) is not int or self.key < 0:
            raise ValueError("mode and pump ID must be integers")
        if self.phase_mode not in ("fixed", "locked", "random"):
            raise ValueError("expected fixed, locked or random phase")
        object.__setattr__(self, "phase", scalar(self.phase, "phase"))
        if self.reference not in ("cold", "grid") or self.lock not in ("cold", "laser", "grid"):
            raise ValueError("invalid detuning reference or lock")
        if self.lock == "laser":
            object.__setattr__(self, "anchor", scalar(self.anchor, "laser anchor", positive=True))
        elif self.anchor is not None:
            raise ValueError("only a locked laser uses a frequency anchor")
        if not isinstance(self.nodes, (tuple, list)) or not self.nodes or not all(
                isinstance(n, Node) for n in self.nodes):
            raise ValueError("pump requires a list of nodes")
        nodes = tuple(sorted(self.nodes, key=lambda node: node.time))
        if nodes[0].time != 0. or nodes[0].detuning is None or nodes[0].power is None:
            raise ValueError("the first node must specify detuning and power at time 0")
        if any(same_tick(a.time, b.time) for a, b in zip(nodes, nodes[1:])):
            raise ValueError("duplicate node times")
        object.__setattr__(self, "nodes", nodes)
        # Relocking across a mode shift must preserve discontinuities independently
        # of the slope between two explicit controls.
        corrections = []
        for t, value in self.offsets:
            t = scalar(t, "offset time", nonnegative=True)
            if (corrections and t <= corrections[-1][0]) or (not corrections and t != 0.):
                raise ValueError("lock offsets must increase from 0")
            corrections.append((t, scalar(value, "frequency offset")))
        object.__setattr__(self, "offsets", tuple(corrections))

    def redraw(self):
        return replace(self, phase=math.tau * secrets.randbits(53) / 2**53)


class _Curve:
    """Independent piecewise linear or held values and their exact primitive."""
    def __init__(self, points):
        times, values, modes = zip(*points)
        self.t = times
        self.y = values
        slopes = []
        areas = [0.]
        for i in range(1, len(times)):
            dt = times[i] - times[i-1]
            slope = 0. if modes[i] == "step" else (values[i]-values[i-1])/dt
            slopes.append(slope)
            areas.append(areas[-1] + dt*(values[i-1] + .5*dt*slope))
        self.slope = tuple(slopes + [0.])
        self.area = tuple(areas)

    def at(self, t, integral=False):
        if isinstance(t, np.ndarray):
            i = np.searchsorted(self.t, t + 4*np.spacing(t), side="right") - 1
            dt = t - np.asarray(self.t)[i]
            dt = np.maximum(dt, 0.)
            y, slope = np.asarray(self.y)[i], np.asarray(self.slope)[i]
            if integral:
                return np.asarray(self.area)[i] + dt*(y + .5*dt*slope)
            return y + dt*slope
        i = bisect_right(self.t, t + 4*math.ulp(t)) - 1
        dt = max(0., t-self.t[i])
        if integral:
            return self.area[i] + dt*(self.y[i] + .5*dt*self.slope[i])
        return self.y[i] + dt*self.slope[i]


def _column(pump, name):
    return _Curve((n.time, getattr(n, name), getattr(n, name+"_mode"))
                  for n in pump.nodes if getattr(n, name) is not None)


def _held(points):
    return _Curve((t, v, "step") for t, v in points)


class Program:
    """Validated source paths and their shared cold-cavity shift schedule."""
    def __init__(self, model, pumps, *, calibrated=False):
        self.model = model
        self.physical = not model.fixed_x or calibrated
        if not pumps or not all(isinstance(p, Pump) for p in pumps):
            raise ValueError("at least one pump is required")
        used = {p.key for p in pumps if p.key}
        if len(used) != sum(bool(p.key) for p in pumps):
            raise ValueError("duplicate pump ID")
        sources = []
        for p in pumps:
            if not p.key:
                key = max(used, default=0) + 1
                p = replace(p, key=key)
                used.add(key)
            sources.append(p)
        self.pumps = tuple(sources)
        self.end = max(p.nodes[-1].time for p in sources)
        if self.end <= 0:
            raise ValueError("supply a positive end time on at least one pump")
        self.times = sorted({node.time for p in sources for node in p.nodes}
                            | {t for p in sources for t, _ in p.offsets if t <= self.end})
        self.rate = float(model.kappa[model.reference_index])/2
        if model.fixed_x and (model.g0 <= 0 or self.rate <= 0):
            raise ValueError("normalization requires positive reference linewidth and g0")
        self.x_scale = math.sqrt(self.rate**3/model.g0) if model.fixed_x else None
        self.events = {0.: {}}
        for i, p in enumerate(sources):
            for n in p.nodes:
                if n.shifts_hz is None:
                    continue
                if i or not self.physical:
                    raise ValueError("device resonance shifts belong to the first pump timeline")
                if any(mu < model.mu[0] or mu > model.mu[-1] for mu, _ in n.shifts_hz):
                    raise ValueError("shifted mode outside the window")
                self.events[n.time] = {mu: math.tau*hz for mu, hz in n.shifts_hz}
        self.shifts = {mu: _held((t, shift.get(mu, 0.)) for t, shift in self.events.items())
                       for mu in sorted({k for d in self.events.values() for k in d})}
        self.slots = tuple(p.mu + model.pump_index for p in sources)
        self.active = tuple(sorted({j for j, p in zip(self.slots, sources)
                                    if any(n.power for n in p.nodes)}))
        self.base = []
        self.coupling = []
        self.deltas = []
        self.powers = []
        self.corrections = []
        self.max_drive = 0.
        for i, (j, p) in enumerate(zip(self.slots, sources)):
            if not 0 <= j < len(model.mu):
                raise ValueError(f"pump {i+1}: mode {p.mu} outside the window")
            if p.lock == "laser" and not self.physical:
                raise ValueError("absolute laser locking requires device calibration")
            if p.lock == "grid" and self.physical:
                raise ValueError("use cold or laser locking for a calibrated device")
            self.base.append(model.omega0 + p.mu*model.d1)
            coupling = math.sqrt(model.kappa_ex[j])
            self.coupling.append(coupling)
            self.deltas.append(_column(p, "detuning"))
            self.powers.append(_column(p, "power"))
            self.corrections.append(_held(p.offsets or ((0., 0.),)))
            power = max(self.powers[i].y)
            if model.fixed_x and not coupling and power:
                raise ValueError(f"pump {i+1}: positive X needs external coupling")
            times = np.asarray(self.times)
            # Also check left limits at discontinuities.
            times = np.r_[times, np.maximum(0., times[1:] - 16*np.spacing(times[1:]))]
            w = self.omega(i, times)
            if not np.isfinite(w).all() or w.min() <= 0:
                raise ValueError(f"pump {i+1}: nonpositive or nonfinite laser frequency")
            self.max_drive += (self.x_scale * math.sqrt(power) if model.fixed_x else
                               coupling * math.sqrt(power/(hbar*w.min())))
        if not math.isfinite(self.max_drive):
            raise ValueError("drive exceeds numeric range")

    def preview_times(self):
        """Plot both limits of a jump at its true abscissa without adding a frame."""
        x = np.repeat(self.times, 2)[1:]
        t = x.copy()
        t[1::2] = np.maximum(0., t[1::2]-16*np.spacing(t[1::2]))
        return x, t

    def shift(self, mu, t, integral=False):
        if mu not in self.shifts:
            return 0.
        return self.shifts[mu].at(t, integral)

    def grid(self, i, t, integral=False):
        p = self.pumps[i]
        value = self.deltas[i].at(t, integral)
        if p.offsets:
            value += self.corrections[i].at(t, integral)
        unit = t if integral else 1.
        if p.lock == "cold":
            value -= self.model.dint[self.slots[i]]*unit + self.shift(p.mu, t, integral)
        elif p.lock == "laser":
            value += (self.base[i]-p.anchor)*unit
        return value

    def detuning(self, i, t, reference=None):
        p = self.pumps[i]
        value = self.grid(i, t)
        if (reference or p.reference) == "cold":
            value += self.model.dint[self.slots[i]] + self.shift(p.mu, t)
        return value

    def local_alpha(self, i, t):
        k = self.model.kappa[self.slots[i]]
        return 2*self.detuning(i, t, "cold")/k if k else None

    def omega(self, i, t):
        return self.base[i] - self.grid(i, t)

    def angle(self, i, t):
        phase = self.pumps[i].phase
        if not i:
            return phase
        return phase + (self.grid(i, t, True) - self.grid(0, t, True))

    def power(self, i, t):
        return self.powers[i].at(t)

    def watts(self, i, t):
        if not self.model.fixed_x:
            return self.power(i, t)
        if not self.coupling[i]:
            return self.power(i, t)*0.
        return self.power(i, t)*(self.x_scale/self.coupling[i])**2*hbar*self.omega(i, t)

    def incident(self, i, t):
        if self.model.fixed_x:
            scale = self.x_scale/self.coupling[i] if self.coupling[i] else 0.
            flux = self.power(i, t)
        else:
            scale = 1.
            flux = self.power(i, t)/(hbar*self.omega(i, t))
        angle = self.angle(i, t)
        if isinstance(t, np.ndarray):
            return (scale*np.sqrt(flux)) * np.exp(1j*angle)
        return cmath.rect(scale*math.sqrt(flux), angle)

    def drive(self, i, t):
        return self.coupling[i]*self.incident(i, t)

    def indices(self, t, *, dynamic=False):
        if not dynamic:
            return self.active
        return tuple(sorted({j for i, j in enumerate(self.slots) if self.power(i, t) > 0}))

    def relock(self, i, lock):
        """Preserve the current frequency trajectory, including pre-existing jumps."""
        p = self.pumps[i]
        if lock == p.lock:
            return p
        if lock not in (("cold", "laser") if self.physical else ("cold", "grid")):
            raise ValueError("this frequency lock is unavailable for this calibration")
        changes = sorted({*self.events, *(t for t, _ in p.offsets)})
        correction = []
        for t in changes:
            delta = self.detuning(i, t, "cold" if lock == "cold" else "grid")
            value = delta - self.deltas[i].at(t)
            if not correction or value != correction[-1][1]:
                correction.append((t, value))
        shift = correction[0][1]
        nodes = tuple(replace(n, detuning=n.detuning + shift)
                      if n.detuning is not None else n for n in p.nodes)
        return replace(p, nodes=nodes, lock=lock, anchor=self.base[i] if lock == "laser" else None,
                       offsets=tuple((t, v-shift) for t, v in correction) if len(correction)>1 else ())

    def steady_since(self, end):
        """Beginning of the last interval with constant linear terms and drives."""
        # Include the value immediately before every jump. Two equal endpoints
        # alone do not prove that a sweep never left its starting detuning.
        def settings(t):
            values = [self.grid(0, t)]
            values.extend(self.shift(mu, t) for mu in self.shifts)
            for i in range(len(self.pumps)):
                power = self.power(i, t)
                values.append(power)
                if power:
                    delta = self.grid(i, t)
                    if i and delta != values[0]:
                        return None  # Beating drives are not stationary.
                    values.append(delta)
            return values
        last = settings(end)
        if last is None:
            return end
        stop = end
        for start in reversed(self.times):
            if start >= stop or same_tick(start, stop):
                continue
            before = max(start, stop-16*math.ulp(stop))
            if settings(before) != last or settings(start) != last:
                return stop
            stop = start
        return 0.
