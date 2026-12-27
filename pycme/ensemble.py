"""CPU batches with immutable inputs and independently readable trajectory files."""

from dataclasses import dataclass
import json
from pathlib import Path
import shutil

import h5py
import numpy as np

from .archive import _metadata, _read, load_result, save_result
from .batch_workers import SolverPool
from .observables import cavity_energy, pulse_metrics
from .output import new_file
from .project import Project, _unique_fields
from .units import scalar


_active = set()


@dataclass(frozen=True)
class Record:
    project: Project
    status: str
    message: str
    steps: int
    indices: np.ndarray
    fields: np.ndarray
    energy: np.ndarray
    counts: np.ndarray

    @property
    def time(self):
        return self.project.time_s[:len(self.energy)]


@dataclass(frozen=True)
class Plan:
    tasks: int
    window_s: float
    keep: tuple[int, ...]
    full: bool
    prepared: bool = False
    workers: int = 1

    def __post_init__(self):
        if type(self.tasks) is not int or not 1 <= self.tasks <= 10000:
            raise ValueError("expected 1 to 10000 tasks")
        if type(self.workers) is not int or self.workers not in (1, 2, 4):
            raise ValueError("choose 1, 2 or 4 CPU processes")
        object.__setattr__(self, "window_s", scalar(self.window_s, "window_s", nonnegative=True))
        if (type(self.full) is not bool or type(self.prepared) is not bool
                or not isinstance(self.keep, (tuple, list))):
            raise ValueError("invalid retention policy")
        for i in self.keep:
            self.check(i)
        object.__setattr__(self, "keep", tuple(sorted(set(self.keep))))

    def check(self, i):
        if type(i) is not int or not 0 <= i < self.tasks:
            raise ValueError("invalid task index")

    def indices(self, i, grid, samples):
        if self.full or i in self.keep:
            return np.arange(samples)
        first = np.searchsorted(grid, np.nextafter(grid[-1]-self.window_s, -np.inf))
        return np.arange(min(int(first), samples-1), samples)


def _write_json(path, data):
    with new_file(path) as temp:
        temp.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        if _json(temp) != json.loads(json.dumps(data)):
            raise ValueError("batch metadata verification failed")


def _json(path):
    if path.stat().st_size > 1024**2:
        raise ValueError("invalid batch metadata size")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)


def load_plan(folder):
    data = _json(Path(folder)/"batch.json")
    if not isinstance(data, dict) or data.pop("format", None) != "pycme-batch-1":
        raise ValueError("unsupported batch format")
    if data.keys() - {"prepared", "workers"} != {"tasks", "window_s", "keep", "full"}:
        raise ValueError("invalid batch plan")
    return Plan(**data)


def budget(projects, plan):
    """Estimate inputs, active solvers, transfer buffers and the output folder."""
    if len(projects) != plan.tasks:
        raise ValueError("task count mismatch")
    disk, inputs, largest = 65536, 0, 0
    for i, p in enumerate(projects):
        n, m = p.time_s.size, p.model.mu.size
        frames = len(plan.indices(i, p.time_s, n))
        size = len(p.to_json().encode())
        disk += int(1.1*(2*size + 65536 + 24*n + (16*m+8)*frames))
        inputs += size + 128*m + 8*n
        largest = max(largest, p.estimated_bytes + 8*size + 1024*m)
    return largest + inputs + process_bytes(plan.workers, plan.tasks, largest), disk


def process_bytes(workers, tasks, largest):
    if workers == 1 or tasks == 1:
        return 0
    # Reserve the child interpreter, its imports and space for IPC copies.
    return min(workers, tasks)*(96*2**20 + 2*largest)


def analyze_record(p, result):
    """Use the original output grid before choosing what to keep."""
    if p.protocol is not None:
        raise ValueError("legacy SI records do not support segmented projects")
    if result.project_json != p.to_json():
        raise ValueError("trajectory does not match its project")
    energy = cavity_energy(p.model, result.amplitudes)
    counts = np.array([pulse_metrics(p.model, a).count for a in result.amplitudes], dtype="i8")
    return Record(p, result.status, result.message, result.steps, np.arange(len(result.time)),
                  result.amplitudes, energy, counts)


