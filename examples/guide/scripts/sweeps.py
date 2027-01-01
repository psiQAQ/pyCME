"""Short comparisons from independent pyCME calculations, one at a time.

Run in the source tree, or put the downloaded file alongside pyproject.toml:
    python sweeps.py --case E04-study --out results

Use --backend cuda only with the matching optional native kernel and device.
Default counts are small teaching samples. No confidence claim or original
paper data are encoded. Each CSV row records an actual calculation or sample.
For E03/E04 see Jaramillo-Villegas et al., DOI 10.1364/OE.23.009618, Figs. 1–2.
The stability and capture tests use the textbook sweep, not that resonator.
"""

import argparse
import csv
from dataclasses import replace
from html import escape
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

here = Path(__file__).resolve().parent
if here.parts[-3:] == ("examples", "guide", "scripts"):
    sys.path.insert(0, str(here.parents[2]))

from pycme import Node, Project, Pump, Simulation, example
from pycme.normalized import scales
from pycme.observables import cavity_energy, pulse_metrics
from pycme.research import diagnose
from pycme.sweep import single_window, soliton_sweep


def calculate(project, backend, outputs=("trajectory",)):
    result = Simulation(project).run(backend=backend, outputs=outputs)
    if result.status != "completed":
        raise RuntimeError(f"{result.status}: {result.message}")
    return result


def metadata(result):
    s = result.summary
    return dict(backend=s["runtime"]["backend"], pycme=s["runtime"]["pycme"],
                modes=s["modes"], steps=s["steps"], K=s["sample_every"],
                h=s["min_step"], time_unit=result.units["time"])


def ramp(backend, count):
    """Fig. 1(b). Vary only the initial noise, count peaks on the final ring."""
    template = example("E03-ramp-v1").as_path()
    for seed in range(42, 42 + count):
        p = template.with_noise(seed=seed, rms=template.perturbation.rms)
        result = calculate(p, backend)
        r = result.trajectory
        e = cavity_energy(p.model, r.amplitudes)
        d = diagnose(p.model, r.time, e, r.final_field, recommend=False)
        print(f"seed {seed}: {d.peaks} peaks", file=sys.stderr, flush=True)
        # Read all five instants on this one trajectory. No restarts or
        # interpolation of the integer pulse count across neighboring frames.
        times = (1300, 1475, 1650, 1825, 2000)
        indices = [int(np.argmin(abs(r.time-ns*1e-9))) for ns in times]
        np.testing.assert_allclose(r.time[indices]*1e9, times, rtol=1e-13, atol=0)
        counts = [pulse_metrics(p.model, r.amplitudes[j]).count for j in indices]
        if counts[-1] != d.peaks:
            raise RuntimeError("The final frame does not match the terminal count")
        history = {f"peaks_{ns}ns": k for ns, k in zip(times, counts, strict=True)}
        yield dict(**metadata(result), seed=seed, end_s=r.final_time, peaks=d.peaks, **history,
                   energy_pJ=e[-1]*1e12, peak_W=d.peak_w, tail_span=d.span)


def jump(backend, full=False, *, fields):
    """Fig. 2(c–f). Start each hold from exactly the same preparation field."""
    prep = example("E04-prep-v1").as_path()
    initial = calculate(prep, backend, outputs=())
    model = prep.model
    rate = scales(model)[0]
    # X = 8 g0 kappa_ex P / (hbar omega_laser kappa^3).
    # At fixed X the physical power scales with the laser photon energy.
    watts0 = prep.program.power(0, 0.)
    targets = (("c", 0., 6.3), ("d", 3.9, 10.5), ("e", 4.8, 10.5), ("f", 4.8, 6.3))
    if full:
        targets += (("g*", 4.35, 10.5), ("h*", 4.8, 8.4))
    for panel, delta, x in targets:
        watts = watts0*(x/6.3)*(1-delta*rate/model.omega0)
        end = 2e-6-initial.final_state.time
        pump = Pump((Node(0., delta*rate, watts), Node(end, power=watts)),
                    phase=initial.final_state.pump_phases[0])
        p = Project(model, initial.final_state.amplitudes, pumps=[pump],
                    sample_every=prep.sampling.every, **prep.solver)
        result = calculate(p, backend)
        r = result.trajectory
        energy = cavity_energy(p.model, r.amplitudes)
        d = diagnose(p.model, r.time, energy, r.final_field)
        # Store the undistorted complex field for checking both representations.
        u = r.final_field * scales(p.model)[1]
        for mu, value in zip(p.model.mu, u, strict=True):
            fields.append(dict(panel=panel, delta=delta, X=x, mu=int(mu),
                               u_real=value.real, u_imag=value.imag))
        print(f"2{panel}: {d.candidate}, span={d.span:.4g}", file=sys.stderr, flush=True)
        for t, e in zip(r.time, energy, strict=True):
            yield dict(**metadata(result), panel=panel, seed=initial.summary["seed"],
                       delta=delta, X=x, time_us=(initial.final_state.time+t)*1e6,
                       energy_pJ=e*1e12, tail_span=d.span, periodicity=d.periodicity,
                       final_peaks=d.peaks, candidate=d.candidate)


