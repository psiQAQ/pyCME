"""Local project validation and explicit CPU or CUDA simulation."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

from .project import Project
from . import run_project


def replay_batch(args):
    from .replay import environment
    from .cuda_replay import CudaBatch, GROUP_SIZE, cuda_environment, export_tasks, open_seed_batch

    batch = open_seed_batch(args.folder)
    gpu = isinstance(batch, CudaBatch)
    study = batch.study
    info = dict(tasks=study.tasks, study="E04" if study.targets else "E03",
                modes=2*batch.radius+1, step_s=batch.step, workers=study.workers,
                differences=batch.differences(), backend="cuda" if gpu else "cpu")
    if gpu:
        info["group_size"] = GROUP_SIZE
    if not args.all and args.task is None:
        if args.csv:
            raise ValueError("use --task or --all to compute results for --csv")
        if info["differences"]:
            current = cuda_environment() if gpu else environment()
            info["current_values"] = {key: current[key] for key in info["differences"]}
        print(json.dumps(dict(info, status="inputs_only", seed=study.seed)))
        return 0
    if args.task is not None and not 1 <= args.task <= study.tasks:
        raise ValueError(f"choose a task between 1 and {study.tasks}")
    if args.csv and (args.csv.exists() or not args.csv.parent.is_dir()):
        raise ValueError("CSV already exists or its parent directory is missing")
    index = None if args.all else args.task-1
    batch.run(index)
    report = batch.report()
    if args.csv:
        export_tasks(args.csv, report, batch)
    info["completed"] = sum(r.status == "completed" for r in report.rows)
    info["failed"] = [r.index+1 for r in report.rows if r.status == "failed"]
    info["status"] = batch.last_status
    if index is not None:
        row = report.rows[index]
        record = batch.record(index)
        diagnosis = row.diagnosis
        info.update(seed=row.seed, status=row.status, message=row.message,
                    samples=row.samples, end_s=row.end_s,
                    steps=record.steps if record is not None else None,
                    peaks=diagnosis.peaks if diagnosis else None)
        if report.spatial:
            info.update(delta=row.delta, x=row.x)
        else:
            info.update(scan_end_delta=row.delta, initial_x=row.x)
        if diagnosis:
            info.update(energy_j=diagnosis.energy_j, bandwidth_hz=diagnosis.bandwidth_hz,
                        peak_w=diagnosis.peak_w, width_s=diagnosis.width_s)
    elif report.distribution:
        distribution = report.distribution
        info.update(peak_counts=distribution.counts.tolist(), peak_cdf=distribution.cdf.tolist(),
                    peak_mode=distribution.mode, single_ci_95=distribution.interval,
                    figure_cdf_distance=distribution.distance)
    print(json.dumps(info, allow_nan=False))
    return 0 if info["completed"] == (study.tasks if args.all else 1) else 2


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pycme")
    sub = parser.add_subparsers(dest="action", required=True)
    gui = sub.add_parser("gui", help="open the local desktop application")
    gui.add_argument("project", nargs="?")
    sub.add_parser("validate", help="check a project without integrating").add_argument("project")
    run = sub.add_parser("run", help="solve and emit JSON or save HDF5")
    sub.add_parser("cuda-info", help="probe the optional CUDA component and device")
    run.add_argument("project")
    run.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    run.add_argument("--output", type=Path, help="new HDF5 file")
    run.add_argument("--csv", type=Path, help="new final spectrum CSV")
    replay = sub.add_parser("replay", help="inspect or recompute a seed-only E03/E04 batch")
    replay.add_argument("folder", type=Path, help="directory containing seeds.json")
    mode = replay.add_mutually_exclusive_group()
    mode.add_argument("--task", type=int, help="compute one task, numbered from 1")
    mode.add_argument("--all", action="store_true", help="compute the entire batch")
    replay.add_argument("--csv", type=Path, help="explicitly save a new table of task results")
    args = parser.parse_args(argv)
    try:
        if args.action == "cuda-info":
            from . import cuda
            print(json.dumps(cuda.info()))
            return 0
        if args.action == "replay":
            return replay_batch(args)
        if args.action == "gui":
            if not all(importlib.util.find_spec(name) for name in ("PySide6", "pyqtgraph")):
                raise ValueError("desktop dependencies missing. Install the gui extra.")
            from .desktop import launch
            return launch(args.project)
        project = Project.load(args.project)
        if project.cost_notice:
            print(project.cost_notice, file=sys.stderr)
        if args.action == "validate":
            print(json.dumps(dict(status="valid", modes=project.model.mu.size,
                                  samples=project.time_s.size, estimated_bytes=project.estimated_bytes)))
            return 0
        destinations = [path for path in (args.output, args.csv) if path is not None]
        if len({path.resolve() for path in destinations}) != len(destinations):
            raise ValueError("output paths must differ")
        for path in destinations:
            if path.exists() or not path.parent.is_dir():
                raise ValueError(f"choose a new file in an existing folder: {path}")
        if not destinations and project.model.mu.size * project.time_s.size > 100000:
            raise ValueError("use --output for more than 100000 complex amplitudes")
        result = run_project(project, backend=args.backend)
        if destinations:
            from .archive import export_spectrum, save_result

            if args.output:
                save_result(args.output, project, result)
            if args.csv:
                export_spectrum(args.csv, project, result)
            print(json.dumps(dict(status=result.status, samples=len(result.time),
                                  message=result.message, runtime=dict(result.runtime))))
            return 0 if result.status == "completed" else 1
        output = dict(status=result.status, message=result.message,
                      runtime=dict(result.runtime), mu=project.model.mu.tolist())
        if project.physical:
            output.update(time_s=result.time.tolist(), real=result.amplitudes.real.tolist(),
                          imag=result.amplitudes.imag.tolist())
        else:
            from .normalized import scales

            rate, factor = scales(project.model)
            u = result.amplitudes*factor
            output.update(T=(result.time*rate).tolist(), real_u=u.real.tolist(), imag_u=u.imag.tolist())
        print(json.dumps(output, allow_nan=False))
        return 0 if result.status == "completed" else 1
    except (OSError, ValueError, ArithmeticError, RuntimeError, MemoryError) as error:
        print(f"pycme: error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
