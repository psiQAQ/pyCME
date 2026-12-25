"""HDF5 format 1 for small CPU and CUDA runs. All fields use physical SI units."""

import csv
from types import MappingProxyType

import h5py
import numpy as np

from .fourier import FFT_METHODS, fft_length
from .observables import reference_frequencies, spectrum
from .output import new_file
from .project import MAX_JSON_BYTES, Project
from .solve import Trajectory


UNITS = {"mu": "1", "time": "s", "amplitudes": "sqrt(photon)", "initial": "sqrt(photon)",
         "reference_omega": "rad/s", "cold_omega": "rad/s", "project_json": "UTF-8"}


def _axes(project, times):
    detuning = project.model.detuning
    if project.scan is not None:
        detuning = [project.detuning_at(t) for t in times]
    return dict(mu=project.model.mu, initial=project.initial,
                reference_omega=reference_frequencies(project.model, detuning),
                cold_omega=project.model.omega)


def _metadata(project):
    size = (fft_length(None, 2*project.model.mu.size - 1)
            if project.solver["nonlinear"] in FFT_METHODS and project.model.g0 else 0)
    return dict(model="single-family-kerr-v1", frame="pump + mu*D1", fft_length=size,
                fft_norm="backward" if size else "unused",
                sampling="end at each sample" if project.solver["method"] == "RK4"
                else "dense output", format_version=1)


def _check_origin(project, result):
    if result.project_json != project.to_json() or not result.runtime:
        raise ValueError("result does not belong to this project. Use Project.run()")


def save_result(path, project, result):
    """Save exactly the valid prefix. Never replace an existing file."""
    _check_origin(project, result)
    with new_file(path) as temp:
        with h5py.File(temp, "w") as f:
            f.attrs.update(_metadata(project))
            f.attrs.update(result.runtime)
            f.attrs.update(dict(status=result.status, message=result.message,
                                samples=len(result.time), steps=result.steps,
                                min_step_s=result.min_step, max_step_s=result.max_step,
                                h5py=h5py.__version__))
            arrays = _axes(project, result.time)
            arrays.update(time=result.time, amplitudes=result.amplitudes,
                          project_json=np.frombuffer(result.project_json.encode(), dtype="u1"))
            for key, data in arrays.items():
                ds = f.create_dataset(key, data=data, fletcher32=True)
                ds.attrs["units"] = UNITS[key]
        saved, replay = load_result(temp)
        if (saved.to_dict() != project.to_dict()
                or not np.array_equal(replay.amplitudes, result.amplitudes)):
            raise ValueError("result verification failed")


def _read(f, key, shape, dtype, units=None):
    if not isinstance(f.get(key, getlink=True), h5py.HardLink):
        raise ValueError(f"missing or linked dataset: {key}")
    ds = f[key]
    if (not isinstance(ds, h5py.Dataset) or ds.is_virtual or ds.external
            or ds.attrs.get("units") != (units or UNITS[key]) or ds.dtype != np.dtype(dtype)):
        raise ValueError(f"invalid dataset or units: {key}")
    if shape is None:
        if ds.ndim != 1 or not 0 < ds.size <= MAX_JSON_BYTES:
            raise ValueError("invalid project size")
    elif ds.shape != shape:
        raise ValueError(f"invalid shape: {key}")
    return ds[...]


