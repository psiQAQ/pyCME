"""Follow one noisy field from the first sidebands to the loss of a soliton.

See guide/chapters/18.md, section 18.6 or #run-soliton_sweep in either book.
Run python -m examples.soliton_sweep to generate the editable project in
the working directory. Add --run to simulate and print measured intervals.
"""

import argparse

from pycme.sweep import classify_sweep, soliton_sweep


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="simulate in memory instead of writing JSON")
    project = soliton_sweep()
    if parser.parse_args().run:
        report = classify_sweep(project, project.run())
        for stage in report.stages:
            print(stage.name, stage.status, stage.first + 1, stage.last + 1, stage.metrics)
    else:
        project.save("soliton_sweep.json")
