"""Opt-in CUDA acceptance checks for the exact application being exercised."""

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from scipy.constants import hbar
from scipy.fft import ifft, next_fast_len

from . import cuda
from .cuda_plan import RADICES
from .model import CME
from .normalized import scales
from .observables import cavity_energy
from .project import Project
from .sweep import classify_sweep
from .version import __version__


# In order: breathing period, peak intensity, pulse width and mean cavity energy.
SWEEP_LIMITS = (.02, .01, .01, .01)


def check_installation(folder, path, runtime):
    """Bind the report to the ZIP as well as the files actually being executed."""
    if not path.is_file():
        raise ValueError("Supply the original universal ZIP with --archive.")
    files = {"pyCME/" + p.relative_to(folder).as_posix(): p
             for p in folder.rglob("*") if p.is_file()}
    with path.open("rb") as data:
        digest = hashlib.file_digest(data, "sha256").hexdigest()
        with ZipFile(data) as archive:
            names = archive.namelist()
            if len(files) != len(names) or set(files) != set(names):
                raise ValueError("Extract the original ZIP to a fresh folder and keep results outside it.")
            for name, source in files.items():
                with archive.open(name) as entry, source.open("rb") as used:
                    if hashlib.file_digest(entry, "sha256").digest() != hashlib.file_digest(used, "sha256").digest():
                        raise ValueError(f"Extracted file differs from the ZIP: {name}")
            build = json.loads(archive.read("pyCME/BUILD.json"))
    if (build["version"] != __version__ or runtime["pycme"] != __version__
            or build["architecture"] != "Windows x64" or build["default_backend"] != "cpu"
            or build["cuda"]["kernels"].get(runtime["compute"]) != runtime["kernel"]):
        raise ValueError("Version or device kernel differs from the candidate ZIP")
    return dict(zip_sha256=digest, revision=build["application_revision"])


def save_errors(folder, time, rate, errors):
    """The CSV stores all raw values. Only the plot maps zeros to the lower grid line."""
    if not np.all(np.isfinite(errors)):
        raise ValueError("Expected finite trajectory errors")
    normalized = time * rate
    np.savetxt(folder / "trajectory.csv", np.column_stack((time, normalized, errors)),
               header="time_s,T,relative_l2", comments="", delimiter=",", fmt="%.17g")
    x = 90 + 750*normalized/normalized[-1]
    y = 42 + 16*(1 - np.log10(np.maximum(errors, 1e-16)))
    points = " ".join(f"{a:.2f},{b:.2f}" for a, b in zip(x, y))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="390" viewBox="0 0 900 390">',
           '<rect width="900" height="390" fill="white"/>',
           '<g font-family="Segoe UI, sans-serif" font-size="14" fill="#243449">',
           '<text x="25" y="22" font-size="16">Trajectory sensitivity · unaligned CPU / GPU fields · 1e-6 is a guide</text>']
    for exponent in (0, -3, -6, -9, -12, -16):
        level = 42 + 16*(1-exponent)
        color = "#c2512c" if exponent == -6 else "#ccd8e4"
        label = "≤ 1e-16" if exponent == -16 else f"1e{exponent}"
        svg += [f'<path d="M90 {level}h750" stroke="{color}"/>',
                f'<text x="80" y="{level+5}" text-anchor="end" fill="#536479">{label}</text>']
    for t in np.linspace(0, normalized[-1], 6):
        px = 90 + t/normalized[-1]*750
        svg.append(f'<text x="{px:.2f}" y="342" text-anchor="middle">{t:g}</text>')
    svg += [f'<polyline points="{points}" fill="none" stroke="#175a94" stroke-width="1.5"/>',
            '<text x="465" y="373" text-anchor="middle">Normalized slow time T</text></g></svg>']
    (folder / "trajectory.svg").write_text("\n".join(svg), encoding="utf-8")
    above = np.flatnonzero(errors > 1e-6)
    peak = int(np.argmax(errors))
    return dict(role="trajectory_sensitivity", peak_T=float(normalized[peak]),
                max_relative_l2=float(errors[peak]), within_1e_6=not above.size,
                first_above_1e_6_T=float(normalized[above[0]]) if above.size else None)


def _operator_error(actual, reference):
    error = actual-reference
    peak = np.max(np.abs(error)) / max(1., np.max(np.abs(reference)))
    relative = np.linalg.norm(error) / np.linalg.norm(reference)
    if not (peak <= 1e-12 and relative <= 1e-11):
        raise ValueError(f"Operator error exceeds tolerance ({peak:.3g}, {relative:.3g})")
    return float(relative)


def _errors(reference, other):
    # A wider window is restricted to the original modes, without fitting phase or position.
    start = (other.amplitudes.shape[1] - reference.amplitudes.shape[1]) // 2
    if start < 0 or not np.allclose(other.time, reference.time, rtol=1e-13, atol=0):
        raise ValueError("Inconsistent sampling grids")
    difference = reference.amplitudes - other.amplitudes[:, start:start+reference.amplitudes.shape[1]]
    return np.linalg.norm(difference, axis=1) / np.linalg.norm(reference.amplitudes, axis=1)


