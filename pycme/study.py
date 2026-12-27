"""Paper-specific CPU studies, review trail and reproducible table exports."""

from collections import Counter
import csv
import hashlib
import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import numpy as np

from .archive import load_result
from .ensemble import Plan, _json, iter_records, load_plan, process_bytes, read_record, run_batch
from .jaramillo import KAPPA, TARGETS, fixed_power, prepare, jump, validate_targets
from .jsonio import MAX_JSON_BYTES
from .output import new_file
from .project import CENTER_NOISE, LEGACY_NOISE, Project
from .research import Diagnosis, Distribution, FIGURE_COUNTS, LABELS, WINDOW_S, diagnose, distribution
from .units import scalar


@dataclass(frozen=True)
class Study:
    """Empty targets selects Fig. 1(b). Each Fig. 2 target uses the same preparation."""
    seed: int = 42
    count: int = 2
    targets: tuple = ()
    full: bool = False
    keep: tuple = ()
    workers: int = 1
    algorithm: str = CENTER_NOISE

    def __post_init__(self):
        if self.algorithm not in (CENTER_NOISE, LEGACY_NOISE):
            raise ValueError("unknown perturbation algorithm")
        if type(self.seed) is not int or self.seed < 0:
            raise ValueError("种子须为非负整数")
        Plan(self.tasks, WINDOW_S, self.keep, self.full, workers=self.workers)
        for delta, x in self.targets:
            scalar(delta, "Δ")
            scalar(x, "X", nonnegative=True)

    @property
    def tasks(self):
        return len(self.targets) or self.count

    @property
    def seeds(self):
        return (self.seed,) if self.targets else tuple(range(self.seed, self.seed+self.count))

    @property
    def retained(self):
        if self.full:
            return tuple(range(self.tasks))
        keep = set(self.keep)
        if self.targets:
            keep.update(i for i, target in enumerate(self.targets) if target in TARGETS)
        else:
            keep.add(0)
        return tuple(sorted(keep))

    def estimate(self):
        # All GUI profiles use 513 modes and a 2.5 ns output interval.
        n = self.tasks
        k = len(self.retained)
        frames = k*(721 if self.targets else 801) + (n-k)*141
        ram = 36*2**20 + 160*1024*n
        ram += process_bytes(self.workers, n, 28*2**20)
        disk = 4*2**20 + 320*1024*n + 9200*frames
        return ram, disk

    def preparation(self, cancelled, progress, *, radius=256, step=2.5e-12):
        p = prepare(self.seed, radius=radius, step=step, algorithm=self.algorithm)
        validate_targets(p, self.targets)
        callback = None if progress is None else lambda n, total: progress(-1, n, total)
        result = p.run(cancelled=cancelled, progress=callback)
        if result.status == "cancelled":
            return None
        if result.status != "completed":
            raise ValueError(result.message)
        return p, result

    def run(self, folder, *, cancelled=None, progress=None, completed=None):
        if Path(folder).exists():
            raise FileExistsError("请选择新目录，不会覆盖原批次")
        source = None
        if self.targets:
            source = self.preparation(cancelled, progress)
            if source is None:
                return
            jobs = [jump(*source, d, x) for d, x in self.targets]
        else:
            jobs = [fixed_power(seed, algorithm=self.algorithm) for seed in self.seeds]
        run_batch(folder, jobs, window_s=WINDOW_S, keep=self.retained, full=self.full,
                  workers=self.workers, cancelled=cancelled, progress=progress, completed=completed,
                  preparation=source)


def representatives(**options):
    return Study(targets=tuple(TARGETS), **options)


def grid(low_d, high_d, nd, low_x, high_x, nx, **options):
    if (not low_d < high_d or not 0 <= low_x < high_x
            or not 2 <= nd <= 51 or not 2 <= nx <= 51):
        raise ValueError("两轴须递增，X ≥ 0，每轴 2 至 51 点")
    targets = tuple((float(d), float(x)) for x in np.linspace(low_x, high_x, nx)
                    for d in np.linspace(low_d, high_d, nd))
    return Study(targets=targets, **options)


@dataclass(frozen=True)
class Row:
    index: int
    status: str
    message: str = ""
    seed: int | None = None
    delta: float | None = None
    x: float | None = None
    end_s: float | None = None
    samples: int = 0
    stored: int = 0
    paper: str | None = None
    human: str | None = None
    diagnosis: Diagnosis | None = None


