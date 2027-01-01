"""Small comparisons for E01 and E05–E08. Each curve comes from a fresh solve.

Save beside pyproject.toml and run, for example:
    python profiles.py --case E05 --out results
Use --backend cuda only with the optional compiled kernel and a supported GPU.
Each CSV includes the plotted samples, units, input preset ID and measurements.
The main textbook gives the full protocols and source figures.
"""

import argparse
import csv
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

from pycme import Simulation, example
from pycme.dark import efficiency, notches, profile_size
from pycme.instability import first_sidebands, gain, pair_slope
from pycme.normalized import scales
from pycme.scaling import FIGURE, stationary_shape
from pycme.xue import comb_spacing, no_shifts


def experiments(case):
    keys = {
        "E01": ["pair", "noise"],
        "E05": ["x10d8", "x10d10", "x10d11", "x30d24", "x30d30", "x30d33"],
        "E06": ["w6", "w4", "w2", "w4detune", "w4drive"],
        "E07": ["two", "one", "shifted"],
        "E08": ["bright", "dark", "widebright", "widedark", "samplebright", "sampledark"],
    }
    for name in keys[case]:
        yield name, example(f"{case}-{name}-v1")
    if case == "E07":
        # Remove the resonance shifts but keep the same initial field.
        for hold in ("laser", "detuning"):
            yield "hold " + hold, no_shifts(example("E07-one-v1"), hold=hold)


def ring(model, field, size):
    bins = np.zeros(size, complex)
    bins[model.mu % size] = field * scales(model)[1]
    return abs(np.fft.fftshift(np.fft.ifft(bins, norm="forward")))**2


def measure(case, name, run):
    p, r = run.project, run.trajectory
    m = p.model
    rate, factor = scales(m)
    last = r.final_field
    if case == "E01":
        # Plot the strongest side mode in normalized intensity, not field amplitude.
        power = abs(r.amplitudes[:, m.mu != 0]*factor)**2
        if name == "pair":
            observed = pair_slope(p, r, 8)
            expected = gain(8, alpha=1, beta=-.04, rho=1.2)
            values = dict(field_slope=observed, theory=expected)
            note = f"field slope {observed:.7f}  /  theory {expected:.7f}"
        else:
            time, modes = first_sidebands(p, r)
            values = dict(crossing_T=time, first_modes=list(modes))
            note = f"threshold 1e−6 at T = {time:g}  /  modes {modes}"
        return "T", r.time*rate, "log10 side intensity", np.log10(power.max(axis=1)), values, note
    if case == "E05":
        # Coen Fig. 2(a). Compare scaled width and peak with the book's readings.
        _, (width, height) = stationary_shape(p, r)
        x, delta = map(int, name[1:].split("d"))
        estimate = FIGURE[x, delta]
        values = dict(X=x, alpha=delta, width_scaled=width, peak_scaled=height,
                      plot_width=estimate[0], plot_peak=estimate[1])
        note = f"width × √X  {width:.4f}    peak / X  {height:.4f}"
        theta = np.linspace(-1., 1., 401)
        power = abs(np.exp(1j*np.outer(theta, m.mu)) @ (last*factor))**2
        return "angle (rad)", theta, "|u|² / X", power/x, values, note
    if case == "E06":
        # Xue Eq. S2, period 32. A uniform field has no finite dark width.
        time = r.time*rate
        begin = 56.5 if name in ("w4detune", "w4drive") else 40.
        tail = time >= begin-1e-9
        power = (abs(r.amplitudes[:, m.mu != 0]*factor)**2).sum(axis=1)
        dips = [notches(ring(m, a, profile_size(m))) for a in r.amplitudes[tail]]
        width = None
        if all(d.count for d in dips):
            width = float(np.mean([32*sum(d.widths) for d in dips]))
        values = dict(begin_T=begin, width_mean=width, comb_mean=power[tail].mean())
        reading = f"mean width {width:.3f}" if width is not None else "no persistent notch"
        note = f"T ≥ {begin:g}    {reading}    side {power[tail].mean():.3g}"
        return "T", time, "side intensity", power, values, note
    if case == "E07":
        # Xue Fig. 5. Use the actual final spectrum to test the comb spacing.
        spacing = comb_spacing(m, last)
        values = dict(fsr=spacing.fsr, odd_fraction=spacing.odd_fraction, end_ns=r.final_time*1e9)
        note = "no resolved spacing" if not spacing.fsr else f"{spacing.fsr} FSR"
        power = abs(last)**2
        db = 10*np.log10(np.maximum(power/power.max(), 1e-12))
        return "mode μ", m.mu, "dB (floor −120)", db, values, note
    # E08: external comb flux and residual pump share the incident denominator.
    e = efficiency(p, last)
    values = dict(internal=e.internal, external=e.external, residual=e.residual)
    note = f"external {e.external:.3%}    residual pump {e.residual:.3%}"
    size = 2048
    return "turns", np.arange(size)/size-.5, "|u|²", ring(m, last, size), values, note


