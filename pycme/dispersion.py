"""Integrated dispersion curves and centered selections on a physical mode grid."""

from dataclasses import dataclass, field, replace
import json
from math import tau
from types import MappingProxyType

import numpy as np

from .jsonio import MAX_JSON_BYTES, check_keys, load_json
from .model import CME, _mode_table, mode_numbers
from .output import new_file
from .units import numeric_array, scalar


REPRESENTATIONS = {False: ("physical", "Hz", "dint_hz"),
                   True: ("dimensionless", "1", "dint_normalized")}
SOURCE_FIELDS = ("source", "notes", "date", "case", "description")
REFERENCES = ("omega0_hz", "d1_hz")


def _indices(mu, lo, hi, name):
    if lo < mu[0] or hi > mu[-1]:
        left = max(0, int(mu[0])-lo)
        right = max(0, hi-int(mu[-1]))
        raise ValueError(f"{name} covers μ={mu[0]}…{mu[-1]}, need μ={lo}…{hi} "
                         f"(missing left {left}, right {right})")
    return slice(int(lo-mu[0]), int(hi-mu[0])+1)


def _limits(mu):
    return int(mu[0]), int(mu[-1])


@dataclass(frozen=True, eq=False)
class Dispersion:
    """One offset per mode, in Hz for a device or q=2 D_int/κ for a normalized input."""
    mu: np.ndarray
    values: np.ndarray
    normalized: bool = False
    active_window: tuple | None = None
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        mu = mode_numbers(self.mu)
        if mu.size > 32768:
            raise ValueError("dispersion exceeds 32768 modes")
        raw = numeric_array(self.values, "dispersion")
        if (raw.shape != mu.shape or raw.dtype.kind not in "iuf"
                or not np.isfinite(raw).all() or raw[-mu[0]] != 0):
            raise ValueError("dispersion needs one finite real offset per mode and zero at μ=0")
        values = raw.astype(float)
        if type(self.normalized) is not bool:
            raise ValueError("invalid dispersion representation")
        limits = self.active_window if self.active_window is not None else _limits(mu)
        if (not isinstance(limits, (list, tuple)) or len(limits) != 2
                or not all(type(x) is int for x in limits) or not limits[0] <= 0 <= limits[1]):
            raise ValueError("active_window must contain two integer endpoints spanning mode zero")
        _indices(mu, *limits, "dispersion")
        meta = dict(self.metadata)
        check_keys(meta, "metadata", (), SOURCE_FIELDS if self.normalized else SOURCE_FIELDS+REFERENCES)
        for key, value in meta.items():
            if key in REFERENCES:
                meta[key] = scalar(value, key, positive=True)
            elif not isinstance(value, str):
                raise ValueError(f"{key} must be text")
        mu.flags.writeable = values.flags.writeable = False
        object.__setattr__(self, "mu", mu)
        object.__setattr__(self, "values", values)
        object.__setattr__(self, "active_window", tuple(limits))
        object.__setattr__(self, "metadata", MappingProxyType(meta))

    def to_dict(self):
        representation, unit, key = REPRESENTATIONS[self.normalized]
        return {"format": "pycme-dispersion", "version": 1, "representation": representation,
                "unit": unit, "mu": self.mu.tolist(), key: self.values.tolist(),
                "active_window": list(self.active_window), **self.metadata}

    @classmethod
    def from_dict(cls, data):
        if (not isinstance(data, dict) or data.get("format") != "pycme-dispersion"
                or type(data.get("version")) is not int or data["version"] != 1):
            raise ValueError("expected pycme-dispersion version 1")
        normalized = data.get("representation") == "dimensionless"
        representation, unit, key = REPRESENTATIONS[normalized]
        if data.get("representation") != representation or data.get("unit") != unit:
            raise ValueError("dispersion representation and unit must match")
        required = ("format", "version", "representation", "unit", "mu", key, "active_window")
        check_keys(data, "dispersion", required, SOURCE_FIELDS+REFERENCES)
        if data["active_window"] is None:
            raise ValueError("active_window is required")
        metadata = {k: v for k, v in data.items() if k not in required}
        return cls(data["mu"], data[key], normalized, data["active_window"], metadata)

    @classmethod
    def load(cls, path, *, normalized):
        curve = cls.from_dict(load_json(path))
        if curve.normalized != normalized:
            raise ValueError("wrong dispersion representation for this project")
        return curve

    def save(self, path):
        with new_file(path) as temp:
            temp.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False, allow_nan=False),
                            encoding="utf-8", newline="\n")
            if self.load(temp, normalized=self.normalized).to_dict() != self.to_dict():
                raise ValueError("dispersion verification failed")

    def offsets(self, model):
        """Full curve in the model's numerical coordinates."""
        scale = model.kappa[model.reference_index]/2 if self.normalized else tau
        return self.values*scale


