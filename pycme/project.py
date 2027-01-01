"""Small, self-contained single-family simulation projects in SI units."""

from copy import copy
from dataclasses import asdict, dataclass, fields, replace
import json
import re
from numbers import Complex
from pathlib import Path
from types import MappingProxyType

import numpy as np

from .dispersion import ModalData
from .jsonio import MAX_JSON_BYTES, check_keys as _check_keys, unique_fields as _unique_fields
from .model import CME, Scan, complex_state, mode_numbers
from .output import new_file
from .pumps import Node, Program, Pump
from .sampling import Sampling, same_tick
from . import path_io
from .segments import Protocol, run_segments
from .solve import sample_times, solve, solver_options
from .units import analysis_eta, numeric_array, scalar
from .version import runtime_info


MAX_RUN_BYTES = 256 * 2**20
LEGACY_NOISE = "PCG64-normal-pairs-v1"
CENTER_NOISE = "PCG64-center-out-v2"


@dataclass(frozen=True, kw_only=True)
class Perturbation:
    """Initial circular Gaussian field with RMS amplitude in sqrt(photons)."""

    seed: int
    rms: float
    mu_min: int
    mu_max: int
    numpy_version: str = np.__version__
    algorithm: str = CENTER_NOISE

    def __post_init__(self):
        if type(self.seed) is not int or self.seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        if type(self.mu_min) is not int or type(self.mu_max) is not int or self.mu_min > self.mu_max:
            raise ValueError("mu_min and mu_max must specify an ordered integer range")
        object.__setattr__(self, "rms", scalar(self.rms, "rms", nonnegative=True))
        if (self.algorithm not in (LEGACY_NOISE, CENTER_NOISE) or not isinstance(self.numpy_version, str)
                or not self.numpy_version.strip()):
            raise ValueError("unknown perturbation algorithm or invalid numpy_version")

    def field(self, mu):
        if not mu[0] <= self.mu_min <= self.mu_max <= mu[-1]:
            raise ValueError("perturbation range exceeds the retained modes")
        selected = np.flatnonzero((mu >= self.mu_min) & (mu <= self.mu_max))
        if self.algorithm == CENTER_NOISE:
            # Order by distance, breaking ties in favour of +mu (independent draws).
            modes = mu[selected]
            selected = selected[np.lexsort((-modes, np.abs(modes)))]
        rng = np.random.Generator(np.random.PCG64(self.seed))
        draws = rng.standard_normal((selected.size, 2))
        a = np.zeros(mu.size, dtype=np.complex128)
        a[selected] = self.rms*(draws[:,0] + 1j*draws[:,1])/np.sqrt(2)
        return a


def check_budget(modes, samples):
    """Reserve room for complex output, validation copies and solver work arrays."""
    estimated = samples * (64*modes + 128) + 1024*modes
    if samples > 262144 or modes > 32768 or estimated > MAX_RUN_BYTES:
        raise ValueError("Project exceeds output budget (256 MiB estimate, up to "
                         "262144 samples and 32768 modes). Reduce time_s or mu.")
    return estimated


def _band(mu, values, active):
    if active[0] < mu[0] or active[-1] > mu[-1]:
        raise ValueError(f"initial field covers μ={mu[0]}…{mu[-1]}, need μ={active[0]}…{active[-1]}")
    start = int(active[0]-mu[0])
    return values[start:start+len(active)]


