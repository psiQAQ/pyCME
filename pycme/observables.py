"""Modal observations in the pump's reference frame, for a sample or a trajectory."""

from dataclasses import dataclass, field

import numpy as np
from scipy.constants import hbar

from .fourier import reconstruct
from .model import complex_state
from .normalized import scales
from .units import analysis_eta, numeric_array


@dataclass(frozen=True, eq=False)
class Spectrum:
    photons: np.ndarray
    phase: np.ma.MaskedArray
    reference_omega: np.ndarray
    cold_omega: np.ndarray
    _magnitude: np.ndarray | None = field(default=None, repr=False)

    @property
    def db(self):
        """Decibels relative to one photon. Exactly dark bins have no finite dB."""
        # A nonzero tail can be smaller than sqrt(the least positive float).
        magnitude = self._magnitude if self._magnitude is not None else np.sqrt(self.photons)
        nonzero = magnitude > 0
        values = np.zeros_like(magnitude)
        np.log10(magnitude, out=values, where=nonzero)
        return np.ma.array(20*values, mask=~nonzero)


def reference_frequencies(model, detuning):
    """Reference grid in rad/s, static [mode] or scanned [time, mode]."""
    if isinstance(detuning, list):
        omega = np.array([model.pump_omega(value) for value in detuning])[:, None]
    else:
        omega = model.pump_omega(detuning)
    return omega + model.d1 * model.mu


def spectrum(model, amplitudes, *, detuning=None):
    """Intracavity photon counts, phase (rad) and frequency axes (rad/s)."""
    a = complex_state(amplitudes, model.mu.size)
    reference = model.pump_omega(detuning) + model.d1 * model.mu
    phase = np.ma.array(np.angle(a), mask=(a == 0))
    with np.errstate(over="raise", invalid="raise"):
        magnitude = np.abs(a)
        return Spectrum(magnitude**2, phase, reference, model.omega, magnitude)


def spectrum_readout(model, spec, *, normalized=False, scale="db", relative=False,
                     threshold=None, pump_index=None):
    """Intensity and phase in turns, referenced to the first drive's cavity mode."""
    pump = model.pump_index if pump_index is None else pump_index
    factor = scales(model)[1] if normalized else 1.
    db = spec.db
    if scale == "linear":
        intensity = np.ma.array(spec.photons * factor**2)
    elif scale == "db":
        intensity = db + 20*np.log10(factor)
    elif scale in ("pump", "peak"):
        reference = db[pump] if scale == "pump" else db.max()
        intensity = db - reference
    else:
        raise ValueError("unknown spectrum scale")

    turns = spec.phase / (2*np.pi)
    if relative:
        turns = (turns - turns[pump] + .5) % 1 - .5
    if threshold is not None:
        if not np.isfinite(threshold) or threshold > 0:
            raise ValueError("phase threshold must be finite and nonpositive")
        turns = np.ma.masked_where(db - db.max() < threshold, turns)
    return intensity, turns


def through_port(model, amplitudes, *, detuning=None):
    """Return modal amplitudes in sqrt(photons/s), including the incident pump."""
    a = complex_state(amplitudes, model.mu.size)
    incident = model.incident_at(model.detuning if detuning is None else detuning)
    return _through_fields(model, a, incident)


def _through_fields(model, amplitudes, incident):
    with np.errstate(over="raise", invalid="raise"):
        out = -np.sqrt(model.kappa_ex) * amplitudes
        out[..., model.pump_index] += incident
        return out


def _field_array(model, amplitudes):
    state = numeric_array(amplitudes, "amplitudes")
    if (state.ndim not in (1, 2) or state.shape[-1] != model.mu.size
            or state.dtype.kind not in "iufc" or not np.isfinite(state).all()):
        raise ValueError("expected a finite field with one column per retained mode")
    return np.asarray(state, dtype=np.complex128)


@np.errstate(over="raise", invalid="raise")
def cavity_energy(model, amplitudes):
    """Energy in J of the populated cold modes, weighted by hbar*omega_mu."""
    photons = np.abs(_field_array(model, amplitudes))**2
    return np.sum(photons * (hbar * model.omega), axis=-1)


@dataclass(frozen=True, eq=False)
class ModalTotals:
    """All modes and all except μ=0, on the same slow-time samples."""

    total: np.ndarray
    comb: np.ndarray


def _sum_modes(values, pump):
    # Subtraction from the total would discard weak sidebands of a bright pump.
    comb = values[..., :pump].sum(axis=-1) + values[..., pump+1:].sum(axis=-1)
    return ModalTotals(values.sum(axis=-1), comb)


@np.errstate(over="raise", invalid="raise")
def circulating_power(model, amplitudes):
    """Mean circulating watts using cold-mode energies and a single round-trip time."""
    photons = np.abs(_field_array(model, amplitudes))**2
    photons *= hbar * model.omega * (model.d1/(2*np.pi))
    return _sum_modes(photons, model.pump_index)


