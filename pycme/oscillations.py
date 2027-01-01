"""Power oscillations in slow time. Frequencies are cycles per input time unit."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.signal import find_peaks

from .units import numeric_array


def three_bin_fraction(trace):
    """Fraction of AC power near a resolved peak on a uniform sampling grid."""
    power = abs(np.fft.rfft((trace-trace.mean())*np.hanning(len(trace))))**2
    peak = int(np.argmax(power[1:]))+1
    if 4 <= peak < len(power)-2 and power[1:].sum() > 0:
        return float(power[peak-1:peak+2].sum()/power[1:].sum())
    return None


def _signal(time, trace):
    t, y = numeric_array(time, "time"), numeric_array(trace, "trace")
    if (t.ndim != 1 or t.size < 2 or t.shape != y.shape or
            not np.isrealobj(t) or not np.isrealobj(y) or not np.isfinite(t).all()
            or not np.isfinite(y).all() or not np.all(np.diff(t) > 0)):
        raise ValueError("expected finite real samples on a strictly increasing time grid")
    return t.astype(float, copy=False), y.astype(float, copy=False)


def uniform(time):
    dt = (time[-1] - time[0])/(len(time)-1)
    return bool(np.allclose(np.diff(time), dt, rtol=1.e-9,
                            atol=16*np.spacing(np.max(np.abs(time)))))


def slow_spectrum(time, trace):
    """One-sided amplitude, mean removed and Hann coherent gain corrected."""
    t, y = _signal(time, trace)
    if len(t) < 4 or not uniform(t):
        raise ValueError("slow-time FFT needs at least four uniformly spaced samples")
    window = np.hanning(len(t))
    frequency = np.fft.rfftfreq(len(t), (t[-1]-t[0])/(len(t)-1))
    amplitude = abs(np.fft.rfft((y-y.mean())*window))*(2/window.sum())
    amplitude[0] = 0.
    if len(t) % 2 == 0:
        amplitude[-1] /= 2
    return frequency, amplitude


@dataclass(frozen=True)
class Oscillation:
    period: float | None = None
    cycles: int = 0
    jitter: float | None = None
    reason: str = ""


def oscillation(time, trace):
    """Estimate repeat time from local maxima, checking for a stronger harmonic."""
    t, y = _signal(time, trace)
    if len(t) < 25 or not uniform(t):
        return Oscillation(reason="sampling")
    span = np.ptp(y)
    if span <= .01*np.mean(abs(y)):
        return Oscillation(reason="low_signal")
    peaks, _ = find_peaks(y, prominence=.2*span)
    frequency, amplitude = slow_spectrum(t, y)
    dominant = int(amplitude.argmax())
    # A lower resolved line plus repeated maxima can identify alternating peaks.
    for harmonic in (3, 2):
        lower = round(dominant/harmonic)
        if (lower >= 3 and abs(harmonic*lower-dominant) <= 1 and
                amplitude[lower] >= .15*amplitude[dominant] and
                amplitude[lower] == max(amplitude[lower-1:lower+2])):
            peaks, _ = find_peaks(y, prominence=.2*span, distance=.75*len(t)/lower)
            break
    if len(peaks) < 4:
        return Oscillation(reason="few_cycles")
    left, center, right = y[peaks-1], y[peaks], y[peaks+1]
    dt = (t[-1]-t[0])/(len(t)-1)
    times = t[peaks] + .5*dt*(left-right)/(left+right-2*center)
    intervals = np.diff(times)
    period = float(intervals.mean())
    if period < (8-1.e-9)*dt:
        return Oscillation(reason="undersampled")
    # Edge prominence depends on where the observer stops sampling. Compare
    # excursions between successive peaks and over the final full period.
    heights = np.array([np.ptp(y[a:b+1]) for a, b in zip(peaks, peaks[1:])])
    tail = np.ptp(y[-(math.ceil(period/dt)+1):])
    if (t[-1]-times[-1] > 1.15*period or
            min(tail, np.median(heights[-2:])) < .7*np.median(heights[:2])):
        return Oscillation(reason="transient")
    if np.ptp(intervals) > .1*period or abs(frequency[dominant]*period -
                                           round(frequency[dominant]*period)) > .25:
        return Oscillation(reason="irregular")
    return Oscillation(period, len(intervals), float(intervals.std()))


def band_phase(time, reference, other, frequency):
    """Return arg(C_other C_reference*) in radians and the zero-lag correlation.

    Fit a constant and both quadratures at the common frequency. This corrects
    for noninteger periods in a finite window. Ignore unresolved spectral lines.
    """
    t, a = _signal(time, reference)
    _, b = _signal(time, other)
    if (not math.isfinite(frequency) or frequency <= 0 or not uniform(t) or
            frequency*(t[-1]-t[0]) < 3 or frequency*(t[1]-t[0]) > .1250000001):
        return None, None
    angle = math.tau*frequency*(t-t[0])
    basis = np.column_stack((np.ones(len(t)), np.cos(angle), np.sin(angle)))
    signals = np.column_stack((a, b))
    _, real, negative_imag = np.linalg.lstsq(basis, signals, rcond=None)[0]
    coeff = real-1j*negative_imag
    floor = np.maximum(.05*np.ptp(signals, axis=0), 1.e-5*np.mean(abs(signals), axis=0))
    if np.any(abs(coeff) <= floor):
        return None, None
    return float(np.angle(coeff[1]*coeff[0].conjugate())), float(np.corrcoef(a, b)[0, 1])


@dataclass(frozen=True)
class Rotation:
    angle: np.ndarray | None = None
    peak_angle: np.ndarray | None = None
    speed: float | None = None
    peak_speed: float | None = None
    residual: float | None = None
    peak_residual: float | None = None


def _slope(time, angle):
    x = time-time.mean()
    y = angle-angle.mean()
    v = float((x @ y)/(x @ x))
    return v, float(np.max(abs(y-x*v)))


def track_rotation(time, field, peak_angle):
    """Track a nonvanishing first intensity moment and check against the peak.

    Columns are consecutive integer modes in ascending order, with exp(+iμθ).
    Position sampling must resolve motion between outputs to within half a turn.
    """
    t, peaks = _signal(time, peak_angle)
    field = numeric_array(field, "field")
    if field.ndim != 2 or field.shape[0] != len(t) or not np.isfinite(field).all():
        raise ValueError("expected one finite modal field per time sample")
    moment = np.einsum("ij,ij->i", field[:, :-1], field[:, 1:].conj())
    power = np.sum(abs(field)**2, axis=1)
    if len(t) < 3 or np.any(abs(moment) <= 1.e-5*power):
        return Rotation()
    angle = np.unwrap(np.angle(moment))
    if max(abs(np.diff(angle))) >= .95*math.pi:
        return Rotation()
    speed, error = _slope(t, angle)
    peak_angle = np.unwrap(peaks)
    if max(abs(np.diff(peak_angle))) >= .95*math.pi:
        return Rotation(angle, None, speed, None, error)
    peak_speed, peak_error = _slope(t, peak_angle)
    return Rotation(angle, peak_angle, speed, peak_speed, error, peak_error)