@dataclass(frozen=True, eq=False)
class LossTable:
    """Retain both loss rates, including any modes outside the selected window."""
    mu: np.ndarray
    intrinsic: np.ndarray
    external: np.ndarray
    csv: str | None = None
    offsets: np.ndarray | None = None

    @classmethod
    def from_dict(cls, data):
        if isinstance(data, dict) and "mode_table_csv" in data:
            check_keys(data, "loss table", ("mode_table_csv",))
            csv = data["mode_table_csv"]
            modes, offsets, k0, kex = _mode_table(csv)
            mu = mode_numbers(modes)
            offsets = np.asarray(offsets, dtype=float)
            if not np.isfinite(offsets).all() or offsets[-mu[0]] != 0:
                raise ValueError("invalid original table dispersion")
            offsets.flags.writeable = False
        else:
            check_keys(data, "loss table", ("mu", "kappa0", "kappa_ex"))
            csv = offsets = None
            mu = mode_numbers(data["mu"])
            k0, kex = data["kappa0"], data["kappa_ex"]
        if mu.size > 32768:
            raise ValueError("loss table exceeds 32768 modes")
        mu.flags.writeable = False
        arrays = []
        for values in (k0, kex):
            raw = numeric_array(values, "loss")
            if (raw.shape != mu.shape or raw.dtype.kind not in "iuf"
                    or not np.isfinite(raw).all() or np.any(raw < 0)):
                raise ValueError("invalid mode loss table")
            rates = raw.astype(float)
            rates.flags.writeable = False
            arrays.append(rates)
        return cls(mu, *arrays, csv, offsets)

    def to_dict(self):
        if self.csv is not None:
            return {"mode_table_csv": self.csv}
        return dict(mu=self.mu.tolist(), kappa0=self.intrinsic.tolist(),
                    kappa_ex=self.external.tolist())


