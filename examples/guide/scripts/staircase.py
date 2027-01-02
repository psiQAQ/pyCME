"""E02. Compare a descending power step to the fields on either side.

Read Herr et al., Nature Photonics 8, 145 (2014), Fig. 3(a-c).
Run beside pyproject.toml or from examples/guide/scripts:
    python staircase.py --out results
Add --backend cuda to include the GPU run. DOP853 always uses CPU.
The local ramp is a teaching choice. Chaotic histories can diverge.
"""

import argparse
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np
import scipy

here = Path(__file__).resolve().parent
if here.parts[-3:] == ("examples", "guide", "scripts"):
    sys.path.insert(0, str(here.parents[2]))

from pycme import Simulation, example
from pycme.observables import cavity_energy, pulse_metrics


def snapshots(project, amplitudes, frames):
    model = project.model
    if amplitudes.shape != (1001, 101) or not np.isfinite(amplitudes).all():
        raise ValueError("Expected a complete, finite 101-mode E02 trajectory")
    kappa = model.kappa[model.pump_index]
    u = amplitudes * np.sqrt(2 * model.g0 / kappa)
    data = {
        "trace": np.sum(np.abs(u)**2, axis=1).round(7).tolist(),
        "energy_pj": (cavity_energy(model, amplitudes) * 1e12).round(8).tolist(),
        "frames": [],
    }
    for frame in frames:
        index = frame - 1
        snapshot = u[index]
        metrics = pulse_metrics(model, amplitudes[index])
        data["frames"].append({
            "sample": frame,
            "detuning": round(2 * project.detuning_at(project.time_s[index]) / kappa, 8),
            "count": int(metrics.count),
            "modes": np.column_stack((snapshot.real, snapshot.imag)).round(11).tolist(),
        })
    return data


def generate(gpu=False):
    version = {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__}
    adaptive, fixed = dict(version), dict(version, seed=42, normalized_step=.005)
    rows = []
    reference = None
    for key in (["42", "43", "cpu", "cuda"] if gpu else ["42", "43", "cpu"]):
        rk4 = key in ("cpu", "cuda")
        p = example("E02-rk4-v1" if rk4 else "E02-ramp-v1")
        if key == "43":
            p = p.with_noise(seed=43, rms=p.perturbation.rms)
        calc = Simulation(p)
        result = calc.run(backend=key if rk4 else "cpu",
                          outputs=["trajectory", "cavity_total", "cavity_comb",
                                   "through_total", "through_comb"])
        if result.status != "completed" or (rk4 and result.summary["steps"] != 50000):
            raise RuntimeError(result.message or "unexpected step count")
        r = result.trajectory
        output = fixed if rk4 else adaptive
        output["algorithm"] = p.perturbation.algorithm
        frames = [481, 721, 769, 817, 865, 913, 961, 1001]
        if rk4:
            frames[6:6] = [933, 934, 938, 942, 944]
        run = snapshots(p, r.amplitudes, frames)
        if key == "cuda":
            output.update(device=r.runtime["device"], cuda_bindings=r.runtime["cuda_bindings"])
        pulses = [pulse_metrics(p.model, a) for a in r.amplitudes]
        counts = [pulse.count for pulse in pulses]
        if key == "cpu":
            reference = r.amplitudes
        if key == "cuda":
            # Keep the actual phases and ring positions in the error metric.
            error = np.linalg.norm(r.amplitudes-reference, axis=1)/np.linalg.norm(reference, axis=1)
        if rk4:
            run["regions_913_961"] = counts[912:961]
        print(key, [(f["sample"], round(run["trace"][f["sample"]-1], 4), f["count"])
                    for f in run["frames"]], file=sys.stderr, flush=True)
        output[key] = run
        rate = p.model.kappa[p.model.reference_index]/2
        detuning = p.program.detuning(0, r.time)/rate
        for i, t in enumerate(r.time):
            rows.append(dict(method=p.solver["method"], backend=r.runtime["backend"],
                             seed=p.perturbation.seed, steps=r.steps, frame=i+1, T=t*rate,
                             zeta=detuning[i], mean_intensity=run["trace"][i],
                             energy_pJ=run["energy_pj"][i], regions=counts[i],
                             cavity_W=result.curves["cavity_total"][i],
                             comb_W=result.curves["cavity_comb"][i],
                             through_mW=1e3*result.curves["through_total"][i],
                             through_comb_mW=1e3*result.curves["through_comb"][i],
                             peak_W=pulses[i].peak_w,
                             relative_l2_vs_cpu_rk4=error[i] if key == "cuda" else ""))
    return adaptive, fixed, rows


