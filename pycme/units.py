"""Conversions for scalar SI inputs. Infinity is a display limit only."""

import math
from numbers import Real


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
    return external / total if total else None


def dbm(power_w):
    power = scalar(power_w, "power", nonnegative=True)
    return 10 * math.log10(power) + 30 if power else -math.inf


def watts(power_dbm):
    return 10 ** ((scalar(power_dbm, "dBm") - 30) / 10)