TITLES = {
    "E01": ("Sideband growth", "Godey Figs. 8, 10 · isolated pair and broadband noise"),
    "E05": ("Pulse scaling", "Coen Fig. 2(a) · width and peak measured over a full ring"),
    "E06": ("Dark-pulse evolution", "Xue Fig. S11 · three initial widths and two changes at T = 33 for width 4"),
    "E07": ("Line spacing", "Xue Fig. 5 · prescribed shifts and two controls without shifts"),
    "E08": ("Input and output", "Bright and dark seeds · window size and initial projection"),
}


def figure(case, backend, panels):
    cols = 1 if len(panels) < 4 else 2
    width, height = 960, 117+math.ceil(len(panels)/cols)*226
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           'font-family="Segoe UI, DejaVu Sans, sans-serif">',
           '<rect width="100%" height="100%" rx="10" fill="#fff"/>']

    def label(x, y, text, size=14, color="#4b6478", anchor="start", weight=400):
        svg.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(text))}</text>')

    title, subtitle = TITLES[case]
    label(28, 36, case+"    "+title, 23, "#16314a", weight=650)
    label(28, 65, subtitle, 16)
    label(928, 36, backend.upper(), 15, anchor="end", weight=600)
    for i, (name, data) in enumerate(panels):
        xlabel, x, ylabel, y, values, note = data
        color = ["#087d78", "#b44b22", "#6354ab"][i % 3]
        x0, y0 = 76+480*(i % cols), 147+226*(i//cols)
        w, h = width/cols-111, 115
        upper = max(y)
        lower = min(y) if case in ("E01", "E07") else 0.
        if case == "E01":
            upper = math.ceil(upper)
            lower = math.floor(lower)
        if case == "E07":
            lower, upper = -120., 0.
        if not upper > lower or not np.all(np.isfinite(y)):
            raise ValueError(f"unresolved plot limits for {name}")
        label(x0-47, y0-36, name, 17, color, weight=600)
        label(x0+w, y0-36, ylabel, 14, anchor="end")
        label(x0-47, y0-13, note, 14)
        # On the periodic grid the right endpoint is not duplicated.
        span = 1. if case == "E08" else np.ptp(x)
        for f in (0, .5, 1):
            yp = y0+f*h
            svg.append(f'<path d="M{x0} {yp:g}h{w:g}" stroke="#dbe5eb"/>')
            label(x0-7, yp+5, f"{upper-f*(upper-lower):.3g}", 13, anchor="end")
            label(x0+f*w, y0+h+26, f"{x[0]+f*span:g}", 13, anchor="middle")
        label(x0+w/2, y0+h+47, xlabel, 14, anchor="middle")
        xs = x0+w*(x-x[0])/span
        ys = y0+h*(upper-y)/(upper-lower)
        if case == "E07":
            path = "".join(f"M{a:.2f},{y0+h}V{b:.2f}" for a, b in zip(xs, ys, strict=True))
        else:
            path = "M"+" ".join(f"{a:.2f},{b:.2f}" for a, b in zip(xs, ys, strict=True))
        svg.append(f'<path d="{path}" stroke="{color}" stroke-width="1.6" fill="none"/>')
        if (case == "E06" and name in ("w4detune", "w4drive")) or (case == "E01" and name == "noise"):
            line = (f"M{x0+w*33/80:g} {y0}v{h}" if case == "E06" else
                    f"M{x0} {y0+h*(upper+6)/(upper-lower):g}h{w:g}")
            svg.append(f'<path d="{line}" stroke="#7b8893" stroke-dasharray="4 4"/>')
    return "\n".join(svg+["</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=TITLES)
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    stem = args.case.lower()+"-profiles"
    table, plot = (args.out/(stem+suffix) for suffix in (".csv", ".svg"))
    if table.exists() or plot.exists():
        parser.error("choose another output directory")
    args.out.mkdir(exist_ok=True, parents=True)
    print(f"PID {os.getpid()} / {args.case} / {args.backend}", file=sys.stderr, flush=True)
    panels, rows = [], []
    for name, project in experiments(args.case):
        run = Simulation(project).run(backend=args.backend, outputs=["trajectory"])
        if run.status != "completed":
            raise RuntimeError(run.message)
        data = measure(args.case, name, run)
        panels.append((name, data))
        xlabel, x, ylabel, y, values, note = data
        print(name, note, file=sys.stderr, flush=True)
        s = run.summary
        metadata = dict(preset=project.preset, variant=name, backend=s["runtime"]["backend"],
                        pycme=s["runtime"]["pycme"], modes=s["modes"], h_s=run.project.solver["step"],
                        steps=s["steps"], K=s["sample_every"], x_label=xlabel, y_label=ylabel)
        readings = json.dumps(values, allow_nan=False, separators=(",", ":"))
        for j, (a, b) in enumerate(zip(x, y, strict=True)):
            rows.append(dict(**metadata, x=a, y=b, measurements=readings if j == 0 else ""))
    svg = figure(args.case, args.backend, panels)
    with table.open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with plot.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(svg)
    print(json.dumps(dict(status="completed", case=args.case, backend=args.backend,
                          table=str(table), figure=str(plot), rows=len(rows))))


if __name__ == "__main__":
    main()
