"""Regenerate the interactive Chapter 31 chart from the downloadable example."""
import argparse
import json
from pathlib import Path

from examples.guide.scripts.controlled import comparison



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--legacy", action="store_true", help="Repeat the earlier negative-to-positive assignment")
    mode.add_argument("--write-traces", action="store_true", help="Replace the adjacent controlled.json")
    args = parser.parse_args()
    report = comparison(legacy=args.legacy, traces=args.write_traces)
    if args.write_traces:
        Path(__file__).with_suffix(".json").write_text(
            json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
        )
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