@dataclass(frozen=True)
class Report:
    rows: list[Row]
    spatial: bool
    distribution: Distribution | None
    seed_identity: str | None = None
    archive_identity: str | None = None


def seed_identity(data):
    """Bind explicit annotations to the complete ordered input, not just a row number."""
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def archive_identity(folder, *, cancelled=None):
    """Bind reviews to the ordered project files and their shared preparation.

    Input bytes, not the directory name, identify a study. Task HDF5 files are
    separately checked against those inputs by read_record.
    """
    folder = Path(folder)
    plan = load_plan(folder)
    digest = hashlib.sha256()
    paths = [folder/"batch.json", folder/"preparation.h5"]
    paths.extend(folder/f"{i:06d}.json" for i in range(plan.tasks))
    for path in paths:
        if cancelled and cancelled():
            raise InterruptedError("已停止读取，原始记录保留")
        digest.update(path.name.encode())
        try:
            if path.suffix == ".json" and path.stat().st_size > MAX_JSON_BYTES:
                digest.update(b"oversized")
                continue
            with path.open("rb") as stream:
                digest.update(hashlib.file_digest(stream, "sha256").digest())
        except FileNotFoundError:
            digest.update(b"missing")
    return digest.hexdigest()


def _human(folder, index, *, binding=""):
    files = sorted(folder.glob(f"{binding}review-{index:06d}-*.txt"))
    if files:
        if files[-1].stat().st_size > 16:
            raise ValueError("invalid review")
        value = files[-1].read_text(encoding="utf-8")
        if value not in LABELS:
            raise ValueError("invalid review")
        return value


def review(folder, index, value, *, expected=None):
    """Append a new independent human decision. Never change the simulation."""
    folder = Path(folder)
    identity = archive_identity(folder)
    if expected is not None and identity != expected:
        raise ValueError("批次输入已更改，请重新打开")
    r = read_record(folder, index)
    _save_review(folder, index, r, value, binding=identity+"-")


def _save_review(folder, index, r, value, *, binding=""):
    if (r is None or r.status != "completed" or r.project.preset != "E04-hold-v1"
            or value not in LABELS):
        raise ValueError("请选择已完成的工作点和有效的标注")
    prefix = f"{binding}review-{index:06d}-"
    version = 1 + len(list(folder.glob(prefix+"*.txt")))
    with new_file(folder/f"{prefix}{version:06d}.txt") as temp:
        temp.write_text(value, encoding="utf-8")


def summarize(folder, *, recommend=True, cancelled=None):
    """Rebuild from files, never from the current GUI settings."""
    folder = Path(folder)
    plan = load_plan(folder)
    identity = archive_identity(folder, cancelled=cancelled)
    spatial = plan.prepared or (folder/"preparation.h5").exists()
    source_seed = None
    if spatial:
        try:
            source, _ = load_result(folder/"preparation.h5")
            if source.perturbation:
                source_seed = source.perturbation.seed
        except (OSError, ValueError, KeyError):
            return Report([Row(i, "damaged", "制备档损坏或缺失") for i in range(plan.tasks)],
                          True, None, archive_identity=identity)
    rows, counts, seeds = [], [], set()
    algorithms = set()
    comparable = not spatial
    for i, (status, record) in enumerate(iter_records(folder)):
        if cancelled and cancelled():
            raise InterruptedError("已停止读取，原始记录保留")
        if status == "damaged":
            rows.append(Row(i, status, "记录损坏或缺失"))
            continue
        try:
            p = record.project if record else Project.load(folder/f"{i:06d}.json")
        except (ValueError, OSError, KeyError):
            rows.append(Row(i, "damaged", "无法读取输入"))
            continue
        m = p.model
        seed = p.perturbation.seed if p.perturbation else source_seed
        if p.preset != ("E04-hold-v1" if spatial else "E03-ramp-v1"):
            raise ValueError("此处只读取 E03 或 E04 的批次目录")
        delta = round(float(2*p.detuning_at(p.time_s[-1])/KAPPA), 10)
        x = round(float(8*m.g0*abs(m.drive)**2/KAPPA**3), 10)
        paper = TARGETS.get((delta, x)) if recommend and spatial else None
        human = _human(folder, i, binding=identity+"-") if spatial else None
        diagnosis = None
        if status == "completed":
            diagnosis = diagnose(m, record.time, record.energy, record.fields[-1],
                                 recommend=spatial and recommend)
            if not spatial:
                algorithm = p.perturbation.algorithm if p.perturbation else None
                algorithms.add(algorithm)
                if (seed is None or seed in seeds or len(algorithms) != 1
                        or p.to_dict() != fixed_power(seed, algorithm=algorithm).to_dict()):
                    comparable = False
                seeds.add(seed)
                counts.append(diagnosis.peaks)
        rows.append(Row(i, status, record.message if record else "", seed, delta, x,
                        float(record.time[-1]) if record else None,
                        len(record.time) if record else 0, len(record.indices) if record else 0,
                        paper, human, diagnosis))
    return Report(rows, spatial, distribution(counts) if comparable else None, archive_identity=identity)


