"""One editable configuration per calculation. No Qt, study manager or implicit files."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .archive import export_spectrum, save_result
from .jsonio import check_keys, load_json
from .normalized import scales
from .project import Project
from .solve import Trajectory
from .sweep import classify_sweep, stage_samples
from .traces import Quantity, read_curves


@dataclass(frozen=True)
class Field:
    time: float
    mu: np.ndarray
    amplitudes: np.ndarray
    pump_phases: tuple[float, ...]

    def record(self):
        return dict(time=self.time, mu=self.mu.tolist(), real=self.amplitudes.real.tolist(),
                    imag=self.amplitudes.imag.tolist(), pump_phases=list(self.pump_phases))


@dataclass(frozen=True)
class RunResult:
    status: str
    message: str
    summary: dict
    initial_conditions: Field
    final_state: Field
    project: Project
    metrics: dict
    curves: dict
    units: dict
    trajectory: Trajectory | None
    artifacts: dict

    @property
    def pump_phases(self):
        return self.initial_conditions.pump_phases

    def hold(self, *, duration):
        """Hold the current drive settings for another duration (T or seconds)."""
        rate, factor = _scales(self.project)
        return self.project.hold_state(self.final_state.time/rate,
                                       self.final_state.amplitudes/factor, duration/rate)

    def record(self, *, include_trajectory=True):
        data = dict(status=self.status, message=self.message, summary=self.summary,
                    units=self.units, initial_conditions=self.initial_conditions.record(),
                    pump_phases=self.pump_phases, final_state=self.final_state.record(),
                    metrics=self.metrics, artifacts=self.artifacts)
        if self.curves:
            data["curves"] = {k:y.tolist() for k,y in self.curves.items()}
        if include_trajectory and self.trajectory is not None:
            r = self.trajectory
            rate, factor = _scales(self.project)
            data["trajectory"] = dict(time=(r.time*rate).tolist(),
                                      real=(r.amplitudes.real*factor).tolist(),
                                      imag=(r.amplitudes.imag*factor).tolist())
        return data

    def to_json(self, *, include_trajectory=True):
        return json.dumps(self.record(include_trajectory=include_trajectory),
                          ensure_ascii=False, allow_nan=False, default=_numpy_scalar)


def _numpy_scalar(value):
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"unsupported result field: {type(value).__name__}")


def _scales(p):
    return scales(p.model) if p.normalized else (1., 1.)


def _selection(project, outputs):
    if not isinstance(outputs, (tuple, list)):
        raise ValueError("outputs must be a list")
    extra, curves = set(), {}
    for request in outputs:
        if isinstance(request, str):
            if request in ("final_spectrum", "stage_metrics", "trajectory"):
                extra.add(request)
                continue
            request = {"quantity": request}
        check_keys(request, "output", ("quantity",), ("name", "mode", "pump"))
        key = request.get("name", request["quantity"])
        if not isinstance(key, str) or not key or key == "time" or key in curves:
            raise ValueError("each curve needs a unique nonempty name other than time")
        q = Quantity(request["quantity"], request.get("mode", 0), request.get("pump", 1))
        curves[key] = q.validate(project)
    return extra, curves


class _Observations:
    """Accumulate requested real traces in small blocks, without a full field history."""

    def __init__(self, p, requests, dynamic):
        self.project, self.requests, self.dynamic = p, requests, dynamic
        self.values = {key: np.empty(len(p.time_s)) for key in requests}
        rows = min(128, len(p.time_s), max(1, 65536//len(p.initial)))
        self.fields = np.empty((rows, len(p.initial)), complex)
        self.start = self.stop = 0

    def sample(self, i, t, a):
        self.fields[i-self.start] = a
        self.stop = i + 1
        if self.stop-self.start == len(self.fields):
            self.flush()

    def flush(self):
        if self.start == self.stop:
            return
        block = slice(self.start, self.stop)
        data = read_curves(self.project, self.project.time_s[block],
                           self.fields[:self.stop-self.start], self.requests.values(),
                           normalized=self.project.normalized, dynamic=self.dynamic)
        for key,q in self.requests.items():
            self.values[key][block] = data[q]
        self.start = self.stop


class Simulation:
    """Editable JSON-compatible inputs. Each run validates and freezes a new snapshot."""

    def __init__(self, config):
        if isinstance(config, Project):
            config = json.loads(config.as_path().to_json(include_analysis=True))
        if not isinstance(config, dict):
            raise ValueError("expected a project or a configuration object")
        self.config = json.loads(json.dumps(config, allow_nan=False))
        self.project()

    @classmethod
    def load(cls, path):
        return cls(load_json(path))

    def project(self):
        data = dict(self.config)
        outputs = data.pop("outputs", [])
        backend = data.pop("backend", "cpu")
        if backend not in ("cpu", "cuda"):
            raise ValueError("backend must be cpu or cuda")
        if "device" in data:
            index = data.pop("device")
            if backend != "cuda" or type(index) is not int or index < 0:
                raise ValueError("device requires a CUDA backend and a non-negative integer index")
        if type(data.pop("dynamic_pumps", False)) is not bool:
            raise ValueError("dynamic_pumps must be boolean")
        p = Project.from_json(json.dumps(data, allow_nan=False)).as_path()
        _selection(p, outputs)
        return p

    def run(self, *, backend=None, device=None, outputs=None, output=None, csv=None, dynamic_pumps=None,
            cancelled=None, progress=None):
        from . import run_project

        p = self.project().resolve_phases()
        backend = self.config.get("backend", "cpu") if backend is None else backend
        if backend == "cuda" and device is None:
            device = self.config.get("device", 0)
        if outputs is None:
            outputs = self.config.get("outputs", [])
        if dynamic_pumps is None:
            dynamic_pumps = self.config.get("dynamic_pumps", False)
        if type(dynamic_pumps) is not bool:
            raise ValueError("dynamic_pumps must be boolean")
        paths = [Path(path) for path in (output, csv) if path is not None]
        if len({path.resolve() for path in paths}) < len(paths):
            raise ValueError("output paths must differ")
        for path in paths:
            if path.exists() or not path.parent.is_dir():
                raise ValueError(f"choose a new file in an existing folder: {path}")
        extra, requests = _selection(p, outputs)
        rate, factor = _scales(p)
        units = dict(time="T" if p.normalized else "s", phase="rad",
                     amplitudes="u" if p.normalized else "sqrt(photon)")
        for key,q in requests.items():
            if key in units:
                raise ValueError(f"reserved output name: {key}")
            units[key] = q.unit(p.normalized)
        keep = output is not None or "trajectory" in extra
        retention = stage_samples(p) if not keep and "stage_metrics" in extra else keep
        observer = _Observations(p, requests, dynamic_pumps) if requests else None
        start = perf_counter()
        r = run_project(p, backend=backend, device=device, retain=retention, cancelled=cancelled,
                        progress=progress, observe=observer.sample if observer else None)
        elapsed = perf_counter()-start
        curves, metrics, artifacts = {}, {}, {}
        if observer is not None:
            observer.flush()
            curves = {k: y[:r.sample_count] for k,y in observer.values.items()}
            curves["time"] = p.time_s[:r.sample_count]*rate
        if "final_spectrum" in extra:
            metrics["final_spectrum"] = (np.abs(r.final_field)*factor)**2
            metrics["final_spectrum"] = metrics["final_spectrum"].tolist()
            units["final_spectrum"] = "|u|²" if p.normalized else "photons"
        if "stage_metrics" in extra:
            report = classify_sweep(p, r, selected=not keep, cancelled=cancelled)
            stages = {}
            for s in report.stages:
                row = asdict(s)
                row.update(start=float(p.time_s[s.first]*rate), stop=float(p.time_s[s.last]*rate))
                stages[s.name] = row
            metrics["stage_metrics"] = stages
        if output is not None:
            save_result(output, p, r)
            artifacts["hdf5"] = str(output)
        if csv is not None:
            export_spectrum(csv, p, r, index=None)
            artifacts["csv"] = str(csv)
        noise = p.perturbation
        summary = dict(runtime=dict(r.runtime), elapsed_s=elapsed, steps=r.steps,
                       samples=r.sample_count, last_sample=float(p.time_s[r.sample_count-1]*rate),
                       planned_end=p.program.end*rate, end=r.final_time*rate,
                       solver=p.solver["method"], modes=len(p.initial),
                       min_step=r.min_step*rate, max_step=r.max_step*rate,
                       seed=noise.seed if noise else None, sample_every=p.sampling.every,
                       output_interval=p.sampling.interval*rate, reference_mu=p.model.reference_mu,
                       pump_modes=[pump.mu for pump in p.pumps])
        def record(t, a):
            phases = tuple(float(p.program.angle(i,t)) for i in range(len(p.pumps)))
            return Field(float(t*rate), p.model.mu, a*factor, phases)
        return RunResult(r.status, r.message, summary, record(0., p.initial),
                         record(r.final_time, r.final_field), p, metrics, curves, units,
                         r if "trajectory" in extra else None, artifacts)
