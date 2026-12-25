"""SI input validation and conversions. Infinity is a display limit only."""

import math
from numbers import Real

import numpy as np


# SI value per editor unit. Decay rates use the full energy linewidth.
ENGINEERING = {
    "power": 1e-3, "phase": math.tau,
    "omega0": math.tau*1e12, "d1": math.tau*1e9, "g0": math.tau,
    "step": 1e-12, "start_s": 1e-6, "stop_s": 1e-6, "finish_s": 1e-6,
    **dict.fromkeys(("detuning", "end_rad_s", "d2", "kappa0", "kappa_ex"), math.tau*1e6),
}


def engineering_text(key, value):
    if key == "seed":
        return str(value)
    scaled = np.asarray(value) / ENGINEERING.get(key, 1.)
    if key == "phase" and not 0 <= scaled <= 1:
        scaled %= 1
    if scaled.ndim:
        return "[" + ", ".join(format(v, ".15g") for v in scaled) + "]"
    return format(scaled, ".12g")


def engineering_input(key, value):
    if key in ("kappa0", "kappa_ex") and isinstance(value, list):
        return [scalar(x, key)*ENGINEERING[key] for x in value]
    if key == "seed":
        return value
    value = scalar(value, key)
    if key == "phase" and not 0 <= value <= 1:
        raise ValueError("phase 泵浦相位请输入 0 到 1 之间的数")
    return value * ENGINEERING.get(key, 1.)


def numeric_array(value, name):
    """Check for missing data and flags before NumPy can discard or promote them."""
    if np.ma.is_masked(value):
        raise ValueError(f"{name} contains missing data")
    if isinstance(value, (list, tuple)):
        if any(isinstance(x, (bool, np.bool_)) or np.ma.is_masked(x) for x in value):
            raise ValueError(f"{name} contains a boolean or missing value")
    try:
        return np.asarray(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} requires a regular numeric array") from error


def scalar(value, name, *, positive=False, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite real number")
    if positive and value <= 0:
        raise ValueError(f"{name} must be positive")
    if nonnegative and value < 0:
        raise ValueError(f"{name} must be nonnegative")
    return float(value)


def rad_per_second(hz):
    return math.tau * scalar(hz, "frequency")


def hertz(omega):
    return scalar(omega, "angular frequency") / math.tau


def quality_factor(omega, kappa):
    frequency = scalar(omega, "omega", positive=True)
    loss = scalar(kappa, "kappa", nonnegative=True)
    return frequency / loss if loss else math.inf


def linewidth(omega, q):
    return scalar(omega, "omega", positive=True) / scalar(q, "Q", positive=True)


def coupling_fraction(kappa0, kappa_ex):
    intrinsic = scalar(kappa0, "kappa0", nonnegative=True)
    external = scalar(kappa_ex, "kappa_ex", nonnegative=True)
    total = intrinsic + external
    if not math.isfinite(total):
        raise ValueError("total loss exceeds double precision range")
    return external / total if total else None


def dbm(power_w):
    power = scalar(power_w, "power", nonnegative=True)
    return 10 * math.log10(power) + 30 if power else -math.inf


def watts(power_dbm):
    return 10 ** ((scalar(power_dbm, "dBm") - 30) / 10)
