"""Recompute E04 grid and three additional cuts. Save scalar observations only."""

from collections import Counter
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from pycme import cuda
from pycme.cuda_replay import CudaBatch
from pycme.study import Study, grid


def measure(folder, study):
    batch = CudaBatch.create(folder, study, radius=256, step=2.5e-12)
    started = perf_counter()
    points = []

    def capture(index, status):
        if status != "completed" or index != len(points):
            raise RuntimeError(f"point {index}: {status}")
        record = batch.record(index)
        row = batch.report().rows[index]
        value = row.diagnosis
        if (record.steps != 720009 or record.fields.shape != (721, 513)
                or not np.isfinite(record.fields).all() or not np.isfinite(record.energy).all()
                or record.project.initial.shape != (513,)
                or row.seed != study.seed or (row.delta, row.x) != study.targets[index]
                or value.peaks != record.counts[-1] or value.energy_j != record.energy[-1]):
            raise ValueError(f"Invalid E04 record at {index}")
        points.append({
            "delta": round(row.delta, 10), "x": row.x, "candidate": value.candidate,
            "peaks": int(value.peaks), "energy_pj": round(float(value.energy_j) * 1e12, 8),
            "span": round(float(value.span), 8),
        })
        if len(points) % 32 == 0 or len(points) == study.tasks:
            print(folder.name, len(points), round(perf_counter() - started, 1), flush=True)

    batch.run(completed=capture)
    if batch.last_status != "completed" or len(points) != study.tasks:
        raise RuntimeError(batch.last_status)
    print(Counter(p["candidate"] for p in points), flush=True)
    return points


if __name__ == "__main__":
    print(f"PID {os.getpid()}", flush=True)
    matrix = grid(0., 6.21, 17, 0., 10.5, 17, seed=42, workers=1)
    cuts = Study(targets=tuple((d, float(x)) for x in np.linspace(0., 10.5, 17)
                               for d in (2.5, 3.9, 4.8)), seed=42, workers=1)
    output = {"python": sys.version.split()[0], "numpy": np.__version__,
              "algorithm": matrix.algorithm, "device": cuda.info()}
    build = Path(__file__).resolve().parents[3] / "build"
    build.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=build) as work:
        output["grid"] = measure(Path(work) / "grid", matrix)
        output["cuts"] = measure(Path(work) / "cuts", cuts)
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(output, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
