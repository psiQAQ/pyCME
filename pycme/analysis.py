"""Postprocessing of existing modal fields. No GUI, device or solver calls."""
import csv
from dataclasses import asdict, dataclass
import hashlib
import json
import math

import numpy as np
from scipy.constants import hbar
from scipy.fft import ifft

from .dynamics import make_rhs, rhs
from .fourier import fft_length
from .jsonio import check_keys, load_json
from .normalized import scales
from .observables import coherent_input, reference_frequencies, relative_output, through_port, through_power
from .oscillations import (Oscillation, Rotation, band_phase, oscillation, slow_spectrum,
                           track_rotation, uniform)
from .output import new_file
from .patterns import pattern_metrics
from .radiation import dispersion_roots, measure, pulse_shape, theory
from .solve import Trajectory
from .units import numeric_array, scalar


@dataclass
class Analysis:
    """Plain JSON readings and separate sampled traces on their native axes."""
    selection: dict
    metrics: dict
    traces: dict
    spectra: dict
    source: str

    def record(self):
        return dict(format="pycme-analysis", version=1, source=self.source,
                    selection=self.selection, metrics=self.metrics)

    def save(self, path):
        """Keep interpretation separate from the original, immutable field data."""
        with new_file(path) as temp:
            temp.write_text(json.dumps(self.record(), allow_nan=False, ensure_ascii=False,
                                       indent=2), encoding="utf-8")

    def export_csv(self, path):
        """Long-form readings and sampled curves, including units and input ranges."""
        with new_file(path) as temp, temp.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["section", "name", "coordinate", "coordinate_unit",
                             "value", "unit", "valid", "reason"])
            _write_rows(writer, self)


def default_range(project, time):
    """Inclusive output indices. Stay inside the last hold when possible."""
    last = len(time)-1
    if last < 1:
        return 0, 0
    if project.program is not None:
        begin = project.program.steady_since(float(time[-1]))
        if begin >= time[-1]:
            return 0, last
    else:
        start = project.model_at(float(time[-1]))
        begin = project.time_s[next(a for a, _, m in project.parts if m is start)]
    if project.scan is not None:
        if project.scan.stop_s >= time[-1]:
            return 0, last
        begin = project.scan.stop_s
    fraction = 1/3 if (project.preset or "").startswith("E09-lucas") else .5
    cutoff = begin + fraction*(time[-1]-begin)
    return min(last, int(np.searchsorted(time, cutoff-16*np.spacing(abs(cutoff))))), last


def _indices(project, times, first, last, frame):
    n = len(times)
    if first is None:
        first = default_range(project, times)[0]
    if last is None:
        last = n-1
    if frame is None or frame == "highest":
        frame = last
    if not all(type(i) is int for i in (first, last, frame)) or not 0 <= first <= last < n:
        raise ValueError("expected ordered inclusive sample indices")
    if frame == -1:
        frame = n-1
    if not 0 <= frame < n:
        raise ValueError("frame outside the available trajectory")
    return first, last, frame


def _bands(mu, bands):
    if bands is None:
        r = min(5, int(mu[-1]), -int(mu[0]))
        return ((-r, -1), (1, r)) if r else ()
    if not isinstance(bands, (list, tuple)) or len(bands) not in (0, 2):
        raise ValueError("expected two inclusive mode bands")
    for band in bands:
        if (not isinstance(band, (list, tuple)) or len(band) != 2 or
                not all(type(i) is int for i in band) or not mu[0] <= band[0] <= band[1] <= mu[-1]):
            raise ValueError("invalid band or mode outside the physical window")
    return tuple(map(tuple, bands))


