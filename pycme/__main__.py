"""Local project validation and CPU simulation."""

import argparse
import json
import sys

from .project import Project
from .version import runtime_info


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pycme")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("validate", help="check a project without integrating").add_argument("project")
    run = sub.add_parser("run", help="solve and emit results as JSON")
    run.add_argument("project")
    args = parser.parse_args(argv)
    try:
        project = Project.load(args.project)
        if args.action == "validate":
            print(json.dumps(dict(status="valid", modes=project.model.mu.size,
                                  samples=project.time_s.size, estimated_bytes=project.estimated_bytes)))
            return 0
        result = project.run()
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
