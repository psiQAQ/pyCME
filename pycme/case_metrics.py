"""Single-trajectory observations used by the E09–E12 examples."""
import numpy as np

from .analysis import analyze
from .dark import cw_levels
from .instability import gain
from .normalized import scales
from .oscillations import band_phase, oscillation
from .patterns import D2


def _state(metrics, total):
    """Finite-window candidates only. The 1e−4 port check assumes an ideal bus."""
    if not len(total) or not total.mean() or metrics["status"] != "completed":
        return "undetermined"
    if metrics["period"]:
        return "oscillating"
    if np.ptp(total)/total.mean() > .001 or (
            metrics["eta"] == 1. and metrics["balance"] is not None and abs(metrics["balance"]) > 1.e-4):
        return "unsettled"
    if metrics["pattern"]["comb_fraction"] <= 1.e-8:
        return "cw"
    count = metrics["pattern"]["peak_count"]
    return "single" if count == 1 else ("multiple" if count > 1 else "undetermined")


def _early_growth(p, r):
    # The linear rate is a field rate. Fit pair amplitudes only over 5 ≤ T ≤ 20.
    t = r.time*scales(p.model)[0]
    mask = (t >= 5.-1.e-10) & (t <= 20.+1.e-10)
    rho = abs(cw_levels(1., 1.15**2)[0])**2
    metrics = {}
    for k in (8, 9, 10):
        metrics[f"gain_{k}"] = float(gain(k, alpha=1., beta=-2*D2, rho=rho))
        pair = np.linalg.norm(r.amplitudes[mask][:, abs(p.model.mu) == k], axis=1)
        metrics[f"growth_{k}"] = (float(np.polyfit(t[mask], np.log(pair), 1)[0])
                                  if len(pair) >= 3 and np.min(pair) > 0 else None)
    return metrics


def angular_readings(traces):
    """Compare two fixed interleaved sets of probes, apart from the cavity mean."""
    t, a, b = (traces[k] for k in ("time", "even", "odd"))
    p, q = (oscillation(t, y).period for y in (a, b))
    period = phase = corr = None
    if p and q and abs(p/q-1.) <= .05:
        period = p
        phase, corr = band_phase(t, a, b, 1/period)
    return dict(period=period, phase_rad=phase, correlation=corr,
                even_span=float(np.ptp(a)/a.mean()) if a.mean() else None,
                odd_span=float(np.ptp(b)/b.mean()) if b.mean() else None)


def measure_point(name, p, r, *, cancelled=None):
    """Use the same diagnostics as the ordinary result view, with protocol windows."""
    options = {}
    if name == "herr":
        options.update(first=0, frame="highest")
    report = analyze(p, r, cancelled=cancelled, **options)
    metrics = report.metrics
    if name.startswith("lucas"):
        # Only this protocol assigns a measured linewidth to its normalized T.
        frequency = metrics["frequency"]
        metrics["frequency_hz"] = frequency*scales(p.model)[0] if frequency else None
    if name == "bao":
        # The default bands straddle the pump. Also compare the two negative bands.
        metrics["wing_phase_rad"] = None
        if metrics["frequency"] and p.model.mu[0] <= -15:
            selected = slice(report.selection["first"], report.selection["last"]+1)
            mu = p.model.mu
            wing = r.amplitudes[selected, (mu >= -15) & (mu <= -6)]
            power = (abs(wing)*scales(p.model)[1])**2
            phase, _ = band_phase(report.traces["time"], report.traces["band_a"],
                                  power.sum(axis=1), metrics["frequency"])
            metrics["wing_phase_rad"] = phase
    if name == "selection":
        metrics.update(_early_growth(p, r))
    if name == "alternating":
        metrics["probes"] = angular_readings(report.traces)
    if name in ("shift", "map-a", "map-b"):
        from .shift import controls
        c = controls(p)
        metrics.update(delta=c.delta, s=c.s, delta_p=c.delta_p)
    metrics.update(frame=report.selection["frame"], steps=r.steps, samples=len(r.time),
                   h=p.solver["step"]*scales(p.model)[0])
    total = report.traces["total"]
    metrics["total_span"] = float(np.ptp(total)/total.mean()) if total.mean() else None
    return metrics, _state(metrics, total)
