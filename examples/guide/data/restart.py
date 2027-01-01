"""Regenerate the Chapter 24 error plot from the downloadable restart experiment."""
import json
from pathlib import Path

from examples.guide.scripts.controlled import restart


if __name__ == "__main__":
    data = restart()
    for kind in ("full", "side", "local"):
        trace = data[kind]
        print(kind, "max", max(trace), "at", data["first"]+trace.index(max(trace)), "end", trace[-1])
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n"
    )