class Project:
    """A snapshot of the model, actual initial amplitudes and output grid."""

    def __init__(self, model, initial, time_s=None, *, scan=None, preset=None, protocol=None,
                 pumps=None, sample_every=None, output_interval=None, realized=False,
                 normalized=False, calibrated=False, locks=(), pump_background=None, **solver):
        if preset is not None and (not isinstance(preset, str)
                                   or not re.fullmatch(r"E[0-9]{2}-[a-z0-9]{1,24}-v[1-9][0-9]{0,3}", preset)):
            raise ValueError("invalid preset identifier")
        self.preset = preset
        if type(normalized) is not bool or type(calibrated) is not bool:
            raise ValueError("normalized and calibrated must be booleans")
        if (not isinstance(locks, (list, tuple)) or not all(
                isinstance(key, str) and key for key in locks) or len(set(locks)) != len(locks)):
            raise ValueError("locks must be a sequence of unique field names")
        if normalized and (model.kappa[model.reference_index] <= 0 or model.g0 <= 0):
            raise ValueError("normalization requires positive reference linewidth and g0")
        self.calibrated = calibrated
        self._postprocess_eta = None
        self.locks = tuple(sorted(locks))
        if model.fixed_x != normalized:
            # A mode table supplies these fields itself during construction.
            clear = dict(mu=None, d2=None, kappa0=None, kappa_ex=None) if model.mode_table_csv else {}
            model = replace(model, fixed_x=normalized, **clear)
        self.program = self.sampling = None
        self.realized = realized
        if type(realized) is not bool:
            raise ValueError("realized must be a boolean")
        if pumps is not None:
            if any(x is not None for x in (time_s, scan, protocol)):
                raise ValueError("pump paths supply their own time grid and drive")
            program = Program(model, pumps, calibrated=calibrated)
            self.program = program
            method = solver.get("method", "DOP853")
            if method not in ("RK4", "DOP853"):
                raise ValueError("method must be RK4 or DOP853")
            if method == "RK4":
                if solver.get("step") is None or output_interval is not None:
                    raise ValueError("RK4 needs a fixed step and sample_every")
                self.sampling = Sampling(program.end, step=solver["step"], every=sample_every)
            else:
                self.sampling = Sampling(program.end, interval=output_interval, every=sample_every)
            time_s = self.sampling.times
            # Keep the scalar one-pump view used by the original diagnostics.
            model = self._source_model(model, 0.)
            self.program.model = model
            scan = self._single_ramp()
        elif sample_every is not None or output_interval is not None:
            raise ValueError("sample_every and output_interval require pump paths")
        self.model = model
        self.modal_data = None
        self.perturbation = None
        self.pump_background = None
        self.scaled_noise = False
        if pump_background is not None:
            if (not isinstance(initial, Perturbation) or (protocol is None and pumps is None)
                    or isinstance(pump_background, bool) or not isinstance(pump_background, Complex)
                    or not np.isfinite(pump_background)):
                raise ValueError("expected a finite CW pump with a segmented noise input")
            self.pump_background = complex(pump_background)
        if isinstance(initial, Perturbation):
            self.perturbation = replace(initial, numpy_version=np.__version__)
            initial = self.perturbation.field(model.mu)
            if self.pump_background is not None:
                initial[model.pump_index] += self.pump_background
        self.initial = complex_state(initial, model.mu.size).copy()
        self.initial_mu = model.mu
        self.initial_full = self.initial
        self.scan = scan
        self.protocol = protocol
        self.requested_time_s = sample_times(time_s) if self.program is None else time_s
        self.requested_time_s.flags.writeable = False
        self.estimated_bytes = check_budget(model.mu.size, self.requested_time_s.size)
        if protocol is not None:
            if not isinstance(protocol, Protocol) or scan is not None:
                raise ValueError("expected a segment protocol without a continuous scan")
            self.time_s, self.parts, options = protocol.prepare(model, self.requested_time_s, solver)
            self.estimated_bytes = check_budget(model.mu.size, self.time_s.size)
        else:
            self.time_s = self.requested_time_s
            self.parts = ((0, len(self.time_s)-1, model),)
            if self.program is not None:
                options = solver_options(model, np.array([0., self.program.end]), **solver)
                if options["method"] == "RK4" and self.sampling.steps:
                    self._check_paths()
            else:
                options = solver_options(model, self.time_s, scan=scan, **solver)
        self.initial.flags.writeable = self.time_s.flags.writeable = False
        self.solver = MappingProxyType(options)

    def _check_paths(self):
        from .solve import _check_step
        # The extrema of each affine interval occur at its two limits.
        m = self.model
        _, t = self.program.preview_times()
        delta = self.program.grid(0, t)
        step = self.sampling.step

        def check_extrema(detunings, *, index=None):
            for i in (np.argmin(detunings), np.argmax(detunings)):
                try:
                    _check_step(m, [0., step], step, float(detunings[i]), index=index,
                                exclude=self.program.shifts)
                except ValueError as error:
                    segment = np.searchsorted(self.program.times, t[i], side="right")
                    raise ValueError(f"segment {segment}: {error}") from error

        for mu in self.program.shifts:
            check_extrema(delta + self.program.shift(mu, t), index=m.pump_index+mu)
        check_extrema(delta)

    def _source_model(self, model, t):
        program = self.program
        settings = dict(detuning=program.grid(0, t), power=program.watts(0, t),
                        phase=program.pumps[0].phase)
        if model.mode_table_csv:
            settings.update(mu=None, kappa0=None, kappa_ex=None, d2=None)
        return replace(model, **settings)

    def _single_ramp(self):
        """Expose the existing single-source, steady-power sweep diagnostic."""
        if len(self.program.pumps) != 1 or self.program.shifts:
            return None
        p = self.program.pumps[0]
        if (p.mu or len(set(self.program.powers[0].y)) > 1
                or p.offsets or any(n.detuning_mode == "step" for n in p.nodes)):
            return None
        points = [(n.time, float(self.program.grid(0, n.time))) for n in p.nodes
                  if n.detuning is not None]
        while len(points) > 1 and points[-1][1] == points[-2][1]:
            points.pop()
        if len(points) == 1:
            return None
        return Scan(start_s=points[0][0], stop_s=points[-1][0], end_rad_s=points[-1][1],
                    knots=tuple(points[1:-1]))

    @property
    def pumps(self):
        if self.program is not None:
            return self.program.pumps
        # Existing literature constructors use the physical model and segment
        # objects. Convert them once at the editing / simulation boundary.
        m = self.model
        def control(model):
            if not self.normalized:
                return model.power
            from .normalized import scales
            rate, factor = scales(model)
            return abs(model.drive * factor/rate)**2

        power = control(m)
        end = float(self.time_s[-1])
        if self.protocol is not None:
            nodes = []
            bare = self.protocol.reference == "bare" and not self.normalized
            for row in self.protocol.rows:
                nodes.append(Node(row.start_s, row.detuning,
                                  power if row.drive_x is None else row.drive_x,
                                  "step", "step", row.shifts_hz if not self.normalized else None))
            nodes.append(Node(end, nodes[-1].detuning, detuning_mode="step"))
            return (Pump(nodes, phase=m.phase, key=1, lock="laser" if bare else "cold",
                         anchor=m.omega0 if bare else None, reference="grid" if bare else "cold"),)
        nodes = [Node(0., m.detuning, power)]
        if self.scan is not None:
            nodes.extend(Node(t, d) for t, d in self.scan.points(m.detuning) if t > 0)
        if nodes[-1].time < end:
            nodes.append(Node(end, nodes[-1].detuning))
        return (Pump(nodes, phase=m.phase, key=1),)

    def path_options(self):
        if self.sampling is not None:
            if self.sampling.step is not None:
                return dict(sample_every=self.sampling.every)
            return dict(output_interval=self.sampling.interval)
        t = self.requested_time_s
        interval = (t[-1]-t[0])/(len(t)-1)
        if self.solver["method"] == "RK4":
            return dict(sample_every=max(1, round(interval/self.solver["step"])))
        return dict(output_interval=interval)

    def as_path(self):
        if self.program is not None:
            return self
        if self.time_s[0] != 0:
            raise ValueError("pump paths start at zero")
        return self.with_pumps(self.pumps)

    def _inherit(self, result):
        result.perturbation = self.perturbation
        result.pump_background = self.pump_background
        result.scaled_noise = self.scaled_noise
        result.initial_mu, result.initial_full = self.initial_mu, self.initial_full
        result._postprocess_eta = self.postprocess_eta
        result.modal_data = self.modal_data
        return result

    def with_pumps(self, pumps, *, realized=False, **options):
        settings = dict(self.solver)
        if not {"sample_every", "output_interval"}.intersection(options):
            settings.update(self.path_options())
        if options.get("method", settings["method"]) != settings["method"]:
            for key in ("step", "rtol", "atol"):
                settings.pop(key, None)
        settings.update(options)
        return self._inherit(Project(self.model, self.initial, pumps=pumps, realized=realized,
                                     normalized=self.normalized, calibrated=self.calibrated,
                                     preset=self.preset, locks=self.locks, **settings))

    def resolve_phases(self):
        if self.program is None or self.realized or not any(
                p.phase_mode == "random" for p in self.pumps):
            return self
        return self.with_pumps([p.redraw() if p.phase_mode == "random" else p for p in self.pumps],
                               realized=True)

    def for_result(self, result):
        """Match this request to a run, accepting draws only for unlocked random phases."""
        snapshot = result.project_json
        if snapshot == self.to_json():
            return self
        if (snapshot and self.program is not None and not self.realized
                and any(p.phase_mode == "random" for p in self.pumps)):
            recorded = Project.from_json(snapshot)
            if recorded.realized and len(recorded.pumps) == len(self.pumps):
                sources = [replace(p, phase=draw.phase) if p.phase_mode == "random" else p
                           for p, draw in zip(self.pumps, recorded.pumps)]
                actual = self.with_pumps(sources, realized=True)
                if actual.to_json() == snapshot:
                    return actual
        raise ValueError("trajectory belongs to a different project")

    def with_reference(self, mu):
        """Change the shared linewidth, preserving SI dynamics and physical phases."""
        p = self.as_path()
        m = p.model
        clear = dict(mu=None, d2=None, kappa0=None, kappa_ex=None) if m.mode_table_csv else {}
        updated = replace(m, reference_mu=mu, **clear)
        k = updated.kappa[updated.reference_index]
        if k <= 0:
            raise ValueError("reference linewidth must be positive")
        ratio = (m.kappa[m.reference_index]/k)**3 if p.normalized else 1.
        pumps = tuple(replace(source, nodes=tuple(
            replace(n, power=n.power*ratio) if n.power is not None else n
            for n in source.nodes)) for source in p.pumps)
        result = p._inherit(Project(updated, p.initial, pumps=pumps, normalized=p.normalized,
                                  calibrated=p.calibrated, locks=p.locks, preset=p.preset,
                                  realized=p.realized, **p.path_options(), **p.solver))

        data = p.modal_data
        if p.normalized and data is not None and data.curve is not None:
            offsets = data.offsets(m)
            offsets.flags.writeable = False
            curve = replace(data.curve, values=offsets/(k/2))
            result.modal_data = replace(data, curve=curve, original_offsets=offsets)
            result.modal_data.validate(result)
        return result

    def with_model(self, model, *, modal_data=None):
        """Select the actual initial field by mode number, retaining any outer samples."""
        mu, values = self.initial_mu, self.initial_full
        active = model.mu
        if self.perturbation and (active[0] < mu[0] or active[-1] > mu[-1]):
            # Beyond a recorded noise band the field is exactly zero by definition.
            lo, hi = min(mu[0], active[0]), max(mu[-1], active[-1])
            if hi-lo+1 > 32768:
                raise ValueError("initial field exceeds 32768 modes")
            full = np.arange(lo, hi+1)
            values = np.pad(values, (mu[0]-full[0], full[-1]-mu[-1]))
            mu = full
            values.flags.writeable = mu.flags.writeable = False
        if self.protocol is not None and (modal_data is not None or not np.array_equal(model.mu, self.model.mu)):
            raise ValueError("segmented projects require the original mode window")
        times = self.requested_time_s if self.protocol is not None else self.time_s
        timing = (dict(time_s=times, scan=self.scan, protocol=self.protocol) if self.program is None
                  else dict(pumps=self.pumps, realized=self.realized, **self.path_options()))
        result = Project(model, _band(mu, values, active), **timing,
                         normalized=self.normalized, calibrated=self.calibrated,
                         locks=self.locks, preset=self.preset, **self.solver)
        result.perturbation = self.perturbation
        result.pump_background = self.pump_background
        result.scaled_noise = self.scaled_noise
        result.initial_mu, result.initial_full = mu, values
        result._postprocess_eta = self.postprocess_eta
        result.modal_data = self.modal_data if modal_data is None else modal_data
        if result.modal_data is not None:
            result.modal_data.validate(result)
        return result

    def with_noise(self, *, seed, rms):
        """Edit a seeded band on its original support, even while viewing a subwindow."""
        old = self.perturbation
        if old is None:
            raise ValueError("cannot reseed an explicit initial field")
        noise = replace(old, seed=seed, rms=rms)
        if noise == old:
            return self
        if seed == old.seed and old.numpy_version != np.__version__ and old.rms:
            values = self.initial_full.copy()
            if self.pump_background is not None:
                values[-self.initial_mu[0]] -= self.pump_background
            values *= noise.rms / old.rms
        else:
            noise = replace(noise, numpy_version=np.__version__)
            values = noise.field(self.initial_mu)
        if self.pump_background is not None:
            values[-self.initial_mu[0]] += self.pump_background
        result = copy(self)
        result.perturbation = noise
        result.scaled_noise = noise.numpy_version != np.__version__ and self.scaled_noise
        result.initial_full = complex_state(values, self.initial_mu.size)
        result.initial_full.flags.writeable = False
        result.initial = _band(self.initial_mu, result.initial_full, self.model.mu)
        return result

    def model_at(self, t):
        """Effective cold resonances. At a switch the new parameters apply."""
        t = scalar(t, "time")
        if self.program is not None:
            if t < 0. or (t > self.program.end and not same_tick(t, self.program.end)):
                raise ValueError("time outside the project interval")
            m = self._source_model(self.model, t)
            shifts = self.program.shifts
            if shifts:
                from .segments import Segment
                shift = tuple((mu, self.program.shift(mu, t)/np.pi/2) for mu in shifts)
                m = Segment(t, m.detuning, shift).effective(m, "bare")
            return m
        if not self.time_s[0] <= t <= self.time_s[-1]:
            raise ValueError("time outside the project interval")
        for start, _, model in reversed(self.parts):
            if t >= self.time_s[start]:
                return model
        raise ValueError("missing initial segment")

    def segment_indices(self, times):
        """Zero-based active segment for each sample, including a partial run."""
        times = numeric_array(times, "times")
        if (times.ndim != 1 or times.dtype.kind not in "iuf" or not np.isfinite(times).all()
                or np.any(times < self.time_s[0]) or np.any(times > self.time_s[-1])):
            raise ValueError("expected sample times within the project interval")
        if self.program is not None:
            # The last node closes the final interval. A grid time can round
            # a few ulps below its matching decimal control time.
            return np.searchsorted(self.program.times[1:-1], times+4*np.spacing(times), side="right")
        starts = [self.time_s[start] for start, _, _ in self.parts]
        return np.searchsorted(starts[1:], times, side="right").astype(np.uint8)

    def detuning_at(self, t):
        if self.program is not None:
            return self.program.detuning(0, t, "cold")
        if self.scan is None:
            return self.model_at(t).detuning
        return self.scan.at(t, self.model.detuning)

    def same_calculation(self, other):
        """Compare effective inputs independently of inactive data and analysis choices."""
        if not isinstance(other, Project):
            return False
        a, b = self.model, other.model
        scalars = ("omega0", "d1", "detuning", "phase", "g0", "power", "fixed_x")
        arrays = ("mu", "kappa0", "kappa_ex", "dint")
        return (self.scan == other.scan and self.protocol == other.protocol
                and self.sampling == other.sampling and self.pumps == other.pumps
                and a.reference_mu == b.reference_mu
                and self.solver == other.solver
                and all(getattr(a, k) == getattr(b, k) for k in scalars)
                and all(np.array_equal(getattr(a, k), getattr(b, k)) for k in arrays)
                and np.array_equal(self.initial, other.initial)
                and np.array_equal(self.time_s, other.time_s))

    def power_at(self, t):
        """Input watts at this sample, on the equivalent scale if uncalibrated."""
        model = self.model_at(t)
        if self.program is not None:
            return self.program.watts(0, t)
        if self.normalized and self.scan is not None:
            return model.power * (model.pump_omega(self.detuning_at(t)) / model.pump_omega())
        return model.power

    @property
    def normalized(self):
        """True for the fixed-X protocol, regardless of display units."""
        return self.model.fixed_x

    @property
    def physical(self):
        """True when the SI scales describe a physical device."""
        return not self.normalized or self.calibrated

    @property
    def postprocess_eta(self):
        """Assumed external coupling for interpreting an uncalibrated field only."""
        return self._postprocess_eta

    def with_analysis_eta(self, eta):
        """Return the same simulation inputs with a new interpretation of the output."""
        if eta is not None and self.physical:
            raise ValueError("analysis eta requires an uncalibrated project")
        project = copy(self)
        project._postprocess_eta = None if eta is None else analysis_eta(eta)
        return project

    @property
    def cost_notice(self):
        n = self.model.mu.size
        if self.solver["nonlinear"] == "direct" and self.model.g0 and n > 63:
            return (f"direct evaluates {n**3} triples per RHS. "
                    "Use fft for large systems.")
        return ""

    def run(self, *, cancelled=None, progress=None, retain=True, observe=None):
        if self.program is not None:
            from .solve import solve_path
            actual = self.resolve_phases()
            snapshot = actual.to_json()
            result = solve_path(actual, cancelled=cancelled, progress=progress,
                                retain=retain, observe=observe)
            return replace(result, project_json=snapshot, runtime=MappingProxyType(runtime_info(result)))
        if retain is not True or observe is not None:
            return self.as_path().run(cancelled=cancelled, progress=progress,
                                      retain=retain, observe=observe)
        if self.protocol is not None:
            return run_segments(self, Project.run, cancelled, progress)
        snapshot = self.to_json()
        result = solve(self.model, self.initial, self.time_s, scan=self.scan, cancelled=cancelled,
                       progress=progress, **self.solver)
        return replace(result, project_json=snapshot, runtime=MappingProxyType(runtime_info(result)))

    def hold(self, result, *, duration, frame=None):
        """Create an editable constant-drive project from a real frame."""
        actual = self.for_result(result)
        if frame is None:
            t, state = result.final_time, result.final_field
        elif type(frame) is int and 0 <= frame < len(result.time):
            t, state = float(result.time[frame]), result.amplitudes[frame]
        else:
            raise ValueError("select an available frame")
        return actual.hold_state(t, state, duration)

    def hold_state(self, t, state, duration):
        """Freeze controls at t, keeping the beat phase of each source."""
        duration = scalar(duration, "hold duration", positive=True)
        path = self.as_path()
        program = path.program
        if t < 0 or (t > program.end and not same_tick(t, program.end)):
            raise ValueError("hold time outside the source project")
        shifts = tuple((mu, program.shift(mu, t)/np.pi/2) for mu in program.shifts)
        pumps = []
        for i, p in enumerate(path.pumps):
            detuning = program.deltas[i].at(t) + program.corrections[i].at(t)
            first = Node(0., detuning, program.power(i, t),
                         shifts_hz=shifts if shifts and not i else None)
            pumps.append(replace(p, nodes=(first, Node(duration, detuning)),
                                 phase=program.angle(i, t), phase_mode="fixed", offsets=()))
        held = Project(path.model, state, pumps=pumps, normalized=self.normalized,
                       calibrated=self.calibrated, **path.path_options(), **self.solver)
        return held.with_analysis_eta(self.postprocess_eta)

    def to_dict(self):
        params = {}
        for field in fields(self.model):
            if field.name == "fixed_x" or (field.name == "reference_mu" and not self.model.reference_mu):
                continue  # The project protocol is the single source of truth.
            if self.model.mode_table_csv is not None and field.name in ("mu", "d2", "kappa0", "kappa_ex"):
                continue
            value = getattr(self.model, field.name)
            if value is not None:
                params[field.name] = value.tolist() if isinstance(value, np.ndarray) else value
        data = {
            "version": 1,
            "model_si": params,
            "initial": {"real": self.initial_full.real.tolist(), "imag": self.initial_full.imag.tolist()},
            "time_s": (self.requested_time_s if self.protocol is not None else self.time_s).tolist(),
            "solver": dict(self.solver),
        }
        cropped = self.initial_mu.size != self.model.mu.size
        if self.modal_data is not None:
            data["modal_data"] = self.modal_data.to_dict()
        extended = (cropped or self.scaled_noise or self.modal_data is not None
                    or any(key in params for key in ("d3", "d4", "d5", "dint_rad_s")))
        if self.protocol is not None:
            data.update(version=4, normalized=self.normalized, calibrated=self.calibrated,
                        locks=list(self.locks), protocol=self.protocol.to_dict())
        elif self.normalized or self.calibrated or self.locks or extended:
            data.update(version=3 if extended else 2, normalized=self.normalized, calibrated=self.calibrated,
                        locks=list(self.locks))
        if cropped:
            data["initial"]["mu"] = self.initial_mu.tolist()
        if self.preset is not None:
            data["preset"] = self.preset
        if self.scan is not None:
            data["scan"] = self.scan.to_dict()
        if self.program is not None:
            # Source parameters live only in the nodes, never in two editable places.
            for name in ("detuning", "power", "phase"):
                params.pop(name, None)
            data.pop("scan", None)
            data.pop("time_s")
            rate = self.program.rate if self.normalized else 1.
            data.update(version=5, normalized=self.normalized, calibrated=self.calibrated,
                        locks=list(self.locks), pumps=path_io.encode(self.pumps, rate),
                        units=path_io.units(self.normalized), realized=self.realized)
            if self.sampling.step is not None:
                data["sample_every"] = self.sampling.every
                data["solver"]["step"] *= rate
            else:
                data["output_interval"] = self.sampling.interval*rate
        if self.perturbation is not None:
            data["initial"]["perturbation"] = asdict(self.perturbation)
            if self.pump_background is not None:
                data["initial"]["pump_background"] = [self.pump_background.real, self.pump_background.imag]
            if self.scaled_noise:
                data["initial"]["origin"] = "scaled-field"
        return data

    def to_json(self, *, include_analysis=False):
        """Canonical solver snapshot by default. Project files also carry optional analysis."""
        data = self.to_dict()
        if include_analysis and self.postprocess_eta is not None:
            data["postprocess"] = {"eta": self.postprocess_eta}
        return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)

    def save(self, path):
        """Validate a closed, same-directory file before publishing it."""
        with new_file(path) as temp:
            temp.write_text(self.to_json(include_analysis=True), encoding="utf-8", newline="\n")
            saved = Project.load(temp)
            if saved.to_dict() != self.to_dict() or saved.postprocess_eta != self.postprocess_eta:
                raise ValueError("project verification failed")

    @classmethod
    def from_json(cls, text):
        if len(text.encode("utf-8")) > MAX_JSON_BYTES:
            raise ValueError("project JSON exceeds 16 MiB")
        data = json.loads(text, object_pairs_hook=_unique_fields)
        if isinstance(data, dict) and data.get("format") == "pycme-dispersion":
            raise ValueError("open this file with Import dispersion, not Open project")
        if isinstance(data, dict) and data.get("format") == "pycme-parameters":
            raise ValueError("open this file with Import parameters")
        if (not isinstance(data, dict) or type(data.get("version")) is not int
                or data["version"] not in (1, 2, 3, 4, 5)):
            raise ValueError("unsupported project version")
        flags = ("normalized", "calibrated", "locks") if data["version"] >= 2 else ()
        optional = ("scan", "preset", "postprocess") if flags else ("scan", "preset")
        if data["version"] == 3:
            optional += ("modal_data",)
        extra = ("protocol",) if data["version"] == 4 else ()
        paths = data["version"] == 5
        if paths:
            _check_keys(data, "project v5", ("version", "model_si", "initial", "solver", *flags,
                        "pumps", "units"), ("sample_every", "output_interval", "preset",
                                           "modal_data", "postprocess", "realized"))
            if data["units"] != path_io.units(data["normalized"]):
                raise ValueError("incorrect pump path units")
        else:
            _check_keys(data, f"project version {data['version']}",
                        ("version", "model_si", "initial", "time_s", "solver", *flags, *extra),
                        optional)
        if "preset" in data and data["preset"] is None:
            raise ValueError("preset cannot be null")
        initial_keys = ("perturbation", "mu", "origin") if data["version"] in (3, 5) else ("perturbation",)
        if data["version"] in (4, 5):
            initial_keys += ("pump_background",)
        _check_keys(data["initial"], "initial", ("real", "imag"), initial_keys)
        if "pump_background" in data["initial"] and "perturbation" not in data["initial"]:
            raise ValueError("CW background requires a recorded perturbation")
        if "origin" in data["initial"] and (data["initial"]["origin"] != "scaled-field"
                or "perturbation" not in data["initial"] or not data["normalized"]):
            raise ValueError("invalid scaled perturbation origin")
        params = data["model_si"]
        table = isinstance(params, dict) and "mode_table_csv" in params
        required = ("mode_table_csv",) if table else ("mu", "kappa0", "kappa_ex")
        choices = ("g0", "reference_mu") if paths else ("g0", "power", "detuning", "phase")
        if not table and data["version"] >= 3:
            choices += ("d3", "d4", "d5", "dint_rad_s")
        _check_keys(params, "model_si", ("omega0", "d1", *required),
                    choices if table else (*choices, "d2"))
        for key, value in params.items():
            if value is None:
                raise ValueError(f"model_si.{key} cannot be null")
        _check_keys(data["solver"], "solver", (), ("method", "nonlinear", "step", "rtol", "atol"))
        for key, value in data["solver"].items():
            if value is None:
                raise ValueError(f"solver.{key} cannot be null")
        model = CME(**data["model_si"])
        mu = mode_numbers(data["initial"]["mu"]) if "mu" in data["initial"] else model.mu
        if mu.size > 32768:
            raise ValueError("initial field exceeds 32768 modes")
        state = np.empty(mu.size, dtype=np.complex128)
        for name in ("real", "imag"):
            values = numeric_array(data["initial"][name], "initial." + name)
            if values.shape != mu.shape or values.dtype.kind not in "iuf":
                raise ValueError(f"initial.{name} requires one real value per mode")
            getattr(state, name)[:] = values
        scan = None
        if "scan" in data:
            _check_keys(data["scan"], "scan", ("start_s", "stop_s", "end_rad_s"), ("knots",))
            scan = Scan(**data["scan"])
        state = complex_state(state, mu.size)
        state.flags.writeable = mu.flags.writeable = False
        solver = dict(data["solver"])
        if paths:
            rate = float(model.kappa[model.reference_index])/2 if data["normalized"] else 1.
            if rate <= 0:
                raise ValueError("normalized reference linewidth must be positive")
            if "step" in solver:
                solver["step"] = scalar(solver["step"], "step", positive=True)/rate
            timing = dict(pumps=path_io.decode(data["pumps"], rate),
                          realized=data.get("realized", False),
                          sample_every=data.get("sample_every"))
            if "output_interval" in data:
                timing["output_interval"] = scalar(data["output_interval"], "interval")/rate
        else:
            timing = dict(time_s=data["time_s"], scan=scan,
                          protocol=Protocol.from_dict(data["protocol"]) if extra else None)
        project = cls(model, _band(mu, state, model.mu), preset=data.get("preset"),
                      **timing, **{key: data[key] for key in flags}, **solver)
        if mu.size != model.mu.size:
            project.initial_mu, project.initial_full = mu, state
        if "perturbation" in data["initial"]:
            noise = data["initial"]["perturbation"]
            _check_keys(noise, "perturbation", [f.name for f in fields(Perturbation)])
            source = Perturbation(**noise)
            if not mu[0] <= source.mu_min <= source.mu_max <= mu[-1]:
                raise ValueError("perturbation range exceeds the retained modes")
            outside = (mu < source.mu_min) | (mu > source.mu_max)
            residual = state
            if "pump_background" in data["initial"]:
                pair = data["initial"]["pump_background"]
                if not isinstance(pair, list) or len(pair) != 2:
                    raise ValueError("invalid CW background")
                project.pump_background = complex(*(scalar(x, "CW background") for x in pair))
                residual = state.copy()
                residual[-mu[0]] -= project.pump_background
            if np.any(residual[outside]) or (source.rms == 0 and np.any(residual)):
                raise ValueError("initial amplitudes contradict perturbation support or RMS")
            # The recorded complex vector is authoritative across NumPy versions.
            project.scaled_noise = "origin" in data["initial"]
            if source.numpy_version == np.__version__:
                drawn = source.field(mu)
                if project.pump_background is not None:
                    drawn[-mu[0]] += project.pump_background
                matches = np.array_equal(drawn, state)
                if project.scaled_noise:
                    # An exported u is scale * (rms * z / √2), not (scale * rms) * z / √2.
                    # Only explicitly converted fields can differ by arithmetic roundoff.
                    matches = np.allclose(drawn, state, rtol=4*np.finfo(float).eps, atol=0.)
                if not matches:
                    raise ValueError("seeded perturbation does not match initial amplitudes")
            project.perturbation = source
        if "modal_data" in data:
            project.modal_data = ModalData.from_dict(data["modal_data"], project)
        if "postprocess" in data:
            _check_keys(data["postprocess"], "postprocess", ("eta",))
            eta = data["postprocess"]["eta"]
            if eta is None:
                raise ValueError("postprocess.eta cannot be null")
            project = project.with_analysis_eta(eta)
        return project

    @classmethod
    def load(cls, path):
        path = Path(path)
        if path.stat().st_size > MAX_JSON_BYTES:
            raise ValueError("project JSON exceeds 16 MiB")
        return cls.from_json(path.read_text(encoding="utf-8-sig"))
