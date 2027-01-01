"""Single-trajectory observations shared by desktop charts and automation."""
from dataclasses import dataclass
import math
import numpy as np
from scipy.constants import hbar

from .normalized import scales
from .units import analysis_eta


QUANTITIES = tuple(f"{where}_{part}" for where in ("cavity", "through")
                   for part in ("total", "comb", "pump", "mode")) + ("detuning", "input_power")


@dataclass(frozen=True)
class Quantity:
    """Mode numbers are physical indices. Pump numbers are one-based for files and UI."""
    quantity: str
    mode: int = 0
    pump: int = 1

    def validate(self, project):
        if self.quantity not in QUANTITIES:
            raise ValueError(f"unknown quantity: {self.quantity}")
        if self.quantity in ("input_power", "detuning"):
            if type(self.pump) is not int or not 1 <= self.pump <= len(project.pumps):
                raise ValueError("input pump number outside the project")
        elif self.quantity.endswith("_mode"):
            mu = project.model.mu
            if type(self.mode) is not int or not mu[0] <= self.mode <= mu[-1]:
                raise ValueError("mode outside the project")
        return self

    def unit(self, normalized):
        if self.quantity == "detuning":
            return "alpha" if normalized else "rad/s"
        if not normalized:
            return "W"
        if self.quantity == "input_power":
            return "X"
        return "X_out" if self.quantity.startswith("through") else "|u|²"


def _modal_power(project, t, field, where, normalized, eta):
    path, model = project.program, project.model
    if normalized:
        rate, factor = scales(model)
        if where == "cavity":
            return (np.abs(field)*factor)**2
        # Output in dimensionless drive units, defined also with the pump off.
        if project.physical:
            coupling = model.kappa_ex
        else:
            if eta is None:
                raise ValueError("specify external coupling fraction eta for normalized output")
            coupling = model.kappa * analysis_eta(eta)
        out = -(coupling*factor/rate)*field
        for i, j in enumerate(path.slots):
            out[:, j] += path.drive(i, t)*(factor/rate)
        return np.abs(out)**2
    if not project.physical:
        raise ValueError("watts require a calibrated device")
    if where == "cavity":
        energy = np.abs(field)**2 * (hbar*model.omega)
        for mu in path.shifts:
            j = model.pump_index+mu
            energy[:, j] = np.abs(field[:, j])**2*hbar*(model.omega[j]+path.shift(mu, t))
        return energy*(model.d1/math.tau)
    out = -np.sqrt(model.kappa_ex)*field
    for i, j in enumerate(path.slots):
        out[:, j] += path.incident(i, t)
    frequency = model.omega0-path.grid(0, t)[:, None] + model.d1*model.mu
    if not np.all(frequency > 0):
        raise ValueError("through power requires positive grid frequencies")
    return np.abs(out)**2 * (hbar*frequency)


def _pumped(path, t, dynamic):
    if not dynamic:
        mask = np.zeros(len(path.model.mu), dtype=bool)
        mask[list(path.active)] = True
        return mask[None, :]
    mask = np.zeros((len(t), len(path.model.mu)), dtype=bool)
    for i, j in enumerate(path.slots):
        mask[:, j] |= path.power(i, t) > 0.
    return mask


def read_curves(project, times, amplitudes, quantities, *, normalized=None, dynamic=False, eta=None):
    """Return one real vector per requested quantity, with bounded scratch space."""
    p = project.as_path()
    path = p.program
    if normalized is None:
        normalized = not p.physical
    if eta is None:
        eta = p.postprocess_eta
    t = np.asarray(times, dtype=float)
    if t.ndim != 1 or not np.isfinite(t).all() or np.any(t < 0):
        raise ValueError("one finite time per frame is required")
    result = {}
    groups = {"through": [], "cavity": []}
    for q in dict.fromkeys(quantities):
        q.validate(p)
        i = q.pump - 1
        if q.quantity == "detuning":
            d = path.detuning(i, t)
            if not normalized and not p.physical:
                raise ValueError("frequency requires device calibration")
            result[q] = d/scales(p.model)[0] if normalized else d
        elif q.quantity == "input_power":
            if normalized:
                rate, scale = scales(p.model)
                result[q] = (path.power(i, t) if p.normalized else
                             (np.abs(path.drive(i, t))*(scale/rate))**2)
            elif p.physical:
                result[q] = path.watts(i, t)
            else:
                raise ValueError("input watts require device calibration")
        else:
            where, which = q.quantity.split("_")
            groups[where].append((q, which))
            result[q] = np.empty(len(t))
    for where, requests in groups.items():
        if not requests:
            continue
        if np.shape(amplitudes) != (len(t), len(p.model.mu)):
            raise ValueError("expected one complex field per time")
        chunk = max(1, 131072 // len(p.model.mu))
        for first in range(0, len(t), chunk):
            block = slice(first, first+chunk)
            y = _modal_power(p, t[block], amplitudes[block], where, normalized, eta)
            pumped = _pumped(path, t[block], dynamic)
            for q, which in requests:
                if which == "mode":
                    values = y[:, p.model.pump_index+q.mode]
                elif which == "total":
                    values = y.sum(axis=1)
                else:
                    # Do not subtract a strong pump from the sum to extract weak teeth.
                    mask = pumped if which == "pump" else ~pumped
                    values = y.sum(axis=1, where=mask)
                result[q][block] = values
    if any(not np.isfinite(v).all() for v in result.values()):
        raise ValueError("nonfinite observation")
    return result
