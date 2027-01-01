"""Typed input exchange, distinct from exact project and HDF5 replay snapshots."""

from dataclasses import asdict
import json

import numpy as np
from scipy.constants import hbar

from .dispersion import Dispersion, LossTable, ModalData, _indices, _limits
from .jsonio import check_keys, load_json
from .model import Scan, mode_numbers, polynomial_offsets
from .normalized import scales, uncalibrated_pumps
from . import path_io
from .output import new_file
from .project import Project
from .units import numeric_array, scalar


def _dimensionless(project):
    if project.protocol is not None:
        raise ValueError("save the complete segmented project instead")
    m = project.model
    rate, factor = scales(m)
    modal = ModalData.from_project(project)
    full = modal.losses
    k0 = full.intrinsic if full else m.kappa0
    kex = full.external if full else m.kappa_ex
    losses = dict(mu=(full.mu if full else m.mu).tolist(),
                  intrinsic=(k0/(2*rate)).tolist(), external=(kex/(2*rate)).tolist())
    if full and full.offsets is not None:
        losses["original_q"] = (full.offsets/rate).tolist()
    u = project.initial_full*factor
    initial = dict(mu=project.initial_mu.tolist(), real=u.real.tolist(), imag=u.imag.tolist())
    if project.perturbation:
        noise = asdict(project.perturbation)
        noise["rms_u"] = noise.pop("rms")*factor
        initial["perturbation"] = noise
    solver = dict(project.solver)
    if "step" in solver:
        solver["step"] *= rate
    if "atol" in solver:
        solver["atol"] *= factor
    values = dict(mu=m.mu.tolist(), losses=losses, source=modal.source, initial=initial,
                  alpha=m.detuning/rate, X=abs(m.drive*factor/rate)**2, phase_rad=m.phase,
                  T=(project.time_s*rate).tolist(), solver=solver)
    if modal.source == "polynomial":
        values["coefficients"] = [(v or 0.)/(2*rate) for v in (m.d2, m.d3, m.d4, m.d5)]
    if modal.curve:
        values["curve"] = modal.curve.to_dict()
    if project.preset:
        values["preset"] = project.preset
    if project.program is not None:
        for key in ("T", "alpha", "X", "phase_rad"):
            del values[key]
        if project.pump_background is not None:
            bg = project.pump_background*factor
            initial["pump_background"] = [bg.real, bg.imag]
        values.update(reference_mu=m.reference_mu,
                      pumps=path_io.encode(uncalibrated_pumps(project), rate),
                      realized=project.realized, **project.path_options())
        if "output_interval" in values:
            values["output_interval"] *= rate
    elif project.scan:
        scan = project.scan
        values["scan"] = dict(start_T=scan.start_s*rate, stop_T=scan.stop_s*rate,
                              end_alpha=scan.end_rad_s/rate)
        if scan.knots:
            values["scan"]["knots"] = [[t*rate, delta/rate] for t, delta in scan.knots]
    if project.postprocess_eta is not None:
        values["eta"] = project.postprocess_eta
    return values


def _losses(data, reference=0):
    check_keys(data, "loss fractions", ("mu", "intrinsic", "external"), ("original_q",))
    rates = []
    for key in ("intrinsic", "external"):
        raw = numeric_array(data[key], key)
        if raw.dtype.kind not in "iuf":
            raise ValueError("expected numerical loss fractions")
        rates.append(2.*raw)
    table = LossTable.from_dict(dict(mu=data["mu"], kappa0=rates[0], kappa_ex=rates[1]))
    if type(reference) is not int or not table.mu[0] <= reference <= table.mu[-1]:
        raise ValueError("invalid reference mode")
    pump = reference-table.mu[0]
    if abs(table.intrinsic[pump]+table.external[pump]-2.) > 4*np.finfo(float).eps:
        raise ValueError("pump loss fractions must sum to one")
    if "original_q" in data:
        curve = Dispersion(table.mu, data["original_q"], True)
        rows = ["mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv"]
        for mu, q, a, b in zip(table.mu, curve.values, *rates, strict=True):
            rows.append(f"{mu},{q},{a},{b}")
        table = LossTable.from_dict({"mode_table_csv": "\n".join(rows)})
    return table


