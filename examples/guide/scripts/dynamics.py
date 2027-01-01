"""E09–E12 | Literature comparisons from individual pyCME trajectories.

Run in the repository root, either from this directory or after exporting:
    python examples/guide/scripts/dynamics.py --case yu
    python dynamics.py --case branch --full --out my-results

The default is CPU. An installed CUDA backend can run the same grids except
lucas90 and herr, whose widest windows need CPU. --full adds points or
controls, keeping each integration step fixed. Output files are never replaced.

Each CSV row is one simulation. T = κt/2, h_T is the RK4 step, K the number
of steps between saved fields, alpha is pump detuning in half-linewidths,
X = F² is normalized drive power. Energies, powers and spans are ratios unless
specified. A blank measured value means unavailable, never zero. A reported
state describes a finite observation window only. No trajectories are saved.
"""
import argparse
import csv
from dataclasses import dataclass, replace
from decimal import Decimal
from html import escape
import json
import math
import os
from pathlib import Path
import sys
from typing import Callable

import numpy as np

# A downloaded copy beside pyproject.toml already has pycme on sys.path.
here = Path(__file__).resolve().parent
if here.parts[-3:] == ("examples", "guide", "scripts"):
    sys.path.insert(0, str(here.parents[2]))

import pycme
from pycme import breathers, patterns, radiation, shift
from pycme.case_metrics import measure_point
from pycme.normalized import scales


@dataclass(frozen=True)
class Point:
    group: str
    preset: str
    prepare: Callable
    inputs: dict
    inherit: bool = False


def both_paths(points):
    """Repeat the grid, passing the entire complex field only on the second pass."""
    yield from points
    for i, point in enumerate(points):
        yield replace(point, group="continued", inherit=i > 0)


def breathing(name, full):
    if name == "yu":
        # Yu Fig. 1(a,b). The SI conversion changes more than one coefficient.
        for key in ("yu", "yusi", "yustable", "yufine"):
            if key == "yufine" and not full:
                continue
            fine = key == "yufine"
            yield Point(key, f"E09-{key}-v1", breathers.yu, dict(
                alpha=8. if key == "yustable" else 4.5,
                source="si" if key == "yusi" else "printed",
                modes=321 if fine else 257, step=.000625 if fine else .00125))
    elif name == "bao":
        # Bao Fig. 4(d). Repeat at a wider window and a smaller step if requested.
        yield Point("no Raman", "E09-bao-v1", breathers.bao,
                    dict(modes=513, step=.000625))
        if full:
            yield Point("wide", "E09-bao-v1", breathers.bao,
                        dict(modes=769, step=.0003125, samples=3001))
    else:
        # Lucas Fig. 6. Eq. (3) initializes every independent solve.
        high = name == "lucas90"
        f = 9. if high else 4.4
        grid = breathers.lucas_grid(f, fine=name == "lucas-fine")
        if not full:
            grid = {"lucas44": (5.6, 5.8, 6., 6.2, 6.4, 6.6),
                    "lucas-fine": (6.05, 6.10, 6.15),
                    "lucas90": (13.3, 14.8, 16.8)}[name]
        key = "E09-lucas90-v1" if high else "E09-lucas44-v1"
        yield from both_paths([
            Point("independent", key, breathers.lucas,
                  dict(f=f, alpha=a, modes=1537 if high else 1025,
                       step=math.pi/(6400 if high else 3200))) for a in grid])


