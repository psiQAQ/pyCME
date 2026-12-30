"""Portable summaries with actual trial inputs and full local error traces."""

import csv
import json

import numpy as np

from .jsonio import MAX_JSON_BYTES, check_keys, load_json
from .output import new_file
from .project import Project
from .sweep import CRITERIA, STAGES
from .sweep_study import (BROADBAND_SEED, StudyResult, TrialResult, _check_schedule,
                          _held_plan, capture_plan)
from .units import numeric_array, scalar


def _pair(field):
    return [field.real.tolist(), field.imag.tolist()]


def _record(row):
    return dict(initial=_pair(row.initial), status=row.status, reason=row.reason, checks=list(row.checks),
                peak=row.peak, width=row.width, period=row.period,
                traces=None if row.raw is None else [x.tolist() for x in (row.raw, row.aligned, row.shift)])


def _document(result):
    plan = result.plan
    settings = dict(levels=list(plan.levels), broadband_seed=BROADBAND_SEED)
    if plan.kind == "capture":
        settings.update(count=plan.count, first_seed=plan.first_seed)
    else:
        settings.update(frame=plan.frame, initial=_pair(plan.base.initial), duration=plan.duration)
    return dict(format="pycme-sweep-study", version=1, criteria=CRITERIA, kind=plan.kind,
                source=plan.source.to_dict(), settings=settings, runtime=result.runtime,
                status=result.status, backend=result.backend, error=result.error,
                rows=[_record(row) for row in result.rows])


def save(path, result):
    data = _document(result)
    content = json.dumps(data, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    if len(content.encode("utf8")) > MAX_JSON_BYTES:
        raise ValueError("JSON exceeds 16 MiB")
    with new_file(path) as temp:
        temp.write_text(content, encoding="utf8", newline="\n")
        checked = load(temp)
        if _document(checked) != data or not checked.plan.base.same_calculation(result.plan.base):
            raise ValueError("study verification failed")


def _array(value, shape):
    a = numeric_array(value, "study data")
    if a.dtype.kind not in "iuf" or a.shape != shape or not np.isfinite(a).all():
        raise ValueError("invalid study array")
    return a.astype(float, copy=False)


def _field(value, source):
    real, imag = _array(value, (2, len(source.initial)))
    a = real+1j*imag
    a.flags.writeable = False
    return a


def _plan(data):
    source = Project.from_json(json.dumps(data["source"], allow_nan=False))
    _check_schedule(source)
    settings = data["settings"]
    common = ("levels", "broadband_seed")
    if data["kind"] == "capture":
        check_keys(settings, "settings", (*common, "first_seed", "count"))
    elif data["kind"] == "stability":
        check_keys(settings, "settings", (*common, "frame", "duration", "initial"))
    else:
        raise ValueError("unknown sweep study")
    if settings["broadband_seed"] != BROADBAND_SEED or not isinstance(settings["levels"], list):
        raise ValueError("invalid perturbation settings")
    levels = settings["levels"]
    if data["kind"] == "capture":
        return capture_plan(source, levels=levels, first_seed=settings["first_seed"], count=settings["count"])
    initial = _field(settings["initial"], source)
    return _held_plan(source, settings["frame"], initial, settings["duration"], levels)


def _read_row(item, plan, i, same_rng):
    check_keys(item, "trial", ("initial", "status", "reason", "checks", "peak", "width", "period", "traces"))
    initial = _field(item["initial"], plan.base)
    if (i == 0 or same_rng) and not np.array_equal(initial, plan.project(i).initial):
        raise ValueError("recorded field disagrees with the trial input")
    status = item["status"]
    if status not in ("completed", "cancelled", "failed") or not isinstance(item["reason"], str):
        raise ValueError("invalid trial status")
    done = status == "completed"
    fixed = plan.kind == "stability"
    expected = (2 if fixed else 5) if done else 0
    checks = item["checks"]
    if (not isinstance(checks, list) or len(checks) != expected
            or any(s not in ("detected", "absent", "unresolved") for s in checks)):
        raise ValueError("invalid stage decisions")
    metrics = [scalar(item[k], k, positive=True) if item[k] is not None else None
               for k in ("peak", "width", "period")]
    traces = ()
    if done and fixed:
        raw, aligned, shift = _array(item["traces"], (3, len(plan.base.time_s)))
        if (np.any(aligned < 0) or np.any(aligned > raw) or np.any(abs(shift) > np.pi)
                or not np.isclose(raw[0], plan.cases[i].level, rtol=1e-6, atol=1e-14)):
            raise ValueError("invalid perturbation trace")
        expected = checks[0]
        if i and expected == "detected" and max(aligned[-201:]) > .1*plan.cases[i].level:
            expected = "absent"
        if checks[1] != expected:
            raise ValueError("recovery disagrees with the recorded error")
        traces = raw, aligned, shift
    elif item["traces"] is not None:
        raise ValueError("unexpected recovery traces")
    return TrialResult(initial, status, item["reason"], tuple(checks), *metrics, *traces)


def load(path):
    data = load_json(path)
    check_keys(data, "study", ("format", "version", "criteria", "kind", "source", "settings",
                               "runtime", "status", "backend", "error", "rows"))
    if (data["format"] != "pycme-sweep-study" or type(data["version"]) is not int
            or data["version"] != 1 or data["criteria"] != CRITERIA):
        raise ValueError("unsupported sweep study or criteria version")
    run = data["runtime"]
    if (data["backend"] not in ("cpu", "cuda") or data["status"] not in ("completed", "cancelled", "failed")
            or not isinstance(data["error"], str) or not isinstance(run, dict)
            or not all(isinstance(value, str) for value in run.values())):
        raise ValueError("invalid study status")
    plan = _plan(data)
    n = len(plan.cases)
    items = data["rows"]
    if not isinstance(items, list) or len(items) > n or (data["status"] == "completed" and len(items) < n):
        raise ValueError("incomplete or oversized study")
    if items and (run.get("backend") != data["backend"] or run.get("dtype") != "complex128"):
        raise ValueError("invalid study runtime")
    rows = tuple(_read_row(item, plan, i, run.get("numpy") == np.__version__) for i, item in enumerate(items))
    if data["status"] == "completed" and any(row.status == "cancelled" for row in rows):
        raise ValueError("cancelled trials in a completed study")
    return StudyResult(plan, data["backend"], data["status"], rows, run, data["error"])


def export(path, result):
    """One row per trial, including the unperturbed control and any missing trials."""
    with new_file(path) as temp, temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("criteria", "study", "backend", "trial", "kind", "seed", "level", "sign",
                         "status", *STAGES, "complete_or_recovered", "peak", "fwhm_turns", "period_T",
                         "initial_relative", "raw_max_late", "aligned_max_late", "final_shift_rad", "reason"))
        for i, case in enumerate(result.plan.cases):
            prefix = [CRITERIA, result.plan.kind, result.backend, i+1, case.kind, case.seed, case.level, case.sign]
            if i >= len(result.rows):
                writer.writerow([*prefix, "pending", *([""]*14)])
                continue
            row = result.rows[i]
            stages = row.checks if len(row.checks) == 5 else ["", "", "", row.captured, ""]
            errors = [""]*4 if row.raw is None else [row.raw[0], max(row.raw[-201:]),
                                                    max(row.aligned[-201:]), row.shift[-1]]
            reason = row.reason
            if reason.lstrip().startswith(("=", "+", "-", "@")):
                reason = "'" + reason
            writer.writerow([*prefix, row.status, *stages, row.complete, row.peak, row.width, row.period,
                             *errors, reason])
