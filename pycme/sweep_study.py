"""Paired perturbations of an actual held pulse or of the pre-scan noise."""

from dataclasses import dataclass, replace
import math

import numpy as np

from .batch_workers import SolverPool
from .ensemble import process_bytes
from .normalized import scales
from .patterns import wilson
from .project import Project
from .sweep import classify_sweep, internal_holds, single_window
from .units import scalar


LEVELS = (1e-6, 1e-4, 1e-2)
DIRECTIONS = ("amplitude", "phase", "broadband")
BROADBAND_SEED = 702


@dataclass(frozen=True)
class Trial:
    kind: str
    level: float = 0.
    sign: int = 0
    seed: int | None = None


def _levels(values):
    levels = tuple(scalar(v, "relative perturbation", positive=True) for v in values)
    if not 1 <= len(levels) <= 6 or tuple(sorted(set(levels))) != levels or levels[-1] > .1:
        raise ValueError("use 1 to 6 increasing perturbation levels up to 0.1")
    # Every level includes a positive amplitude trial. If the multiplier
    # rounds to unity, that trial would simply repeat the control.
    if 1. + levels[0] == 1.:
        raise ValueError("increase the smallest kick. It vanishes at double precision")
    return levels


def _change(initial, case):
    e = case.level*case.sign
    if case.kind == "amplitude":
        return (1+e)*initial
    if case.kind == "phase":
        # |exp(i phi)-1| = 2 sin(|phi|/2), even for the largest kick.
        return np.exp(2j*math.asin(e/2))*initial
    rng = np.random.Generator(np.random.PCG64(BROADBAND_SEED))
    z = rng.standard_normal(initial.size) + 1j*rng.standard_normal(initial.size)
    return initial + e*np.linalg.norm(initial)*(z/np.linalg.norm(z))


def _with_field(base, field):
    return Project(base.model, field, base.time_s, scan=base.scan, normalized=base.normalized,
                   calibrated=base.calibrated, locks=base.locks, **base.solver)