def figure(rows):
    # Focus on late plateaus. Plot the same saved frames on both axes.
    series = {}
    for r in rows:
        if r["frame"] >= 721:
            key = f'{r["method"]}  /  {r["backend"].upper()}  /  seed {r["seed"]}'
            series.setdefault(key, []).append(r)
    height = 144 + len(series)*170
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" '
           'font-family="Segoe UI, DejaVu Sans, sans-serif" fill="#193751">',
           '<rect width="100%" height="100%" rx="10" fill="white"/>',
           '<text x="30" y="38" font-size="23" font-weight="bold">E02    What changes across a power step?</text>',
           '<text x="30" y="68" font-size="16">101 modes    /    slow time T = 180 to 250    /    hold begins at T = 240</text>']
    for i, (name, data) in enumerate(series.items()):
        y = 132+i*170
        svg.append(f'<text x="30" y="{y-24}" font-size="16" font-weight="bold">{name}</text>')
        for j, (key, label, color) in enumerate((("mean_intensity", "Mean intensity", "#087d78"),
                                                  ("regions", "Half-maximum regions", "#b44b22"))):
            x = 72 + 452*j
            limit = max(2, 2*int(np.ceil(max(r[key] for r in rows if r["frame"] >= 721)/2)))
            svg.append(f'<text x="{x+383}" y="{y-24}" fill="{color}" text-anchor="end">{label}</text>')
            for k in (0, 1, 2):
                z = y+45*k
                svg.append(f'<path d="M{x},{z}h383" stroke="#dbe5eb"/>')
                svg.append(f'<text x="{x-12}" y="{z+4}" font-size="13" text-anchor="end">{limit*(2-k)//2}</text>')
            for t in (180, 200, 220, 240, 250):
                u = x+383*(t-180)/70
                svg.append(f'<text x="{u}" y="{y+109}" text-anchor="middle" font-size="13">{t}</text>')
                if t == 240:
                    svg.append(f'<path d="M{u},{y}v90" stroke="#59798c" stroke-dasharray="4 4"/>')
            pts = " ".join(f'{x+383*(r["T"]-180)/70:.2f},{y+90*(1-r[key]/limit):.2f}' for r in data)
            svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.8"/>')
    svg.append(f'<text x="30" y="{height-18}" fill="#4b6478" font-size="14">A region is a connected part of the ring above half of that frame’s peak. Counts alone do not establish stability.</text>')
    return "\n".join(svg+["</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    folder = args.out
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder/n for n in ("e02-steps.csv", "e02-steps.svg", "staircase.json", "staircase-rk4.json")]
    if any(p.exists() for p in paths):
        parser.error("choose a different output directory to preserve previous results")
    print(f"PID {os.getpid()}", file=sys.stderr, flush=True)
    adaptive, fixed, rows = generate(args.backend == "cuda")
    chart = figure(rows)
    with paths[0].open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with paths[1].open("x", encoding="utf-8", newline="\n") as f:
        f.write(chart)
    for path, data in zip(paths[2:], (adaptive, fixed), strict=True):
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, allow_nan=False, separators=(",", ":"))
            f.write("\n")
    print(json.dumps(dict(status="completed", files=list(map(str, paths)), rows=len(rows))))


if __name__ == "__main__":
    main()
