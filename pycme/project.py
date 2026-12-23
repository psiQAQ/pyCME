"""Small, self-contained single-family simulation projects in SI units."""

from dataclasses import asdict, fields, replace
import json
from pathlib import Path
from types import MappingProxyType

import numpy as np

from .model import CME, Scan, complex_state
from .output import new_file
from .solve import sample_times, solve, solver_options
from .units import numeric_array
from .version import runtime_info


MAX_JSON_BYTES = 16 * 2**20
MAX_RUN_BYTES = 256 * 2**20


def check_budget(modes, samples):
    """Reserve room for complex output, validation copies and solver work arrays."""
    estimated = samples * (64*modes + 128) + 1024*modes
    if samples > 262144 or modes > 32768 or estimated > MAX_RUN_BYTES:
        raise ValueError("Project exceeds output budget (256 MiB estimate, up to "
                         "262144 samples and 32768 modes). Reduce time_s or mu.")
    return estimated


def _unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate field: {key}")
        obj[key] = value
    return obj


def _check_keys(value, name, required, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"missing {name} fields: {sorted(missing)}")
    if unknown:
        raise ValueError(f"unknown {name} fields: {sorted(unknown)}")


class Project:
    """A snapshot of the model, actual initial amplitudes and output grid."""

    def __init__(self, model, initial, time_s, *, scan=None, **solver):
        self.model = model
        self.initial = complex_state(initial, model.mu.size).copy()
        self.time_s = sample_times(time_s)
        self.initial.flags.writeable = self.time_s.flags.writeable = False
        self.estimated_bytes = check_budget(model.mu.size, self.time_s.size)
        self.scan = scan
        self.solver = MappingProxyType(solver_options(model, self.time_s, scan=scan, **solver))

    def detuning_at(self, t):
        if self.scan is None:
            return self.model.detuning
        return self.scan.at(t, self.model.detuning)

    @property
    def cost_notice(self):
        n = self.model.mu.size
        if self.solver["nonlinear"] == "direct" and self.model.g0 and n > 63:
            return (f"direct evaluates {n**3} triples per RHS. "
                    "Use fft for large systems.")
        return ""

    def run(self, *, cancelled=None, progress=None):
        snapshot = self.to_json()
        result = solve(self.model, self.initial, self.time_s, scan=self.scan, cancelled=cancelled,
                       progress=progress, **self.solver)
        return replace(result, project_json=snapshot, runtime=MappingProxyType(runtime_info(result)))

    def to_dict(self):
        params = {}
        for field in fields(self.model):
            if self.model.mode_table_csv is not None and field.name in ("mu", "d2", "kappa0", "kappa_ex"):
                continue
            value = getattr(self.model, field.name)
            if value is not None:
                params[field.name] = value.tolist() if isinstance(value, np.ndarray) else value
        data = {
            "version": 1,
            "model_si": params,
            "initial": {"real": self.initial.real.tolist(), "imag": self.initial.imag.tolist()},
            "time_s": self.time_s.tolist(),
            "solver": dict(self.solver),
        }
        if self.scan is not None:
            data["scan"] = asdict(self.scan)
        return data

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, allow_nan=False, indent=2)

    def save(self, path):
        """Validate a closed, same-directory file before publishing it."""
        with new_file(path) as temp:
            temp.write_text(self.to_json(), encoding="utf-8", newline="\n")
            if Project.load(temp).to_dict() != self.to_dict():
                raise ValueError("project verification failed")

    @classmethod
    def from_json(cls, text):
        if len(text.encode("utf-8")) > MAX_JSON_BYTES:
            raise ValueError("project JSON exceeds 16 MiB")
        data = json.loads(text, object_pairs_hook=_unique_fields)
        _check_keys(data, "project", ("version", "model_si", "initial", "time_s", "solver"), ("scan",))
        if type(data["version"]) is not int or data["version"] != 1:
            raise ValueError("unsupported project version")
        _check_keys(data["initial"], "initial", ("real", "imag"))
        params = data["model_si"]
        table = isinstance(params, dict) and "mode_table_csv" in params
        required = ("mode_table_csv",) if table else ("mu", "kappa0", "kappa_ex")
        choices = ("g0", "power", "detuning", "phase")
        _check_keys(params, "model_si", ("omega0", "d1", *required),
                    choices if table else (*choices, "d2"))
        for key, value in params.items():
            if value is None:
                raise ValueError(f"model_si.{key} cannot be null")
        _check_keys(data["solver"], "solver", (), ("method", "nonlinear", "step", "rtol", "atol"))
        for key, value in data["solver"].items():
            if value is None:
                raise ValueError(f"solver.{key} cannot be null")
        model = CME(**data["model_si"])
        state = np.empty(model.mu.size, dtype=np.complex128)
        for name in ("real", "imag"):
            values = numeric_array(data["initial"][name], "initial." + name)
            if values.shape != model.mu.shape or values.dtype.kind not in "iuf":
                raise ValueError(f"initial.{name} requires one real value per mode")
            getattr(state, name)[:] = values
        scan = None
        if "scan" in data:
            _check_keys(data["scan"], "scan", ("start_s", "stop_s", "end_rad_s"))
            scan = Scan(**data["scan"])
        return cls(model, state, data["time_s"], scan=scan, **data["solver"])

    @classmethod
    def load(cls, path):
        path = Path(path)
        if path.stat().st_size > MAX_JSON_BYTES:
            raise ValueError("project JSON exceeds 16 MiB")
        return cls.from_json(path.read_text(encoding="utf-8-sig"))
