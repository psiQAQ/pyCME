"""Power–detuning grids. Each row owns its own history and initial field."""

from dataclasses import dataclass, field, replace
from math import gcd, tau

import numpy as np
from scipy.constants import hbar

from .fourier import fft_length
from .model import Scan
from .normalized import scales
from .observables import cavity_energy
from .project import Project
from .research import diagnose
from .solve import Trajectory
from .units import numeric_array, scalar
from .version import runtime_info


@dataclass(frozen=True)
class GridSpec:
    detunings: tuple
    powers: tuple
    duration_s: float
    samples: int
    units: str = "engineering"
    mode: str = "independent"
    direction: str = "forward"
    tail: float = .25
    pre_s: float = 0.
    storage: str = "fields"
    backend: str = "cpu"
    workers: int = 1
    batch: int = 1

    def __post_init__(self):
        for key, choices in (
            ("mode", ("independent", "branch", "scan", "dwell")),
            ("units", ("engineering", "normalized")),
            ("direction", ("forward", "reverse", "roundtrip")),
            ("storage", ("light", "fields", "full")),
            ("backend", ("cpu", "cuda")),
        ):
            if getattr(self, key) not in choices:
                raise ValueError(f"invalid grid {key}")
        for key in ("detunings", "powers"):
            a = numeric_array(getattr(self, key), key)
            if (a.ndim != 1 or not 1 <= a.size <= 4096 or a.dtype.kind not in "iuf"
                    or not np.isfinite(a).all()):
                raise ValueError(f"{key} must contain 1–4096 finite numbers")
            if key == "powers" and a[0] < 0:
                raise ValueError("power must be nonnegative")
            delta = np.diff(a.astype(float))
            if delta.size and (min(delta) <= 0 or not np.allclose(delta, delta[0], 1e-9, 0)):
                raise ValueError(f"{key} must be a regular increasing axis")
            object.__setattr__(self, key, tuple(map(float, a)))
        if self.mode == "scan" and len(self.detunings) < 2:
            raise ValueError("scan requires at least two detunings")
        if self.mode in ("independent", "branch") and self.direction != "forward":
            raise ValueError("direction applies to scan and dwell only")
        for name, low, high in (("samples", 2, 262144), ("workers", 1, 20), ("batch", 1, 128)):
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{name} must be an integer in [{low}, {high}]")
        scalar(self.duration_s, "duration_s", positive=True)
        scalar(self.pre_s, "pre_s", nonnegative=True)
        if (self.mode == "branch") != (self.pre_s > 0):
            raise ValueError("use positive pre_s only for a common preparation")
        if scalar(self.tail, "tail", positive=True) > 1:
            raise ValueError("tail must be a fraction in (0, 1]")
        if self.size > 65536:
            raise ValueError("at most 65536 points including both directions")

    @property
    def directions(self):
        return ("forward", "reverse") if self.direction == "roundtrip" else (self.direction,)

    @property
    def size(self):
        return len(self.detunings)*len(self.powers)*len(self.directions)


@dataclass(frozen=True)
class GridEstimate:
    points: int
    steps: int | None
    output_bytes: int
    working_bytes: int
    device_bytes: int

    def __post_init__(self):
        if self.device_bytes > 2**30:
            raise ValueError("预计 CUDA 缓冲区超过 1 GiB，请减少批量或采样数。")
        if self.working_bytes > 2**30:
            raise ValueError("预计工作内存超过 1 GiB。请缩小网格、减少采样或并行数，"
                             "或将完整轨迹改为每点复场。")


@dataclass(eq=False)
class GridPoint:
    row: int
    col: int
    direction: str
    detuning: float
    power: float
    detuning_mhz: float | None
    power_mw: float | None
    alpha: float | None
    x: float | None
    time_s: float
    source_index: int | None = None
    status: str = "pending"
    message: str = ""
    metrics: dict = field(default_factory=dict)
    candidate: str | None = None
    label: str = ""
    field: np.ndarray | None = None
    trajectory: Trajectory | None = None