@dataclass(frozen=True, eq=False)
class ModalData:
    """The reusable inputs. The active arrays always live in the solver model."""
    source: str
    losses: LossTable | None = None
    curve: Dispersion | None = None
    original_offsets: np.ndarray | None = None

    @classmethod
    def from_project(cls, project):
        if project.modal_data is not None:
            return project.modal_data
        m = project.model
        if m.mode_table_csv is not None:
            return cls("table", LossTable(m.mu, m.kappa0, m.kappa_ex, m.mode_table_csv, m.dint))
        losses = None
        if any(np.any(v != v[0]) for v in (m.kappa0, m.kappa_ex)):
            losses = LossTable(m.mu, m.kappa0, m.kappa_ex)
        if m.dint_rad_s is not None:
            return cls("file", losses, _from_model(project, "embedded"), m.dint)
        return cls("polynomial", losses)

    def to_dict(self):
        data = {"source": self.source}
        if self.losses is not None:
            data["losses"] = self.losses.to_dict()
        if self.curve is not None:
            data["curve"] = self.curve.to_dict()
        if self.original_offsets is not None:
            data["original_offsets"] = self.original_offsets.tolist()
        return data

    @classmethod
    def from_dict(cls, data, project):
        check_keys(data, "modal_data", ("source",), ("losses", "curve", "original_offsets"))
        losses = LossTable.from_dict(data["losses"]) if "losses" in data else None
        curve = Dispersion.from_dict(data["curve"]) if "curve" in data else None
        raw = None
        if "original_offsets" in data:
            raw = numeric_array(data["original_offsets"], "original_offsets")
            if curve is None or raw.shape != curve.mu.shape or raw.dtype.kind not in "iuf":
                raise ValueError("expected an original offset for each mode")
            raw = raw.astype(float)
            raw.flags.writeable = False
        result = cls(data["source"], losses, curve, raw)
        result.validate(project)
        return result

    def offsets(self, model):
        if self.original_offsets is not None:
            return self.original_offsets
        return self.curve.offsets(model)

    def replace_curve(self, model, curve):
        """Preserve exact solver values of shared rows across a unit conversion."""
        offsets = None
        if self.original_offsets is not None:
            previous = self.curve
            _, old, new = np.intersect1d(previous.mu, curve.mu, assume_unique=True, return_indices=True)
            same = previous.values[old] == curve.values[new]
            if np.any(same):
                offsets = curve.offsets(model)
                offsets[new[same]] = self.original_offsets[old[same]]
                offsets.flags.writeable = False
        return replace(self, source="file", curve=curve, original_offsets=offsets)

    def validate(self, project):
        m = project.model
        if self.curve is not None and self.curve.normalized != project.normalized:
            raise ValueError("wrong dispersion representation for this project")
        if self.original_offsets is not None:
            if not np.allclose(self.original_offsets, self.curve.offsets(m),
                               rtol=4*np.finfo(float).eps, atol=0):
                raise ValueError("stored offsets disagree with dispersion units")
        if self.losses is None and (m.mode_table_csv is not None
                or any(np.any(v != v[0]) for v in (m.kappa0, m.kappa_ex))):
            raise ValueError("modal_data requires the original loss table")
        if self.losses is not None:
            sel = _indices(self.losses.mu, *_limits(m.mu), "loss table")
            if (not np.array_equal(m.kappa0, self.losses.intrinsic[sel])
                    or not np.array_equal(m.kappa_ex, self.losses.external[sel])):
                raise ValueError("model loss rates disagree with the retained table")
        if self.source == "file" and self.curve is not None and m.dint_rad_s is not None:
            window = _indices(self.curve.mu, *_limits(m.mu), "dispersion")
            if (self.curve.active_window != _limits(m.mu)
                    or not np.array_equal(self.offsets(m)[window], m.dint)):
                raise ValueError("model offsets disagree with the retained dispersion")
        elif self.source == "table" and self.losses is not None and self.losses.csv is not None:
            if ((m.mode_table_csv is None and m.dint_rad_s is None)
                    or not np.array_equal(m.dint, self.losses.offsets[sel])):
                raise ValueError("model offsets disagree with the original table")
        elif self.source != "polynomial" or m.dint_rad_s is not None or m.mode_table_csv is not None:
            raise ValueError("invalid or missing dispersion source")


def _from_model(project, source, *, table=None):
    m = project.model
    mu, values = (table.mu, table.offsets) if table else (m.mu, m.dint)
    scale = m.kappa[m.reference_index]/2 if project.normalized else tau
    meta = {"source": source}
    if not project.normalized:
        meta.update(omega0_hz=m.omega0/tau, d1_hz=m.d1/tau)
    if project.preset:
        meta["case"] = project.preset
    return Dispersion(mu, values/scale, project.normalized, _limits(m.mu), meta)


