"""Five E03 observations per trajectory using the current fixed-step solver.

Run from the repository root. The historical 1,000-seed table used an older
time grid. This generator writes a fresh table to a new file.
"""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from dataclasses import dataclass

import numpy as np

from scipy.stats import binomtest

from pycme import Simulation
from pycme.jaramillo import fixed_power
from pycme.observables import pulse_metrics
from pycme.project import CENTER_NOISE, LEGACY_NOISE


FIGURE_COUNTS = (6, 12, 38, 117, 277, 312, 194, 37, 7)


@dataclass(frozen=True)
class Distribution:
    samples: int
    counts: np.ndarray
    cdf: np.ndarray
    mode: tuple
    interval: tuple[float, float]
    distance: float


def distribution(peaks):
    """Pass one count per valid independent sample, including zeros."""
    if not len(peaks):
        return None
    values = np.asarray(peaks)
    if (values.ndim != 1 or values.dtype.kind not in "iu"
            or np.any(values < 0) or np.any(values > 32768)):
        raise ValueError("invalid peak count")
    counts = np.bincount(values.astype(int), minlength=len(FIGURE_COUNTS))
    n = len(values)
    cdf = np.cumsum(counts)/n
    ref = np.pad(np.cumsum(FIGURE_COUNTS)/1000, (0, len(cdf)-len(FIGURE_COUNTS)),
                 constant_values=1.)
    interval = binomtest(int(counts[1]), n).proportion_ci()
    return Distribution(n, counts, cdf, tuple(np.flatnonzero(counts == max(counts)).tolist()),
                        tuple(interval), float(np.max(np.abs(cdf-ref))))


TIMES_US = ("1.30", "1.475", "1.65", "1.825", "2.00")
FRAMES = [520, 590, 660, 730, 800]


def summarize(observations):
    """Keep the pairing across times when counting changes from the final frame."""
    samples = np.asarray(observations)
    final = samples[:, -1]
    return {
        time: {"counts": np.bincount(values).tolist(),
               "changed": int(np.count_nonzero(values != final))}
        for time, values in zip(TIMES_US, samples.T, strict=True)
    }


def compare_pairs(legacy, current):
    """Compare counts in seed order. Resample *pairs* for the single-region difference."""
    legacy, current = np.asarray(legacy), np.asarray(current)
    if not len(legacy) or legacy.shape != current.shape:
        raise ValueError("Expected two nonempty lists in the same seed order")
    old, new = distribution(legacy), distribution(current)
    length = max(len(old.cdf), len(new.cdf))
    cdf_old, cdf_new = (np.pad(d.cdf, (0, length - len(d.cdf)), constant_values=1.)
                        for d in (old, new))
    transitions = Counter(zip(legacy.tolist(), current.tolist(), strict=True))
    differences = (current == 1).astype(int) - (legacy == 1).astype(int)
    # Canonicalize only after pairing. Expanding a transition table or changing
    # the batch order must give the same finite set of bootstrap resamples.
    differences.sort()
    rng = np.random.Generator(np.random.PCG64(20261227))
    draws = np.concatenate([rng.choice(differences, (200, len(legacy))).mean(axis=1)
                            for _ in range(100)])
    return {
        "pairs": len(legacy),
        "same": int(np.count_nonzero(legacy == current)),
        "transitions": [[a, b, n] for (a, b), n in sorted(transitions.items())],
        "cdf_gap": float(np.max(np.abs(cdf_new - cdf_old))),
        "single_difference": float(differences.mean()),
        "paired_95": np.quantile(draws, [.025, .975]).tolist(),
        "legacy_single_95": old.interval,
        "current_single_95": new.interval,
        "legacy_paper_gap": old.distance,
        "current_paper_gap": new.distance,
    }


def collect(count, algorithm, backend, seed=10000):
    rows = []
    for index in range(count):
        p = fixed_power(seed + index, algorithm=algorithm).as_path()
        result = Simulation(p).run(backend=backend, outputs=["trajectory"])
        if result.status != "completed":
            raise RuntimeError(f"seed {seed + index}: {result.message}")
        r = result.trajectory
        if r.steps != 800000 or r.amplitudes.shape != (801, 513):
            raise ValueError(f"Invalid E03 grid at seed {seed + index}")
        np.testing.assert_allclose(r.time[FRAMES]*1e6, np.array(TIMES_US, float), rtol=1e-14, atol=0.)
        rows.append([pulse_metrics(p.model, r.amplitudes[j]).count for j in FRAMES])
        print(index+1, "/", count, flush=True)
    return np.asarray(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=8)
    parser.add_argument("--paired", nargs="?", type=int, const=8, metavar="N",
                        help="Compare two initial-noise conventions on N seeds")
    parser.add_argument("--backend", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--out", type=Path, default=Path("histograms-current.json"))
    options = parser.parse_args()
    count = options.count if options.paired is None else options.paired
    if not 1 <= count <= 1000:
        parser.error("use 1 to 1000 seeds")
    if options.out.exists():
        parser.error("choose a new output file")
    print(f"PID {os.getpid()} · {CENTER_NOISE}", flush=True)
    current = collect(count, CENTER_NOISE, options.backend)
    figures = summarize(current)
    if options.paired:
        legacy = collect(count, LEGACY_NOISE, options.backend)
        figures = compare_pairs(legacy[:, -1], current[:, -1])
        figures.update(legacy=summarize(legacy), current=summarize(current))
    with options.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(figures, out, allow_nan=False, indent=2)
        out.write("\n")
