"""HDF5 formats 1 (SI), 2 (dimensionless), 3 (segmented) and 4 (pump paths)."""

import csv
from types import MappingProxyType

import h5py
import numpy as np

from .fourier import FFT_METHODS, fft_length
from .normalized import scales
from .observables import reference_frequencies, spectrum
from .output import new_file
from .project import MAX_JSON_BYTES, Project
from .solve import Trajectory


UNITS = {"mu": "1", "time": "s", "amplitudes": "sqrt(photon)", "initial": "sqrt(photon)",
         "reference_omega": "rad/s", "cold_omega": "rad/s", "project_json": "UTF-8"}
NORMALIZED_UNITS = {"mu": "1", "time": "T", "amplitudes": "internal_field",
                    "initial": "internal_field", "alpha": "1", "dint_normalized": "1",
                    "project_json": "UTF-8"}


def _units(project):
    units = UNITS if project.physical else NORMALIZED_UNITS
    if project.program is not None:
        return dict(mu="1", time=units["time"], initial=units["initial"],
                    amplitudes=units["amplitudes"], project_json="UTF-8",
                    final_field=units["amplitudes"], final_time=units["time"],
                    final_phase="rad", pump_detuning="rad/s" if project.physical else "alpha",
                    pump_power="X" if project.normalized else "W")
    if project.protocol is not None:
        units = dict(units, segment_index="1")
        if not project.physical:
            units["drive_x"] = "1"
    return units


def _axes(project, times):
    if project.program is not None:
        rate = 1. if project.physical else scales(project.model)[0]
        path = project.program
        return dict(mu=project.model.mu, initial=project.initial, time=times*rate,
                    pump_detuning=np.array([path.detuning(i, times)/rate
                                            for i in range(len(path.pumps))]),
                    pump_power=np.array([path.power(i, times) for i in range(len(path.pumps))]))
    if project.protocol is not None:
        models = [m for _, _, m in project.parts]
        common = dict(mu=project.model.mu, initial=project.initial,
                      segment_index=project.segment_indices(times))
        if project.physical:
            return dict(common, time=times, cold_omega=np.array([m.omega for m in models]),
                        reference_omega=np.array([reference_frequencies(m, m.detuning) for m in models]))
        rate, factor = scales(project.model)
        return dict(common, time=times*rate, alpha=np.array([m.detuning/rate for m in models]),
                    dint_normalized=np.array([m.dint/rate for m in models]),
                    drive_x=np.array([abs(m.drive*factor/rate)**2 for m in models]))
    if not project.physical:
        rate, _ = scales(project.model)
        return dict(mu=project.model.mu, initial=project.initial, time=times*rate,
                    alpha=np.array([project.detuning_at(t)/rate for t in times]),
                    dint_normalized=project.model.dint/rate)
    detuning = project.model.detuning
    if project.scan is not None:
        detuning = [project.detuning_at(t) for t in times]
    return dict(mu=project.model.mu, initial=project.initial, time=times,
                reference_omega=reference_frequencies(project.model, detuning),
                cold_omega=project.model.omega)


def _metadata(project):
    size = (fft_length(None, 2*project.model.mu.size - 1)
            if project.solver["nonlinear"] in FFT_METHODS and project.model.g0 else 0)
    metadata = dict(model="single-family-kerr-v1", frame="pump + mu*D1", fft_length=size,
                    fft_norm="backward" if size else "unused",
                    sampling="end at each sample" if project.solver["method"] == "RK4"
                    else "dense output", format_version=1)
    if project.normalized:
        metadata.update(pump_control="fixed_X")
    if not project.physical:
        rate, factor = scales(project.model)
        metadata.update(format_version=2, representation="dimensionless",
                        project_scale="internal_only", time_to_T=rate, amplitude_to_u=factor)
    if project.protocol is not None:
        metadata.update(format_version=3, segment_reference=project.protocol.reference,
                        segment_count=len(project.parts))
        if project.normalized:
            metadata["pump_control"] = "piecewise_X"
    if project.program is not None:
        metadata.update(format_version=4, frame="first laser grid + mu*D1",
                        sampling="fixed h; save every K" if project.sampling.step else "dense output")
        if project.normalized:
            metadata["pump_control"] = "paths_X"
    return metadata