def dispersion_curve(project, *, active_only=False):
    """Export the active dispersion, preserving supplied precision and original extent."""
    if project.protocol is not None:
        raise ValueError("save the complete segmented project instead")
    data = ModalData.from_project(project)
    if data.source == "file":
        curve = data.curve
    elif data.source == "table":
        curve = _from_model(project, "mode_table", table=data.losses)
    else:
        curve = _from_model(project, "polynomial")
    if active_only:
        sel = _indices(curve.mu, *curve.active_window, "dispersion")
        return replace(curve, mu=curve.mu[sel], values=curve.values[sel])
    return curve


def mode_limits(modes):
    if type(modes) is not int or not 1 <= modes <= 32767:
        raise ValueError("modes must be an integer from 1 to 32767")
    radius = modes//2
    return -radius, radius


def configure_modes(project, *, modes=None, bounds=None, source=None, curve=None, coefficients=None):
    """Change one modal input, reselecting every array by μ. Coefficients are in rad/s."""
    return _configure_modes(project, {}, modes=modes, bounds=bounds, source=source,
                            curve=curve, coefficients=coefficients)


def _configure_modes(project, device, *, modes=None, bounds=None, source=None,
                     curve=None, coefficients=None):
    """Construct the final frequency grid and device in one validation step."""
    if project.protocol is not None:
        raise ValueError("segmented projects require the original mode window")
    m = project.model
    data = ModalData.from_project(project)
    if modes is not None and bounds is not None:
        raise ValueError("choose modes or bounds")
    if modes is not None:
        lo, hi = mode_limits(modes)
    elif bounds is not None:
        lo, hi = bounds
    else:
        lo, hi = _limits(m.mu)
    if (type(lo) is not int or type(hi) is not int or not lo <= 0 <= hi or hi-lo >= 32768):
        raise ValueError("invalid mode window")
    if sum(item is not None for item in (source, curve, coefficients)) > 1:
        raise ValueError("choose only one dispersion source")
    if curve is not None:
        if curve.normalized != project.normalized:
            raise ValueError("wrong dispersion representation for this project")
        data = data.replace_curve(m, curve)
    elif coefficients is not None:
        data = replace(data, source="polynomial")
    elif source is not None:
        data = replace(data, source=source)
    params = dict(omega0=m.omega0, d1=m.d1, detuning=m.detuning, g0=m.g0, power=m.power,
                  phase=m.phase, fixed_x=m.fixed_x, reference_mu=m.reference_mu)
    params.update((key, device[key]) for key in params if key in device)
    losses = data.losses
    if losses is None:
        k0 = device.get("kappa0", m.kappa0[0])
        kex = device.get("kappa_ex", m.kappa_ex[0])
    else:
        sel = _indices(losses.mu, lo, hi, "loss table")
        k0, kex = losses.intrinsic[sel], losses.external[sel]
    mu = np.arange(lo, hi+1)
    grid = dict(mu=mu, kappa0=k0, kappa_ex=kex)
    if data.source == "table" and losses is not None and losses.csv is not None:
        if (lo, hi) == _limits(losses.mu):
            grid = {"mode_table_csv": losses.csv}
        else:
            grid["dint_rad_s"] = losses.offsets[sel]
    elif data.source == "file" and data.curve is not None:
        sel = _indices(data.curve.mu, lo, hi, "dispersion")
        data = replace(data, curve=replace(data.curve, active_window=(lo, hi)))
        grid["dint_rad_s"] = data.offsets(m)[sel]
    elif data.source == "polynomial":
        if coefficients is None:
            if m.dint_rad_s is not None or m.mode_table_csv is not None:
                raise ValueError("polynomial coefficients required for tabulated dispersion")
            coefficients = m.d2, m.d3, m.d4, m.d5
        grid.update(zip(("d2", "d3", "d4", "d5"), coefficients, strict=True))
    else:
        raise ValueError("missing dispersion source")
    retained = data if losses is not None or data.curve is not None else None
    result = project.with_model(CME(**params, **grid), modal_data=retained)
    if len(result.to_json(include_analysis=True).encode("utf-8")) > MAX_JSON_BYTES:
        raise ValueError("project JSON exceeds 16 MiB")
    return result