def _intensity_blocks(mu, field, size, cancelled):
    """Reconstruct the whole periodic ring in bounded batches."""
    rows = max(1, 262144//size)
    bins = mu % size
    for i in range(0, len(field), rows):
        if cancelled and cancelled():
            raise InterruptedError("analysis cancelled")
        block = field[i:i+rows]
        grid = np.zeros((len(block), size), dtype=np.complex128)
        grid[:, bins] = block
        yield i, abs(ifft(grid, axis=1, norm="forward", overwrite_x=True))**2


def _peak_trace(mu, field, size, cancelled):
    heights = np.empty(len(field))
    angles = np.empty(len(field))
    for i, intensity in _intensity_blocks(mu, field, size, cancelled):
        rows = len(intensity)
        peak = intensity.argmax(axis=1)
        heights[i:i+rows] = intensity[np.arange(rows), peak]
        angles[i:i+rows] = peak*(math.tau/size)
    return heights, angles


def _common_period(peak, comb):
    if peak is None or comb is None:
        return None
    small, large = sorted((peak, comb))
    multiple = round(large/small)
    if multiple in (1, 2, 3) and abs(large/(multiple*small)-1) <= .05:
        return comb if multiple == 1 else large
    return None


def _temporal(traces, field, angles, held, complete):
    time = traces["time"]
    spectra = {}
    peak = comb = Oscillation(reason="single_frame")
    rotation = Rotation()
    reason = ""
    if len(time) > 1:
        rotation = track_rotation(time, field, angles)
        if rotation.angle is not None:
            traces["angle"] = rotation.angle
        if rotation.peak_angle is not None:
            traces["peak_angle"] = rotation.peak_angle
        if len(time) >= 4 and uniform(time):
            for key in ("peak", "comb", "band_a", "band_b"):
                if key in traces:
                    spectra["frequency"], spectra[key] = slow_spectrum(time, traces[key])
        peak, comb = (oscillation(time, traces[k]) for k in ("peak", "comb"))
        if not held:
            reason = "changing_drive"
        elif not complete:
            reason = "incomplete"
    period = None if reason else _common_period(peak.period, comb.period)
    phase = correlation = None
    if period and "band_b" in traces:
        phase, correlation = band_phase(time, traces["band_a"], traces["band_b"], 1/period)
    average = float(traces["comb"].mean())
    return dict(period=period, frequency=1/period if period else None,
                resolution=float(spectra["frequency"][1]) if spectra else None,
                reason=reason or ("" if period else peak.reason or comb.reason or "inconsistent"),
                peak=asdict(peak), comb=asdict(comb), phase_rad=phase, correlation=correlation,
                comb_span=float(np.ptp(traces["comb"])/average) if average else None,
                speed=rotation.speed, peak_speed=rotation.peak_speed, residual=rotation.residual,
                peak_residual=rotation.peak_residual), spectra


@np.errstate(over="raise", invalid="raise", divide="raise")
def analyze(project, result, *, first=None, last=None, frame=None, bands=None,
            include_pump=False, size=None, threshold_db=-30., order=None,
            main_radius=None, far_window=None, cancelled=None):
    """Analyze an inclusive range of stored frames. Frame and range are independent.

    Spectral phases refer to power oscillations at a common resolved frequency.
    T = κt/2 is used whenever normalization is available, otherwise seconds.
    """
    if result.project_json is not None:
        project = project.for_result(result)
    times = numeric_array(result.time, "time")
    states = numeric_array(result.amplitudes, "amplitudes")
    model = project.model
    mu = model.mu
    if (times.ndim != 1 or not len(times) or not np.isrealobj(times) or
            states.shape != (len(times), len(mu)) or not np.isfinite(times).all()
            or not np.isfinite(states).all() or np.any(np.diff(times) <= 0)
            or times[0] < project.time_s[0] or times[-1] > project.time_s[-1]):
        raise ValueError("expected finite fields and increasing times within the project")
    highest = frame == "highest"
    first, last, frame = _indices(project, times, first, last, frame)
    t = times[first:last+1]
    field = states[first:last+1]
    bands = _bands(mu, bands)
    if type(include_pump) is not bool:
        raise ValueError("include_pump must be boolean")
    size = max(4096, len(mu)) if size is None else fft_length(size, len(mu))
    if size > 262144:
        raise ValueError("fast-time analysis limited to 262144 samples")
    scaled = model.g0 > 0 and model.kappa[model.reference_index] > 0
    rate, factor = scales(model) if scaled else (1., 1.)
    power = (abs(field)*factor)**2
    peak, angles = _peak_trace(mu, field, size, cancelled)
    side = np.ones(len(mu), dtype=bool)
    side[list(project.program.active) if project.program else [model.pump_index]] = False
    traces = dict(time=t*rate, comb=power[:, side].sum(axis=1),
                  peak=peak*factor**2, total=power.sum(axis=1))
    for name, (lo, hi) in zip(("band_a", "band_b"), bands):
        keep = (mu >= lo) & (mu <= hi)
        if not include_pump:
            keep &= side
        traces[name] = power[:, keep].sum(axis=1)
    if project.program is not None:
        start = project.program.steady_since(float(t[-1]))
        held = t[0] + 4*np.spacing(t[0]) >= start
    else:
        held = project.model_at(t[0]) is project.model_at(t[-1])
    if project.scan is not None:
        start = project.detuning_at(t[0])
        held = (held and start == project.detuning_at(t[-1])
                and all(delta == start for point, delta in project.scan.points(project.model.detuning)
                        if t[0] < point < t[-1]))
    metrics, spectra = _temporal(traces, field, angles, held, result.status == "completed")
    if highest:
        ratios = np.divide(traces["peak"], traces["total"], out=np.zeros(len(t)),
                           where=traces["total"] > 0)
        frame = first+int(np.argmax(ratios))
    herr = project.scan is not None and (project.preset or "").startswith("E12-")
    if far_window is None:
        far_window = (55, 80) if herr else (360, 440)
    if main_radius is None:
        main_radius = 30 if herr else 80
    threshold_db = scalar(threshold_db, "threshold_db")
    if order is None and (project.preset or "").startswith("E10-"):
        order = 8
    if order == 8 and len(t) > 1 and result.status != "sparse":
        # Fixed probes at jπ/4. They do not follow displaced peaks or rephase the field.
        basis = np.exp(1j*mu[:, None]*(math.tau*np.arange(8)/8))
        local = abs((field @ basis)*factor)**2
        traces["even"] = local[:, ::2].mean(axis=1)
        traces["odd"] = local[:, 1::2].mean(axis=1)
    if result.status == "sparse":
        metrics.update(speed=None, peak_speed=None, speed_z=None, residual=None, peak_residual=None,
                       reason="sparse", frequency=None, period=None, resolution=None,
                       peak=asdict(Oscillation(reason="sparse")), comb=asdict(Oscillation(reason="sparse")))
        for key in ("angle", "peak_angle"):
            traces.pop(key, None)
        spectra.clear()
    metrics.update(_frame_metrics(project, states[frame], times[frame], size, order,
                                  threshold_db, main_radius, far_window))
    if metrics["b"] and metrics["speed"] is not None:
        metrics["speed_z"] = metrics["speed"]/math.sqrt(2*metrics["b"])
    if project.physical and scaled:
        metrics["frequency_hz"] = metrics["frequency"]*rate if metrics["frequency"] else None
    metrics.update(time_unit="T" if scaled else "s", intensity_unit="1" if scaled else "photons",
                   start=float(t[0]*rate), stop=float(t[-1]*rate), frame_time=float(times[frame]*rate),
                   status=result.status, preset=project.preset, modes=len(mu),
                   eta=project.postprocess_eta, field_complete=result.status == "completed")
    selection = dict(first=first, last=last, frame=frame, bands=bands,
                     include_pump=include_pump, size=size, threshold_db=threshold_db,
                     order=order, main_radius=main_radius, far_window=tuple(far_window))
    return Analysis(selection, metrics, traces, spectra, trajectory_identity(project, result))


def _frame_metrics(project, state, time, size, order, threshold, radius, window):
    model = project.model_at(time)
    shape = pattern_metrics(model.mu, state, order=order, size=size, threshold_db=threshold)
    radiation = measure(model, state, main_radius=radius, window=window)
    metrics = dict(pattern=asdict(shape), spectrum=asdict(radiation), roots=dispersion_roots(model),
                   **pulse_shape(model, state, size=size), gvd_zero=None, prediction=None, speed_z=None,
                   alpha=None, x=None, b=None, r=None)
    # A candidate needs support from both real space and the modal lattice.
    metric_order = shape.spacing
    if (not metric_order or shape.peak_count != metric_order or
            shape.strongest_pair != metric_order or
            max(abs(gap-1/metric_order) for gap in shape.gaps) > max(2/size, .05/metric_order)):
        metric_order = None
    metrics["pattern_order"] = metric_order
    if model.g0 > 0 and model.kappa[model.reference_index] > 0:
        rate, factor = scales(model)
        alpha = float(project.detuning_at(time)/rate)
        if project.program is not None:
            intensity = float(coherent_input(project, time, normalized=True))
            f = math.sqrt(intensity)
        else:
            f = float(abs(model.drive)*factor/rate)
            if project.scan is not None and not project.normalized:
                f *= math.sqrt(model.pump_omega()/model.pump_omega(project.detuning_at(time)))
        metrics.update(alpha=alpha, x=f**2)
        if model.d2 and model.d2 > 0 and not (model.d4 or model.d5):
            b, r = float(model.d2/(2*rate)), float((model.d3 or 0.)/model.d2)
            metrics.update(b=b, r=r, gvd_zero=-1/r if r else None)
            if (alpha > 0 and f and project.scan is None and project.protocol is None
                    and (project.program is None or (len(project.pumps) == 1
                         and project.pumps[0].mu == 0 and not project.program.shifts
                         and project.program.steady_since(time) == 0))
                    and np.all(model.kappa == 2*rate)):
                metrics["prediction"] = asdict(theory(alpha, b, r, f))
    metrics.update(internal=shape.comb_fraction if np.any(state) else None,
                   external=None, residual_pump=None, balance=None, port_reason="",
                   storage=None, loss=None, port_residual=None)
    if project.program is not None:
        return _path_balance(project, state, time, metrics)
    if project.physical:
        incident = project.power_at(time)
        if not incident:
            metrics["port_reason"] = "no_pump"
            return metrics
        out = through_power(project, np.array([time]), state[None, :])
        external = float(out.comb[0]/incident)
        detuning = project.detuning_at(time)
        pump = through_port(model, state, detuning=detuning)[model.pump_index]
        pump_out = float(abs(pump)**2*hbar*model.pump_omega(detuning)/incident)
        # Instantaneous balance on the same reference grid used by through_power.
        # The grid is held fixed while evaluating the photon-number derivatives.
        weight = hbar*reference_frequencies(model, detuning)/incident
        derivative = rhs(time, state, model, scan=project.scan, nonlinear="fft-split")
        storage = float(2*np.vdot(weight*state, derivative).real)
        loss = float(np.dot(weight*model.kappa0, abs(state)**2))
    else:
        eta = project.postprocess_eta
        if eta is None or not model.drive:
            metrics["port_reason"] = "missing_eta" if eta is None else "no_pump"
            return metrics
        if not (np.all(model.kappa == model.kappa[0]) and np.all(model.kappa_ex == model.kappa_ex[0])):
            metrics["port_reason"] = "nonuniform_loss"
            return metrics
        out = relative_output(project, state[None, :], eta, times=np.array([time]))
        external = float(out.comb[0])
        rate, factor = scales(model)
        pump_out = float(abs(1-2*eta*rate*state[model.pump_index]/model.drive)**2)
        # Power in the ideal bus can exceed input transiently. Check against
        # dU/dT from the full RHS, independently of the coherent output sum.
        derivative = rhs(time, state, model, scan=project.scan, nonlinear="fft-split")
        energy = float(np.vdot(state, state).real*factor**2)
        change = float(2*np.vdot(state, derivative).real*factor**2/rate)
        storage = 2*eta*change/metrics["x"]
        loss = 4*eta*(1-eta)*energy/metrics["x"]
    metrics.update(storage=storage, loss=loss, port_residual=1-external-pump_out-storage-loss,
                   external=external, residual_pump=pump_out, balance=1-external-pump_out)
    return metrics


def _path_balance(project, state, time, metrics):
    """One instantaneous moving grid for incident, output, storage and loss."""
    from .traces import Quantity, read_curves

    model, path = project.model, project.program
    pumped = np.zeros(len(state), bool)
    pumped[list(path.active)] = True
    photons = np.abs(state)**2
    if np.any(photons):
        metrics["internal"] = float(photons[~pumped].sum()/photons.sum())
        metrics["pattern"]["comb_fraction"] = metrics["internal"]
    normalized = not project.physical
    if normalized:
        eta = project.postprocess_eta
        if eta is None:
            metrics["port_reason"] = "missing_eta"
            return metrics
        if not (np.all(model.kappa == model.kappa[0]) and np.all(model.kappa_ex == model.kappa_ex[0])):
            metrics["port_reason"] = "nonuniform_loss"
            return metrics
        incident = metrics["x"]
    else:
        incident = float(coherent_input(project, time, normalized=False))
    if not incident:
        metrics["port_reason"] = "no_pump"
        return metrics

    side, pumps = Quantity("through_comb"), Quantity("through_pump")
    out = read_curves(project, [time], state[None, :], [side, pumps], normalized=normalized)
    external = float(out[side][0]/incident)
    residual = float(out[pumps][0]/incident)
    derivative = make_rhs(model, "fft-split", program=path)(time, state)
    if normalized:
        rate, factor = scales(model)
        weight = 2*eta*factor**2/(rate*incident)
        loss = float((1-eta)*2*rate*weight*photons.sum())
    else:
        weight = hbar*reference_frequencies(model, path.grid(0, time))/incident
        loss = float(np.dot(weight*model.kappa0, photons))
    storage = float(2*np.vdot(weight*state, derivative).real)
    metrics.update(storage=storage, loss=loss, port_residual=1-external-residual-storage-loss,
                   external=external, residual_pump=residual, balance=1-external-residual)
    return metrics


def analyze_frame(project, state, time, **options):
    """A grid point may have only a final field. It carries no temporal evidence."""
    result = Trajectory(np.asarray([time]), np.asarray(state)[None, :], "snapshot")
    return analyze(project, result, **options)


def trajectory_identity(project, result):
    """Bind a sidecar to the full time grid, fields, completion and port settings."""
    digest = hashlib.sha256(project.to_json(include_analysis=True).encode())
    digest.update(result.status.encode())
    digest.update(np.ascontiguousarray(result.time, dtype="<f8"))
    digest.update(np.ascontiguousarray(result.amplitudes, dtype="<c16"))
    return digest.hexdigest()


def replay_analysis(project, result, path):
    """Recompute the recorded selection. Never rely on readings in a supplied file."""
    data = load_json(path)
    check_keys(data, "analysis", ("format", "version", "selection", "source", "metrics"))
    if (data["format"] != "pycme-analysis" or type(data["version"]) is not int or
            data["version"] != 1):
        raise ValueError("expected pycme-analysis version 1")
    check_keys(data["selection"], "selection", ("first", "last", "frame", "bands", "include_pump",
                                               "size", "threshold_db", "order", "main_radius", "far_window"))
    analysis = analyze(project, result, **data["selection"])
    if data["source"] != analysis.source:
        raise ValueError("analysis refers to different input data or port settings")
    return analysis


def flatten(data, prefix=""):
    for key, item in data.items():
        name = prefix + key
        if isinstance(item, dict):
            yield from flatten(item, name+".")
        elif isinstance(item, (list, tuple)):
            yield name, json.dumps(item, allow_nan=False, ensure_ascii=False)
        else:
            yield name, item


def reading_unit(name, time="T"):
    suffix = name.split(".")[-1]
    if suffix in ("start", "stop", "frame_time", "period", "jitter"):
        return time
    if suffix in ("frequency", "resolution"):
        return "1/"+time
    if suffix in ("angle", "peak_angle", "phase_rad", "wing_phase_rad", "residual", "peak_residual", "fwhm_rad"):
        return "rad"
    if suffix in ("speed", "peak_speed"):
        return "rad/"+time
    if suffix == "speed_z":
        return "1/T"
    if suffix == "gaps":
        return "turn"
    if suffix == "threshold_db":
        return "dB"
    if suffix == "frequency_hz":
        return "Hz"
    if suffix in ("power", "main_power", "background"):
        return "photons"
    if suffix in ("main_mu", "main_interp", "moment", "mu", "root", "center", "width",
                  "roots", "recoil", "gvd_zero", "spacing", "strongest_pair", "far_window"):
        return "mode"
    return "1"


def _write_rows(writer, analysis):
    m = analysis.metrics
    time = m["time_unit"]
    for section, entries in (("selection", analysis.selection), ("metrics", m)):
        for name, value in flatten(entries):
            reason = ""
            if value is None:
                if name in ("external", "residual_pump", "balance"):
                    reason = m["port_reason"]
                else:
                    reason = (m["reason"] if name in ("period", "frequency", "phase_rad", "correlation")
                              else "") or "unresolved"
            writer.writerow([section, name, "", "", value, reading_unit(name, time),
                             value is not None, reason])
    for section, values, axis in (("trace", analysis.traces, "time"),
                                  ("spectrum", analysis.spectra, "frequency")):
        for name, samples in values.items():
            if name == axis:
                continue
            unit = "rad" if name in ("angle", "peak_angle") else m["intensity_unit"]
            for x, y in zip(values[axis], samples, strict=True):
                writer.writerow([section, name, x, time if axis == "time" else "1/"+time,
                                 y, unit, True, ""])