def capture_row(project, backend, **inputs):
    result = calculate(project, backend, ["stage_metrics"])
    stages = result.metrics["stage_metrics"]
    states = {name: value["status"] for name, value in stages.items()}
    reasons = [name + "/" + value["reason"] for name, value in stages.items()
               if value["status"] != "detected"]
    print(f"{inputs}: {states['single']}", file=sys.stderr, flush=True)
    return dict(**metadata(result), **inputs, **states, reasons=" | ".join(reasons))


def capture(backend, count):
    """Classify the interior holds, even though the last state has no pulse."""
    for seed in range(1000, 1000 + count):
        yield capture_row(soliton_sweep(seed=seed), backend, seed=seed)


def kicks(project, full):
    """Match relative complex-field L2 errors, retaining each sign and direction."""
    a = project.initial
    rng = np.random.Generator(np.random.PCG64(702))
    noise = rng.standard_normal(len(a)) + 1j*rng.standard_normal(len(a))
    noise *= np.linalg.norm(a)/np.linalg.norm(noise)
    levels = (.01, -.01, .0001, -.0001, .000001, -.000001) if full else (.01, -.01)
    for kick in levels:
        fields = {"amplitude": a*(1+kick), "phase": a*np.exp(2j*math.asin(kick/2)),
                  "broadband": a+kick*noise}
        for kind, field in fields.items():
            trial = Project(project.model, field, pumps=project.pumps, normalized=True,
                            sample_every=project.sampling.every, **project.solver)
            yield kind, kick, trial


def initial(backend, full=False):
    """Perturb only the initial noise of the same sweep, before any hold."""
    base = soliton_sweep()
    for kind, kick, project in kicks(base, full):
        yield capture_row(project, backend, seed=base.perturbation.seed, direction=kind, kick=kick)


def field_errors(mu, control, field):
    """Keep global phase. Optimize only angular translation of a single pulse."""
    norm = np.linalg.norm(control, axis=1)
    if np.any(norm == 0):
        raise ValueError("zero control field")
    raw = np.linalg.norm(field-control, axis=1)/norm

    def moment(a):
        return np.sum(a[:, :-1]*a[:, 1:].conj(), axis=1)

    theta = np.angle(moment(field)*moment(control).conj())
    cross = field*control.conj()
    for _ in range(4):
        terms = cross*np.exp(1j*theta[:, None]*mu)*mu
        curvature = (terms.real*mu).sum(axis=1)
        usable = curvature > 1e-12*norm**2
        theta[usable] -= terms.imag.sum(axis=1)[usable]/curvature[usable]
    aligned = np.linalg.norm(field*np.exp(1j*theta[:, None]*mu)-control, axis=1)/norm
    theta[raw <= aligned] = 0.
    return raw, np.minimum(raw, aligned), np.angle(np.exp(1j*theta))