@dataclass(eq=False)
class GridResult:
    project: Project
    spec: GridSpec
    points: list[GridPoint]
    kind: str = "grid"
    status: str = "completed"
    runtime: dict = field(default_factory=dict)
    prepared: np.ndarray | None = None
    preparation: Trajectory | None = None
    source_spec: GridSpec | None = None
    hold_inputs: np.ndarray | None = None
    differences: list[int] = field(default_factory=list)


def coordinates(model):
    """Engineering and normalized coordinates at this model's pump frequency."""
    k = model.kappa[model.pump_index]
    alpha = 2*model.detuning/k if k > 0 else None
    x = None
    if k > 0 and model.g0 > 0:
        x = 8*model.g0*abs(model.drive)**2/k**3
    return model.detuning/(tau*1e6), model.power*1e3, alpha, x


def _model(project, spec, row, col):
    m = project.model
    d, p = spec.detunings[col], spec.powers[row]
    if spec.units == "engineering":
        detuning, power = tau*1e6*d, 1e-3*p
    else:
        k, ex = m.kappa[m.pump_index], m.kappa_ex[m.pump_index]
        if k <= 0 or m.g0 <= 0 or ex <= 0:
            raise ValueError("alpha, X require positive pump linewidth, coupling and g0")
        detuning = d*k/2
        power = p*k**3*hbar*m.pump_omega(detuning)/(8*m.g0*ex)
    clear = dict(mu=None, d2=None, kappa0=None, kappa_ex=None) if m.mode_table_csv else {}
    return replace(m, detuning=detuning, power=power, **clear)


def _point(project, spec, row, col, direction, t):
    d, p, alpha, x = coordinates(_model(project, spec, row, col))
    if not project.physical:
        d = p = None
    return GridPoint(row, col, direction, spec.detunings[col], spec.powers[row],
                     d, p, alpha, x, t)


def _observe(point, task, run, spec, index=None):
    point.status, point.message = run.status, run.message
    if spec.storage == "full":
        point.trajectory = run
    if index is not None and index < len(run.time):
        point.status, point.message = "completed", ""
    elif point.status != "completed":
        return
    m = task.model
    dynamic = index is not None
    a = run.amplitudes[index if dynamic else -1]
    point.field = a.copy()
    n = 0 if dynamic else max(1, int(np.ceil(spec.tail*(len(run.time)-1))))
    tail = np.array([a]) if dynamic else run.amplitudes[-n-1:]
    t = run.time[index:index+1] if dynamic else run.time[-n-1:]
    energy = (cavity_energy(m, tail) if task.physical
              else np.sum(abs(tail*scales(m)[1])**2, axis=1))
    obs = diagnose(m, t, energy, a, window_s=t[-1]-t[0], recommend=not dynamic)
    point.candidate = obs.candidate
    fsr = m.d1/tau
    k = m.kappa[m.pump_index]
    norm = 2*m.g0/k if k > 0 and m.g0 > 0 else None
    total = np.sum(abs(a)**2)
    point.metrics = dict(peaks=obs.peaks, side_fraction=obs.side_fraction,
                         bandwidth_modes=obs.bandwidth_hz/fsr, contrast=obs.contrast,
                         comb_fraction=obs.comb_fraction, span=None if dynamic else obs.span,
                         periodicity=None if dynamic else obs.periodicity, tail_samples=n+1,
                         energy_j=obs.energy_j if task.physical else None,
                         peak_w=obs.peak_w if task.physical else None,
                         width_s=obs.width_s if task.physical else None,
                         bandwidth_hz=obs.bandwidth_hz if task.physical else None,
                         energy_u=norm*total if norm else None,
                         peak_u=norm*total*obs.contrast if norm else None,
                         width_rad=obs.width_s*m.d1 if obs.width_s else None)


def _task(project, model, initial, times, scan=None):
    return Project(model, initial, times, scan=scan, normalized=project.normalized,
                   calibrated=project.calibrated, **project.solver)


