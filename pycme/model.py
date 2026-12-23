"""Single-family Kerr CME inputs in SI, in order of increasing mode number."""

import cmath
import math
from dataclasses import dataclass

import numpy as np
from scipy.constants import hbar

from .units import numeric_array, scalar


def complex_state(a, n):
    state = numeric_array(a, "state")
    if state.shape != (n,) or state.dtype.kind not in "iufc" or not np.isfinite(state).all():
        raise ValueError("state must contain one finite complex amplitude per mode")
    return np.asarray(state, dtype=np.complex128)


def mode_numbers(mu):
    """Validate the physical grid before computing array or Fourier indices."""
    modes = numeric_array(mu, "mu")
    if modes.ndim != 1 or modes.dtype.kind not in "iu" or modes.size == 0:
        raise ValueError("mu must be a nonempty vector of integers")
    if (not (modes[0] <= 0 <= modes[-1])
            or int(modes[-1]) - int(modes[0]) != modes.size - 1
            or not np.all(modes[:-1] < modes[1:])):
        raise ValueError("mu must be consecutive and increasing, including mode zero")
    return modes.astype(np.int64)


@dataclass(frozen=True, kw_only=True, eq=False)
class CME:
    """Array index i denotes mu[i]. Modal intensities |a|² count photons.

    omega0, d1, d2 and detuning are angular frequencies in rad/s.
    detuning = omega0 - omega_p. kappa0 and kappa_ex are energy loss
    rates in 1/s, scalar or per mode. g0 is signed in rad/s/photon,
    power in W and phase in rad, relative to the tracked pump.
    """

    mu: np.ndarray
    omega0: float
    d1: float
    kappa0: float | np.ndarray
    kappa_ex: float | np.ndarray
    d2: float = 0.0
    g0: float = 0.0
    detuning: float = 0.0
    power: float = 0.0
    phase: float = 0.0

    def __post_init__(self):
        mu = mode_numbers(self.mu)
        mu.flags.writeable = False
        object.__setattr__(self, "mu", mu)
        for name in ("omega0", "d1", "d2", "detuning", "power", "phase", "g0"):
            value = scalar(getattr(self, name), name, positive=name in ("omega0", "d1"),
                           nonnegative=name == "power")
            object.__setattr__(self, name, value)
        if self.omega0 <= self.detuning or not math.isfinite(self.omega0 - self.detuning):
            raise ValueError("detuning must give a positive finite pump angular frequency")
        for name in ("kappa0", "kappa_ex"):
            raw = numeric_array(getattr(self, name), name)
            if raw.dtype.kind not in "iuf" or raw.shape not in ((), mu.shape):
                raise ValueError(f"{name} must be real, scalar or one value per mode")
            rates = np.broadcast_to(raw, mu.shape).astype(float)
            if not np.isfinite(rates).all() or np.any(rates < 0):
                raise ValueError(f"{name} must be finite and nonnegative")
            rates.flags.writeable = False
            object.__setattr__(self, name, rates)
        omega = self.omega
        if not np.isfinite(omega).all() or omega[0] <= 0 or np.any(np.diff(omega) <= 0):
            raise ValueError("d2, d1 and omega0 must give finite, positive, increasing cold-cavity frequencies")
        if not np.isfinite(self.kappa).all() or not cmath.isfinite(self.drive):
            raise ValueError("loss or pump drive exceeds the numeric range")

    @property
    def pump_index(self):
        return -int(self.mu[0])

    @property
    def dint(self):
        return (0.5 * self.d2) * self.mu**2

    @property
    def omega(self):
        return self.omega0 + self.d1 * self.mu + self.dint

    @property
    def kappa(self):
        return self.kappa0 + self.kappa_ex

    @property
    def linear(self):
        return -self.kappa / 2 - 1j * (self.detuning + self.dint)

    @property
    def incident(self):
        """Incident pump amplitude in sqrt(photons/s)."""
        flux = self.power / (hbar * (self.omega0 - self.detuning))
        return cmath.rect(math.sqrt(flux), self.phase)

    @property
    def drive(self):
        return math.sqrt(self.kappa_ex[self.pump_index]) * self.incident

    def pump_power(self, drive):
        """Convert the injected mode's drive amplitude to incident watts."""
        coupling = self.kappa_ex[self.pump_index]
        if coupling == 0:
            raise ValueError("cannot infer incident power with zero external coupling")
        if not cmath.isfinite(drive):
            raise ValueError("drive must be finite")
        return abs(drive)**2 * hbar * (self.omega0 - self.detuning) / coupling