def load_result(path):
    """Read and check state layout, axes and status before exposing the data."""
    with h5py.File(path, "r") as f:
        meta = f.attrs
        if not isinstance(meta.get("format_version"), np.integer) or meta["format_version"] != 1:
            raise ValueError("unsupported result version")
        if meta.get("dtype") != "complex128" or meta.get("backend") not in ("cpu", "cuda"):
            raise ValueError("unsupported dtype or backend")
        if set(f) != set(UNITS):
            raise ValueError("missing or unknown result dataset")
        versions = ("pycme", "numpy", "scipy", "python", "device")
        device_fields = ("compute", "cuda_driver", "cuda_runtime", "cupy", "kernel")
        if meta["backend"] == "cuda":
            versions += device_fields
        elif any(key in meta for key in device_fields):
            raise ValueError("CUDA provenance conflicts with CPU backend")
        for key in (*versions, "h5py"):
            if not isinstance(meta.get(key), str) or not meta[key]:
                raise ValueError(f"invalid runtime field: {key}")
        if not isinstance(meta.get("message"), str):
            raise ValueError("invalid message")
        status = meta.get("status")
        if status not in ("completed", "cancelled", "failed"):
            raise ValueError("invalid status")
        if status == "failed" and not meta["message"]:
            raise ValueError("missing failure message")
        steps = meta.get("steps")
        low, high = meta.get("min_step_s"), meta.get("max_step_s")
        if (not isinstance(steps, np.integer) or steps < 0
                or not all(isinstance(h, np.floating) and np.isfinite(h) for h in (low, high))
                or not 0 <= low <= high or (steps and not low)
                or (not steps and (high or status == "completed"))):
            raise ValueError("invalid step statistics")
        text = _read(f, "project_json", None, "u1").tobytes().decode()
        project = Project.from_json(text)
        if meta["backend"] == "cuda":
            from .cuda import validate
            validate(project)  # Does not import CuPy or open a device.
            if (meta["compute"] != "sm_89" or not meta["cuda_driver"].isdigit()
                    or not meta["cuda_runtime"].isdigit() or len(meta["kernel"]) != 64
                    or not set(meta["kernel"]) <= set("0123456789abcdef")):
                raise ValueError("Invalid CUDA runtime metadata")
        for key, expected in _metadata(project).items():
            if meta.get(key) != expected:
                raise ValueError(f"invalid metadata: {key}")
        n = meta.get("samples")
        if not isinstance(n, np.integer) or not 1 <= n <= len(project.time_s):
            raise ValueError("invalid sample count")
        if status == "completed" and n != len(project.time_s):
            raise ValueError("incomplete time grid")
        if project.solver["method"] == "RK4" and steps < int(n) - 1:
            raise ValueError("too few RK4 steps to reach the stored samples")
        time = _read(f, "time", (n,), "f8")
        a = _read(f, "amplitudes", (n, project.model.mu.size), "c16")
        if not np.array_equal(time, project.time_s[:n]):
            raise ValueError("inconsistent output time")
        for key, axis in _axes(project, time).items():
            if not np.array_equal(axis, _read(f, key, axis.shape, axis.dtype)):
                raise ValueError(f"inconsistent {key}")
        if not np.isfinite(a).all() or not np.array_equal(a[0], project.initial):
            raise ValueError("invalid amplitudes or initial state")
        runtime = MappingProxyType({k: meta[k] for k in (*versions, "backend", "dtype")})
        return project, Trajectory(time, a, status, meta["message"], int(steps),
                                   float(low), float(high), project.to_json(), runtime)


def export_spectrum(path, project, result, index=-1):
    """Export one actual sample. Phase is undefined for dark modes."""
    _check_origin(project, result)
    state = result.amplitudes[index]
    spec = spectrum(project.model, state, detuning=project.detuning_at(result.time[index]))
    with new_file(path) as temp:
        with temp.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            header = ("preset",) if project.preset else ()
            origin = (project.preset,) if project.preset else ()
            if result.runtime["backend"] == "cuda":
                header += ("backend", "device")
                origin += ("cuda", result.runtime["device"])
            writer.writerow(("status", "time_s", "mu", "reference_rad_s", "cold_rad_s",
                             "photons", "phase_rad", "real_sqrt_photon", "imag_sqrt_photon", *header))
            for i, mu in enumerate(project.model.mu):
                phase = "" if spec.phase.mask[i] else spec.phase[i]
                writer.writerow((result.status, result.time[index], mu, spec.reference_omega[i],
                                 spec.cold_omega[i], spec.photons[i], phase,
                                 state[i].real, state[i].imag, *origin))