def _trace(project, times, amplitudes, measure):
    """Evaluate a whole trace with per-segment coefficients, even for reordered samples."""
    field = _field_array(project.model, amplitudes)
    t = numeric_array(times, "times")
    if (field.ndim != 2 or t.shape != (len(field),) or t.dtype.kind not in "iuf"
            or not np.isfinite(t).all()):
        raise ValueError("expected one time per modal field")
    if project.protocol is None:
        return measure(project.model, t, field)
    index = project.segment_indices(t)
    total, comb = np.empty(len(t)), np.empty(len(t))
    for i, (_, _, model) in enumerate(project.parts):
        selected = index == i
        if np.any(selected):
            values = measure(model, t[selected], field[selected])
            total[selected], comb[selected] = values.total, values.comb
    return ModalTotals(total, comb)


def circulating_trace(project, times, amplitudes):
    """Intracavity watts using each sample's effective cold-mode energies."""
    if not project.physical:
        raise ValueError("circulating watts require a calibrated device")
    if project.program is not None:
        return _path_totals(project, times, amplitudes, "cavity")
    return _trace(project, times, amplitudes, lambda m, t, a: circulating_power(m, a))


def _path_totals(project, times, amplitudes, source, *, normalized=False, eta=None):
    from .traces import Quantity, read_curves
    names = (Quantity(source+"_total"), Quantity(source+"_comb"))
    curves = read_curves(project, times, amplitudes, names, normalized=normalized, eta=eta)
    return ModalTotals(*(curves[q] for q in names))


@np.errstate(over="raise", invalid="raise")
def through_power(project, times, amplitudes):
    """Through-port watts on the reference grid ωp(t) + μ D1, not instantaneous frequencies."""
    if not project.physical:
        raise ValueError("through power requires a calibrated device")
    if project.program is not None:
        return _path_totals(project, times, amplitudes, "through")
    return _trace(project, times, amplitudes, lambda m, t, a: _through_watts(project, m, t, a))