def _sweep_times(spec):
    """Merge both regular grids, resolving coincident samples by integer indices."""
    cols = len(spec.detunings)
    output = np.linspace(0., spec.duration_s, spec.samples)
    hits = np.linspace(0., spec.duration_s, cols)
    common = gcd(cols-1, spec.samples-1)
    hits[::(cols-1)//common] = output[::(spec.samples-1)//common]
    times = np.union1d(output, hits)
    return times, times.searchsorted(hits)


def _sweep(project, spec, row, direction, initial, times):
    first, last = (0, -1) if direction == "forward" else (-1, 0)
    model = _model(project, spec, row, first)
    end = _model(project, spec, row, last).detuning
    scan = Scan(start_s=0., stop_s=spec.duration_s, end_rad_s=end)
    return _task(project, model, initial, times, scan)


def field_context(result, point):
    """Return the saved leg and its crossing, or the detuning of a single field."""
    run = point.trajectory
    if run is None:
        model = _model(result.project, result.spec, point.row, point.col)
        return result.project, 0, model.detuning
    sample = len(run.time)-1
    if result.spec.mode == "scan":
        _, hits = _sweep_times(result.spec)
        col = point.col if point.direction == "forward" else -1-point.col
        sample = int(hits[col])
    return Project.from_json(run.project_json), sample, None


def analysis_input(result, point):
    """Use the crossing's own pump settings even when only its field survives."""
    if point.trajectory is not None:
        p, _, _ = field_context(result, point)
        return p.with_analysis_eta(result.project.postprocess_eta), point.trajectory
    if point.field is None:
        raise ValueError("the selected point has no stored field")
    base = result.project
    model = _model(base, result.spec, point.row, point.col)
    t = point.time_s
    # This is a snapshot, not a new integration or a reconstruction of its input.
    p = Project(model, point.field, [min(0., t), max(t, result.spec.duration_s)],
                normalized=base.normalized, calibrated=base.calibrated)
    return (p.with_analysis_eta(base.postprocess_eta),
            Trajectory(np.array([t]), point.field[None, :], "snapshot"))


def _estimate(project, spec, tasks, points):
    samples = 0
    metadata = 0
    largest = 0
    device = 0
    steps = 0 if project.solver["method"] == "RK4" else None
    group = spec.batch if spec.backend == "cuda" else spec.workers
    if spec.mode in ("scan", "dwell"):
        group = min(group, len(spec.powers))
    modes = len(project.initial)
    for task, count in tasks:
        schedule = 0
        if spec.backend == "cuda":
            from .cuda import validate
            from .cuda_plan import schedule_layout
            validate(task)
            _, (n, width) = schedule_layout(task.time_s, task.scan, task.solver["step"])
            schedule = n*width*8
            # Same arrays as cuda._compute: output, state, linear, pump, g0,
            # failure index, shared roots and one shared integration schedule.
            batch = 1 if task.scan else min(count, group)
            per_task = (len(task.time_s)+1)*modes*16 + 16 + 8 + 4
            device = max(device, schedule+16*fft_length(None, 2*modes-1)+batch*per_task)
            steps += n*count
        elif steps is not None:
            t = task.time_s
            step = task.solver["step"]
            rounding = 2*np.maximum(np.spacing(t[1:]), np.spacing(t[:-1]))/step
            intervals = np.ceil(np.diff(t)/step - np.minimum(rounding, 1e-10))
            steps += int(np.maximum(1, intervals).sum())*count
        parallel = 1 if spec.backend == "cuda" and task.scan else group
        largest = max(largest, min(count, parallel)*task.estimated_bytes + schedule)
        samples += len(task.time_s)*count
        if spec.storage == "full":
            metadata += (len(task.to_json().encode())+4096)*count
    summaries = 8192 + len(project.to_json().encode()) + 2048*points
    fields = 16*modes*points
    history = samples*(16*modes+8)+metadata if spec.storage == "full" else 0
    output = summaries + history + (fields if spec.storage != "light" else 0)
    return GridEstimate(points, steps, output, largest + summaries + fields + history, device)


def estimate_grid(project, spec):
    """Screen extreme drive and detuning values without connecting to a device."""
    if project.protocol is not None:
        raise ValueError("grid studies require a project without segments")
    if not project.physical and spec.units != "normalized":
        raise ValueError("an uncalibrated project requires normalized axes")
    if spec.mode == "scan":
        if project.normalized != (spec.units == "normalized"):
            raise ValueError("A sweep must use the project's fixed pump convention")
        times, _ = _sweep_times(spec)
        task = _sweep(project, spec, -1, spec.directions[0], project.initial, times)
        return _estimate(project, spec, [(task, len(spec.powers)*len(spec.directions))], spec.size)
    times = np.linspace(0., spec.duration_s, spec.samples)
    for col in (0, -1):
        task = _task(project, _model(project, spec, -1, col), project.initial, times)
    tasks = [(task, spec.size)]
    if spec.mode == "branch":
        tasks.append((_prepare(project, spec), 1))
    return _estimate(project, spec, tasks, spec.size)


def _prepare(project, spec):
    return _task(project, project.model, project.initial, np.linspace(0., spec.pre_s, spec.samples))


def _points(project, spec):
    points = []
    for row in range(len(spec.powers)):
        elapsed = spec.pre_s
        for leg, direction in enumerate(spec.directions):
            columns = range(len(spec.detunings))
            if direction == "reverse":
                columns = reversed(columns)
            for j, col in enumerate(columns):
                if spec.mode == "scan":
                    t = (leg+j/(len(spec.detunings)-1))*spec.duration_s
                elif spec.mode == "dwell":
                    elapsed += spec.duration_s
                    t = elapsed
                else:
                    t = spec.pre_s+spec.duration_s
                points.append(_point(project, spec, row, col, direction, t))
    return points


def _groups(spec, count, stride, width):
    """Independent points may share a group. Histories advance one leg or dwell at a time."""
    if spec.mode in ("scan", "dwell"):
        row_size = len(spec.detunings)*len(spec.directions)
        for offset in range(0, row_size, stride):
            indices = range(offset, count, row_size)
            for start in range(0, len(indices), width):
                yield indices[start:start+width]
    else:
        for start in range(0, count, width):
            yield range(start, min(start+width, count))


def _advance(result, cancelled, progress):
    from .batch_workers import SolverPool

    spec = result.spec
    if spec.backend == "cuda":
        width = 1 if spec.mode == "scan" else spec.batch
        pool = None
    else:
        chains = len(spec.powers) if spec.mode in ("scan", "dwell") else len(result.points)
        width = min(chains, spec.workers)
        pool = SolverPool(width, len(result.points))

    def solve(tasks):
        if pool is not None:
            runs = pool.run(tasks, cancelled, None)
        else:
            from .cuda import run_group
            runs = run_group([task for _, task in tasks], cancelled=cancelled,
                             expected_device=result.runtime or None)
        result.runtime = dict(runs[0].runtime)
        return runs

    try:
        _evolve(result, solve, width, cancelled, progress)
    finally:
        if pool is not None:
            pool.close()
    for point in result.points:
        if point.status == "pending":
            point.status, point.message = "cancelled", "Not run after cancellation"
    statuses = {p.status for p in result.points}
    if "failed" in statuses:
        result.status = "failed"
    elif "cancelled" in statuses:
        result.status = "cancelled"
    if not result.runtime:
        initial = Trajectory(result.project.time_s[:1], result.project.initial[None, :], "cancelled")
        result.runtime = dict(runtime_info(initial), backend=spec.backend, device="not started")
    return result


def _evolve(result, solve, width, cancelled, progress):
    project, spec = result.project, result.spec
    start = project.initial
    if spec.mode == "branch":
        run, = solve([(0, _prepare(project, spec))])
        if spec.storage == "full":
            result.preparation = run
        if run.status != "completed":
            for point in result.points:
                point.status, point.message = run.status, "Preparation: " + run.message
            return
        result.prepared = start = run.amplitudes[-1].copy()
    states = [start]*len(spec.powers)
    if spec.mode == "scan":
        times, hits = _sweep_times(spec)
    else:
        times, hits = np.linspace(0., spec.duration_s, spec.samples), (None,)
    done = 0
    for indices in _groups(spec, len(result.points), len(hits), width):
        if cancelled and cancelled():
            return
        tasks = []
        for index in indices:
            point = result.points[index]
            initial = result.hold_inputs[index] if result.kind == "hold" else states[point.row]
            if initial is None:
                for q in result.points[index:index+len(hits)]:
                    q.status, q.message = "failed", "No valid preceding field in this row"
                continue
            if spec.mode == "scan":
                task = _sweep(project, spec, point.row, point.direction, initial, times)
            else:
                task = _task(project, _model(project, spec, point.row, point.col), initial, times)
            tasks.append((index, task))
        runs = solve(tasks) if tasks else []
        for (index, task), run in zip(tasks, runs, strict=True):
            group = result.points[index:index+len(hits)]
            for point, sample in zip(group, hits, strict=True):
                _observe(point, task, run, spec, sample)
            if spec.mode in ("scan", "dwell"):
                states[group[0].row] = group[-1].field
        if any(run.status == "cancelled" for run in runs):
            return
        done += len(indices)*len(hits)
        if progress:
            progress(done, len(result.points))


def run_grid(project, spec, *, cancelled=None, progress=None):
    estimate_grid(project, spec)
    return _advance(GridResult(project, spec, _points(project, spec)), cancelled, progress)


def _hold_spec(source, indices, duration_s, samples, tail):
    if source.kind != "grid" or source.spec.mode != "scan":
        raise ValueError("holding requires a continuous scan")
    if not indices or len(set(indices)) != len(indices):
        raise ValueError("select one or more distinct indices")
    for i in indices:
        if (isinstance(i, (bool, np.bool_)) or not isinstance(i, (int, np.integer))
                or not 0 <= i < len(source.points)):
            raise ValueError("invalid point index")
        point = source.points[i]
        if point.status != "completed" or point.field is None:
            raise ValueError("a completed field is required; replay a light archive first")
    return replace(source.spec, mode="independent", direction="forward",
                   duration_s=duration_s, samples=samples, tail=tail)


def estimate_hold(result, indices, *, duration_s, samples, tail=.25):
    indices = tuple(indices)
    spec = _hold_spec(result, indices, duration_s, samples, tail)
    selected = [result.points[i] for i in indices]
    times = np.linspace(0., duration_s, samples)
    for point in (min(selected, key=lambda q: q.col), max(selected, key=lambda q: q.col)):
        model = _model(result.project, spec, point.row, point.col)
        task = _task(result.project, model, point.field, times)
    estimate = _estimate(result.project, spec, [(task, len(indices))], len(indices))
    inputs = len(indices)*result.project.initial.nbytes
    return replace(estimate, output_bytes=estimate.output_bytes+inputs,
                   working_bytes=estimate.working_bytes+inputs)


def hold_points(result, indices, *, duration_s, samples, tail=.25, cancelled=None, progress=None):
    """Freeze each selected scan coordinate. The original sweep remains unchanged."""
    indices = tuple(indices)
    estimate_hold(result, indices, duration_s=duration_s, samples=samples, tail=tail)
    spec = _hold_spec(result, indices, duration_s, samples, tail)
    points = []
    for i in indices:
        src = result.points[i]
        point = _point(result.project, spec, src.row, src.col, src.direction, src.time_s+duration_s)
        point.source_index = int(i)
        points.append(point)
    held = GridResult(result.project, spec, points, kind="hold", source_spec=result.spec,
                      hold_inputs=np.stack([result.points[i].field for i in indices]))
    return _advance(held, cancelled, progress)


def replay_grid(result, *, cancelled=None, progress=None):
    """Re-run the stored protocol and compare all reported observations exactly."""
    if result.kind == "grid":
        fresh = run_grid(result.project, result.spec, cancelled=cancelled, progress=progress)
    else:
        points = [replace(q, field=None, trajectory=None, metrics={}, candidate=None,
                          status="pending", message="") for q in result.points]
        fresh = GridResult(result.project, result.spec, points, kind="hold",
                           source_spec=result.source_spec, hold_inputs=result.hold_inputs.copy())
        _advance(fresh, cancelled, progress)
    for i, (old, new) in enumerate(zip(result.points, fresh.points, strict=True)):
        new.label = old.label
        if (old.status != new.status or old.candidate != new.candidate
                or old.metrics != new.metrics
                or (old.field is not None and not np.array_equal(old.field, new.field))):
            fresh.differences.append(i)
    return fresh


def save_grid(path, result):
    """Write an offline grid archive without overwriting an existing file."""
    from .grid_archive import save
    save(path, result)


def load_grid(path):
    """Open the stored results. Reading never starts an integration or opens CUDA."""
    from .grid_archive import load
    return load(path)
