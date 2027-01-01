"""Single-family Kerr CME inputs in SI, in order of increasing mode number."""

from bisect import bisect_right
import cmath
import csv
from io import StringIO
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.constants import hbar

from .units import numeric_array, scalar


def _mode_table(text):
    """Use every supplied row as-is. No interpolation, reordering or extrapolation."""
    if not isinstance(text, str):
        raise ValueError("mode_table_csv must contain CSV text")
    reader = csv.reader(StringIO(text.removeprefix("\ufeff")), strict=True)
    header = ["mu", "dint_rad_s", "kappa0_s_inv", "kappa_ex_s_inv"]
    rows = []
    try:
        if next(reader, None) != header:
            raise ValueError(f"expected CSV header {','.join(header)}")
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"expected four columns at row {reader.line_num}")
            mu, dint, k0, kex = row
            rows.append((int(mu), float(dint), float(k0), float(kex)))
    except (ValueError, csv.Error) as error:
        raise ValueError(f"mode_table_csv line {reader.line_num}: {error}") from error
    if not rows:
        raise ValueError("mode_table_csv is empty")
    return zip(*rows)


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


def polynomial_offsets(mu, d2, d3=None, d4=None, d5=None):
    dint = (0.5 * d2) * mu**2
    for order, value in enumerate((d3, d4, d5), 3):
        if value:
            # The fifth power of a legal mode index can exceed int64.
            dint += (value / math.factorial(order)) * mu.astype(float)**order
    return dint


@dataclass(frozen=True, kw_only=True)
class Scan:
    """Continuous linear ramps. Interior knots are (time in s, detuning in rad/s).

    The initial detuning comes from the model. Repeating a detuning at a later
    time makes a hold. The same drive convention applies on every interval.
    """

    start_s: float
    stop_s: float
    end_rad_s: float
    knots: tuple[tuple[float, float], ...] = ()

    def __post_init__(self):
        for name in ("start_s", "stop_s", "end_rad_s"):
            object.__setattr__(self, name, scalar(getattr(self, name), name))
        if not self.start_s < self.stop_s:
            raise ValueError("scan start_s must precede stop_s")
        if not isinstance(self.knots, (tuple, list)):
            raise ValueError("scan knots must be time and detuning pairs")
        points = []
        previous = self.start_s
        for pair in self.knots:
            if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                raise ValueError("scan knots must be time and detuning pairs")
            t = scalar(pair[0], "scan time")
            if not previous < t < self.stop_s:
                raise ValueError("scan knots must increase strictly between start_s and stop_s")
            points.append((t, scalar(pair[1], "scan detuning")))
            previous = t
        object.__setattr__(self, "knots", tuple(points))

    def points(self, initial):
        return ((self.start_s, initial), *self.knots, (self.stop_s, self.end_rad_s))

    def to_dict(self):
        data = dict(start_s=self.start_s, stop_s=self.stop_s, end_rad_s=self.end_rad_s)
        if self.knots:
            data["knots"] = [list(point) for point in self.knots]
        return data

    @property
    def maximum(self):
        """Largest scheduled detuning after the initial (model-validated) value."""
        return max((self.end_rad_s, *(delta for _, delta in self.knots)))

    def at(self, t, initial):
        if t <= self.start_s:
            return initial
        if t >= self.stop_s:
            return self.end_rad_s
        start, stop, end = self.start_s, self.stop_s, self.end_rad_s
        if self.knots:
            index = bisect_right(self.knots, (t, math.inf))
            if index:
                start, initial = self.knots[index-1]
            if index < len(self.knots):
                stop, end = self.knots[index]
            if initial == end:
                return initial
        fraction = (t - start) / (stop - start)
        return (1 - fraction)*initial + fraction*end