def _through_watts(project, model, t, field):
    total, comb = np.empty(len(t)), np.empty(len(t))
    # Bound the temporary field and frequency matrices, including on wide windows.
    rows = max(1, 131072 // model.mu.size)
    for start in range(0, len(t), rows):
        block = slice(start, start+rows)
        detunings = [project.detuning_at(time) for time in t[block]]
        omega = reference_frequencies(model, detunings)
        if np.any(omega <= 0):
            raise ValueError("through power requires positive reference frequencies")
        incident = np.array([model.incident_at(delta) for delta in detunings])
        out = _through_fields(model, field[block], incident)
        power = _sum_modes(np.abs(out)**2 * (hbar * omega), model.pump_index)
        total[block], comb[block] = power.total, power.comb
    return ModalTotals(total, comb)


@np.errstate(over="raise", invalid="raise")
def mean_intensity(model, amplitudes):
    """Angular mean of |u|², via Parseval on the physical mode window."""
    _, factor = scales(model)
    values = np.abs(_field_array(model, amplitudes))**2
    values *= factor**2
    return _sum_modes(values, model.pump_index)


@np.errstate(over="raise", invalid="raise", divide="raise")
def coherent_input(project, times, *, normalized):
    """Incident intensity for a port ratio. Sum fields on each tooth first.

    For physical powers the weighting is the same moving frequency grid as the
    through port. Destructive interference at roundoff gives no usable ratio.
    """
    path, model = project.program, project.model
    t = np.asarray(times, dtype=float)
    combined, magnitude = {}, {}
    for i, j in enumerate(path.slots):
        field = path.drive(i, t) if normalized else path.incident(i, t)
        combined[j] = combined.get(j, 0.) + field
        magnitude[j] = magnitude.get(j, 0.) + np.abs(field)
    if normalized:
        rate, factor = scales(model)
    else:
        origin = model.omega0-path.grid(0, t)
    total = np.zeros_like(t)
    for j, field in combined.items():
        weight = (factor/rate)**2 if normalized else hbar*(origin+model.d1*model.mu[j])
        resolved = np.abs(field) > 8*np.finfo(float).eps*magnitude[j]
        total += np.where(resolved, np.abs(field)**2*weight, 0.)
    return total


def relative_output(project, amplitudes, eta, *, times=None):
    """Through-port photon flux / incident photon flux at fixed complex drive F."""
    eta = analysis_eta(eta)
    model = project.model
    if project.physical:
        raise ValueError("analysis eta requires an uncalibrated project")
    if project.program is not None:
        if times is None:
            if len(amplitudes) != len(project.time_s):
                raise ValueError("supply times for a subset of pump path samples")
            times = project.time_s
        t = np.asarray(times, dtype=float)
        totals = _path_totals(project, t, amplitudes, "through", normalized=True, eta=eta)
        denominator = coherent_input(project, t, normalized=True)
        def ratio(y):
            return np.divide(y, denominator, out=np.full_like(y, np.nan), where=denominator > 0)
        return ModalTotals(ratio(totals.total), ratio(totals.comb))
    if project.protocol is not None:
        if times is None:
            raise ValueError("segmented output requires sample times")
        return _trace(project, times, amplitudes, lambda m, t, a: _relative(m, a, eta))
    return _relative(model, amplitudes, eta)


def _relative(model, amplitudes, eta):
    if not (np.all(model.kappa == model.kappa[0]) and np.all(model.kappa_ex == model.kappa_ex[0])):
        raise ValueError("relative output requires uniform linewidth and coupling")
    rate, factor = scales(model)
    drive = model.drive * (factor/rate)
    if not np.isfinite(drive) or drive == 0:
        raise ValueError("relative output requires a nonzero normalized drive")
    # The equivalent device sets the scale of u and F only, never the user's eta.
    field = _field_array(model, amplitudes)
    out = field * ((-2*eta/drive) * factor)
    out[..., model.pump_index] += 1
    return _sum_modes(np.abs(out)**2, model.pump_index)


@dataclass(frozen=True, eq=False)
class Pulse:
    time_s: np.ndarray
    intensity: np.ndarray
    count: int
    peak_w: float
    fwhm_s: float | None


def _instantaneous_watts(model, intensity):
    # Narrowband approximation: all photons assigned the pump-mode energy.
    return hbar*model.omega0*intensity / (2*np.pi/model.d1)


@np.errstate(over="raise", invalid="raise")
def waveform(project, pulse, unit="normalized", *, time=None):
    """Scale the same fast-time samples without normalizing by a frame's peak."""
    if unit == "normalized":
        return pulse.intensity * scales(project.model)[1]**2
    if not project.physical:
        raise ValueError("physical waveform units require a calibrated device")
    if unit == "envelope":
        return pulse.intensity
    if unit == "watts":
        if project.protocol is not None and time is None:
            raise ValueError("segmented waveform requires a sample time")
        model = project.model if time is None else project.model_at(time)
        return _instantaneous_watts(model, pulse.intensity)
    raise ValueError("unknown waveform unit")


def centered_waveform(project, pulse, unit="normalized", *, ps=False, time=None):
    """One turn with the same angular zero for every field, without a duplicate endpoint."""
    if ps and not project.physical:
        raise ValueError("physical waveform units require a calibrated device")
    values = waveform(project, pulse, unit, time=time)
    size = len(values)
    x = (np.arange(size) - size//2) / size
    if ps:
        x *= (2*np.pi/project.model.d1)*1e12
    return x, np.fft.fftshift(values)


@np.errstate(over="raise", invalid="raise")
def pulse_metrics(model, amplitudes, size=None):
    """Periodic half-maximum regions, strongest width and approximate circulating watts.

    Count connected regions above half of the global maximum without subtracting
    the background. Interpolate edge crossings. A CW has no isolated pulse.
    """
    if size is None:
        size = max(1024, 8*model.mu.size)
    tau, field = reconstruct(model, amplitudes, size)
    intensity = np.abs(field)**2
    peak = int(np.argmax(intensity))
    period = 2*np.pi/model.d1
    watts = _instantaneous_watts(model, intensity[peak])
    half = intensity[peak]/2
    above = intensity > half
    count = int(np.count_nonzero(above & ~np.roll(above, 1)))
    width = None
    if count:
        below = np.flatnonzero(~above)

        def distance(direction):
            offset = int(np.min(((below - peak)*direction) % size))
            edge = (peak + direction*offset) % size
            inside = intensity[(edge - direction) % size]
            return offset - 1 + (inside - half)/(inside - intensity[edge])

        width = (distance(1) + distance(-1)) * period/size
    return Pulse(tau, intensity, count, float(watts), width)


@dataclass(frozen=True)
class HoldStatistics:
    samples: int
    count_range: tuple[int, int]
    energy_span_j: float
    peak_span_w: float
    width_span_s: float | None

    def circulating_span(self, model):
        return self.energy_span_j * (model.d1/(2*np.pi))


def hold_statistics(project, result, *, start_s=None, cancelled=None):
    """Peak-to-peak changes during a hold or an explicit constant-drive window."""
    project = project.for_result(result)
    if project.scan is None and start_s is None:
        return None
    hold = project.scan.stop_s if project.scan is not None else project.time_s[project.parts[-1][0]]
    start = hold if start_s is None else start_s
    if not hold <= start <= project.time_s[-1]:
        raise ValueError("start_s must lie within the hold")
    first = np.searchsorted(result.time, start)
    tail = result.amplitudes[first:]
    if len(tail) < 2:
        return None
    counts, watts, widths = [], [], []
    for a in tail:
        if cancelled is not None and cancelled():
            return None
        pulse = pulse_metrics(project.parts[-1][2], a)
        counts.append(pulse.count)
        watts.append(pulse.peak_w)
        if pulse.fwhm_s is not None:
            widths.append(pulse.fwhm_s)
    energy = cavity_energy(project.parts[-1][2], tail)
    return HoldStatistics(len(tail), (min(counts), max(counts)), float(np.ptp(energy)),
                          float(np.ptp(watts)), float(np.ptp(widths)) if len(widths) == len(tail) else None)