def stability(backend, full=False):
    """Control + six matched kicks, each with initial relative L2 error 0.01."""
    base = calculate(soliton_sweep(), backend, ["stage_metrics", "trajectory"])
    stage = base.metrics["stage_metrics"]["single"]
    if stage["status"] != "detected":
        raise ValueError("No verified single soliton to perturb")
    rate = scales(base.project.model)[0]
    hold = base.project.hold(base.trajectory, frame=stage["frame"], duration=30/rate)
    reference = calculate(hold, backend).trajectory
    t = reference.time*rate
    first = len(t) - 201
    if not single_window(hold.model, t, reference.amplitudes, first, len(t)-1).detected:
        raise ValueError("Unperturbed hold did not retain one stable pulse")
    for kind, kick, p in kicks(hold, full):
        result = calculate(p, backend)
        r = result.trajectory
        if not np.array_equal(r.time, reference.time):
            raise ValueError("mismatched sampling grids")
        single = single_window(p.model, t, r.amplitudes, first, len(t)-1)
        raw, aligned, theta = field_errors(p.model.mu, reference.amplitudes, r.amplitudes)
        recovery = single.status
        if single.detected and max(aligned[first:]) > .1*abs(kick):
            recovery = "absent"
        print(f"{kind} {kick:+g}: {recovery}", file=sys.stderr, flush=True)
        for i, time in enumerate(t):
            yield dict(**metadata(result), seed=base.summary["seed"], frame=stage["frame"],
                       direction=kind, kick=kick, T=time, raw=raw[i], aligned=aligned[i],
                       shift_rad=theta[i], single=single.status, recovery=recovery)


def checks(backend, full=False):
    """Branch from measured fields to probe MI sensitivity and the upper boundary."""
    base = calculate(soliton_sweep(), backend, ["stage_metrics", "trajectory"])
    project, r = base.project, base.trajectory
    stages = base.metrics["stage_metrics"]
    if not all(stages[name]["status"] == "detected" for name in ("mi", "single")):
        raise ValueError("choose a trajectory with both an irregular and a stable hold")
    rate = scales(project.model)[0]
    common = dict(seed=base.summary["seed"], X=project.pumps[0].nodes[0].power)
    mi = stages["mi"]["frame"]
    start = project.hold(r, frame=mi, duration=10/rate)
    rng = np.random.default_rng(702)
    noise = rng.normal(size=start.initial.shape) + 1j*rng.normal(size=start.initial.shape)
    noise *= np.linalg.norm(start.initial)/np.linalg.norm(noise)
    for stride in (20, 40):
        hold = start.with_pumps(start.pumps, step=.05/stride/rate, sample_every=stride)
        control = calculate(hold, backend).trajectory.amplitudes
        for kick in (1e-7, 1e-8):
            trial = Project(hold.model, hold.initial+kick*noise, pumps=hold.pumps, normalized=True,
                            sample_every=stride, **hold.solver)
            run = calculate(trial, backend)
            error = np.linalg.norm(run.trajectory.amplitudes-control, axis=1)/np.linalg.norm(control, axis=1)
            print("MI", stride, kick, error[-1]/error[0], file=sys.stderr, flush=True)
            for t, e in zip(run.trajectory.time, error, strict=True):
                yield dict(**metadata(run), **common, branch="mi", source_frame=mi+1,
                           from_alpha=3.5, alpha=3.5, T=t*rate, kick=kick, relative_error=e,
                           growth=e/error[0], side_fraction=None, single=None, cw=None, extended_single=None)

    # Double the original 32-unit hold. The selected frame at T=197 already
    # follows 27 units at alpha 7.5. Ramp in 40 units and wait another 26.
    single = stages["single"]["frame"]
    held = project.hold(r, frame=single, duration=103/rate)
    source = held.pumps[0]
    nodes = (source.nodes[0], Node(37/rate, 7.5*rate), Node(77/rate, 13.5*rate),
             Node(103/rate, 13.5*rate))
    ramped = held.with_pumps([replace(source, nodes=nodes)])
    slow = calculate(ramped, backend)
    a = slow.trajectory
    t = a.time*rate
    alpha = ramped.program.detuning(0, a.time)/rate
    check = single_window(ramped.model, t, a.amplitudes, 540, 740)
    print("Extended hold", check.status, file=sys.stderr, flush=True)
    trials = [(slow, "slow", single+1, 7.5)]
    for target in ((12., 12.2, 12.3, 12.4, 12.5) if full else (12.3, 12.4)):
        j = int(np.argmin(abs(alpha-target)))
        fixed = ramped.hold(a, frame=j, duration=30/rate)
        drive = replace(fixed.pumps[0], nodes=(Node(0., target*rate, common["X"]),
                                               Node(30/rate, target*rate)))
        trials.append((calculate(fixed.with_pumps([drive]), backend), "fixed", j+1, alpha[j]))
    for run, branch, frame, source_alpha in trials:
        q = run.project
        field = run.trajectory.amplitudes
        t = run.trajectory.time*rate
        alpha = q.program.detuning(0, run.trajectory.time)/rate
        power = abs(field)**2
        fraction = power[:, q.model.mu != 0].sum(axis=1)/power.sum(axis=1)
        tail = field[-101:]
        bins = np.zeros((len(tail), 4096), dtype=complex)
        bins[:, q.model.mu % 4096] = tail
        peak = np.max(abs(np.fft.ifft(bins, norm="forward"))**2, axis=1)
        contrast = peak/power[-101:].sum(axis=1)
        cw = max(fraction[-101:]) < 1e-8 and max(contrast) < 1.01
        state = single_window(q.model, t, field, len(t)-201, len(t)-1)
        print(branch, alpha[-1], state.status, "cw", cw, file=sys.stderr, flush=True)
        for i in range(len(t)):
            yield dict(**metadata(run), **common, branch=branch, source_frame=frame,
                       from_alpha=source_alpha, alpha=alpha[i], T=t[i], kick=None, relative_error=None,
                       growth=None, side_fraction=fraction[i], single=state.status, cw=bool(cw),
                       extended_single=check.status if branch == "slow" else None)