def trains(name, full):
    # Qi Figs. 5–7. The paired noise study is a local control.
    if name == "selection":
        for seed in range(42, 42+(64 if full else 3)):
            for case in ("free", "roll"):
                yield Point(case, f"E10-{case}-v1", patterns.qi, dict(case=case, seed=seed))
    elif name == "branch":
        count = 17 if full else 4
        yield from both_paths([
            Point("independent", "E10-roll-v1", patterns.qi, dict(
                case="roll", alpha=1.+3.4*i/count, f=1.15+1.15*i/count,
                end=80. if i == 0 else (60. if i == count else 8.), sample=.05,
                modes=385, step=.0025)) for i in range(count+1)])
    elif name == "instability":
        grid = range(23700, 24001, 50) if full else (23800, 23900, 24000)
        stages = [(4.4, 2.3, 80.), (4., 2.3, 30.)]+[(4., k/10000, 40.) for k in grid]
        for i, (alpha, f, end) in enumerate(stages):
            yield Point("continued", "E10-train-v1", patterns.qi, dict(
                case="train", alpha=alpha, f=f, end=end, sample=.05,
                modes=385, step=.0025), inherit=i > 0)
    else:
        arms = [(2.40, 1.e-6, 10)]
        if full:
            arms += [(2.38, 1.e-6, 10), (2.40, 0., 10), (2.39, 1.e-6, 20)]
        for f, kick, count in arms:
            for i in range(count):
                # Inject at μ = +4 once. Later segments use the previous final field.
                yield Point(f"F={f:.2f}, kick={kick:g}", "E10-train-v1", patterns.qi, dict(
                    case="alternating", alpha=4., f=f, end=200., sample=.05,
                    modes=385, step=.0025, kick=kick if i == 0 else 0.), inherit=i > 0)


def conversion(name, full):
    # Helgason Fig. 2. Hold preparation fixed throughout each grid, including s = 0.
    reference = "A" if name == "map-a" else "B"
    delta, x, s = shift.POINTS[reference]
    base = dict(reference=reference, modes=1025, step=.00125)
    if name == "shift":
        grid = range(-550, -449, 5) if full else (-510, -500, -490)
        for k in [*grid, 0]:
            yield Point("B", "E11-b-v1", shift.helgason, dict(**base, s=k/100))
    else:
        # Construct the decimal coordinates before converting to solver floats.
        radius = 4 if full else 1
        grid = [Decimal(i)/radius for i in range(-radius, radius+1)]
        for j in grid:
            for i in grid:
                yield Point(reference, f"E11-{reference.lower()}-v1", shift.helgason, dict(
                    **base, s=s, delta=float(Decimal(str(delta))+i*Decimal(".2")),
                    x=float(Decimal(str(x))*(1+j*Decimal(".1")))))


def dispersion(name, full):
    if name == "herr":
        # Herr Fig. 4. Use the wider windows even in the four-point comparison.
        for key, (b, d3) in radiation.HERR_SCANS.items():
            modes = 385 if d3 else (2049 if key == "E12-weak-v1" else 513)
            yield Point(key.split("-")[1], key, radiation.herr_scan, dict(
                b=b, d3=d3, modes=modes, step=.00015625 if d3 else .0003125))
        if full:
            # Additional unshifted control at the same b as both signs of D3.
            yield Point("no D3", "E12-herrplus-v1", radiation.herr_scan,
                        dict(b=.04, d3=0., modes=385, step=.00015625))
        return
    # Cherenkov Figs. 1, 3. Keep h small on the entire detuning sweep.
    if name == "radiation":
        grid = [i/1.e5 for i in range(700, 801, 25)] if full else [.0075]
        points = [(r, 10.) for r in [-v for v in reversed(grid)]+[0., *grid]]
    else:
        points = [(.0075, float(a)) for a in range(10, 21, 2 if full else 4)]
    for r, alpha in points:
        tag = "plus" if r > 0 else ("minus" if r < 0 else "zero")
        yield Point(tag, f"E12-{tag}-v1", radiation.cherenkov, dict(
            r=r, alpha=alpha, step=.00015625 if name == "detuning" else .0003125))