@dataclass(frozen=True, kw_only=True, eq=False)
class CME:
    """Array index i denotes mu[i]. Modal intensities |a|² count photons.

    omega0, d1, d2 through d5 and detuning are angular frequencies in rad/s.
    Supply either Taylor coefficients or one integrated offset per mode.
    detuning = omega0 - omega_p. kappa0 and kappa_ex are energy loss
    rates in 1/s, scalar or per mode. g0 is signed in rad/s/photon,
    power in W at the initial detuning and phase in rad, relative to the
    tracked pump. With fixed_x the photon flux remains constant on a scan.
    """

    mu: np.ndarray | None = None
    omega0: float
    d1: float
    kappa0: float | np.ndarray | None = None
    kappa_ex: float | np.ndarray | None = None
    d2: float | None = None
    d3: float | None = None
    d4: float | None = None
    d5: float | None = None
    dint_rad_s: np.ndarray | None = None
    g0: float = 0.0
    detuning: float = 0.0
    power: float = 0.0
    phase: float = 0.0
    mode_table_csv: str | None = None
    fixed_x: bool = False
    reference_mu: int = 0

    @classmethod
    def from_csv(cls, path, **parameters):
        """Read a UTF-8, SI mode table and carry its full source into the project."""
        return cls(mode_table_csv=Path(path).read_bytes().decode("utf-8"), **parameters)

    def __post_init__(self):
        if type(self.fixed_x) is not bool:
            raise ValueError("fixed_x must be a boolean")
        coefficients = (self.d2, self.d3, self.d4, self.d5)
        if self.mode_table_csv is not None:
            if any(v is not None for v in (*coefficients, self.dint_rad_s, self.mu,
                                           self.kappa0, self.kappa_ex)):
                raise ValueError("mode_table_csv replaces mu, d2–d5, dint_rad_s, kappa0 and kappa_ex")
            modes, offsets, intrinsic, external = _mode_table(self.mode_table_csv)
            object.__setattr__(self, "mu", modes)
            object.__setattr__(self, "kappa0", intrinsic)
            object.__setattr__(self, "kappa_ex", external)
        if self.dint_rad_s is not None:
            if any(v is not None for v in coefficients):
                raise ValueError("dint_rad_s replaces all polynomial coefficients d2–d5")
        elif self.d2 is None:
            object.__setattr__(self, "d2", 0.)
        mu = mode_numbers(self.mu)
        mu.flags.writeable = False
        object.__setattr__(self, "mu", mu)
        if type(self.reference_mu) is not int or not mu[0] <= self.reference_mu <= mu[-1]:
            raise ValueError("normalization reference outside the retained modes")
        for name in ("d2", "d3", "d4", "d5"):
            if getattr(self, name) is not None:
                object.__setattr__(self, name, scalar(getattr(self, name), name))
        for name in ("omega0", "d1", "detuning", "power", "phase", "g0"):
            value = scalar(getattr(self, name), name, positive=name in ("omega0", "d1"),
                           nonnegative=name == "power")
            object.__setattr__(self, name, value)
        self.pump_omega()
        for name in ("kappa0", "kappa_ex"):
            raw = numeric_array(getattr(self, name), name)
            if raw.dtype.kind not in "iuf" or raw.shape not in ((), mu.shape):
                raise ValueError(f"{name} must be real, scalar or one value per mode")
            rates = np.broadcast_to(raw, mu.shape).astype(float)
            if not np.isfinite(rates).all() or np.any(rates < 0):
                raise ValueError(f"{name} must be finite and nonnegative")
            rates.flags.writeable = False
            object.__setattr__(self, name, rates)
        if self.mode_table_csv is not None or self.dint_rad_s is not None:
            if self.dint_rad_s is not None:
                offsets = self.dint_rad_s
            raw = numeric_array(offsets, "dint_rad_s")
            if raw.shape != mu.shape or raw.dtype.kind not in "iuf":
                raise ValueError("dint_rad_s requires one real value per mode")
            dint = raw.astype(float)
            if not np.isfinite(dint).all() or dint[self.pump_index] != 0:
                raise ValueError("dint_rad_s must be finite and exactly zero at mu=0")
            if self.dint_rad_s is not None:
                object.__setattr__(self, "dint_rad_s", dint)
        else:
            dint = polynomial_offsets(mu, self.d2, self.d3, self.d4, self.d5)
        dint.flags.writeable = False
        object.__setattr__(self, "_dint", dint)
        omega = self.omega
        if not np.isfinite(omega).all() or omega[0] <= 0 or np.any(np.diff(omega) <= 0):
            raise ValueError("dispersion, d1 and omega0 must give finite, positive, increasing cold-cavity frequencies")
        if not np.isfinite(self.kappa).all() or not cmath.isfinite(self.drive):
            raise ValueError("loss or pump drive exceeds the numeric range")

    @property
    def reference_index(self):
        return self.pump_index + self.reference_mu

    @property
    def pump_index(self):
        return -int(self.mu[0])

    @property
    def dint(self):
        return self._dint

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
        return self.incident_at(self.detuning)

    def pump_omega(self, detuning=None):
        delta = self.detuning if detuning is None else scalar(detuning, "detuning")
        omega_p = self.omega0 - delta
        if not math.isfinite(omega_p) or omega_p <= 0:
            raise ValueError("detuning must give a positive finite pump angular frequency")
        return omega_p

    def incident_at(self, detuning):
        omega = self.pump_omega(detuning)
        if self.fixed_x:
            omega = self.pump_omega()
        flux = self.power / (hbar * omega)
        return cmath.rect(math.sqrt(flux), self.phase)

    @property
    def drive(self):
        return math.sqrt(self.kappa_ex[self.pump_index]) * self.incident

    def pump_power(self, drive, *, detuning=None):
        """Convert drive to watts. For a scan, supply the detuning at this sample."""
        coupling = self.kappa_ex[self.pump_index]
        if coupling == 0:
            raise ValueError("cannot infer incident power with zero external coupling")
        if not cmath.isfinite(drive):
            raise ValueError("drive must be finite")
        return abs(drive)**2 * hbar * self.pump_omega(detuning) / coupling