CASES = {"sweep-checks": checks, "E03-study": ramp, "E04-study": jump, "sweep-capture": capture,
         "sweep-initial": initial, "sweep-stability": stability}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=CASES)
    parser.add_argument("--backend", default="cpu", choices=("cpu", "cuda"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--full", action="store_true", help="more seeds, control points or kick sizes")
    parser.add_argument("--count", type=int, help="number of noise seeds for E03 or capture")
    args = parser.parse_args()
    sampling = args.case in ("E03-study", "sweep-capture")
    if args.count is not None and (args.count <= 0 or not sampling):
        parser.error("use a positive --count only with E03-study or sweep-capture")
    name = args.case.lower()
    table = args.out / (name + ".csv")
    chart = args.out / (name + ".svg")
    field_file = args.out / "e04-fields.csv" if args.case == "E04-study" else None
    if table.exists() or chart.exists() or (field_file and field_file.exists()):
        parser.error("choose a different output directory to preserve previous runs")
    args.out.mkdir(parents=True, exist_ok=True)
    print(f"PID {os.getpid()} / {args.case} / {args.backend}", file=sys.stderr, flush=True)
    count = args.count or (32 if args.full else 8)
    fields = []
    if field_file:
        rows = list(jump(args.backend, args.full, fields=fields))
    else:
        rows = list(CASES[args.case](args.backend, count if sampling else args.full))
    svg = figure(args.case, rows, fields)
    for target, records in ((table, rows), (field_file, fields)):
        if target is not None:
            with target.open("x", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(records)
    with chart.open("x", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    response = dict(case=args.case, status="completed", backend=args.backend, rows=len(rows),
                    table=str(table), figure=str(chart))
    if field_file:
        response["fields"] = str(field_file)
    print(json.dumps(response, ensure_ascii=False))


def figure(case, rows, fields=()):
    """Draw from measured values, without a plotting package or network access."""
    ink, muted, rule = "#16314a", "#4b6478", "#dbe5eb"
    teal, copper, gray = "#087d78", "#b44b22", "#76899b"
    height = 436
    if case == "E03-study":
        height = 685
    if case == "sweep-checks":
        height = 462
    if case == "sweep-stability":
        height = 125 + 248*len({abs(r["kick"]) for r in rows})
    if case == "E04-study":
        height = 162 + 190*len({r["panel"] for r in rows})
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" '
           'font-family="Segoe UI, DejaVu Sans, sans-serif">',
           '<rect width="100%" height="100%" rx="10" fill="#ffffff"/>']

    def label(x, y, text, size=15, color=ink, anchor="start", weight=400):
        svg.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" fill="{color}" '
                   f'font-size="{size}" font-weight="{weight}">{escape(str(text))}</text>')

    def line(x, y, w):
        svg.append(f'<path d="M{x:g} {y:g}h{w:g}" stroke="{rule}"/>')

    def series(xs, ys, color, dashed=False):
        points = " ".join(f"{x:.2f},{y:.2f}" for x, y in zip(xs, ys, strict=True))
        dash = ' stroke-dasharray="4 4"' if dashed else ""
        svg.append(f'<polyline points="{points}" stroke="{color}" stroke-width="1.8" '
                   f'stroke-linejoin="round" fill="none"{dash}/>')

    def title(main, sub):
        label(32, 37, main, 23, weight=650)
        label(32, 65, sub, 16, muted)
        row = rows[0]
        label(930, 36, f"{row['backend'].upper()}  ·  {row['modes']} modes", 14, muted, "end")

    if case == "E03-study":
        title("E03    Peak counts after a fixed-power ramp",
              f"{len(rows)} independent noise seeds   /   180 mW   /   final ring at 2 µs")
        counts = np.bincount([r["peaks"] for r in rows], minlength=9)
        width = 842/len(counts)
        maximum = max(counts)
        for y in sorted({0, maximum//2, maximum}):
            label(65, 343-212*y/maximum, y, 15, muted, "end")
            line(78, 338-212*y/maximum, 842)
        label(32, 101, "Runs", 15, muted)
        for i, count in enumerate(counts):
            x = 78+width*(i+.5)
            h = 212*count/maximum
            svg.append(f'<rect x="{x-width*.31}" y="{338-h}" width="{width*.62}" height="{h}" '
                       f'rx="3" fill="{copper if i == 1 else teal}"/>')
            if count:
                label(x, 330-h, count, 16, ink, "middle", 600)
            label(x, 362, i, 15, ink, "middle")
        label(499, 400, "Number of connected regions above half maximum", 16, ink, "middle")

        times = (1300, 1475, 1650, 1825, 2000)
        label(32, 446, "How many seeds still differ from their own final count?", 18, ink, weight=600)
        label(32, 471, "Same rows at all five times. The ramp ends at 1300 ns.", 15, muted)
        for j, ns in enumerate(times):
            x = 130+174*j
            different = sum(r[f"peaks_{ns}ns"] != r["peaks"] for r in rows)
            h = 104*different/len(rows)
            line(x-72, 617, 144)
            svg.append(f'<rect x="{x-42}" y="{617-h}" width="84" height="{h}" rx="3" fill="{copper}"/>')
            label(x, 608-h, f"{different}/{len(rows)}", 16, ink, "middle", 600)
            label(x, 646, f"{ns} ns", 15, muted, "middle")

    elif case == "E04-study":
        title("E04    One preparation, four physical signatures",
              "One ring at 2 µs   /   modal photon fraction relative to the strongest line   /   full hold")
        for x, name in zip((182, 489, 788), ("Fast time · turns", "Mode index μ", "Slow time · µs")):
            label(x, 100, name, 15, muted, "middle", 600)
        for i, panel in enumerate(dict.fromkeys(r["panel"] for r in rows)):
            group = [r for r in rows if r["panel"] == panel]
            r = group[0]
            y = 150+190*i
            label(31, y-17, f"{panel}    Δ = {r['delta']:g}    X = {r['X']:g}", 16, ink, weight=600)
            label(328, y-17, f"Peak regions   {r['final_peaks']}", 14, muted)
            label(624, y-17, "candidate   " + str(r["candidate"] or "?"), 15, teal, weight=600)
            records = [f for f in fields if f["panel"] == panel]
            mu = np.array([v["mu"] for v in records])
            u = np.array([complex(v["u_real"], v["u_imag"]) for v in records])
            # u(theta) = sum_mu u_mu exp(i mu theta). Preserve the angular
            # origin and the peak positions. Do not duplicate the endpoint.
            size = max(1024, 8*len(mu))
            bins = np.zeros(size, dtype=complex)
            bins[mu % size] = u
            wave = abs(np.fft.fftshift(size*np.fft.ifft(bins)))**2
            np.testing.assert_allclose(wave.mean(), np.sum(abs(u)**2), rtol=1e-12)
            turns = (np.arange(size)-size//2)/size
            db = 10*np.log10(np.maximum(abs(u)**2/max(abs(u)**2), 1e-8))
            t = np.array([v["time_us"] for v in group])
            energy = np.array([v["energy_pJ"] for v in group])
            pad = max(.05*energy.mean(), .05*np.ptp(energy), 1e-12)
            lo, hi = max(0, min(energy)-pad), max(energy)+pad
            w = 235
            for x, axis, ticks, unit in (
                    (65, (max(wave), 0.), ("−0.5", "0", "0.5"), "|u|²"),
                    (372, (0., -80.), (str(mu[0]), "0", str(mu[-1])), "dB"),
                    (671, (hi, lo), ("0.2", "1.1", "2.0"), "pJ")):
                label(x-8, y+61, unit, 13, muted, "end")
                for j, v in enumerate(axis):
                    label(x-8, y+j*112+5, f"{v:.3g}", 13, muted, "end")
                for j, tick in enumerate(ticks):
                    line(x, y+j*56, w)
                    label(x+w*j/2, y+139, tick, 14, muted, "middle")
            series(65+w*(turns+.5), y+112*(1-wave/max(wave)), teal)
            sticks = "".join(f"M{x:.2f},{y+112}v{-112*(1+v/80):.2f}" for x, v in
                             zip(372+w*(mu-mu[0])/np.ptp(mu), db, strict=True) if v > -80)
            svg.append(f'<path d="{sticks}" stroke="{copper}" stroke-width="0.85"/>')
            series(671+w*(t-min(t))/np.ptp(t), y+112*(hi-energy)/(hi-lo), teal)
        label(32, height-15, "Fig. 2(c–f) settings. Separate vertical scales. Spectrum floor −80 dB. * Extra controls.", 14, muted)

    elif case == "sweep-checks":
        title("Field sensitivity and loss of the pulse", "Local time T since each restart. Vertical axes are logarithmic.")
        mi = [r for r in rows if r["branch"] == "mi"]
        slow = [r for r in rows if r["branch"] == "slow"]
        fixed = [r for r in rows if r["branch"] == "fixed"]
        top = max(1, math.ceil(math.log10(max(r["growth"] for r in mi))))
        bottom = min(0, math.floor(math.log10(min(r["growth"] for r in mi))))

        def panel(x, heading, lo, hi, duration, groups):
            label(x, 112, heading, 16, ink, weight=600)
            for power in range(hi, lo-1, -max(1, math.ceil((hi-lo)/4))):
                y = 132+172*(hi-power)/(hi-lo)
                label(x-6, y+5, f"1e{power}", 12, muted, "end")
                line(x, y, 235)
            for index, (key, records, color, dashed) in enumerate(groups):
                times = np.array([r["T"] for r in records])/duration
                values = [r["growth"] if r["branch"] == "mi" else r["side_fraction"] for r in records]
                log_values = np.log10(np.maximum(10.**lo, values))
                series(x+235*times, 132+172*(hi-log_values)/(hi-lo), color, dashed)
                label(x+(index%2)*120, 364+22*(index//2), key, 13, color)
            for j in range(3):
                label(x+117.5*j, 326, f"{j*duration/2:g}", 14, muted, "middle")

        panel(70, "MI   /   error growth", bottom, top, 10, [
            (f"K {k}, ε {e:g}", [r for r in mi if r["K"] == k and r["kick"] == e], color, e < 1e-7)
            for k, color in ((20, teal), (40, copper)) for e in (1e-7, 1e-8)])
        panel(377, "Slow scan   /   side fraction", -12, 0, 103,
              [("7.5 → 13.5", slow, teal, False)])
        panel(685, "Fixed α   /   side fraction", -12, 0, 30, [
            (f"α = {key:g}", [r for r in fixed if r["alpha"] == key], color, False)
            for key, color in zip(dict.fromkeys(r["alpha"] for r in fixed),
                                  [teal, copper, "#625ca7", "#476d32", "#85507a"])])
        label(32, 446, "MI: dashed ε = 1e−8. Both steps sample every 0.05. Side fractions use a display floor of 1e−12.", 14, muted)

    elif case in ("sweep-capture", "sweep-initial"):
        noise = case == "sweep-capture"
        n = len(rows)
        hits = sum(r["single"] == "detected" for r in rows)
        title("Which stages survive a change of initial noise?" if noise else
              "How do small changes before the scan affect capture?",
              f"Single pulse in the designated hold   {hits} / {n}   ·   All attempts included")
        width = 738/n
        cell = width - min(width*.1, 3)
        colors = {"detected": teal, "absent": copper, "unresolved": gray}
        marks = {"detected": "+", "absent": "−", "unresolved": "?"}
        for j, key in enumerate(("primary", "mi", "breather", "single", "off")):
            label(165, 127+45*j, ("Primary", "Irregular MI", "Breather", "Single pulse", "Beyond range")[j],
                  16, ink, "end", 600 if j == 3 else 400)
            for i, r in enumerate(rows):
                x, y = 181+width*i, 102+45*j
                color = colors[r[key]]
                svg.append(f'<rect x="{x:g}" y="{y}" width="{cell:g}" height="36" rx="3" fill="{color}"/>')
                mid = x+cell/2
                if cell >= 16:
                    label(mid, y+25, marks[r[key]], 19, "white", "middle", 600)
                if j == 4 and noise and i % max(1, math.ceil(n/12)) == 0:
                    label(mid, y+60, r["seed"], 14, muted, "middle")
                if j == 4 and not noise:
                    letter = {"amplitude": "A", "phase": "φ", "broadband": "B"}[r["direction"]]
                    label(mid, y+58, ("+" if r["kick"] > 0 else "−")+letter, 15, ink, "middle")
                    if i % 6 == 0:
                        label(x+3*width, y+78, f"|ε| = {abs(r['kick']):g}", 14, muted, "middle")
        label(165, 340, "Seed" if noise else "Kick", 14, muted, "end")
        if not noise:
            label(550, 424, "A   amplitude      φ   phase      B   broadband", 14, muted, "middle")
        for x, key in zip((185, 415, 660), colors):
            label(x, 396, marks[key]+"   "+key, 16, colors[key], weight=600)

    else:
        title("Recovery at fixed drive after a small field perturbation",
              "Relative L2 error   /   solid = translated, dashed = raw   /   green = +kick, orange = −kick")
        for j, level in enumerate(dict.fromkeys(abs(r["kick"]) for r in rows)):
            group = [r for r in rows if abs(r["kick"]) == level]
            y = 125+248*j
            low = math.floor(math.log10(min(max(r["aligned"], 1e-16) for r in group)))
            high = math.ceil(math.log10(max(r["raw"] for r in group)))
            for i, key in enumerate(("amplitude", "phase", "broadband")):
                x = 77+306*i
                label(x, y-20, f"{key.capitalize()}   ·   {level:g}", 16, ink, weight=600)
                for exponent in range(high, low-1, -max(1, math.ceil((high-low)/4))):
                    pos = y+150*(high-exponent)/(high-low)
                    line(x, pos, 243)
                    label(x-7, pos+5, f"1e{exponent}", 12, muted, "end")
                for kick, color in ((level, teal), (-level, copper)):
                    g = [r for r in group if r["kick"] == kick and r["direction"] == key]
                    xs = [x+243*r["T"]/30 for r in g]
                    for field in ("raw", "aligned"):
                        logs = np.log10(np.maximum([r[field] for r in g], 1e-16))
                        series(xs, y+150*(high-logs)/(high-low), color, field == "raw")
                for k in (0, 10, 20, 30):
                    label(x+k*8.1, y+171, k, 14, muted, "middle")
                label(x+121, y+195, "Hold time T", 14, muted, "middle")
        label(32, height-16, "Only angular shift is removed. Values below 1e−16 share the plot floor.", 14, muted)
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    main()
