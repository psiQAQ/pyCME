"""SI input validation and conversions. Infinity is a display limit only."""

import math
from numbers import Real

import numpy as np
from scipy.constants import hbar


# SI value per editor unit. Decay rates use the full energy linewidth.
ENGINEERING = {
    "power": 1e-3, "phase": math.tau,
    "omega0": math.tau*1e12, "d1": math.tau*1e9, "g0": math.tau,
    "d3": math.tau, "d4": math.tau, "d5": math.tau,
    "step": 1e-12, "output_interval": 1e-6, "start_s": 1e-6, "stop_s": 1e-6, "finish_s": 1e-6,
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


def pump_value(rate, pump):
    return rate[pump] if np.ndim(rate) else rate


def normalized_factors(values, pump):
    """Multipliers from SI to the pump-mode convention, evaluated at scan start."""
    external = pump_value(values["kappa_ex"], pump)
    k = pump_value(values["kappa0"], pump) + external
    if k <= 0:
        return {}
    factors = dict.fromkeys(("start_s", "stop_s", "finish_s", "step", "output_interval"), k/2)
    factors.update(detuning=2/k, end_rad_s=2/k, d2=1/k, d3=1/k, d4=1/k, d5=1/k,
                   kappa0=1/k, kappa_ex=1/k)
    omega = values["omega0"] - values["detuning"]
    if values["g0"] > 0:
        factors["rms"] = factors["atol"] = math.sqrt(2*values["g0"]/k)
        if external > 0 and omega > 0:
            factors["power"] = 8*values["g0"]*external / (k**3*hbar*omega)
    return factors


def change_parameter(values, pump, locked, key, value, normalized=False):
    """Resolve losses first, then detuning, then the incident photon flux."""
    old = normalized_factors(values, pump)
    updated = values.copy()
    if key in ("kappa0", "kappa_ex"):
        other = "kappa_ex" if key == "kappa0" else "kappa0"
        if normalized:
            if other in locked:
                raise ValueError("两个损耗比的和必须为 1，请先解锁另一侧的比例")
            ratio = pump_value(value, pump)
            if not 0 <= ratio < 1 or pump_value(values[other], pump) <= 0:
                raise ValueError("损耗比例不能唯一确定线宽，请输入实际损耗")
            k = pump_value(values[other], pump)/(1-ratio)
            value = (np.asarray(value)*k).tolist()
        elif other in locked:
            previous = pump_value(values[key], pump)
            if previous <= 0 or pump_value(value, pump) <= 0:
                raise ValueError("无法保持损耗比，请先解锁另一侧的比例")
            scale = pump_value(value, pump)/previous
            updated[other] = (np.asarray(values[other])*scale).tolist()
    elif normalized:
        if key not in old:
            raise ValueError(f"{key} 缺少换算尺度")
        value /= old[key]
    updated[key] = value
    new = normalized_factors(updated, pump)
    for name in ("detuning", "end_rad_s", "d2", "start_s", "stop_s", "finish_s",
                 "step", "atol", "rms", "power"):
        if name == key or name not in locked or values.get(name) is None:
            continue
        if name == "power":
            new = normalized_factors(updated, pump)
        if name not in old or name not in new:
            raise ValueError(f"{name} 锁定的归一化量无法换算，请检查线宽、耦合与 g₀")
        if old[name] != new[name]:
            updated[name] = values[name]*(old[name]/new[name])
    return updated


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


def analysis_eta(value):
    """An assumed external coupling fraction at fixed nonzero normalized drive."""
    fraction = scalar(value, "eta", positive=True)
    if fraction > 1:
        raise ValueError("eta must not exceed 1")
    return fraction


def dbm(power_w):
    power = scalar(power_w, "power", nonnegative=True)
    return 10 * math.log10(power) + 30 if power else -math.inf


def watts(power_dbm):
    return 10 ** ((scalar(power_dbm, "dBm") - 30) / 10)
