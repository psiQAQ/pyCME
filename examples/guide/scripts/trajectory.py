"""Reproduce textbook §18.8 from the pyCME source root.

    python trajectory.py --backend cuda --device 0 --out trajectory
    python trajectory.py --backend cuda --full --out trajectory-full
    python trajectory.py --out cpu-controls

CUDA adds a comparison with the CPU reference. CPU alone runs
the perturbation and growth experiments. --full adds the held-out seeds
and a halved step on the same sampling grid. No GUI or plotting package.
The input is the unmodified examples/soliton_sweep.json shipped with pyCME.
"""

import argparse
import csv
from html import escape
import json
from pathlib import Path
import sys

import numpy as np

# A downloaded copy can live anywhere when launched from the source root.
here = Path(__file__).resolve().parent
root = here.parents[2] if here.parts[-3:] == ("examples", "guide", "scripts") else Path.cwd()
if not (root/"examples/soliton_sweep.json").is_file():
    raise FileNotFoundError("Run from the pyCME source root containing examples/soliton_sweep.json")
sys.path.insert(0, str(root))

from pycme import Project, run_project
from pycme.fourier import reconstruct
from pycme.normalized import scales
from pycme.observables import cavity_energy
from pycme.sweep import CRITERIA, classify_sweep


def run(p, device=None):
    backend = "cuda" if device is not None else "cpu"
    r = run_project(p, backend=backend, device=device)
    if (r.status != "completed" or r.runtime["backend"] != backend
            or (device is not None and r.runtime.get("device_index") != device)):
        raise RuntimeError(f"{backend} · {r.status} · {r.message}")
    if (r.amplitudes.shape != (len(p.time_s), len(p.model.mu))
            or r.amplitudes.dtype != np.complex128 or not np.isfinite(r.amplitudes).all()
            or not np.array_equal(r.time, p.time_s) or not np.array_equal(r.amplitudes[0], p.initial)):
        raise ValueError("Invalid field, grid or initial condition")
    return r