def readings(name, m):
    """Only resolved oscillations have a frequency. Keep raw controls and reasons."""
    if name in ("yu", "bao") or name.startswith("lucas"):
        return dict(peak_T=m["peak"]["period"], comb_T=m["comb"]["period"],
                    peak_cycles=m["peak"]["cycles"], comb_cycles=m["comb"]["cycles"],
                    frequency_Hz=m.get("frequency_hz"), mirror_rad=m.get("phase_rad"),
                    mirror_corr=m.get("correlation"), wing_rad=m.get("wing_phase_rad"))
    if name in ("selection", "branch", "instability", "alternating"):
        shape = m["pattern"]
        row = dict(pattern_order=m["pattern_order"], peaks=shape["peak_count"], lattice=shape["spacing"],
                   pair=shape["strongest_pair"], P16_P8=shape["harmonic_ratio"],
                   off_lattice=shape["off_lattice"], fwhm_rad=m["fwhm_rad"])
        if name == "selection":
            for k in (8, 9, 10):
                for key in ("growth", "gain"):
                    row[f"{key}_{k}_per_T"] = m[f"{key}_{k}"]
        if name == "alternating":
            row.update({"local_"+k: v for k, v in m["probes"].items()})
        return row
    if name == "shift" or name.startswith("map-"):
        return {key: m[key] for key in ("delta", "s", "delta_p", "eta", "external",
                                         "residual_pump", "balance", "storage", "port_residual")}
    spectrum = m["spectrum"]
    row = dict(b=m["b"], r=m["r"], left_mu=spectrum["left"]["mu"],
               right_mu=spectrum["right"]["mu"], moment=spectrum["moment"],
               root_mu=m["roots"][0] if m["roots"] else None)
    if name == "herr":
        row.update(D3_over_kappa=m["r"]*m["b"], fwhm_rad=m["fwhm_rad"],
                   peak_to_mean=m["peak_to_mean"], ripple_plus=m.get("ripple_positive"),
                   ripple_minus=m.get("ripple_negative"))
    else:
        row.update(v_rad_per_T=m["speed"], v_peak_rad_per_T=m["peak_speed"],
                   v_z=m["speed_z"], predicted_v_z=m["prediction"]["speed_z"],
                   predicted_mu=m["prediction"]["center"])
    return row


def simulate(name, full, backend):
    rows = []
    previous = None
    for index, point in enumerate(CASES[name](name, full), 1):
        args = point.inputs.copy()
        if point.inherit:
            args["initial"] = previous
        p = point.prepare(**args)
        p.preset = point.preset
        p = p.as_path()
        print(f"{name} {index}: {point.group} {point.inputs}", file=sys.stderr, flush=True)
        result = pycme.run_project(p, backend=backend)
        if result.status != "completed" or result.final_field is None:
            raise RuntimeError(f"{name} {index}: {result.status} {result.message}")
        previous = result.final_field.copy()
        rate = scales(p.model)[0]
        m, state = measure_point(name, p, result)
        row = dict(case=name, index=index, group=point.group, parent=index-1 if point.inherit else None,
                   preset=p.preset, inputs=json.dumps(point.inputs, separators=(",", ":")),
                   backend=result.runtime["backend"], pycme=result.runtime["pycme"],
                   modes=m["modes"], h_T=m["h"], K=p.sampling.every, steps=m["steps"],
                   samples=m["samples"], end_T=result.final_time*rate,
                   start_T=m["start"], stop_T=m["stop"], frame_T=m["frame_time"],
                   alpha=m["alpha"], X=m["x"], F=math.sqrt(m["x"]), state=state,
                   period_T=m["period"], period_reason=m["reason"], total_span=m["total_span"],
                   comb_span=m["comb_span"], internal=m["internal"], **readings(name, m))
        if name == "selection":
            row.update(seed=point.inputs["seed"])
        if name == "alternating":
            row.update(elapsed_T=row["end_T"]+(rows[-1]["elapsed_T"] if point.inherit else 0.))
        rows.append(row)
        del result
    return rows


CASES = dict.fromkeys(("yu", "lucas44", "lucas-fine", "lucas90", "bao"), breathing)
CASES.update(dict.fromkeys(("selection", "branch", "instability", "alternating"), trains))
CASES.update(dict.fromkeys(("shift", "map-a", "map-b"), conversion))
CASES.update(dict.fromkeys(("radiation", "detuning", "herr"), dispersion))


# Small offline SVG plots. Keep the original measured values in the CSV.
INK, FAINT, GRID = "#172e49", "#486581", "#d7e2e9"
BLUE, RED = "#007978", "#be4b28"