def _store(folder, plan, i, p, result):
    n = len(result.time)
    indices = plan.indices(i, p.time_s, n)
    record = analyze_record(p, result)
    energy, counts = record.energy, record.counts
    with new_file(folder/f"{i:06d}.h5") as temp:
        with h5py.File(temp, "w") as f:
            f.attrs.update(_metadata(p))
            f.attrs.update(result.runtime)
            f.attrs.update(dict(batch_version=1, task=i, status=result.status,
                                message=result.message, steps=result.steps, samples=n,
                                min_step_s=result.min_step, max_step_s=result.max_step,
                                h5py=h5py.__version__, analysis="periodic-half-height-v1"))
            source = np.frombuffer(result.project_json.encode(), "u1")
            for key, array, unit in (("project_json", source, "UTF-8"),
                                     ("indices", indices, "1"), ("energy", energy, "J"),
                                     ("counts", counts, "1"), ("time", result.time, "s"),
                                     ("amplitudes", result.amplitudes[indices], "sqrt(photon)")):
                ds = f.create_dataset(key, data=array, fletcher32=True)
                ds.attrs["units"] = unit
        saved = _load(temp, plan, i, p)
        if (not np.array_equal(saved.fields, result.amplitudes[indices])
                or not np.array_equal(saved.energy, energy)
                or not np.array_equal(saved.counts, counts)):
            raise ValueError("batch record verification failed")


def _load(path, plan, i, p):
    if p.protocol is not None:
        raise ValueError("legacy SI records do not support segmented projects")
    with h5py.File(path, "r") as f:
        if set(f) != {"indices", "counts", "energy", "time", "amplitudes", "project_json"}:
            raise ValueError("missing or unknown task dataset")
        meta = f.attrs
        expected = dict(_metadata(p), batch_version=1, task=i, dtype="complex128",
                        backend="cpu", analysis="periodic-half-height-v1")
        if any(meta.get(k) != value for k, value in expected.items()):
            raise ValueError("invalid task metadata")
        if _read(f, "project_json", None, "u1").tobytes().decode() != p.to_json():
            raise ValueError("task input does not match record")
        for key in ("pycme", "numpy", "python", "scipy", "device", "h5py"):
            if not isinstance(meta.get(key), str) or not meta[key]:
                raise ValueError(f"missing runtime metadata: {key}")
        low, high = meta.get("min_step_s"), meta.get("max_step_s")
        n, steps = meta.get("samples"), meta.get("steps")
        status, message = meta.get("status"), meta.get("message")
        if (status not in ("completed", "cancelled", "failed") or not isinstance(message, str)
                or not isinstance(n, np.integer) or not 1 <= n <= len(p.time_s)
                or not isinstance(steps, np.integer) or steps < 0
                or not all(isinstance(h, np.floating) and np.isfinite(h) for h in (low, high))
                or not 0 <= low <= high or (steps and not low) or (not steps and high)
                or (p.solver["method"] == "RK4" and steps < n-1)
                or (status == "completed" and (n != len(p.time_s) or not steps))
                or (status == "failed" and not message)):
            raise ValueError("invalid task status or sample count")
        expected_indices = plan.indices(i, p.time_s, int(n))
        indices = _read(f, "indices", expected_indices.shape, "i8", "1")
        if not np.array_equal(indices, expected_indices):
            raise ValueError("invalid retained indices")
        if not np.array_equal(_read(f, "time", (n,), "f8"), p.time_s[:n]):
            raise ValueError("invalid sample grid")
        m = p.model.mu.size
        fields = _read(f, "amplitudes", (len(indices), m), "c16")
        energy = _read(f, "energy", (n,), "f8", "J")
        counts = _read(f, "counts", (n,), "i8", "1")
        if (not np.isfinite(fields).all() or not np.isfinite(energy).all()
                or np.any(energy < 0) or np.any((counts < 0) | (counts >= m))
                or (indices[0] == 0 and not np.array_equal(fields[0], p.initial))
                or not np.array_equal(energy[indices], cavity_energy(p.model, fields))):
            raise ValueError("inconsistent field or observations")
        if any(counts[j] != pulse_metrics(p.model, a).count for j, a in zip(indices, fields)):
            raise ValueError("inconsistent peak counts")
        return Record(p, status, message, int(steps), indices, fields, energy, counts)


