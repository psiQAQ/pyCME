"""Seed-only recording for the two deterministic, versioned CPU studies."""

from contextlib import closing
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sys

import numpy as np
import scipy
from scipy.fft import next_fast_len, set_workers

from .batch_workers import SolverPool
from .ensemble import _json, _write_json, analyze_record, process_bytes
from .jaramillo import KAPPA, TARGETS, fixed_power, jump, prepare, validate_targets
from .project import check_budget
from .research import diagnose, distribution
from .study import Report, Row, Study, _human, _save_review, seed_identity
from .version import __version__, host_info


LIVE_RECORDS = 4


def _implementation():
    # Development builds can share a version while integrating differently.
    if getattr(sys, "frozen", False):
        with open(sys.executable, "rb") as binary:
            return "frozen:" + hashlib.file_digest(binary, "sha256").hexdigest()
    digest = hashlib.sha256()
    for name in ("model", "units", "project", "dispersion", "jsonio", "dynamics", "fourier", "solve",
                 "jaramillo", "observables", "research", "replay", "batch_workers",
                 "study", "ensemble"):
        text = Path(__file__).with_name(name+".py").read_text(encoding="utf-8")
        digest.update(text.encode("utf-8"))
    return "source:" + digest.hexdigest()


def environment():
    threads = ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
               "NPY_DISABLE_CPU_FEATURES", "NPY_ENABLE_CPU_FEATURES")
    system, processor, machine = host_info()
    return dict(pycme=__version__, implementation=_implementation(),
                python=platform.python_version(), interpreter=platform.python_implementation(),
                numpy=np.__version__, scipy=scipy.__version__, system=system,
                processor=processor, machine=machine, endian=sys.byteorder,
                backend="cpu", dtype="complex128", fft_workers=1,
                settings={k: os.environ.get(k) for k in threads})


def _check_environment(saved):
    current = environment()
    if (not isinstance(saved, dict) or saved.keys() != current.keys()
            or any(type(saved[k]) is not type(v) for k, v in current.items())
            or saved["settings"].keys() != current["settings"].keys()
            or any(v is not None and not isinstance(v, str) for v in saved["settings"].values())):
        raise ValueError("运行环境记录损坏")


def _protocol(study, radius, step):
    if study.full or study.keep:
        raise ValueError("种子记录不包含任何全存编号")
    if type(study.count) is not int or not 1 <= study.count <= 10000:
        raise ValueError("样本数超出范围")
    factory = prepare if study.targets else fixed_power
    p = factory(study.seed, radius=radius, step=step, algorithm=study.algorithm)
    m, noise = p.model, p.perturbation
    protocol = dict(preset=p.preset, radius=radius, fft_length=next_fast_len(4*radius+1),
                    rng=noise.algorithm, rms_sqrt_photon=noise.rms,
                    noise_mu=[noise.mu_min, noise.mu_max], solver=dict(p.solver),
                    omega0_rad_s=m.omega0, d1_rad_s=m.d1, d2_rad_s=m.d2, g0_rad_s=m.g0,
                    kappa0_s_inv=float(m.kappa0[0]), kappa_ex_s_inv=float(m.kappa_ex[0]),
                    detuning_rad_s=m.detuning, phase_rad=m.phase, power_w=m.power,
                    grid=dict(start_s=0., end_s=float(p.time_s[-1]), samples=len(p.time_s)))
    if p.scan:
        protocol["scan"] = asdict(p.scan)
    else:
        grid = validate_targets(p, study.targets)
        protocol["branch"] = dict(preset="E04-hold-v1", end_s=float(grid[-1]), samples=len(grid))
    return protocol