def _from_dimensionless(data):
    paths = isinstance(data, dict) and "pumps" in data
    fixed = ("pumps", "reference_mu", "realized") if paths else ("alpha", "X", "phase_rad", "T")
    optional = ("sample_every", "output_interval") if paths else ("scan",)
    check_keys(data, "normalized parameters", ("mu", "losses", "source", "initial", "solver", *fixed),
               ("coefficients", "curve", "preset", "eta", *optional))
    mu = mode_numbers(data["mu"])
    losses = _losses(data["losses"], data.get("reference_mu",0))
    sel = _indices(losses.mu, *_limits(mu), "loss table")
    k0, kex = losses.intrinsic[sel], losses.external[sel]
    scale = kex[-mu[0]]
    x = 0. if paths else scalar(data["X"], "X", nonnegative=True)
    if x and not scale:
        raise ValueError("positive X requires a coupled pump mode")
    alpha = 0. if paths else scalar(data["alpha"], "alpha")
    # Numerical coordinates only: κ_r=2 and g0=1 give t=T, a=u and D_int=q.
    # The positive carrier and FSR are hidden and imply no physical calibration.
    model = dict(mu=mu.tolist(), kappa0=k0.tolist(), kappa_ex=kex.tolist(),
                 g0=1., detuning=alpha, phase=data.get("phase_rad", 0.))
    source = data["source"]
    curve = Dispersion.from_dict(data["curve"]) if "curve" in data else None
    if curve and not curve.normalized:
        raise ValueError("wrong dispersion representation for normalized parameters")
    if source == "polynomial":
        coeffs = data.get("coefficients")
        if not isinstance(coeffs, list) or len(coeffs) != 4:
            raise ValueError("expected d2 through d5")
        terms = [2*scalar(value, f"d{j}") for j, value in enumerate(coeffs, 2)]
        model.update({f"d{j}": value for j, value in enumerate(terms, 2) if j == 2 or value})
        offsets = polynomial_offsets(mu, *terms)
    elif "coefficients" in data:
        raise ValueError("dispersion coefficients and table cannot be combined")
    elif source == "file" and curve:
        model["dint_rad_s"] = curve.values[_indices(curve.mu, *_limits(mu), "dispersion")].tolist()
        offsets = curve.values
    elif source == "table" and losses.csv:
        model["dint_rad_s"] = losses.offsets[sel].tolist()
        offsets = losses.offsets
    else:
        raise ValueError("unknown or missing dispersion source")
    # Allow even large q and α without imposing an arbitrary device's FSR.
    end_alpha = alpha
    if "scan" in data:
        scan = data["scan"]
        check_keys(scan, "normalized scan", ("start_T", "stop_T", "end_alpha"), ("knots",))
        schedule = Scan(start_s=scan["start_T"], stop_s=scan["stop_T"],
                        end_rad_s=scan["end_alpha"], knots=scan.get("knots", ()))
        end_alpha = max(abs(delta) for _, delta in schedule.points(alpha))
    if paths:
        controls = path_io.decode(data["pumps"])
        end_alpha = max(abs(n.detuning) for p in controls for n in p.nodes if n.detuning is not None)
    spacing = max(1e8, 4*float(np.max(abs(offsets))), abs(alpha), abs(end_alpha))
    carrier = spacing*1e6
    model.update(omega0=carrier, d1=spacing, power=x*hbar*(carrier-alpha)/scale if scale else 0.)
    if (not losses.csv and np.array_equal(mu, losses.mu)
            and np.all(k0 == k0[0]) and np.all(kex == kex[0])):
        losses = None
    check_keys(data["initial"], "normalized initial field", ("mu", "real", "imag"),
               ("perturbation", "pump_background") if paths else ("perturbation",))
    initial = dict(data["initial"])
    if "perturbation" in initial:
        raw = initial["perturbation"]
        check_keys(raw, "normalized perturbation",
                   ("seed", "rms_u", "algorithm", "numpy_version", "mu_min", "mu_max"))
        noise = dict(raw)
        noise["rms"] = noise.pop("rms_u")
        initial.update(perturbation=noise, origin="scaled-field")
    params = dict(normalized=True, calibrated=False, locks=[], initial=initial,
                  model_si=model, solver=data["solver"])
    if paths:
        for key in ("power", "detuning", "phase"):
            del model[key]
        model["reference_mu"] = data["reference_mu"]
        params.update(version=5, pumps=data["pumps"], units=path_io.units(True),
                      realized=data["realized"])
        for key in ("sample_every", "output_interval"):
            if key in data:
                params[key] = data[key]
    else:
        params.update(version=3, time_s=data["T"])
    if losses or curve:
        params["modal_data"] = ModalData(source, losses, curve).to_dict()
    if "scan" in data:
        params["scan"] = schedule.to_dict()
    if "preset" in data:
        params["preset"] = data["preset"]
    if "eta" in data:
        params["postprocess"] = {"eta": data["eta"]}
    return Project.from_json(json.dumps(params, allow_nan=False))


def exchange_coordinates(project):
    """Re-express a fixed-X reference in the same coordinates as a normalized import."""
    if not project.normalized:
        raise ValueError("expected normalized parameters")
    return _from_dimensionless(_dimensionless(project))


def load_parameters(path, *, normalized):
    """Require the destination representation explicitly. Never invert a normalized file."""
    data = load_json(path)
    check_keys(data, "parameters", ("format", "version", "representation", "unit_system", "input"))
    if (data["format"] != "pycme-parameters" or type(data["version"]) is not int
            or data["version"] != 1):
        raise ValueError("expected pycme-parameters version 1")
    expected = ("dimensionless", "1") if normalized else ("physical", "SI")
    if (data["representation"], data["unit_system"]) != expected:
        raise ValueError("wrong parameter representation or units")
    if normalized:
        return _from_dimensionless(data["input"])
    p = Project.from_json(json.dumps(data["input"], allow_nan=False))
    if p.normalized:
        raise ValueError("physical parameters require a fixed-power device")
    return p


def save_parameters(project, path):
    """Publish a validated, self-contained parameters file for the current system."""
    normalized = project.normalized
    data = dict(format="pycme-parameters", version=1,
                representation="dimensionless" if normalized else "physical",
                unit_system="1" if normalized else "SI",
                input=_dimensionless(project) if normalized else project.to_dict())
    with new_file(path) as temp:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
                        encoding="utf-8", newline="\n")
        load_parameters(temp, normalized=normalized)
