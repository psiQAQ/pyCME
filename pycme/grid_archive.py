"""Versioned, self-contained HDF5 grid records. No Python pickles or external links."""

from dataclasses import asdict
import json
from types import MappingProxyType

import h5py
import numpy as np

from .archive import NORMALIZED_UNITS, UNITS, _read
from .grid import GridResult, GridSpec, _points, _sweep_times, estimate_grid
from .normalized import scales
from .output import new_file
from .project import MAX_JSON_BYTES, Project
from .research import LABELS
from .solve import Trajectory

_FORMAT = "pycme-grid-v1"
_CHUNK = 1024
_COORDS = ("row", "col", "direction", "detuning", "power", "time_s", "alpha", "x",
           "detuning_mhz", "power_mw", "source_index")
_STATE = ("status", "message", "candidate", "label", "metrics")


def _scale(project):
    if project.physical:
        return dict(representation="physical", field_unit=UNITS["amplitudes"])
    rate, factor = scales(project.model)
    return dict(representation="dimensionless", project_scale="internal_only",
                field_unit=NORMALIZED_UNITS["amplitudes"], time_to_T=rate, amplitude_to_u=factor)


def _put(f, key, array, units):
    ds = f.create_dataset(key, data=array, fletcher32=True)
    ds.attrs["units"] = units


def _text(f, key, value):
    payload = json.dumps(value, ensure_ascii=False, allow_nan=False,
                         separators=(",", ":")).encode()
    if len(payload) > MAX_JSON_BYTES:
        raise ValueError("grid metadata block exceeds 16 MiB")
    _put(f, key, np.frombuffer(payload, dtype="u1"), "UTF-8")


def _json(f, key):
    return json.loads(_read(f, key, None, "u1", "UTF-8").tobytes().decode())


def _complex(f, key, shape):
    a = _read(f, key, shape, np.complex128, f.attrs["field_unit"])
    if not np.isfinite(a).all():
        raise ValueError("non-finite grid field")
    return a


def _save_run(f, key, run):
    task = Project.from_json(run.project_json)
    _text(f, key, dict(project=task.to_dict(), runtime=dict(run.runtime), status=run.status,
                       message=run.message, steps=run.steps, samples=len(run.time),
                       min_step=run.min_step, max_step=run.max_step))
    _put(f, key+"_field", run.amplitudes, f.attrs["field_unit"])


def _load_run(f, key, modes):
    record = _json(f, key)
    task = Project.from_json(json.dumps(record["project"]))
    count = record["samples"]
    if (not isinstance(count, int) or not 1 <= count <= len(task.time_s)
            or len(task.initial) != modes or record["status"] not in ("completed", "failed", "cancelled")
            or (record["status"] == "completed" and count != len(task.time_s))):
        raise ValueError("invalid grid trajectory")
    data = _complex(f, key+"_field", (count, modes))
    if not np.array_equal(data[0], task.initial):
        raise ValueError("grid trajectory has the wrong initial field")
    return Trajectory(task.time_s[:count], data, record["status"], record["message"],
                      record["steps"], record["min_step"], record["max_step"],
                      task.to_json(), MappingProxyType(record["runtime"]))


def save(path, result):
    spec = result.spec
    with new_file(path) as tmp:
        with h5py.File(tmp, "w") as f:
            f.attrs["format"] = _FORMAT
            f.attrs.update(_scale(result.project))
            _text(f, "project", result.project.to_dict())
            _text(f, "grid", dict(kind=result.kind, spec=asdict(spec), runtime=result.runtime,
                                  differences=result.differences,
                                  status=result.status, prepared=result.prepared is not None,
                                  preparation=result.preparation is not None,
                                  source=asdict(result.source_spec) if result.source_spec else None,
                                  indices=[p.source_index for p in result.points] if result.kind == "hold" else []))
            if result.hold_inputs is not None:
                _put(f, "hold_inputs", result.hold_inputs, f.attrs["field_unit"])
            if result.prepared is not None:
                _put(f, "prepared", result.prepared, f.attrs["field_unit"])
            if result.preparation is not None:
                _save_run(f, "preparation", result.preparation)
            if spec.storage != "light":
                modes = len(result.project.initial)
                states = f.create_dataset("fields", (len(result.points), modes), dtype="c16",
                                          chunks=(1, modes), fletcher32=True)
                states.attrs["units"] = f.attrs["field_unit"]
            # All coordinates on the same ramp share a single trajectory.
            runs = {}
            for start in range(0, len(result.points), _CHUNK):
                records = []
                for i, point in enumerate(result.points[start:start+_CHUNK], start):
                    row = {name: getattr(point, name) for name in _COORDS+_STATE}
                    if point.status == "completed" and spec.storage != "light":
                        if point.field is None:
                            raise ValueError("missing grid field")
                        states[i] = point.field
                    if point.trajectory is not None:
                        key = id(point.trajectory)
                        if key not in runs:
                            runs[key] = i
                            _save_run(f, f"run_{i}", point.trajectory)
                        row["run"] = runs[key]
                    records.append(row)
                _text(f, f"points_{start}", records)
        verified = load(tmp)
        if len(verified.points) != len(result.points):
            raise ValueError("grid archive verification failed")


