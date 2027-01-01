"""One editable simulation, one structured answer. No automatic result files.

From the source root, run python single.py --project examples/seven_modes.json.
An agent can import run_once and read the result object without parsing stdout.
"""
import argparse
import math
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
if here.parts[-3:] == ("examples", "guide", "scripts"):
    sys.path.insert(0, str(here.parents[2]))

from pycme import Simulation


def run_once(project, *, pump=1, turns=None, backend=None, output=None, stages=False):
    job = Simulation.load(project)
    if turns is not None:
        if not 1 <= pump <= len(job.config["pumps"]):
            raise ValueError("pump numbers start at 1")
        source = job.config["pumps"][pump-1]
        source.update(phase=math.tau*turns, phase_mode="fixed")
    checked = job.project()
    mode = checked.pumps[pump-1].mu if 1 <= pump <= len(checked.pumps) else 0
    outputs = ["final_spectrum", "cavity_comb", {"quantity":"cavity_mode", "mode":mode},
               {"quantity":"input_power", "pump":pump}, {"quantity":"detuning", "pump":pump}]
    if stages:
        outputs.append("stage_metrics")
    return job.run(backend=backend, outputs=outputs, output=output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("examples/seven_modes.json"))
    parser.add_argument("--pump", type=int, default=1)
    parser.add_argument("--turns", type=float, help="override this laser's phase, in turns")
    parser.add_argument("--backend", choices=("cpu", "cuda"))
    parser.add_argument("--output", type=Path, help="optional new HDF5 archive for the desktop")
    parser.add_argument("--stages", action="store_true")
    result = run_once(**vars(parser.parse_args()))
    print(result.to_json())
    raise SystemExit(0 if result.status == "completed" else 1)