def export(path, report):
    """One row per planned task, including all failures and unstarted entries."""
    columns = [f.name for f in fields(Row) if f.name != "diagnosis"]
    columns += [f.name for f in fields(Diagnosis)]
    with new_file(path) as temp:
        with temp.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            for row in report.rows:
                data = asdict(row)
                data["index"] += 1
                data.update(data.pop("diagnosis") or {})
                if data["message"].lstrip().startswith(("=", "+", "-", "@")):
                    data["message"] = "'" + data["message"]
                writer.writerow(data)


def audit(report):
    """Count decisions independently of the paper's four development labels."""
    rows = [r for r in report.rows if r.diagnosis and r.diagnosis.candidate]
    undecided = sum(r.diagnosis.candidate == "?" for r in rows)
    pairs = Counter((r.human, r.diagnosis.candidate) for r in rows if r.human is not None)
    agreements = sum(n for (a, b), n in pairs.items() if a == b and a != "?")
    disagreements = sum(n for (a, b), n in pairs.items() if a != b and "?" not in (a, b))
    return dict(coverage=1-undecided/len(rows) if rows else None, undecided=undecided,
                confusion=pairs, agreements=agreements, disagreements=disagreements)


def export_chart_data(folder, destination, report, layer):
    """Keep a figure next to its batch, with replay inputs and a readable audit table."""
    folder, destination = Path(folder), Path(destination)
    if destination.resolve().parent != folder.resolve():
        raise ValueError("请在原批次目录内新建图表目录")
    if report.seed_identity and seed_identity(_json(folder/"seeds.json")) != report.seed_identity:
        raise ValueError("原种子记录已更改，无法关联图表")
    if report.archive_identity and archive_identity(folder) != report.archive_identity:
        raise ValueError("批次输入已更改，请重新打开")
    destination.mkdir()
    export(destination/"tasks.csv", report)
    info = dict(layer=layer, observation_window_s=WINDOW_S, input_folder="..",
                input_index="CSV index minus one, zero-padded to 6 digits",
                calculation="pyCME E04-v1" if report.spatial else "pyCME E03-v1")
    if report.seed_identity:
        info.update(input_file="../seeds.json", seed_identity=report.seed_identity,
                    input_index="CSV index = one-based replay --task number")
    if report.archive_identity:
        info["archive_identity"] = report.archive_identity
    if report.spatial:
        summary = audit(report)
        with (destination/"review.csv").open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["human", "candidate", "count"])
            for pair, n in sorted(summary.pop("confusion").items()):
                writer.writerow([*pair, n])
        info.update(summary)
        info["preparation"] = ("recompute from ../seeds.json" if report.seed_identity
                               else "../preparation.h5")
        info["jump_s"] = 2e-7
    elif report.distribution:
        d = report.distribution
        info.update(samples=d.samples, modes=d.mode, single_peak_95=d.interval, D=d.distance)
        with (destination/"distribution.csv").open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["peak_regions", "count", "fraction", "cdf", "paper_estimate"])
            for i, n in enumerate(d.counts):
                writer.writerow([i, n, n/d.samples, d.cdf[i],
                                 FIGURE_COUNTS[i] if i < len(FIGURE_COUNTS) else ""])
    with new_file(destination/"protocol.json") as tmp:
        tmp.write_text(json.dumps(info, ensure_ascii=False, allow_nan=False, indent=2),
                       encoding="utf-8")
