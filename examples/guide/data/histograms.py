"""Recompute the five E03 teaching histograms from a complete CUDA run."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pycme.cuda_replay import CudaBatch
from pycme.project import CENTER_NOISE, LEGACY_NOISE
from pycme.research import distribution
from pycme.study import Study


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


def collect(folder, study):
    batch = CudaBatch.create(folder, study, radius=256, step=2.5e-12)
    rows = []

    def capture(index, status):
        if status != "completed" or index != len(rows):
            raise RuntimeError(f"run {index}: {status}")
        record = batch.record(index)
        noise = record.project.perturbation
        if (noise.seed != study.seed + index or noise.algorithm != study.algorithm
                or record.steps != 800002 or record.fields.shape != (801, 513)
                or not np.isfinite(record.fields).all() or not np.isfinite(record.energy).all()):
            raise ValueError(f"Invalid E03 record at {index}")
        np.testing.assert_allclose(record.time[FRAMES] * 1e6, np.array(TIMES_US, float),
                                   rtol=1e-14, atol=0.)
        rows.append(record.counts[FRAMES])
        if len(rows) % 64 == 0 or len(rows) == study.tasks:
            print(len(rows), "/", study.tasks, flush=True)

    batch.run(completed=capture)
    if batch.last_status != "completed" or len(rows) != study.tasks:
        raise RuntimeError(batch.last_status)
    return np.asarray(rows)


def measure(folder, study):
    return summarize(collect(folder, study))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paired", nargs="?", type=int, const=1000, metavar="N",
                        help="Print paired results for N seeds without modifying teaching data")
    parser.add_argument("--save-pairs", action="store_true",
                        help="With --paired 1000, also replace the paired transition table")
    options = parser.parse_args()
    if options.paired is not None and not 1 <= options.paired <= 1000:
        parser.error("--paired requires 1 to 1000 seeds")
    if options.save_pairs and options.paired != 1000:
        parser.error("--save-pairs requires --paired 1000")
    plan = Study(seed=10000, count=options.paired or 1000, algorithm=CENTER_NOISE)
    print(f"PID {os.getpid()} · {plan.algorithm}", flush=True)
    build = Path(__file__).resolve().parents[3] / "build"
    build.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=build) as work:
        current = collect(Path(work) / "E03", plan)
        if options.paired:
            print(LEGACY_NOISE, flush=True)
            baseline = Study(seed=plan.seed, count=plan.count, algorithm=LEGACY_NOISE)
            legacy = collect(Path(work) / "legacy", baseline)
            figures = compare_pairs(legacy[:, -1], current[:, -1])
            figures.update(legacy=summarize(legacy), current=summarize(current))
            print(json.dumps(figures, allow_nan=False, indent=2))
            if options.save_pairs:
                Path(__file__).with_name("seed-transitions.json").write_text(
                    json.dumps(figures["transitions"], separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n",
                )
        else:
            Path(__file__).with_suffix(".json").write_text(
                json.dumps(summarize(current), allow_nan=False, separators=(",", ":")) + "\n",
                encoding="utf-8", newline="\n",
            )
