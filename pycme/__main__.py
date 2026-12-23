"""Local project validation and CPU simulation."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

from .project import Project
from .version import runtime_info


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pycme")
    sub = parser.add_subparsers(dest="action", required=True)
    gui = sub.add_parser("gui", help="open the local desktop application")
    gui.add_argument("project", nargs="?")
    sub.add_parser("validate", help="check a project without integrating").add_argument("project")
    run = sub.add_parser("run", help="solve and emit JSON or save HDF5")
    run.add_argument("project")
    run.add_argument("--output", type=Path, help="new HDF5 file")
    run.add_argument("--csv", type=Path, help="new final spectrum CSV")
    args = parser.parse_args(argv)
    try:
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
        result = project.run()
        if destinations:
            from .archive import export_spectrum, save_result

            if args.output:
                save_result(args.output, project, result)
            if args.csv:
                export_spectrum(args.csv, project, result)
            print(json.dumps(dict(status=result.status, samples=len(result.time),
                                  message=result.message)))
            return 0 if result.status == "completed" else 1
        print(json.dumps(dict(status=result.status, message=result.message,
                              runtime=runtime_info(result), mu=project.model.mu.tolist(),
                              time_s=result.time.tolist(), real=result.amplitudes.real.tolist(),
                              imag=result.amplitudes.imag.tolist()), allow_nan=False))
        return 0 if result.status == "completed" else 1
    except (OSError, ValueError, ArithmeticError, RecursionError) as error:
        print(f"pycme: error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
