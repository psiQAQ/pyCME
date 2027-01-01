"""Controlled CPU and CUDA measurements. Run python -m benchmarks.mode_cost."""

import argparse
from dataclasses import replace
import json
import math

from benchmarks.cuda import benchmark_environment, field_errors, noise_option, run_set
from pycme import Project
from pycme.cuda_plan import RADICES
from pycme.normalized import normalized_project
from pycme.project import CENTER_NOISE


def trial(n, seed, *, algorithm=CENTER_NOISE, steps=16384):
    """Hold the input band, drive, time interval, step and output grid fixed across windows."""
    base = normalized_project(modes=n, seed=seed, x=3., alpha=-2., end_alpha=3.1,
                              d2=.12, stop=.375, finish=.5, step=.5/steps, samples=33)
    noise = replace(base.perturbation, mu_min=-3, mu_max=3, algorithm=algorithm)
    return Project(base.model, noise, base.time_s, normalized=True,
                   scan=base.scan, **base.solver)


def measure(n, batches, *, algorithm=CENTER_NOISE, steps=16384):
    projects = [trial(n, seed, algorithm=algorithm, steps=steps) for seed in range(42, 42+max(batches))]
    reference, host = run_set(projects[:1], "cpu")
    if reference[0].steps != steps:
        raise ValueError("Unexpected step count")
    rows = []
    for count in batches:
        results, timing = run_set(projects[:count], "cuda")
        _, error = field_errors(results[0].amplitudes, reference[0].amplitudes)
        rows.append(dict(count=count, cuda=timing, first_seed_max_rel=float(max(error)),
                         runtime=dict(results[0].runtime)))
    return dict(n=n, m=math.prod(RADICES[n]), steps=steps, algorithm=algorithm, cpu=host, groups=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modes", nargs="+", type=int, choices=tuple(RADICES), default=list(RADICES))
    parser.add_argument("--batches", nargs="+", type=int, choices=(1, 8, 32, 64), default=[1],
                        help="Consecutive independent launches per measurement")
    noise_option(parser)
    parser.add_argument("--steps", type=int, choices=(8192, 16384), default=16384)
    options = parser.parse_args()
    if 1281 in options.modes and options.steps == 8192:
        parser.error("1281 modes require --steps 16384 for linear stability in this sweep")
    environment = benchmark_environment()
    for n in options.modes:
        data = measure(n, options.batches, algorithm=options.algorithm, steps=options.steps)
        print(json.dumps(dict(**environment, **data), allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