def read_record(folder, index):
    folder = Path(folder)
    plan = load_plan(folder)
    plan.check(index)
    project = Project.load(folder/f"{index:06d}.json")
    if plan.prepared or project.preset == "E04-hold-v1":
        source, origin = load_result(folder/"preparation.h5")
        if (origin.status != "completed" or origin.time[-1] != project.time_s[0]
                or not np.array_equal(source.model.mu, project.model.mu)
                or not np.array_equal(origin.amplitudes[-1], project.initial)):
            raise ValueError("invalid preparation for task")
    return _load(folder/f"{index:06d}.h5", plan, index, project)


def iter_records(folder):
    """Yield (status, record or None) one task at a time, including missing tasks."""
    folder = Path(folder)
    plan = load_plan(folder)
    receipt = folder/"finished.json"
    written = _json(receipt) if receipt.exists() else 0
    if type(written) is not int or not 0 <= written <= plan.tasks:
        raise ValueError("invalid batch receipt")
    for i in range(plan.tasks):
        record = None
        try:
            if (folder/f"{i:06d}.h5").exists():
                record = read_record(folder, i)
                status = record.status
            elif i < written or not (folder/f"{i:06d}.json").is_file():
                status = "damaged"
            elif (folder.resolve(), i) in _active:
                status = "running"
            elif (folder/f"{i:06d}.started").exists():
                status = "interrupted"
            else:
                status = "not_run"
        except (OSError, KeyError, ValueError, ArithmeticError):
            status = "damaged"
        yield status, record


def inventory(folder):
    return [status for status, _ in iter_records(folder)]


def run_batch(folder, projects, *, window_s, keep=(), full=False, workers=1, cancelled=None,
              progress=None, completed=None, preparation=None):
    """Write each original sampling grid once and only thin fields after analysis."""
    folder = Path(folder)
    jobs = tuple(projects)
    if (any(p.protocol is not None for p in jobs)
            or (preparation is not None and preparation[0].protocol is not None)):
        raise ValueError("legacy SI batches do not support segmented projects")
    if (any(not p.physical for p in jobs)
            or (preparation is not None and not preparation[0].physical)):
        raise ValueError("This SI batch requires physical scales. Use run_grid for uncalibrated projects.")
    plan = Plan(len(jobs), window_s, tuple(sorted(keep)), full, preparation is not None, workers)
    ram, disk = budget(jobs, plan)
    if preparation is not None:
        source, prepared = preparation
        if prepared.status != "completed" or any(
                p.time_s[0] != prepared.time[-1]
                or not np.array_equal(p.initial, prepared.amplitudes[-1]) for p in jobs):
            raise ValueError("inconsistent preparation")
        disk += source.estimated_bytes + len(source.to_json().encode())
        ram += source.estimated_bytes
    elif any(p.preset == "E04-hold-v1" for p in jobs):
        raise ValueError("E04 requires a preparation")
    if ram > 1024**3:
        raise ValueError("batch estimate exceeds 1 GiB RAM, split the tasks into smaller batches")
    if shutil.disk_usage(folder.parent).free < disk:
        raise OSError("insufficient disk space for this batch")
    folder.mkdir()
    if preparation is not None:
        save_result(folder/"preparation.h5", source, prepared)
    for i, p in enumerate(jobs):
        p.save(folder/f"{i:06d}.json")
    _write_json(folder/"batch.json", dict(format="pycme-batch-1", **vars(plan)))
    width = min(workers, plan.tasks)
    pool = SolverPool(width, plan.tasks)
    written = 0
    try:
        for first in range(0, plan.tasks, width):
            if cancelled is not None and cancelled():
                break
            group = range(first, min(first+width, plan.tasks))
            inputs = [(i, Project.load(folder/f"{i:06d}.json")) for i in group]
            for i in group:
                (folder/f"{i:06d}.started").touch(exist_ok=False)
            keys = {(folder.resolve(), i) for i in group}
            _active.update(keys)
            try:
                results = pool.run(inputs, cancelled, progress)
                for (i, p), result in zip(inputs, results, strict=True):
                    _store(folder, plan, i, p, result)
                    written += 1
                    if completed:
                        completed(i, result.status)
                if any(r.status == "cancelled" for r in results):
                    break
                del results, result
            finally:
                _active.difference_update(keys)
    finally:
        pool.close()
    _write_json(folder/"finished.json", written)
