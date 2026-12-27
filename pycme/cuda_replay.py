"""GPU execution of the same seed-only E03/E04 protocols, with strict provenance."""

import csv
from dataclasses import replace
import math
import hashlib
import json
from pathlib import Path
import shutil
import sys

from scipy.fft import set_workers

from . import cuda
from .ensemble import _json, _write_json
from .jaramillo import fixed_power, jump, prepare, validate_targets
from .cuda_plan import schedule_layout
from .replay import SeedBatch, _check_environment, _protocol, environment
from .output import new_file
from .study import Study, _save_review, export, seed_identity


FORMAT = "pycme-seeds-cuda-1"
GROUP_SIZE = 64
DEVICE_KEYS = ("device", "compute", "cuda_driver", "cuda_runtime", "cupy", "kernel", "cuda_implementation")


def cuda_environment():
    current = environment()
    if getattr(sys, "frozen", False):
        version = current["implementation"]
    else:
        digest = hashlib.sha256()
        for name in ("cuda.py", "cuda_plan.py", "cuda_replay.py"):
            digest.update(Path(__file__).with_name(name).read_text(encoding="utf-8").encode())
        version = "source:" + digest.hexdigest()
    return dict(current, backend="cuda", cuda_implementation=version, **cuda.info())


def _validate_environment(saved):
    if not isinstance(saved, dict) or saved.get("backend") != "cuda":
        raise ValueError("需要 CUDA 种子清单")
    if not all(type(saved.get(k)) is str and saved[k] for k in DEVICE_KEYS):
        raise ValueError("CUDA 运行环境记录不完整")
    _check_environment({k: v for k, v in saved.items() if k not in DEVICE_KEYS})


def open_seed_batch(folder):
    data = _json(Path(folder)/"seeds.json")
    if isinstance(data, dict) and data.get("format") == FORMAT:
        return CudaBatch.open(folder)
    return SeedBatch.open(folder)


def export_tasks(path, report, batch):
    """Bind a detached GPU table to the inputs verified at execution time."""
    if not isinstance(batch, CudaBatch):
        return export(path, report)
    batch.verify_inputs()
    if report.seed_identity != batch.report().seed_identity:
        raise ValueError("表格与当前 CUDA 批次不匹配")
    # Use the same row formatting and sanitization as archived CPU studies.
    with new_file(path) as temp:
        rows = temp.with_suffix(".csv")
        export(rows, report)
        try:
            with rows.open(encoding="utf-8-sig", newline="") as source, \
                    temp.open("w", encoding="utf-8-sig", newline="") as target:
                reader, writer = csv.reader(source), csv.writer(target)
                writer.writerow([*next(reader), "backend", "seed_identity"])
                for row in reader:
                    writer.writerow([*row, "cuda", report.seed_identity])
        finally:
            rows.unlink()


def _manifest(study, radius, step, saved):
    if study.workers != 1:
        raise ValueError("CUDA 使用单主机进程，不能同时选择 CPU 多进程")
    protocol = _protocol(study, radius, step)
    if 2*radius+1 not in cuda.RADICES:
        raise ValueError("CUDA 不支持该模式窗口")
    return dict(format=FORMAT, environment=saved, protocol=protocol, seed=study.seed,
                count=study.count, targets=[[float(d), float(x)] for d, x in study.targets],
                group_size=GROUP_SIZE)