def _run(project, device=None):
    result = project.run() if device is None else cuda.run(project, device=device)
    if (result.status != "completed" or not np.isfinite(result.amplitudes).all()
            or (device is not None and (result.runtime["backend"] != "cuda"
                                        or result.runtime["device_index"] != device))):
        raise ValueError(f"Unexpected simulation outcome: {result.status} {result.message}")
    return result


def _window(n, method, device):
    # Check every mode, including the edges, with an independent linear convolution.
    mu = np.arange(n) - n//2
    model = CME(mu=mu, omega0=1e10, d1=1e4, d2=.2, kappa0=.2, kappa_ex=.2,
                detuning=.6, g0=.8, power=.2*hbar*(1e10-.6))
    rng = np.random.default_rng(n)
    state = (rng.normal(size=n)+1j*rng.normal(size=n))/np.sqrt(n)
    state[n//2] += 2
    project = Project(model, state, np.linspace(0., .0008, 9),
                      method="RK4", nonlinear=method, step=1e-5).as_path()
    m = next_fast_len(2*n-1)
    padded = np.zeros(m, complex)
    padded[mu % m] = state
    kerr = np.convolve(np.convolve(state, state), state[::-1].conj())[n-1:2*n-1]
    rhs = model.linear*state + 1j*model.g0*kerr
    rhs[n//2] += model.drive
    row = dict(modes=n, method=method)
    for op, reference in (("field", m*ifft(padded)), ("kerr", kerr), ("rhs", rhs)):
        row[op] = _operator_error(cuda.evaluate(project, op, device=device), reference)
    cpu, gpu = _run(project), _run(project, device)
    if cpu.steps != 80 or gpu.steps != 80 or gpu.amplitudes.shape != (9, n):
        raise ValueError(f"Unexpected integration grid for {n} modes")
    row["trajectory"] = float(_errors(cpu, gpu).max())
    if not row["trajectory"] <= 1e-8:
        raise ValueError(f"Trajectory error exceeds 1e-8 for {n} modes ({method})")
    return row


def _wider(model):
    return replace(model, mu=np.arange(-64, 65), kappa0=model.kappa0[0], kappa_ex=model.kappa_ex[0])


def _measure(project, result, size=4096):
    analysis = classify_sweep(project, result, size=size)
    if not analysis.complete:
        raise ValueError(f"Missing sweep stages: {[(s.name, s.reason) for s in analysis.stages if not s.detected]}")
    single = analysis.stages[3]
    energy = cavity_energy(project.model, result.amplitudes[single.first:single.last+1])
    values = np.array([analysis.stages[2].metrics["period_T"], single.metrics["peak"],
                       single.metrics["fwhm_turns"], np.mean(energy)])
    if not np.all(np.isfinite(values) & (values > 0)):
        raise ValueError("Expected positive finite sweep observables")
    return analysis, values


def _sweep(folder, project, device, report):
    rate, _ = scales(project.model)
    step = project.solver["step"]
    start = perf_counter()
    base = _run(project, device)
    report["sweep_seconds"] = perf_counter()-start
    if base.steps != 95_200 or base.amplitudes.shape != (4761, 97):
        raise ValueError("Unexpected sweep grid")
    # Save the raw trace even if a later stage or convergence check fails.
    cpu = _run(project)
    if (cpu.steps != base.steps or cpu.amplitudes.shape != base.amplitudes.shape
            or not np.array_equal(cpu.amplitudes[0], base.amplitudes[0])
            or not np.array_equal(cpu.amplitudes[0], project.initial)):
        raise ValueError("Different sweep grids or initial fields")
    report["long_trajectory"] = save_errors(folder, base.time, rate, _errors(cpu, base))

    stages, reference = _measure(project, base)
    report["sweep"] = dict(steps=base.steps, frames=len(base.time),
                           stages=[s.name for s in stages.stages],
                           metrics=["period_T", "peak", "fwhm_turns", "energy_J"],
                           values=reference.tolist(), refinement={}, holds={})
    sweep = report["sweep"]
    half = project.with_pumps(project.pumps, sample_every=40, step=step/2)
    dense = project.with_pumps(project.pumps, sample_every=10)
    wide = half.with_model(_wider(half.model))
    for label, trial in (("half_step", half), ("129_modes", wide), ("double_samples", dense),
                         ("double_angular_grid", project)):
        result = base if trial is project else _run(trial, device)
        _, values = _measure(trial, result, 8192 if trial is project else 4096)
        change = np.abs(values/reference-1)
        sweep["refinement"][label] = change.tolist()
        if not np.all(change <= SWEEP_LIMITS):
            raise ValueError(f"Convergence check failed for {label}")
        if trial is dense and not np.array_equal(base.amplitudes, result.amplitudes[::2]):
            raise ValueError("Sampling frequency changed the integrated trajectory")
    for stage in stages.stages:
        frame = stage.first if stage.name == "off" else stage.frame
        hold = project.hold(base, frame=frame, duration=.5/rate)
        fine = hold.with_pumps(hold.pumps, sample_every=40, step=step/2)
        extended = Project(_wider(hold.model), np.pad(fine.initial, 16), pumps=fine.pumps,
                           normalized=True, step=step/2, sample_every=40, method="RK4")
        original, refined = _run(hold, device), _run(fine, device)
        errors = dict(half_step=float(_errors(original, refined).max()),
                      wider=float(_errors(refined, _run(extended, device)).max()),
                      cpu=float(_errors(original, _run(hold)).max()))
        sweep["holds"][stage.name] = errors
        if not all(value <= 1e-6 for value in errors.values()):
            raise ValueError(f"Short-window error exceeds 1e-6 at {stage.name}")
    _, cpu_values = _measure(project, cpu)
    sweep["cpu_values"] = cpu_values.tolist()
    if not np.all(np.abs(reference/cpu_values - 1) <= SWEEP_LIMITS):
        raise ValueError("CPU and GPU sweep observables disagree beyond tolerance")


def examine(folder, example, report, archive=None):
    runtime = report["runtime"]
    device = report["requested_device"]
    if runtime["backend"] != "cuda" or runtime["device_index"] != device:
        raise ValueError("The requested CUDA device was not used")
    if report["frozen"]:
        if archive is None:
            raise ValueError("Use test-gpu.ps1 with the original application ZIP.")
        report["candidate"] = check_installation(Path(sys.executable).parent, Path(archive), runtime)
    elif archive is not None:
        raise ValueError("Source runs cannot certify a packaged application")
    report["windows"] = []
    for n in RADICES:
        for method in ("fft", "fft-split"):
            report["windows"].append(_window(n, method, device))
    _sweep(folder, Project.load(example), device, report)
    observed = cuda.info(device)
    if any(runtime.get(key) != value for key, value in observed.items()):
        raise ValueError("CUDA runtime changed during validation")


def write_summary(folder, report):
    lines = ["# pyCME GPU validation", "", f"**{report['status'].upper()}** · {report['os']}",
             "", "Packaged application" if report["frozen"] else "Source run only. No package certified."]
    if "runtime" in report:
        r = report["runtime"]
        lines += ["", f"pyCME {r['pycme']} · device {r.get('device_index')} · {r['device']} · "
                  f"{r.get('compute')} · CUDA driver API {r.get('cuda_driver')}"]
    if "candidate" in report:
        lines += ["", "ZIP SHA-256 " + report["candidate"]["zip_sha256"]]
    if "error" in report:
        lines += ["", report["error"]]
    if "cpu_values" in report.get("sweep", {}):
        sweep = report["sweep"]
        short = {key: max(entry[key] for entry in sweep["holds"].values())
                 for key in ("cpu", "half_step", "wider")}
        lines += ["", "## Numerical acceptance", "", f"{len(report['windows'])} mode-window and FFT combinations checked.",
                  f"Default sweep · {sweep['steps']} steps · {sweep['frames']} frames · "
                  f"{report['sweep_seconds']:.3f} seconds on this GPU.",
                  "", " → ".join(sweep["stages"]),
                  "", "### Sweep observables", "",
                  "Absolute relative change against CPU, and the largest change across GPU refinements.", "",
                  "| Observable | CPU | GPU | CPU vs GPU | Refinements | Limit |",
                  "|---|---:|---:|---:|---:|---:|"]
        largest = np.max(list(sweep["refinement"].values()), axis=0)
        for name, cpu, gpu, change, cap in zip(sweep["metrics"], sweep["cpu_values"], sweep["values"],
                                                largest, SWEEP_LIMITS, strict=True):
            lines.append(f"| {name} | {cpu:.9g} | {gpu:.9g} | {abs(gpu/cpu-1)*100:.4g}% | "
                         f"{change*100:.4g}% | {cap:.0%} |")
        lines += ["", "### Short holds from identical fields", "",
                  "Maximum relative L2 error over the five holds (limit 1e-6 for each comparison).", "",
                  f"- CPU versus GPU at the same step and mode count · {short['cpu']:.4g}",
                  f"- Half step versus original step on GPU · {short['half_step']:.4g}",
                  f"- 97 versus 129 modes at half step on GPU, common modes only · {short['wider']:.4g}"]
    if "long_trajectory" in report:
        long = report["long_trajectory"]
        lines += ["", "## Trajectory sensitivity · diagnostic only", "",
                  "Full CPU and GPU sweeps use the same initial field. No phase or position alignment was applied.",
                  f"Maximum relative L2 difference {long['max_relative_l2']:.5g} at T = {long['peak_T']:.6g}.",
                  "All frames within 1e-6." if long["within_1e_6"] else
                  f"First sampled difference above 1e-6 at T = {long['first_above_1e_6_T']:.6g}.",
                  "This guide line locates separation. Crossing it does not change numerical acceptance.", "",
                  "![Raw field discrepancy](trajectory.svg)", "",
                  "[All frames](trajectory.csv) · [Detailed results](report.json)"]
    (folder / "summary.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