def _layout(project, spec, meta):
    if meta["kind"] == "grid" and meta["source"] is None and not meta["indices"]:
        estimate_grid(project, spec)
        return GridResult(project, spec, _points(project, spec))
    if meta["kind"] != "hold" or not meta["source"]:
        raise ValueError("invalid grid origin")
    source = GridSpec(**meta["source"])
    indices = meta["indices"]
    if (source.mode != "scan" or spec.mode != "independent"
            or (source.detunings, source.powers, source.units) != (spec.detunings, spec.powers, spec.units)
            or not indices or len(set(indices)) != len(indices)
            or any(type(i) is not int or not 0 <= i < source.size for i in indices)):
        raise ValueError("invalid scan selection")
    estimate_grid(project, source)
    original = _points(project, source)
    selected = []
    for i in indices:
        point = original[i]
        point.time_s += spec.duration_s
        point.source_index = i
        selected.append(point)
    return GridResult(project, spec, selected, kind="hold", source_spec=source)


def _read_point(point, row):
    if any(row[k] != getattr(point, k) for k in _COORDS):
        raise ValueError("grid coordinates disagree with the input axes")
    if (row["label"] not in ("", *LABELS) or row["candidate"] not in (None, *LABELS)
            or row["status"] not in ("completed", "cancelled", "failed")
            or not isinstance(row["message"], str) or not isinstance(row["metrics"], dict)
            or any(v is not None and (type(v) not in (int, float) or not np.isfinite(v))
                   for v in row["metrics"].values())):
        raise ValueError("invalid grid observation or label")
    for key in _STATE:
        setattr(point, key, row[key])


def load(path):
    with h5py.File(path, "r") as f:
        if f.attrs.get("format") != _FORMAT:
            raise ValueError("unsupported grid archive")
        project = Project.from_json(json.dumps(_json(f, "project")))
        if any(f.attrs.get(key) != value for key, value in _scale(project).items()):
            raise ValueError("invalid grid field or time scale")
        meta = _json(f, "grid")
        spec = GridSpec(**meta["spec"])
        result = _layout(project, spec, meta)
        result.status, result.runtime = meta["status"], meta["runtime"]
        if (result.status not in ("completed", "cancelled", "failed")
                or result.runtime.get("backend") != spec.backend
                or result.runtime.get("dtype") != "complex128"):
            raise ValueError("invalid grid status")
        modes, n = len(project.initial), len(result.points)
        result.differences = meta["differences"]
        if any(type(index) is not int or not 0 <= index < n for index in result.differences):
            raise ValueError("invalid replay difference index")
        if result.kind == "hold":
            result.hold_inputs = _complex(f, "hold_inputs", (n, modes))
        if meta["prepared"]:
            result.prepared = _complex(f, "prepared", (modes,))
        if meta["preparation"]:
            result.preparation = _load_run(f, "preparation", modes)
        if spec.storage != "light":
            fields = _complex(f, "fields", (n, modes))
        runs = {}
        hits = _sweep_times(spec)[1] if spec.mode == "scan" else None
        for start in range(0, n, _CHUNK):
            rows = _json(f, f"points_{start}")
            if len(rows) != min(n-start, _CHUNK):
                raise ValueError("grid record count mismatch")
            for i, row in enumerate(rows, start):
                point = result.points[i]
                _read_point(point, row)
                if point.status == "completed" and spec.storage != "light":
                    point.field = fields[i]
                if "run" in row:
                    key = row["run"]
                    offset = i % len(hits) if hits is not None else 0
                    if spec.storage != "full" or type(key) is not int or key != i-offset:
                        raise ValueError("invalid grid trajectory key")
                    if key == i:
                        runs[key] = _load_run(f, f"run_{i}", modes)
                    point.trajectory = runs[key]
                    if point.status == "completed":
                        sample = hits[offset] if hits is not None else -1
                        data = point.trajectory.amplitudes
                        if sample >= len(data) or not np.array_equal(point.field, data[sample]):
                            raise ValueError("grid field differs from the stored trajectory")
                elif spec.storage == "full" and point.status == "completed":
                    raise ValueError("missing trajectory")
        statuses = {p.status for p in result.points}
        overall = "failed" if "failed" in statuses else "cancelled" if "cancelled" in statuses else "completed"
        if overall != result.status:
            raise ValueError("grid status disagrees with point status")
        return result