def _run_inputs(project, result):
    if not result.runtime:
        raise ValueError("missing runtime information. Use Project.run()")
    return project.for_result(result)


def save_result(path, project, result):
    """Save exactly the valid prefix. Never replace an existing file."""
    project = _run_inputs(project, result)
    if not len(result.time) or len(result.time) != result.sample_count:
        raise ValueError("saving a replayable archive requires all recorded frames")
    with new_file(path) as temp:
        with h5py.File(temp, "w") as f:
            units = _units(project)
            f.attrs.update(_metadata(project))
            f.attrs.update(result.runtime)
            if project.postprocess_eta is not None:
                f.attrs["postprocess_eta"] = project.postprocess_eta
            f.attrs.update(dict(status=result.status, message=result.message,
                                samples=len(result.time), steps=result.steps,
                                h5py=h5py.__version__))
            suffix = "_s" if project.physical else "_internal"
            f.attrs["min_step"+suffix] = result.min_step
            f.attrs["max_step"+suffix] = result.max_step
            arrays = _axes(project, result.time)
            if project.program is not None:
                rate = 1. if project.physical else scales(project.model)[0]
                arrays.update(final_time=np.array([result.final_time*rate]),
                              final_field=result.final_field,
                              final_phase=np.array([project.program.angle(i, result.final_time)
                                                    for i in range(len(project.pumps))]))
            arrays.update(amplitudes=result.amplitudes,
                          project_json=np.frombuffer(result.project_json.encode(), dtype="u1"))
            for key, data in arrays.items():
                ds = f.create_dataset(key, data=data, fletcher32=True)
                ds.attrs["units"] = units[key]
        saved, replay = load_result(temp)
        if (saved.to_dict() != project.to_dict()
                or saved.postprocess_eta != project.postprocess_eta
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
        if not isinstance(meta.get("format_version"), np.integer) or meta["format_version"] not in (1, 2, 3, 4):
            raise ValueError("unsupported result version")
        text = _read(f, "project_json", None, "u1").tobytes().decode()
        project = Project.from_json(text)
        units = _units(project)
        if meta.get("dtype") != "complex128" or meta.get("backend") not in ("cpu", "cuda"):
            raise ValueError("unsupported dtype or backend")
        if set(f) != set(units):
            raise ValueError("missing or unknown result dataset")
        versions = ("pycme", "numpy", "scipy", "python", "device")
        device_fields = ("compute", "cuda_driver", "kernel")
        legacy = ("cuda_runtime", "cupy")
        if meta["backend"] == "cuda":
            versions += device_fields
            if "cuda_bindings" in meta:
                if any(key in meta for key in legacy):
                    raise ValueError("Conflicting CUDA driver and CuPy metadata")
                if "device_index" not in meta:
                    raise ValueError("Missing CUDA device index")
                versions += ("cuda_bindings",)
            else:
                versions += legacy
        elif any(key in meta for key in (*device_fields, *legacy, "cuda_bindings", "device_index")):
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
        suffix = "_s" if project.physical else "_internal"
        low, high = meta.get("min_step"+suffix), meta.get("max_step"+suffix)
        if (not isinstance(steps, np.integer) or steps < 0
                or not all(isinstance(h, np.floating) and np.isfinite(h) for h in (low, high))
                or not 0 <= low <= high or (steps and not low)
                or (not steps and (high or (status == "completed" and project.program is None)))):
            raise ValueError("invalid step statistics")
        if project.postprocess_eta is not None:
            raise ValueError("postprocess does not belong in the solver snapshot")
        if "postprocess_eta" in meta:
            project = project.with_analysis_eta(meta["postprocess_eta"])
        if not project.normalized and "pump_control" in meta:
            raise ValueError("pump_control conflicts with the physical project")
        if meta["backend"] == "cuda":
            from .cuda import validate
            from .cuda_plan import ARCHITECTURES
            validate(project)  # Reading a result never opens a device.
            if "device_index" in meta:
                if not isinstance(meta["device_index"], np.integer) or meta["device_index"] < 0:
                    raise ValueError("Invalid CUDA device index")
            if (meta["compute"] not in ARCHITECTURES or not meta["cuda_driver"].isdigit()
                    or ("cuda_runtime" in meta and not meta["cuda_runtime"].isdigit())
                    or len(meta["kernel"]) != 64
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
        time = project.time_s[:n]
        a = _read(f, "amplitudes", (n, project.model.mu.size), "c16", units["amplitudes"])
        for key, axis in _axes(project, time).items():
            if not np.array_equal(axis, _read(f, key, axis.shape, axis.dtype, units[key])):
                raise ValueError(f"inconsistent {key}")
        if not np.isfinite(a).all() or not np.array_equal(a[0], project.initial):
            raise ValueError("invalid amplitudes or initial state")
        runtime = {k: meta[k] for k in (*versions, "backend", "dtype")}
        if "device_index" in meta:
            runtime["device_index"] = int(meta["device_index"])
        runtime = MappingProxyType(runtime)
        end, final = float(time[-1]), a[-1]
        if project.program is not None:
            rate = 1. if project.physical else scales(project.model)[0]
            stored = _read(f, "final_time", (1,), "f8", units["time"])[0]
            grid = project.sampling
            if grid.step is not None:
                end = int(steps)*grid.step
                if (steps > grid.steps or (status == "completed" and steps != grid.steps)
                        or n != 1 + steps//grid.every or (steps and (low != grid.step or high != grid.step))):
                    raise ValueError("inconsistent fixed-step statistics")
            else:
                end = grid.finish if status == "completed" else stored/rate
            if not np.isfinite(end) or stored != end*rate or end < time[-1] or end > grid.finish:
                raise ValueError("inconsistent final time")
            final = _read(f, "final_field", project.model.mu.shape, "c16", units["final_field"])
            if not np.isfinite(final).all() or (end == time[-1] and not np.array_equal(a[-1], final)):
                raise ValueError("inconsistent terminal field")
            phases = [project.program.angle(i, end) for i in range(len(project.pumps))]
            saved = _read(f, "final_phase", (len(phases),), "f8", "rad")
            if not np.allclose(phases, saved, rtol=1e-14, atol=1e-14):
                raise ValueError("inconsistent terminal pump phases")
        return project, Trajectory(time, a, status, meta["message"], int(steps),
                                   float(low), float(high), project.to_json(), runtime, end, final)


def export_spectrum(path, project, result, index=-1):
    """Export one actual sample. Phase is undefined for dark modes."""
    project = _run_inputs(project, result)
    if index is None:
        state, time = result.final_field, result.final_time
    else:
        state, time = result.amplitudes[index], result.time[index]
    model = project.model_at(time)
    detuning = model.detuning if project.program is not None else project.detuning_at(time)
    with new_file(path) as temp:
        with temp.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            header = ("preset",) if project.preset else ()
            origin = (project.preset,) if project.preset else ()
            if result.runtime["backend"] == "cuda":
                header += ("backend", "device")
                origin += ("cuda", result.runtime["device"])
            if not project.physical:
                rate, factor = scales(model)
                x = (project.program.power(0, time) if project.program is not None
                     else abs(model.drive*factor/rate)**2)
                u = state*factor
                writer.writerow(("status", "T", "mu", "alpha", "X", "dint_normalized",
                                 "intensity_u", "phase_rad", "real_u", "imag_u", *header))
                for i, mu in enumerate(model.mu):
                    phase = "" if u[i] == 0 else np.angle(u[i])
                    writer.writerow((result.status, time*rate, mu, detuning/rate, x,
                                     model.dint[i]/rate, abs(u[i])**2, phase,
                                     u[i].real, u[i].imag, *origin))
                return
            spec = spectrum(model, state, detuning=detuning)
            writer.writerow(("status", "time_s", "mu", "reference_rad_s", "cold_rad_s",
                             "photons", "phase_rad", "real_sqrt_photon", "imag_sqrt_photon", *header))
            for i, mu in enumerate(model.mu):
                phase = "" if spec.phase.mask[i] else spec.phase[i]
                writer.writerow((result.status, time, mu, spec.reference_omega[i],
                                 spec.cold_omega[i], spec.photons[i], phase,
                                 state[i].real, state[i].imag, *origin))