class CudaBatch(SeedBatch):
    """Keep the CPU record format and replay identity independent of CUDA."""

    @staticmethod
    def estimate(study, *, radius=256, step=2.5e-12):
        ram, disk = SeedBatch.estimate(study, radius=radius)
        width = min(study.tasks, GROUP_SIZE)
        frames = 721 if study.targets else 801
        # Bound the actual step table including all output-interval remainders.
        if study.targets:
            p = prepare(study.seed, radius=radius, step=step, algorithm=study.algorithm)
            grid = validate_targets(p, ())
        else:
            p = fixed_power(study.seed, radius=radius, step=step, algorithm=study.algorithm)
            grid = p.time_s
        _, shape = schedule_layout(grid, p.scan, step)
        table = math.prod(shape)*8
        return ram + table + width*frames*(2*radius+1)*16, disk

    @classmethod
    def create(cls, folder, study, *, radius=256, step=2.5e-12):
        folder = Path(folder)
        data = _manifest(study, radius, step, cuda_environment())
        ram, disk = cls.estimate(study, radius=radius, step=step)
        if ram > 1024**3 or len(json.dumps(data, allow_nan=False).encode()) > disk:
            raise ValueError("CUDA 种子批次超过内存或清单预算")
        if shutil.disk_usage(folder.parent).free < disk:
            raise OSError("磁盘空间不足")
        folder.mkdir()
        _write_json(folder/"seeds.json", data)
        return cls.open(folder)

    @classmethod
    def open(cls, folder):
        folder = Path(folder)
        if (folder/"batch.json").exists():
            raise ValueError("种子记录与旧批次不能混放")
        data = _json(folder/"seeds.json")
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise ValueError("需要 CUDA 种子清单")
        saved = data.get("environment")
        _validate_environment(saved)
        try:
            protocol = data["protocol"]
            study = Study(seed=data["seed"], count=data["count"], algorithm=protocol["rng"],
                          targets=tuple(tuple(t) for t in data["targets"]))
            radius, step = protocol["radius"], protocol["solver"]["step"]
            expected = _manifest(study, radius, step, saved)
        except (KeyError, TypeError, OverflowError) as error:
            raise ValueError("CUDA 种子记录损坏") from error
        if json.dumps(data, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("CUDA 预设或数值协议不一致")
        if cls.estimate(study, radius=radius, step=step)[0] > 1024**3:
            raise ValueError("CUDA 种子批次超过 1 GiB 估算上限")
        return cls(folder, study, data)

    def differences(self):
        saved = self._data["environment"]
        current = cuda_environment()
        return sorted(k for k in saved if saved[k] != current[k])

    def verify_inputs(self):
        if seed_identity(_json(self.folder/"seeds.json")) != self._identity:
            raise ValueError("原种子记录已更改，请重开目录")

    def review(self, index, value):
        # Reviewing an in-memory result does not start a new run or touch the driver.
        self.verify_inputs()
        _save_review(self.folder, index, self.record(index), value, binding=self._binding)
        self._rows[index] = replace(self._rows[index], human=value)

    def _integrate(self, indices, cancelled, progress, completed):
        if cancelled and cancelled():
            return
        expected = self._data["environment"]
        source = None
        if self.study.targets:
            p = prepare(self.study.seed, radius=self.radius, step=self.step, algorithm=self.study.algorithm)
            callback = None if progress is None else lambda n, total: progress(-1, n, total)
            result = cuda.run(p, cancelled=cancelled, progress=callback, expected_device=expected)
            if result.status == "cancelled":
                return
            if result.status != "completed":
                raise ValueError(result.message)
            source = p, result
        with set_workers(1):
            for start in range(0, len(indices), GROUP_SIZE):
                if cancelled and cancelled():
                    return
                group = indices[start:start+GROUP_SIZE]
                projects = []
                for i in group:
                    if source:
                        p = jump(*source, *self.study.targets[i])
                    else:
                        p = fixed_power(self.study.seed+i, radius=self.radius, step=self.step,
                                        algorithm=self.study.algorithm)
                    projects.append(p)
                    self._rows[i] = replace(self._rows[i], status="running")
                callback = None if progress is None else lambda n, total: progress(group[0], n, total)
                results = cuda.run_group(projects, cancelled=cancelled, progress=callback,
                                         expected_device=expected)
                for i, p, result in zip(group, projects, results, strict=True):
                    self._accept(i, p, result)
                    if completed:
                        completed(i, result.status)
                if any(r.status == "cancelled" for r in results):
                    return
                del results, result
