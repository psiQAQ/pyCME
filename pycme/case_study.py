"""Reproducible local scans and paired seed experiments for E09–E12."""
from collections import Counter
from contextlib import closing
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
from scipy.fft import set_workers

from .analysis import analyze, flatten, reading_unit, trajectory_identity
from .archive import load_result, save_result
from .batch_workers import SolverPool
from .case_protocols import experiments, prepare_point
from .dark import cw_levels
from .ensemble import _json, _write_json, process_bytes
from .instability import gain
from .jsonio import check_keys
from .normalized import scales
from .oscillations import band_phase, oscillation
from .output import new_file
from .patterns import D2, paired_statistics, wilson
from .replay import environment


def _signature(data):
    encoded = json.dumps(data, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def _environment(backend):
    saved = environment()
    saved["backend"] = backend
    if backend == "cuda":
        from .cuda import info
        saved["cuda"] = info()
    return saved


def _identity(project):
    return hashlib.sha256(project.to_json(include_analysis=True).encode()).hexdigest()


def _state(metrics, total):
    """Finite-window candidates only. The 1e−4 port check assumes an ideal bus."""
    if not len(total) or not total.mean() or metrics["status"] != "completed":
        return "undetermined"
    if metrics["period"]:
        return "oscillating"
    if np.ptp(total)/total.mean() > .001 or (
            metrics["eta"] == 1. and metrics["balance"] is not None and abs(metrics["balance"]) > 1.e-4):
        return "unsettled"
    if metrics["pattern"]["comb_fraction"] <= 1.e-8:
        return "cw"
    count = metrics["pattern"]["peak_count"]
    return "single" if count == 1 else ("multiple" if count > 1 else "undetermined")


def _early_growth(p, r):
    # The linear rate is a field rate. Fit pair amplitudes only over 5 ≤ T ≤ 20.
    t = r.time*scales(p.model)[0]
    mask = (t >= 5.-1.e-10) & (t <= 20.+1.e-10)
    rho = abs(cw_levels(1., 1.15**2)[0])**2
    metrics = {}
    for k in (8, 9, 10):
        metrics[f"gain_{k}"] = float(gain(k, alpha=1., beta=-2*D2, rho=rho))
        pair = np.linalg.norm(r.amplitudes[mask][:, abs(p.model.mu) == k], axis=1)
        metrics[f"growth_{k}"] = (float(np.polyfit(t[mask], np.log(pair), 1)[0])
                                  if len(pair) >= 3 and np.min(pair) > 0 else None)
    return metrics


def angular_readings(traces):
    """Compare two fixed interleaved sets of probes, apart from the cavity mean."""
    t, a, b = (traces[k] for k in ("time", "even", "odd"))
    p, q = (oscillation(t, y).period for y in (a, b))
    period = phase = corr = None
    if p and q and abs(p/q-1.) <= .05:
        period = p
        phase, corr = band_phase(t, a, b, 1/period)
    return dict(period=period, phase_rad=phase, correlation=corr,
                even_span=float(np.ptp(a)/a.mean()) if a.mean() else None,
                odd_span=float(np.ptp(b)/b.mean()) if b.mean() else None)


def measure_point(name, p, r, *, cancelled=None):
    """Use the same diagnostics as the ordinary result view, with protocol windows."""
    options = {}
    if name == "herr":
        options.update(first=0, frame="highest")
    report = analyze(p, r, cancelled=cancelled, **options)
    metrics = report.metrics
    if name.startswith("lucas"):
        # Only this protocol assigns a measured linewidth to its normalized T.
        frequency = metrics["frequency"]
        metrics["frequency_hz"] = frequency*scales(p.model)[0] if frequency else None
    if name == "bao":
        # The default bands straddle the pump. Also compare the two negative bands.
        metrics["wing_phase_rad"] = None
        if metrics["frequency"] and p.model.mu[0] <= -15:
            selected = slice(report.selection["first"], report.selection["last"]+1)
            mu = p.model.mu
            wing = r.amplitudes[selected, (mu >= -15) & (mu <= -6)]
            power = (abs(wing)*scales(p.model)[1])**2
            phase, _ = band_phase(report.traces["time"], report.traces["band_a"],
                                  power.sum(axis=1), metrics["frequency"])
            metrics["wing_phase_rad"] = phase
    if name == "selection":
        metrics.update(_early_growth(p, r))
    if name == "alternating":
        metrics["probes"] = angular_readings(report.traces)
    if name in ("shift", "map-a", "map-b"):
        from .shift import controls
        c = controls(p)
        metrics.update(delta=c.delta, s=c.s, delta_p=c.delta_p)
    metrics.update(frame=report.selection["frame"], steps=r.steps, samples=len(r.time),
                   h=p.solver["step"]*scales(p.model)[0])
    total = report.traces["total"]
    metrics["total_span"] = float(np.ptp(total)/total.mean()) if total.mean() else None
    return metrics, _state(metrics, total)


def _label(row):
    if row["status"] != "completed":
        return row["status"]
    return str(row["metrics"]["pattern_order"] or "undetermined")


def _statistics(rows):
    before, after = ([_label(row) for row in rows[i::2]] for i in (0, 1))
    stats = paired_statistics(before, after)
    stats["classes"] = {}
    stats["strongest"] = {}
    for i, (key, labels) in enumerate((("before", before), ("after", after))):
        stats["classes"][key] = {
            label: dict(count=n, rate=n/len(labels), interval=wilson(n, len(labels)))
            for label, n in Counter(labels).items()}
        stats["strongest"][key] = dict(Counter(
            str(row["metrics"]["pattern"]["strongest_pair"] or "undetermined")
            if row["status"] == "completed" else row["status"] for row in rows[i::2]))
    stats["unfinished"] = sum(row["status"] != "completed" for row in rows)
    stats["failed"] = sum(row["status"] == "failed" for row in rows)
    return stats


class CaseStudy:
    """A view of ordered receipts. Only completed points may seed continuation."""

    def __init__(self, folder, manifest):
        self.folder = folder
        self.manifest = manifest
        self.name = manifest["name"]
        self.backend = manifest["environment"]["backend"]
        self.points = experiments(self.name, **manifest["options"])
        self.rows = [dict(status="pending") for _ in self.points]
        self.fields = {}
        self.status = "pending"

    @property
    def statistics(self):
        if self.name == "selection":
            return _statistics(self.rows)
        return dict(Counter(row["status"] for row in self.rows))

    def project(self, index):
        if type(index) is not int or not 0 <= index < len(self.points):
            raise ValueError("invalid study point")
        point = self.points[index]
        p = prepare_point(point, self.fields.get(point.parent))
        if self.rows[index].get("input", _identity(p)) != _identity(p):
            raise ValueError("recreated input differs from the saved record")
        return p

    def replay(self, index, *, cancelled=None, progress=None, extend=False):
        """Reuse a full record when present. Otherwise recompute this exact input."""
        from . import run_project
        p = self.project(index)
        row = self.rows[index]
        if row["status"] != "completed":
            raise ValueError("this point is not complete")
        if extend:
            if self.name not in ("map-a", "map-b", "shift"):
                raise ValueError("extended replay is available only for E11")
            from .shift import helgason
            args = self.points[index].values.copy()
            args.update(finish=2*args["finish"], samples=2*args["samples"]-1)
            p = helgason(**args)
        elif self.manifest["full"]:
            saved, r = load_result(self.folder/f"result-{index+1:04}.h5")
            if (_identity(saved) != row["input"] or r.status != "completed"
                    or r.runtime["backend"] != self.backend or not self._matches(index, saved, r)):
                raise ValueError("full record does not match the study point")
            return saved, r
        if _environment(self.backend) != self.manifest["environment"]:
            raise ValueError("study environment changed. Start a new study.")
        r = run_project(p, backend=self.backend, cancelled=cancelled, progress=progress)
        if not extend and r.status == "completed" and not self._matches(index, p, r):
            raise ValueError("recalculated field differs from the saved study point")
        return p, r

    def _matches(self, index, project, result):
        row = self.rows[index]
        if index in self.fields and not np.array_equal(result.amplitudes[-1], self.fields[index]):
            return False
        if "trajectory" in row:
            return trajectory_identity(project, result) == row["trajectory"]
        # Early trial receipts predate the field digest. Check their recorded observables.
        metrics, state = measure_point(self.name, project, result)
        return _signature(metrics) == _signature(row["metrics"]) and state == row["state"]

    def export_csv(self, path):
        """Use one line per task. Column headings identify the units."""
        data = []
        keys = {}
        for i, (point, row) in enumerate(zip(self.points, self.rows, strict=True)):
            raw = dict(task=i+1, study=self.name, preset=point.preset, path=point.path,
                       parent=point.parent+1 if point.parent is not None else None,
                       backend=self.backend, **point.values, **row)
            flat = dict(flatten(raw))
            keys.update(dict.fromkeys(flat))
            data.append(flat)
        with new_file(path) as temp, temp.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([f"{key} [{reading_unit(key)}]" if key.startswith("metrics.") else key
                             for key in keys])
            for row in data:
                writer.writerow([row.get(k) for k in keys])


def _point_path(folder, i):
    return folder/f"point-{i+1:04}.json"


def _write_point(study, index, row, p, result):
    save_field = study.name != "selection" and row["status"] == "completed"
    field = result.amplitudes[-1].copy() if save_field else None
    if study.folder is not None:
        if study.manifest["full"] and row["status"] == "completed":
            h5 = study.folder/f"result-{index+1:04}.h5"
            if h5.exists():
                # A prior interruption can leave a complete HDF5 before its receipt.
                other, old = load_result(h5)
                if (old.runtime["backend"] != study.backend
                        or trajectory_identity(other, old) != row["trajectory"]):
                    raise ValueError("another result already occupies this study point")
            else:
                save_result(h5, p, result)
        record = dict(index=index, point=asdict(study.points[index]), study=_signature(study.manifest),
                      row=row, field=[field.real.tolist(), field.imag.tolist()] if save_field else None)
        _write_json(_point_path(study.folder, index), dict(record, signature=_signature(record)))
    if save_field:
        field.flags.writeable = False
        study.fields[index] = field
    study.rows[index] = row


def load_case_study(folder):
    """Open summaries without requiring the original device or running an experiment."""
    folder = Path(folder)
    manifest = _json(folder/"case-study.json")
    check_keys(manifest, "study", ("format", "version", "name", "options", "environment", "full"))
    if (manifest["format"] != "pycme-case-study" or type(manifest["version"]) is not int
            or manifest["version"] != 1 or type(manifest["full"]) is not bool
            or not isinstance(manifest["environment"], dict)
            or manifest["environment"].get("backend") not in ("cpu", "cuda")):
        raise ValueError("invalid case study manifest")
    check_keys(manifest["options"], "study options", ("mode", "seed_start", "pairs", "extended",
                                                       "grid_size", "delta_span", "power_span"))
    study = CaseStudy(folder, manifest)
    for i, point in enumerate(study.points):
        path = _point_path(folder, i)
        if not path.exists():
            continue
        data = _json(path)
        check_keys(data, "study record", ("index", "point", "study", "row", "field", "signature"))
        signature = data.pop("signature")
        row = data["row"]
        if (data["index"] != i or data["study"] != _signature(manifest)
                or _signature(data) != signature or data["point"] != asdict(point)
                or not isinstance(row, dict) or row.get("status") not in ("completed", "failed")):
            raise ValueError("invalid study record")
        if point.parent is not None and point.parent not in study.fields:
            raise ValueError("missing parent record")
        if row["status"] == "completed":
            if not isinstance(row.get("metrics"), dict) or not isinstance(row.get("input"), str):
                raise ValueError("missing study record metrics")
            if row.get("state") not in ("single", "multiple", "cw", "undetermined", "unsettled", "oscillating"):
                raise ValueError("invalid study record state")
            project = study.project(i)
            if _identity(project) != row["input"]:
                raise ValueError("recreated input differs from the saved record")
            if study.name != "selection":
                values = np.asarray(data["field"])
                if (values.ndim != 2 or values.dtype.kind not in "iuf" or values.shape[0] != 2
                        or not np.isfinite(values).all()):
                    raise ValueError("invalid study record field")
                field = values[0]+1j*values[1]
                if len(field) != len(project.initial):
                    raise ValueError("invalid study record field size")
                field.flags.writeable = False
                study.fields[i] = field
            if manifest["full"] and not (folder/f"result-{i+1:04}.h5").is_file():
                raise ValueError("missing full study record")
        study.rows[i] = row
    study.status = _status(study.rows)
    return study


def _status(rows):
    if any(row["status"] == "failed" for row in rows):
        return "failed"
    return "completed" if all(r["status"] == "completed" for r in rows) else "cancelled"


def _cuda_batch(p, count):
    """Bound a group by host storage, including its one shared integration table."""
    from math import prod
    from .cuda import MAX_BATCH, MAX_STORAGE
    from .cuda_plan import device_bytes, schedule_layout

    n = len(p.initial)
    if p.protocol is None:
        intervals = [(0, len(p.time_s)-1)]
    else:
        intervals = [(start, end) for start, end, _ in p.parts]
    if p.scan is not None or p.protocol is not None:
        count = 1
    width = min(count, MAX_BATCH)
    table = device = 0
    for start, end in intervals:
        _, shape = schedule_layout(p.time_s[start:end+1], p.scan, p.solver["step"])
        table = max(table, 8*prod(shape))
        width = min(width, (MAX_STORAGE-table)//p.estimated_bytes)
        device = max(device, device_bytes(width, n, end-start, n, shape))
    if width < 1 or device > MAX_STORAGE:
        raise MemoryError("CUDA study exceeds 1 GiB buffer budget")
    return width, width*p.estimated_bytes+table, device


def study_budget(points, *, full=False, workers=1, backend="cpu"):
    """Estimate host, disk and device bytes. Batch counts are upper bounds."""
    disk, largest = 65536, 0
    cache = {}
    counts = Counter()
    for point in points:
        # All seeds and all points of a given map share the same output size.
        key = (point.preset, *(point.values.get(k) for k in
                             ("modes", "step", "samples", "sample", "end", "finish", "duration")))
        if key not in cache:
            independent = type(point)(point.preset, point.values)
            cache[key] = prepare_point(independent)
        counts[key] += 1
        p = cache[key]
        size, n, samples = p.estimated_bytes, len(p.initial), len(p.time_s)
        disk += 16384+64*n if "seed" not in point.values else 16384
        if full:
            disk += 262144+samples*(24+16*n)+256*n
        largest = max(largest, size)
    if backend == "cpu":
        return largest + process_bytes(workers, len(points), largest), disk, 0

    # Each continuation chain has at most one runnable point. Different
    # presets (notably Qi with/without a seed pair) may share a CUDA launch.
    roots = sum(point.parent is None for point in points)
    ram = device = 0
    for key, p in cache.items():
        count = sum(counts[k] for k, q in cache.items() if k == key or _compatible(p, q))
        _, host, buffers = _cuda_batch(p, min(roots, count))
        ram, device = max(ram, host), max(device, buffers)
    return ram, disk, device


def _compatible(p, q):
    return (p.scan is None and q.scan is None and p.protocol is None and q.protocol is None and
            len(p.initial) == len(q.initial) and p.solver == q.solver and np.array_equal(p.time_s, q.time_s))


def _next_group(study, width):
    inputs = []
    total = 0
    for i, point in enumerate(study.points):
        if study.rows[i]["status"] != "pending":
            continue
        if point.parent is not None and point.parent not in study.fields:
            continue
        p = study.project(i)
        if study.backend == "cuda" and not inputs:
            width, _, _ = _cuda_batch(p, width)
        if study.backend == "cuda" and inputs and not _compatible(inputs[0][1], p):
            break
        if total+p.estimated_bytes > 2**30:
            break
        inputs.append((i, p))
        total += p.estimated_bytes
        if len(inputs) == width:
            break
    return inputs


def run_case_study(name, *, mode="teaching", seed_start=42, pairs=None, extended=False,
                   grid_size=None, delta_span=.2, power_span=.1, folder=None, full=False,
                   backend="cpu", workers=1, resume=False, cancelled=None, progress=None,
                   completed=None):
    """Execute finite case comparisons and optional, resumable point receipts.

    Progress receives (completed task count, total). The completed callback receives
    (zero-based index, row). Seed experiments retain the recipe and metrics by
    default. Other studies also retain the last field at each point.
    """
    if backend not in ("cpu", "cuda") or type(workers) is not int or workers not in (1, 2, 4):
        raise ValueError("choose CPU with 1, 2 or 4 workers, or CUDA with one host")
    if backend == "cuda" and workers != 1:
        raise ValueError("CUDA requires one host process")
    if type(full) is not bool or type(resume) is not bool or ((full or resume) and folder is None):
        raise ValueError("full storage and resume require a study folder")
    options = dict(mode=mode, seed_start=seed_start, pairs=pairs, extended=extended,
                   grid_size=grid_size, delta_span=delta_span, power_span=power_span)
    points = experiments(name, **options)
    ram, disk, _ = study_budget(points, full=full, workers=workers, backend=backend)
    if ram > 2**30:
        raise MemoryError("study exceeds 1 GiB working budget. Use fewer CPU processes.")
    manifest = dict(format="pycme-case-study", version=1, name=name, options=options,
                    environment=_environment(backend), full=full)
    folder = Path(folder) if folder is not None else None
    if resume:
        study = load_case_study(folder)
        if manifest != study.manifest:
            raise ValueError("study options or computing environment do not match")
    else:
        if folder is not None:
            if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
                raise FileExistsError("choose an empty or new study folder")
            if shutil.disk_usage(folder.parent).free < disk:
                raise OSError("insufficient free space for the selected storage policy")
            folder.mkdir(exist_ok=True)
            _write_json(folder/"case-study.json", manifest)
        study = CaseStudy(folder, manifest)
    width = 128 if backend == "cuda" else workers
    count = sum(row["status"] != "pending" for row in study.rows)
    if progress:
        progress(count, len(points))
    with closing(SolverPool(workers, len(points))) as pool, set_workers(1):
        while not (cancelled and cancelled()):
            inputs = _next_group(study, width)
            if not inputs:
                break
            if backend == "cpu":
                results = pool.run(inputs, cancelled, None)
            else:
                from .cuda import run_group
                results = run_group([p for _, p in inputs], cancelled=cancelled,
                                    expected_device=manifest["environment"]["cuda"])
            for (i, p), result in zip(inputs, results, strict=True):
                if result.status == "cancelled" or (cancelled and cancelled()):
                    study.status = "cancelled"
                    return study
                row = dict(status=result.status, input=_identity(p), message=result.message)
                if result.status == "completed":
                    try:
                        metrics, state = measure_point(name, p, result, cancelled=cancelled)
                    except InterruptedError:
                        study.status = "cancelled"
                        return study
                    row.update(metrics=metrics, state=state, trajectory=trajectory_identity(p, result))
                _write_point(study, i, row, p, result)
                count += 1
                if completed:
                    completed(i, row)
                if progress:
                    progress(count, len(points))
            del results, result
    study.status = _status(study.rows)
    return study