def write_table(path, columns, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def norm(a):
    return np.linalg.norm(a, axis=-1)


def relative(a, b):
    with np.errstate(divide="raise", invalid="raise"):
        return norm(b-a)/norm(a)


def first_crossing(t, diff):
    indices = np.flatnonzero(diff > 1e-6)
    return float(t[indices[0]]) if len(indices) else None


def fit_turns(a, b, mu):
    """Maximize the real overlap with a single translation. Keep the pump phase."""
    cross = np.conj(a)*b
    grid = np.zeros(8192, complex)
    grid[mu % len(grid)] = cross
    i = np.argmax(np.fft.ifft(grid).real)
    x = (i if i <= len(grid)//2 else i-len(grid))/len(grid)
    for _ in range(6):
        terms = cross*np.exp(2j*np.pi*x*mu)
        curvature = np.sum(mu**2*terms.real)
        if curvature <= 0:
            raise ValueError("No isolated maximum of the pulse overlap")
        x -= np.sum(mu*terms.imag)/(2*np.pi*curvature)
    return float(x)


def compare_fields(t, mu, a, b, energy_a, energy_b, captured):
    raw = relative(a, b)
    modal = relative(np.abs(a)**2, np.abs(b)**2)
    with np.errstate(divide="raise", invalid="raise"):
        energy = np.abs(energy_b-energy_a)/energy_a
    peak = np.argmax(raw)
    result = dict(first_above_1e_6_T=first_crossing(t, raw), peak_T=t[peak],
                  maximum=raw[peak], energy_difference_at_peak=energy[peak], stable=None)
    aligned = np.full(len(t), None)
    if captured:
        # Estimate once at T = 197. Applying a new fit to each frame would hide drift.
        k = np.argmin(abs(t-197))
        window = (t >= 192-1e-9) & (t <= 202+1e-9)
        turns = fit_turns(a[k], b[k], mu)
        diff = relative(a[window], b[window]*np.exp(2j*np.pi*turns*mu))
        aligned[window] = diff
        result["stable"] = dict(turns=turns, fit_T=t[k], frames=len(diff),
                                max_raw=raw[window].max(), max_aligned=diff.max(),
                                max_modal=modal[window].max(), max_energy=energy[window].max())
    return result, dict(T=t, raw_L2=raw, modal_L2=modal, relative_energy=energy, aligned_L2=aligned)


def broadband(n, seed):
    rng = np.random.default_rng(seed)
    return rng.standard_normal(n) + 1j*rng.standard_normal(n)


def restarts(p, t, cpu, gpu, out):
    """Both arms always run on the CPU after the stated starting time."""
    rate, _ = scales(p.model)
    v = broadband(len(p.model.mu), 20270102)
    v /= norm(v)
    records, lines, curves = [], [], {}
    for start, span in ((33, 45), (46.6, 36), (192, 36)):
        if start == 33 and gpu is None:
            continue
        i = np.argmin(abs(t-start))
        field = cpu[i]
        if start == 33:
            trials = [("saved_gpu", gpu[i])]
        else:
            trials = [(str(kick), field+kick*norm(field)*v) for kick in (1e-12, -1e-12, 1e-10)]
        control = run(p.hold_state(p.time_s[i], field, span/rate))
        dt = control.time*rate
        a = control.amplitudes
        # Only the first 10 units of the T=192 control overlap the original hold.
        n = len(dt) if start != 192 else np.count_nonzero(dt <= 10+1e-9)
        replay = relative(cpu[i:i+n], a[:n]).max()
        for label, perturbed in trials:
            b = run(p.hold_state(p.time_s[i], perturbed, span/rate)).amplitudes
            diff = relative(a, b)
            records.append(dict(start=start, span=span, source=label, initial=diff[0],
                                maximum=diff.max(), final=diff[-1], control_replay_max=replay,
                                first_elapsed_T=first_crossing(dt, diff)))
            lines.extend((start, label, x, y) for x, y in zip(dt, diff, strict=True))
            if label in ("saved_gpu", "1e-12"):
                curves[start] = (dt, diff)
    write_table(out/"holds.csv", ("start_T", "source", "elapsed_T", "raw_L2"), lines)
    return records, curves


def growth(p, t, cpu, out):
    """Reset length every 0.4 T and propagate direction. No position alignment."""
    rate, _ = scales(p.model)
    rows, traces = [], []
    for start, end in ((46.6, 101), (192, 202)):
        first, last = (np.argmin(abs(t-x)) for x in (start, end))
        indices = range(first, last, 8)  # 8 samples of 0.05 each
        if indices[-1]+8 != last:
            raise ValueError("Changed time grid")

        def advance(i, field):
            return run(p.hold_state(p.time_s[i], field, .4/rate)).amplitudes[-1]

        # Recompute the unperturbed reference with exactly the same restart operation.
        controls = [advance(i, cpu[i]) for i in indices]
        replay = relative(cpu[first+8:last+1:8], np.asarray(controls)).max()
        for seed in (82, 83):
            for rel in (1e-8, 1e-10):
                v = broadband(cpu.shape[1], seed)
                logs = []
                for i, ref in zip(indices, controls, strict=True):
                    y = cpu[i] + v*(rel*norm(cpu[first])/norm(v))
                    initial = norm(y-cpu[i])
                    v = advance(i, y)-ref
                    logs.append(float(np.log(norm(v)/initial)))
                    traces.append((start, seed, rel, t[i], t[i+8], logs[-1]))
                tail = logs[len(logs)//2:]
                rows.append(dict(start=start, end=end, seed=seed, relative=rel,
                                 control_replay_max=replay, rate=sum(logs)/(end-start),
                                 tail_rate=sum(tail)/(.4*len(tail))))
    keys = ("window_T", "seed", "relative", "from_T", "to_T", "log_growth")
    write_table(out/"growth.csv", keys, traces)
    return rows


def sweep(p, device, seed):
    r = run(p, device)
    rate, _ = scales(p.model)
    h = p.solver["step"]*rate
    if r.steps != round(238/h) or len(r.time) != 4761:
        raise ValueError("Expected the original 4,761 output times")
    analysis = classify_sweep(p, r, size=4096)
    single = analysis.stages[3]
    row = dict(seed=seed, backend=r.runtime["backend"], pycme=r.runtime["pycme"],
               h=h, K=p.sampling.every, steps=r.steps, frames=len(r.time),
               captured=int(analysis.captured), complete=int(analysis.complete))
    for stage in analysis.stages:
        row[stage.name] = stage.status
        row[stage.name+"_reason"] = stage.reason
    row["period_T"] = analysis.stages[2].metrics.get("period_T")
    row["peak"] = single.metrics.get("peak")
    row["fwhm_turns"] = single.metrics.get("fwhm_turns")
    energy = cavity_energy(p.model, r.amplitudes[single.first:single.last+1])
    row["energy_J"] = float(np.mean(energy))
    print(f"{seed} · {row['backend']} · h={h:g} · single={single.status} · "
          f"five stages={analysis.complete}", file=sys.stderr, flush=True)
    return r, row


def refinements(base, devices, rows):
    """Pair identical initial fields. Seed 5 is a demonstration outside the sample."""
    for seed in (5, *range(1000, 1008)):
        p = base if seed == 5 else base.with_noise(seed=seed, rms=base.perturbation.rms)
        fine = p.with_pumps(p.pumps, sample_every=40, step=p.solver["step"]/2)
        np.testing.assert_array_equal(p.initial, fine.initial)
        np.testing.assert_allclose(p.time_s, fine.time_s, rtol=1e-13, atol=0)
        for project in ([fine] if seed == 5 else [p, fine]):
            for device in devices:
                _, row = sweep(project, device, seed)
                rows.append(row)
    counts = []
    for device in devices:
        backend = "cpu" if device is None else "cuda"
        for k in (20, 40):
            group = [r for r in rows if r["seed"] != 5 and r["backend"] == backend and r["K"] == k]
            counts.append(dict(backend=backend, K=k, n=len(group),
                               captured=sum(r["captured"] for r in group),
                               complete=sum(r["complete"] for r in group)))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--device", type=int, help="CUDA device index (default 0)")
    parser.add_argument("--full", action="store_true", help="add paired seeds and halve the step")
    parser.add_argument("--out", type=Path, default=Path("trajectory"), help="new output directory")
    args = parser.parse_args()
    if args.device is not None and (args.device < 0 or args.backend != "cuda"):
        parser.error("--device needs --backend cuda and a nonnegative index")
    devices = [None]
    if args.backend == "cuda":
        devices.append(args.device or 0)
    out = args.out
    if out.exists():
        parser.error("choose a new --out directory")
    p = Project.load(root/"examples/soliton_sweep.json")
    rate, _ = scales(p.model)
    t = p.time_s*rate
    if p.perturbation.seed != 5 or p.sampling.every != 20 or len(p.model.mu) != 97:
        raise ValueError("Use the original default sweep")
    np.testing.assert_allclose(t, np.arange(4761)*.05, atol=1e-12, rtol=0)
    out.mkdir(parents=True)
    p.save(out/"input.json")
    fields, rows = {}, []
    report = dict(criteria=CRITERIA, runtime={}, full=args.full, trajectory_sensitivity=None)
    for device in devices:
        r, row = sweep(p, device, 5)
        fields[row["backend"]] = r.amplitudes
        report["runtime"][row["backend"]] = dict(r.runtime)
        rows.append(row)
    report["default_sweeps"] = rows.copy()
    np.savez(out/"fields.npz", T=t, mu=p.model.mu, **fields)
    cpu, gpu = fields["cpu"], fields.get("cuda")
    data = None
    if gpu is not None:
        result, data = compare_fields(t, p.model.mu, cpu, gpu, cavity_energy(p.model, cpu),
                                      cavity_energy(p.model, gpu), all(row["captured"] for row in rows))
        report["trajectory_sensitivity"] = result
        write_table(out/"trajectory.csv", data.keys(), zip(*data.values(), strict=True))
    report["restarts"], curves = restarts(p, t, cpu, gpu, out)
    report["growth"] = growth(p, t, cpu, out)
    figure(out, p, t, cpu, gpu, data, curves, report["trajectory_sensitivity"])
    if args.full:
        report["counts_excluding_seed_5"] = refinements(p, devices, rows)
    write_table(out/"trajectory-trials.csv", rows[0].keys(), (row.values() for row in rows))
    report["status"] = "completed"
    text = json.dumps(report, indent=2, allow_nan=False, default=lambda v: v.item())
    (out/"summary.json").write_text(text+"\n", encoding="utf-8")
    print(text)


def figure(out, p, t, cpu, gpu, data, curves, result):
    """Use the same symbols and computed annotations in both language editions."""
    ink, muted, grid = "#16334b", "#415d72", "#ccdbe4"
    blue, amber, green = "#105f9c", "#b44717", "#007b65"
    height = 878 if gpu is not None else 440
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {height}" '
           f'width="1120" height="{height}">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<g font-family="Segoe UI,Arial,sans-serif" font-size="19">']

    def label(x, y, value, color=ink, anchor="start", size=19, weight=400):
        svg.append(f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def line(x, y, end, color=grid, width=1, dash="none"):
        svg.append(f'<path d="M{x:g} {y:g}H{end:g}" fill="none" stroke="{color}" '
                   f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def curve(xs, ys, color, dash="none"):
        pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in zip(xs, ys, strict=True))
        svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" '
                   f'stroke-linejoin="round" stroke-width="2.7" stroke-dasharray="{dash}"/>')

    def log_axis(left, right, top, bottom, maximum):
        ceiling = max(1, int(np.ceil(np.log10(max(1., maximum)))))

        def y(value):
            return top+(bottom-top)*(ceiling-np.log10(np.maximum(1e-16, value)))/(ceiling+16)

        for exponent in (*range(0, -13, -3), -16):
            level = y(10.**exponent)
            color = amber if exponent == -6 else muted
            line(left, level, right, amber if exponent == -6 else grid, 1, "6 5" if exponent == -6 else "none")
            label(left-10, level+6, ("≤" if exponent == -16 else "")+f"1e{exponent}", color, "end", 17)
        return y

    if gpu is not None:
        label(30, 40, "A    CPU ↔ GPU   ·   E(T)", size=25, weight=600)
        above = result["first_above_1e_6_T"]
        if above is not None:
            label(544, 39, f"E > 10⁻⁶  ·  T = {above:g}", amber, "middle", 20, 600)
        label(1060, 39, f"max E = {result['maximum']:.5g}  ·  T = {result['peak_T']:g}",
              blue, "end", 20, 600)
        x = 92+968*t/t[-1]
        windows = [(18.35, 29), (46.6, 101), (145, 165), (192, 202), (233, 238)]
        for roman, (start, end) in zip(("I", "II", "III", "IV", "V"), windows, strict=True):
            left, right = 92+968*np.array([start, end])/t[-1]
            svg.append(f'<rect x="{left:g}" y="94" width="{right-left:g}" height="268" fill="#e6f3f2"/>')
            label((left+right)/2, 84, roman, green, "middle", 18, 600)
        y = log_axis(92, 1060, 94, 362, result["maximum"])
        raw = data["raw_L2"]
        curve(x, y(raw), blue)
        for tick, color in ((above, amber), (result["peak_T"], blue)):
            if tick is not None:
                i = np.argmin(abs(t-tick))
                svg.append(f'<circle cx="{x[i]:g}" cy="{y(raw[i]):g}" r="6.5" '
                           f'fill="{color}" stroke="white" stroke-width="2"/>')
        for tick in (0, 40, 80, 120, 160, 200, 238):
            label(92+968*tick/t[-1], 390, tick, muted, "middle")
        label(1090, 390, "T", anchor="middle", weight=600)
        line(30, 425, 1090)

    top = height-410
    label(30, top, "B    CPU   ·   E(ΔT)", size=24, weight=600)
    end = 530 if gpu is not None else 1060
    last = max(x[-1] for x, _ in curves.values())
    y = log_axis(92, end, top+104, top+346, max(diff.max() for _, diff in curves.values()))
    for start, color, dash, left, dy in ((33, amber, "9 5", 92, 36), (46.6, blue, "none", 92, 72),
                                         (192, green, "none", 331, 72)):
        if start in curves:
            dt, diff = curves[start]
            curve(92+(end-92)*dt/last, y(diff), color, dash)
            line(left, top+dy-6, left+29, color, 3, dash)
            source = "CPU / GPU → CPU" if start == 33 else "ε = 10⁻¹²"
            label(left+38, top+dy, f"T₀ = {start:g}  ·  {source}", color, size=17)
    for tick in np.arange(0, last+1e-9, 9):
        label(92+(end-92)*tick/last, top+375, f"{tick:g}", muted, "middle")
    label(end+25, top+375, "ΔT", weight=600)

    if gpu is not None:
        label(612, top, "C    |u(θ)|²   ·   T = 197", size=24, weight=600)
        k = np.argmin(abs(t-197))
        factor = scales(p.model)[1]
        pulses = [np.abs(reconstruct(p.model, a[k], 8192)[1]*factor)**2 for a in (cpu, gpu)]
        for name, color, x0 in (("CPU", blue, 661), ("GPU", amber, 809)):
            line(x0, top+30, x0+34, color, 3)
            label(x0+45, top+36, name, color, weight=600)
        stable = result["stable"]
        if stable:
            label(661, top+72, f"Δθ / 2π = {stable['turns']:+.7g}", green, size=20)
        # Unwrap a neighborhood of the CPU pulse. Widen for large shifts or a missed capture.
        center = np.argmax(pulses[0])/8192
        width = min(.5, .125+abs(stable["turns"])) if stable else .5
        xvals = np.arange(8192)/8192
        position = (xvals-center+.5) % 1-.5
        order = np.argsort(position)
        view = order[np.abs(position[order]) <= width]
        limit = max(1, int(np.ceil(max(q.max() for q in pulses)/4)))*4
        for value in np.linspace(0, limit, 5):
            level = top+346-242*value/limit
            line(661, level, 1045)
            label(649, level+6, f"{value:g}", muted, "end")
        for q, color in zip(pulses, (blue, amber), strict=True):
            curve(853+192*position[view]/width, top+346-242*q[view]/limit, color)
        for value in np.linspace(-width, width, 5):
            label(853+192*value/width, top+375, f"{value+center:.3f}", muted, "middle", 17)
        label(853, top+401, "θ / 2π", anchor="middle", weight=600)
    svg.extend(["</g>", "</svg>", ""])
    (out/"trajectory.svg").write_text("\n".join(svg), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