class Chart:
    def __init__(self, title, subtitle, height=434):
        self.svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" '
            f'viewBox="0 0 920 {height}" role="img" font-family="Segoe UI, sans-serif">',
            f'<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>',
            '<rect width="100%" height="100%" fill="white"/>']
        self.text(30, 39, title, 26, bold=True)
        self.text(30, 69, subtitle, 18, color=FAINT)

    def text(self, x, y, label, size=18, anchor="start", color=INK, bold=False):
        weight = 650 if bold else 400
        self.svg.append(f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" '
                        f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>')

    def rect(self, x, y, width, height, color):
        self.svg.append(f'<rect x="{x:g}" y="{y:g}" width="{width:g}" '
                        f'height="{height:g}" rx="3" fill="{color}"/>')

    def finish(self):
        return "\n".join(self.svg+["</svg>", ""])


def bars(title, subtitle, data):
    chart = Chart(title, subtitle, height=112+len(data)*66)
    largest = max((value or 0 for _, value, _ in data), default=0.) or 1.
    for i, (label, value, note) in enumerate(data):
        y = 120+i*66
        chart.text(176, y, label, 19, "end")
        chart.rect(195, y-20, 345, 24, "#eef3f6")
        if value is not None:
            chart.rect(195, y-20, 345*value/largest, 24, BLUE)
        chart.text(562, y, note, 18, bold=True)
    return chart.finish()


def lines(title, units, xlabel, x, series, ticks=None):
    """One or two series on a common grid. Never connect across missing data."""
    chart = Chart(title, units)
    values = [v for _, ys in series for v in ys if v is not None]
    if not values:
        chart.text(460, 222, "No resolved values in this window", 22, "middle")
        return chart.finish()
    low, high = min(values), max(values)
    target = (high-low)/5 or max(abs(high)*.05, .1)
    scale = 10**math.floor(math.log10(target))
    step = next(n*scale for n in (1, 2, 2.5, 5, 10) if n*scale >= target)
    first = math.floor(low/step-.06)
    last_tick = math.ceil(high/step+.06)
    if low >= 0:
        first = max(0, first)

    def px(v):
        return 113+730*(v-min(x))/(max(x)-min(x))

    def py(v):
        return 338-225*(v/step-first)/(last_tick-first)

    for tick in range(first, last_tick+1):
        v = tick*step
        chart.rect(109, py(v), 740, 1, GRID)
        chart.text(98, py(v)+6, f"{v:.6g}", 17, "end", FAINT)
    indices = range(len(x)) if len(x) <= 8 else np.linspace(0, len(x)-1, 6).round().astype(int)
    for i in indices:
        label = ticks[i] if ticks else f"{x[i]:.5g}"
        chart.text(px(x[i]), 369, label, 17, "middle", FAINT)
    chart.text(478, 408, xlabel, 18, "middle", bold=True)
    for j, (label, values) in enumerate(series):
        color = (BLUE, RED)[j]
        dash = ' stroke-dasharray="8 7"' if j else ""
        chart.text(115+j*370, 100, ("◇  " if j else "●  ")+label, 17, color=color, bold=True)
        last = None
        for u, v in zip(x, values, strict=True):
            if v is None:
                last = None
                continue
            a, b = px(u), py(v)
            if last is not None:
                chart.svg.append(f'<path d="M{last} L{a:g},{b:g}" fill="none" '
                                 f'stroke="{color}" stroke-width="2.8"{dash}/>')
            if j:
                chart.svg.append(f'<path d="M{a:g},{b-9:g} l9,9 -9,9 -9,-9 Z" '
                                 f'stroke="{color}" stroke-width="2.5" fill="none"/>')
            else:
                chart.svg.append(f'<circle cx="{a:g}" cy="{b:g}" r="5" fill="{color}"/>')
            last = f"{a:g},{b:g}"
    return chart.finish()


def efficiency_map(rows):
    deltas = sorted({round(r["delta"], 6) for r in rows})
    powers = sorted({round(r["X"], 6) for r in rows}, reverse=True)
    cells = {(round(r["delta"], 6), round(r["X"], 6)): r for r in rows}
    chart = Chart(f'Helgason · Fig. 2     Preparation {rows[0]["group"]},  s = {rows[0]["s"]:g}',
                  'External conversion (%)   ·   * transient or unresolved   ·   T = 60', 552)
    w, h = 738/len(deltas), 366/len(powers)
    size = 22 if len(powers) == 3 else 16
    for i, x in enumerate(powers):
        y = 97+i*h
        chart.text(115, y+h/2+6, f"{x:g}", 17, "end", FAINT)
        for j, delta in enumerate(deltas):
            left = 129+j*w
            r = cells[delta, x]
            value = r["external"]
            shade = min(1., value)
            # The tint saturates at 100%. Preserve the instantaneous value in text.
            color = f"rgb({230-round(224*shade)},{245-round(148*shade)},{245-round(135*shade)})"
            suffix = "" if r["state"] in ("single", "multiple", "cw") else "*"
            label = ("<0.1" if 0 < value < .001 else f"{100*value:.1f}")+suffix
            chart.rect(left, y, w-4, h-4, color)
            chart.text(left+w/2-2, y+h/2+4, label, size, "middle",
                       "white" if shade >= .65 else INK, bold=True)
    for j, d in enumerate(deltas):
        chart.text(129+(j+.5)*w-2, 487, f"{d:g}", 17, "middle", FAINT)
    chart.text(29, 278, "X", 19, "middle", bold=True)
    chart.text(498, 527, "Bare-cavity detuning Δc", 19, "middle", bold=True)
    return chart.finish()


def comparison(rows):
    name = rows[0]["case"]
    if name == "yu":
        labels = dict(yu="Printed", yusi="SI", yustable="Δ = 8", yufine="321 modes")
        data = []
        for r in rows:
            span, period = 100*r["comb_span"], r["period_T"]
            note = f"{span:.1f}%     P = {period:.6f}" if period else f"{span:.2g}%     no joint period"
            data.append((labels[r["group"]], span, note))
        return bars("Yu · Fig. 1(a,b)     Is the peak breathing?",
                    "Non-pump intensity range / mean   ·   P in units of T, measured over T = 20–40", data)
    if name == "bao":
        data = []
        for r in rows:
            for key, label in (("mirror_rad", "Mirror"), ("wing_rad", "Wing")):
                phase = r[key]
                value = abs(phase) if phase is not None else None
                note = f"|Δφ| = {value:.5f} rad" if value is not None else "no joint period"
                data.append((f'{r["modes"]} · {label}', value, note))
        return bars("Bao · Fig. 4(d)     Phase of band-power oscillations",
                    "Reference μ = −5…−1   ·   mirror +1…+5   ·   wing −15…−6   ·   no Raman", data)
    if name.startswith("lucas"):
        series = []
        for group in ("independent", "continued"):
            selected = [r for r in rows if r["group"] == group]
            values = [r["frequency_Hz"]/1000 if r["frequency_Hz"] else None for r in selected]
            series.append((group, values))
        detail = "     Δ spacing 0.05" if name == "lucas-fine" else ""
        return lines(f'Lucas · Fig. 6     f = {rows[0]["F"]:g}{detail}',
                     "Breathing frequency (kHz)   ·   gaps mark unresolved oscillations",
                     "Detuning Δ", [r["alpha"] for r in selected], series)
    if name == "selection":
        labels = sorted({r["pattern_order"] for r in rows if r["pattern_order"] is not None} | {8, 9, 10})+[None]
        data = []
        for group in ("free", "roll"):
            orders = [r["pattern_order"] for r in rows if r["group"] == group]
            for k in labels:
                label = f"k = {k}" if k else "?"
                count = orders.count(k)
                data.append((f"{group}     {label}", count, f"{count} / {len(orders)}"))
        return bars("Qi · Fig. 5     Does seeding select eight periods?",
                    "Paired noise seeds at T = 160   ·   roll adds ±8   ·   ? includes every unresolved case", data)
    if name == "branch":
        paths = [(group, [100*r["internal"] for r in rows if r["group"] == group])
                 for group in ("independent", "continued")]
        return lines("Qi · Fig. 5     From rolls to a pulse train",
                     "Non-pump fraction (%)   ·   F rises from 1.15 to 2.30",
                     "Detuning α", [r["alpha"] for r in rows if r["group"] == "independent"], paths)
    if name == "instability":
        return lines("Qi · Fig. 6(d,e), path B     A finite hold at each drive",
                     "Non-pump fraction at the end of each hold (%)   ·   equal spacing denotes stage order",
                     "Successive (α, F)", list(range(len(rows))),
                     [("continued", [100*r["internal"] for r in rows])],
                     [f'{r["alpha"]:g}, {r["F"]:g}' for r in rows])
    if name == "alternating":
        panels = []
        for group in dict.fromkeys(r["group"] for r in rows):
            selected = [r for r in rows if r["group"] == group]
            panels.append(lines(f"Qi · Figs. 6–7     {group}",
                                "Intensity range / mean (%)   ·   last 100 T of each segment",
                                "Elapsed T", [r["elapsed_T"] for r in selected],
                                [("even probes", [100*r["local_even_span"] for r in selected]),
                                 ("ring average", [100*r["total_span"] for r in selected])]))
        if len(panels) == 1:
            return panels[0]
        inner = "".join(panel.replace("<svg ", f'<svg y="{434*i}" ', 1)
                        for i, panel in enumerate(panels))
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 {434*len(panels)}">{inner}</svg>\n'
    if name == "shift":
        data = []
        for r in rows:
            value = r["external"]*100
            note = f'{value:.5g}%     Δp = {r["delta_p"]:.2f}'
            if r["state"] not in ("single", "multiple", "cw"):
                note += " *"
            data.append((f's = {r["s"]:g}', value, note))
        return bars("Helgason · Fig. 2     Shifted pump and zero control",
                    "External conversion   ·   Δc = 5.32, X = 0.32   ·   * transient or unresolved", data)
    if name.startswith("map-"):
        return efficiency_map(rows)
    if name in ("radiation", "detuning"):
        ratio = name == "radiation"
        label = "r = D₃ / D₂" if ratio else "Detuning α"
        x = [r["r"] if ratio else r["alpha"] for r in rows]
        peaks = [r["left_mu"] or r["right_mu"] or "—" for r in rows]
        return lines("Cherenkov · Figs. 1, 3     Drift and remote peak",
                     "Drift dz/dT   ·   z = θ / √(2b)   ·   — means no accepted remote peak",
                     label+"   /   peak mode μ", x,
                     [("simulated", [r["v_z"] for r in rows]),
                      ("Eq. (30)", [r["predicted_v_z"] for r in rows])],
                     [f"{value:g} / {mu}" for value, mu in zip(x, peaks)])
    if name == "herr":
        data = []
        for r in rows:
            label = f'b = {r["b"]:g}' if not r["r"] else ("+D₃" if r["r"] > 0 else "−D₃")
            width = r["fwhm_rad"]
            far = r["left_mu"] or r["right_mu"]
            note = f"{1000*width:.2f} mrad" if width else "unresolved"
            data.append((label, width, note+(f"     μ = {far:+d}" if far else "")))
        return bars("Herr · Fig. 4     Dispersion and pulse width",
                    "FWHM at maximum peak / mean   ·   b = D₂ / κ   ·   ±D₃ at b = 0.04", data)
    raise ValueError(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", choices=CASES, required=True)
    parser.add_argument("--full", action="store_true", help="include all grid points or extra controls")
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--out", type=Path, default=Path.cwd(), help="output directory")
    args = parser.parse_args()
    if args.backend == "cuda" and args.case in ("herr", "lucas90"):
        parser.error("Use CPU for these mode counts. The CUDA kernel has no matching FFT.")
    stem = "dyn-"+args.case+("-full" if args.full else "")
    args.out.mkdir(parents=True, exist_ok=True)
    table, plot = (args.out/(stem+ext) for ext in (".csv", ".svg"))
    if table.exists() or plot.exists():
        parser.error(f"Choose a new --out directory. Existing {stem} results are preserved.")
    print(f"PID {os.getpid()} · {args.backend}", file=sys.stderr, flush=True)
    rows = simulate(args.case, args.full, args.backend)
    figure = comparison(rows)
    with table.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with plot.open("x", encoding="utf-8", newline="") as file:
        file.write(figure)
    print(json.dumps(dict(case=args.case, backend=args.backend, simulations=len(rows),
                          table=str(table), plot=str(plot), status="completed")))


if __name__ == "__main__":
    main()