class SeedBatch:
    """A single input file on disk. Opening it does not integrate any trajectory."""

    @staticmethod
    def estimate(study, *, radius=256):
        frames = 721 if study.targets else 801
        modes = 2*radius + 1
        largest = check_budget(modes, frames) + 1024*modes
        live = min(LIVE_RECORDS, study.tasks)*(frames*(16*modes+24) + 1024*modes)
        ram = largest + live + 8192*study.tasks + process_bytes(study.workers, study.tasks, largest)
        if study.targets:
            ram += check_budget(modes, 81)
        return ram, 8192 + 64*len(study.targets)

    def __init__(self, folder, study, data):
        self._folder = Path(folder)
        self._study = study
        self._data = data
        self._identity = seed_identity(data)
        self._binding = f"seed-{self._identity}-"
        self._records = {}
        self.last_status = "inputs_only"
        if study.targets:
            self._rows = [Row(i, "not_run", seed=study.seed, delta=d, x=x,
                              paper=TARGETS.get((d, x)),
                              human=_human(self.folder, i, binding=self._binding))
                          for i, (d, x) in enumerate(study.targets)]
        else:
            self._rows = [Row(i, "not_run", seed=seed) for i, seed in enumerate(study.seeds)]

    @property
    def study(self):
        return self._study

    @property
    def folder(self):
        return self._folder

    @property
    def radius(self):
        return self._data["protocol"]["radius"]

    @property
    def step(self):
        return self._data["protocol"]["solver"]["step"]

    @classmethod
    def create(cls, folder, study, *, radius=256, step=2.5e-12):
        folder = Path(folder)
        protocol = _protocol(study, radius, step)
        data = dict(format="pycme-seeds-1", environment=environment(), protocol=protocol,
                    seed=study.seed, count=study.count,
                    targets=[[float(d), float(x)] for d, x in study.targets],
                    workers=study.workers)
        ram, disk = cls.estimate(study, radius=radius)
        if ram > 1024**3 or len(json.dumps(data, allow_nan=False).encode()) > disk:
            raise ValueError("种子批次超过内存或清单预算")
        if shutil.disk_usage(folder.parent).free < disk:
            raise OSError("磁盘空间不足")
        folder.mkdir()
        _write_json(folder/"seeds.json", data)
        return cls.open(folder)

    @classmethod
    def open(cls, folder):
        if (Path(folder)/"batch.json").exists():
            raise ValueError("种子记录与旧批次不能混放")
        data = _json(Path(folder)/"seeds.json")
        keys = {"format", "seed", "count", "targets", "workers", "protocol", "environment"}
        if not isinstance(data, dict) or set(data) != keys or data["format"] != "pycme-seeds-1":
            raise ValueError("未知种子记录格式")
        _check_environment(data["environment"])
        if (not isinstance(data["targets"], list)
                or not all(isinstance(t, list) and len(t) == 2 for t in data["targets"])):
            raise ValueError("种子记录缺少坐标")
        try:
            protocol = data["protocol"]
            study = Study(seed=data["seed"], count=data["count"], workers=data["workers"],
                          targets=tuple(tuple(t) for t in data["targets"]), algorithm=protocol["rng"])
            expected = _protocol(study, protocol["radius"], protocol["solver"]["step"])
        except (KeyError, TypeError, OverflowError) as exc:
            raise ValueError("无效的种子记录") from exc
        if json.dumps(protocol, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("预设或数值协议不一致")
        if cls.estimate(study, radius=protocol["radius"])[0] > 1024**3:
            raise ValueError("种子批次超过 1 GiB 估算上限")
        return cls(folder, study, data)

    def differences(self):
        saved, current = self._data["environment"], environment()
        return sorted(k for k in saved if saved[k] != current[k])

    def _check_source(self):
        current = _json(self.folder/"seeds.json")
        if seed_identity(current) != self._identity:
            raise ValueError("原种子记录已更改，请重开目录")
        changed = self.differences()
        if changed:
            raise ValueError("复算环境不一致 · " + ", ".join(changed))

    def _check_index(self, index):
        if type(index) is not int or not 0 <= index < self.study.tasks:
            raise ValueError("任务编号超出范围")

    def run(self, index=None, *, cancelled=None, progress=None, completed=None):
        """Replace just the requested rows. Run status lasts for this session only."""
        if self.last_status == "running":
            raise RuntimeError("该批次正在运行")
        self._check_source()
        if index is not None:
            self._check_index(index)
        indices = range(self.study.tasks) if index is None else [index]
        for i in indices:
            self._records.pop(i, None)
            self._rows[i] = replace(self._rows[i], status="not_run", message="", samples=0,
                                    end_s=None, diagnosis=None)
        self.last_status = "running"
        try:
            self._integrate(indices, cancelled, progress, completed)
        except BaseException as error:
            self.last_status = "failed" if isinstance(error, Exception) else "interrupted"
            for i in indices:
                if self._rows[i].status == "running":
                    self._rows[i] = replace(self._rows[i], status="interrupted")
            raise
        statuses = {self._rows[i].status for i in indices}
        if "failed" in statuses:
            self.last_status = "failed"
        elif "cancelled" in statuses or "not_run" in statuses:
            self.last_status = "cancelled"
        else:
            self.last_status = "completed"

    def _integrate(self, indices, cancelled, progress, completed):
        width = min(self.study.workers, len(indices))
        if cancelled and cancelled():
            return
        with set_workers(1), closing(SolverPool(width, self.study.tasks)) as pool:
            source = None
            if self.study.targets:
                source = self.study.preparation(cancelled, progress,
                                                radius=self.radius, step=self.step)
                if source is None:
                    return
            for start in range(0, len(indices), width):
                if cancelled and cancelled():
                    break
                inputs = []
                for i in indices[start:start+width]:
                    if source:
                        p = jump(*source, *self.study.targets[i])
                    else:
                        p = fixed_power(self.study.seed+i, radius=self.radius, step=self.step,
                                        algorithm=self.study.algorithm)
                    inputs.append((i, p))
                for i, _ in inputs:
                    self._rows[i] = replace(self._rows[i], status="running")
                results = pool.run(inputs, cancelled, progress)
                for (i, p), result in zip(inputs, results, strict=True):
                    self._accept(i, p, result)
                    if completed:
                        completed(i, result.status)
                if any(r.status == "cancelled" for r in results):
                    break
                del results, result

    def _accept(self, i, p, result):
        r = analyze_record(p, result)
        m = p.model
        row = self._rows[i]
        if not self.study.targets:
            row = replace(row, delta=round(float(2*p.scan.end_rad_s/KAPPA), 10),
                          x=round(float(8*m.g0*abs(m.drive)**2/KAPPA**3), 10))
        diagnosis = None
        if result.status == "completed":
            diagnosis = diagnose(m, r.time, r.energy, r.fields[-1], recommend=bool(self.study.targets))
        self._rows[i] = replace(row, status=r.status, message=r.message, end_s=float(r.time[-1]),
                                samples=len(r.time), diagnosis=diagnosis)
        self._records.pop(i, None)
        self._records[i] = r
        if len(self._records) > LIVE_RECORDS:
            del self._records[next(iter(self._records))]

    def report(self, *, recommend=True):
        if not self.study.targets:
            counts = [r.diagnosis.peaks for r in self._rows if r.diagnosis]
            return Report(list(self._rows), False, distribution(counts), self._identity)
        rows = list(self._rows)
        if not recommend:
            rows = [replace(r, paper=None, diagnosis=replace(r.diagnosis, candidate=None)
                            if r.diagnosis else None) for r in rows]
        return Report(rows, True, None, self._identity)

    def record(self, index):
        self._check_index(index)
        return self._records.get(index)

    def review(self, index, value):
        self._check_source()
        _save_review(self.folder, index, self.record(index), value, binding=self._binding)
        self._rows[index] = replace(self._rows[index], human=value)
