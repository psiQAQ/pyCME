"""Recompute E04 grid and three additional cuts. Save scalar observations only."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from pycme import cuda
from pycme.observables import cavity_energy
from pycme.project import CENTER_NOISE
from pycme.research import diagnose
from .points import holds


def measure(targets, backend):
    started = perf_counter()
    points = []
    for project, r, delta, x in holds(targets, backend):
        energy = cavity_energy(project.model, r.amplitudes)
        value = diagnose(project.model, r.time, energy, r.final_field)
        if (r.steps != 720000 or r.amplitudes.shape != (721, 513)
                or not np.isfinite(energy).all()):
            raise ValueError(f"Invalid E04 data at delta={delta} X={x}")
        points.append({
            "delta": round(delta, 10), "x": x, "candidate": value.candidate,
            "peaks": int(value.peaks), "energy_pj": round(float(value.energy_j) * 1e12, 8),
            "span": round(float(value.span), 8),
        })
        print(len(points), "/", len(targets), round(perf_counter()-started, 1), flush=True)
    print(Counter(p["candidate"] for p in points), flush=True)
    return points


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=3, help="grid width, 17 for the historical layout")
    parser.add_argument("--backend", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--out", type=Path, default=Path("atlas-current.json"))
    args = parser.parse_args()
    if args.size < 2 or args.out.exists():
        parser.error("choose at least two coordinates per axis and a new output file")
    print(f"PID {os.getpid()}", flush=True)
    xs = np.linspace(0., 10.5, args.size)
    matrix = [(float(d), float(x)) for x in xs for d in np.linspace(0., 6.21, args.size)]
    cuts = [(d, float(x)) for x in xs for d in (2.5, 3.9, 4.8)]
    rows = measure(matrix + cuts, args.backend)
    output = {"python": sys.version.split()[0], "numpy": np.__version__,
              "algorithm": CENTER_NOISE, "device": cuda.info() if args.backend == "cuda" else "cpu",
              "grid": rows[:len(matrix)], "cuts": rows[len(matrix):]}
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(output, out, allow_nan=False, separators=(",", ":"))
        out.write("\n")