@dataclass(frozen=True)
class SweepPlan:
    kind: str
    source: Project
    base: Project
    frame: int | None
    levels: tuple[float, ...]
    first_seed: int = 0
    count: int = 0
    duration: float | None = None

    @property
    def cases(self):
        local = [Trial(kind, e, sign) for e in self.levels for kind in DIRECTIONS for sign in (-1, 1)]
        seeds = [Trial("seed", seed=i) for i in range(self.first_seed, self.first_seed+self.count)]
        return (Trial("control"), *local, *seeds)

    def project(self, index):
        case = self.cases[index]
        if case.kind == "control":
            return self.base
        if case.kind == "seed":
            return self.base.with_noise(seed=case.seed, rms=self.base.perturbation.rms)
        return _with_field(self.base, _change(self.base.initial, case))

    def budget(self, backend, workers):
        if backend not in ("cpu", "cuda") or type(workers) is not int or workers not in (1, 2, 4):
            raise ValueError("select CPU or CUDA and 1, 2 or 4 CPU workers")
        n = len(self.cases)
        p = self.base
        field = p.initial.nbytes*len(p.time_s)
        width = min(workers, n)
        ram = p.estimated_bytes + process_bytes(width, n, p.estimated_bytes)
        device = 0
        if backend == "cuda":
            from .cuda import validate
            from .cuda_plan import device_bytes, schedule_layout
            validate(p)
            _, shape = schedule_layout(p.time_s, p.scan, p.solver["step"])
            width = min(16, n, max(1, (128*2**20)//field))
            device = device_bytes(width, len(p.initial), len(p.time_s)-1, len(p.initial), shape)
            ram = p.estimated_bytes + width*field
        trace = 3*len(p.time_s) if self.kind == "stability" else 0
        archive = len(self.source.to_json().encode()) + n*(3000 + 56*len(p.initial) + trace*26)
        if archive > 15*2**20:
            raise ValueError("study archive budget exceeded. Reduce seeds, levels, duration or modes")
        return dict(trials=n, width=width, ram=ram, device=device, archive=archive)


def _check_schedule(project):
    if len(internal_holds(project)) != 4 or not project.model.drive:
        raise ValueError("select a pumped sweep with four interior holds")
    scales(project.model)


def capture_plan(project, *, levels=LEVELS, first_seed=1000, count=64):
    """Keep the original trajectory, its neighborhood and new seeds distinct."""
    _check_schedule(project)
    if not project.perturbation or not np.linalg.norm(project.initial):
        raise ValueError("capture needs a nonzero, seeded initial field")
    if type(count) is not int or not 1 <= count <= 256 or type(first_seed) is not int or first_seed < 0:
        raise ValueError("use a nonnegative first seed and 1 to 256 independent trials")
    if first_seed <= project.perturbation.seed < first_seed+count:
        raise ValueError("exclude the source seed from the independent trials")
    return SweepPlan("capture", project, project, None, _levels(levels), first_seed, count)


def _held_plan(project, frame, initial, duration, levels):
    if type(frame) is not int or not 0 <= frame < len(project.time_s):
        raise ValueError("invalid single-soliton frame")
    duration = scalar(duration, "hold duration")
    if not 15 <= duration <= 100:
        raise ValueError("hold duration must be between 15 and 100 in T")
    rate, _ = scales(project.model)
    t = project.time_s[frame]
    left, right = internal_holds(project)[3]
    if not max(left, right-10/rate)-1e-10/rate <= t <= right+1e-10/rate:
        raise ValueError("choose a frame inside the verified single-soliton window")
    clear = dict(mu=None, d2=None, kappa0=None, kappa_ex=None) if project.model.mode_table_csv else {}
    model = replace(project.model, detuning=project.detuning_at(t), power=project.power_at(t), **clear)
    # End with exactly ten units, even when duration is not a multiple of .05.
    t0 = duration-10
    early = np.linspace(0., t0, math.ceil(t0/.05), endpoint=False)
    time = np.r_[early, np.linspace(t0, duration, 201)]/rate
    base = Project(model, initial, time, normalized=project.normalized, calibrated=project.calibrated,
                   **project.solver)
    # Recomputing duration from seconds can change ceil(t0 / .05) on reload.
    return SweepPlan("stability", project, base, frame, _levels(levels), duration=duration)


def stability_plan(project, result, *, frame=None, levels=LEVELS, duration=30., cancelled=None):
    """Start at the measured field, without switching the pump or scanning again."""
    _check_schedule(project)
    stage = classify_sweep(project, result, cancelled=cancelled).stages[3]
    return _stability_input(project, result, stage, frame, levels, duration)


def _stability_input(project, result, stage, frame, levels, duration):
    """The desktop already measured this exact trajectory on the worker thread."""
    if frame is None:
        frame = stage.frame
    if not stage.detected or type(frame) is not int or not stage.first <= frame <= stage.last:
        raise ValueError("choose a frame inside the verified single-soliton window")
    return _held_plan(project, frame, result.amplitudes[frame], duration, levels)


def field_errors(mu, control, field):
    """Relative complex-field errors before and after angular translation only."""
    norm = np.linalg.norm(control, axis=1)
    if np.any(norm == 0):
        raise ValueError("zero control field cannot define a relative error")
    raw = np.linalg.norm(field-control, axis=1)/norm

    def moment(a):
        return np.sum(a[:, :-1]*a[:, 1:].conj(), axis=1)

    # The phase of the first intensity moment locates one pulse on the ring.
    # Refine the translation by minimizing ||b exp(i mu theta) - a||².
    theta = np.angle(moment(field)*moment(control).conj())
    cross = field*control.conj()
    for _ in range(4):
        terms = cross*np.exp(1j*theta[:, None]*mu)*mu
        curvature = (terms.real*mu).sum(axis=1)
        usable = curvature > 1e-12*norm**2
        theta[usable] -= terms.imag.sum(axis=1)[usable]/curvature[usable]
    aligned = np.linalg.norm(field*np.exp(1j*theta[:, None]*mu)-control, axis=1)/norm
    theta[raw <= aligned] = 0.
    return raw, np.minimum(raw, aligned), np.angle(np.exp(1j*theta))


@dataclass(frozen=True)
class TrialResult:
    initial: np.ndarray
    status: str
    reason: str
    checks: tuple[str, ...] = ()
    peak: float | None = None
    width: float | None = None
    period: float | None = None
    raw: np.ndarray | None = None
    aligned: np.ndarray | None = None
    shift: np.ndarray | None = None

    @property
    def captured(self):
        if self.status != "completed":
            return self.status
        return self.checks[3] if len(self.checks) == 5 else self.checks[0]

    @property
    def complete(self):
        if self.status != "completed":
            return self.status
        if "absent" in self.checks:
            return "absent"
        return "unresolved" if "unresolved" in self.checks else "detected"


@dataclass(frozen=True)
class StudyResult:
    plan: SweepPlan
    backend: str
    status: str
    rows: tuple[TrialResult, ...]
    runtime: dict
    error: str = ""

    def project(self, index):
        """Replay a recorded initial field even if a future RNG changes."""
        row = self.rows[index]
        job = self.plan.project(index)
        if np.array_equal(job.initial, row.initial):
            return job
        return _with_field(self.plan.base, row.initial)

    def summary(self, group, outcome):
        if group not in ("seed", "local") or outcome not in ("captured", "complete"):
            raise ValueError("unknown trial group or outcome")
        indices = [i for i, case in enumerate(self.plan.cases)
                   if (case.kind == "seed" if group == "seed" else case.kind in DIRECTIONS)]
        values = [getattr(self.rows[i], outcome) for i in indices if i < len(self.rows)]
        n = len(indices)
        success = values.count("detected")
        absent = values.count("absent")
        pending = n-len(values)+values.count("cancelled")
        uncertain = n-success-absent
        # The interval describes a detection in a completed, independent draw.
        # Do not present a success probability for signed kicks or partial runs.
        interval = wilson(success, n) if group == "seed" and n and not pending else None
        bounds = (success/n, (success+uncertain)/n) if n else None
        return dict(n=n, success=success, absent=absent, failed=values.count("failed"),
                    unresolved=values.count("unresolved"), pending=pending,
                    bounds=bounds, wilson=interval)

    def save(self, path):
        from .sweep_archive import save
        save(path, self)

    @classmethod
    def load(cls, path):
        from .sweep_archive import load
        return load(path)

    def export(self, path):
        from .sweep_archive import export
        export(path, self)


def compare_capture(left, right, outcome="captured", *, group="seed"):
    """Count switches only when both trials use the very same original field."""
    if (outcome not in ("captured", "complete") or group not in ("local", "seed")
            or left.plan.kind != "capture" or right.plan.kind != "capture"
            or left.plan.cases != right.plan.cases
            or not left.plan.base.same_calculation(right.plan.base)):
        raise ValueError("pairing requires identical capture plans")
    counts = dict(both=0, left=0, right=0, neither=0, unknown=0)
    for i, case in enumerate(left.plan.cases):
        if i == 0 or (case.kind == "seed") != (group == "seed"):
            continue
        if i >= min(len(left.rows), len(right.rows)):
            counts["unknown"] += 1
            continue
        a, b = left.rows[i], right.rows[i]
        if not np.array_equal(a.initial, b.initial):
            raise ValueError("paired trials have different initial fields")
        x, y = getattr(a, outcome), getattr(b, outcome)
        if x not in ("detected", "absent") or y not in ("detected", "absent"):
            counts["unknown"] += 1
        elif x == y:
            counts["both" if x == "detected" else "neither"] += 1
        else:
            counts["left" if x == "detected" else "right"] += 1
    return counts


def _measure(task, result, case, control, cancelled):
    if result.status != "completed":
        return TrialResult(task.initial, result.status, result.message)
    if task.scan:
        stages = classify_sweep(task, result, cancelled=cancelled).stages
        single = stages[3]
        reason = ", ".join(f"{s.name}/{s.reason}" for s in stages if not s.detected)
        return TrialResult(task.initial, result.status, reason, tuple(s.status for s in stages),
                           single.metrics.get("peak"), single.metrics.get("fwhm_turns"),
                           stages[2].metrics.get("period_T"))
    time = result.time*scales(task.model)[0]
    first = len(time)-201
    single = single_window(task.model, time, result.amplitudes, first, len(time)-1,
                           size=max(4096, 8*len(task.initial)), cancelled=cancelled)
    errors = field_errors(task.model.mu, control.amplitudes, result.amplitudes)
    recovery = single.status
    reason = single.reason
    if single.detected and case.level and max(errors[1][first:]) > .1*case.level:
        recovery = "absent"
        reason = "residual"
    return TrialResult(task.initial, result.status, reason, (single.status, recovery),
                       single.metrics.get("peak"), single.metrics.get("fwhm_turns"), None, *errors)


def run_study(plan, *, backend="cpu", workers=1, progress=None, cancelled=None):
    """Stream bounded groups. Preserve each result before accepting another group."""
    budget = plan.budget(backend, workers)
    width = budget["width"]
    n = budget["trials"]
    frames = len(plan.base.time_s)
    cases = plan.cases
    rows = []
    runtime = {}
    control = None
    pool = SolverPool(width, n) if backend == "cpu" else None

    def finish(status, error=""):
        return StudyResult(plan, backend, status, tuple(rows), runtime, error)

    try:
        for start in range(0, n, width):
            if cancelled and cancelled():
                return finish("cancelled")
            inputs = [(i, plan.project(i)) for i in range(start, min(start+width, n))]
            saved = dict.fromkeys(range(start, start+len(inputs)), 0)

            def report(i, done, total):
                saved[i] = done
                progress(start*frames+sum(saved.values()), n*frames)

            if pool is not None:
                outputs = pool.run(inputs, cancelled, report if progress else None)
            else:
                from .cuda import run_group

                def advance(done, total):
                    progress(start*frames+len(inputs)*done, n*frames)

                outputs = run_group([task for _, task in inputs], cancelled=cancelled,
                                    progress=advance if progress else None, expected_device=runtime or None)
            for (i, task), result in zip(inputs, outputs, strict=True):
                if cancelled and cancelled():
                    return finish("cancelled")
                if not runtime:
                    runtime = dict(result.runtime)
                    runtime.pop("worker_pid", None)
                if i == 0 and plan.kind == "stability":
                    control = result
                row = _measure(task, result, cases[i], control, cancelled)
                rows.append(row)
                if row.status == "cancelled":
                    return finish("cancelled")
                if control is not None and i == 0 and row.captured != "detected":
                    return finish("failed", "the unperturbed control did not retain one stable soliton")
            if progress:
                progress(len(rows)*frames, n*frames)
            del outputs
        return finish("completed")
    except InterruptedError:
        return finish("cancelled")
    except (ValueError, RuntimeError, OSError, ArithmeticError, MemoryError) as error:
        return finish("failed", str(error) or type(error).__name__)
    finally:
        if pool is not None:
            pool.close()
