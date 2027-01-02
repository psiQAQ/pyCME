"""Cross-check the distributed textbook against the examples in this checkout."""

import csv
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

import pytest

from pycme import Project, example, run_project
from pycme.literature import TITLES
from pycme.version import __version__


BOOK = Path("examples/guide")


def test_book_matches_public_examples():
    index = json.loads((BOOK / "script-index.json").read_text(encoding="utf-8"))
    assert index == json.loads(Path("build/site/guide/script-index.json").read_text(encoding="utf-8"))
    assert len(index["examples"]) == 60 and len(TITLES) == 56
    assert {x["preset"] for x in index["examples"] if "preset" in x} == set(TITLES)
    assert len(index["scripts"]) == 33
    assert len(index["chapters"]) == 55
    assert len(index["snippets"]) == 16
    for item in index["examples"]:
        if "preset" in item:
            assert example(item["preset"]).preset == item["preset"]
        else:
            project = Project.load(item["path"])
            assert run_project(project).status == "completed"


def test_textbook_script_reproduces_yu_periods(tmp_path):
    index = json.loads((BOOK / "script-index.json").read_text(encoding="utf-8"))
    task = next(item for item in index["scripts"] if item["id"] == "E09-study-yu")
    assert task["path"] == "examples/guide/scripts/dynamics.py"
    assert task["args"] == ["--case", "yu"]
    proc = subprocess.run([sys.executable, task["path"], *task["args"], "--out", str(tmp_path)],
                          check=True, stdout=subprocess.PIPE)
    report = json.loads(proc.stdout)
    assert report["simulations"] == 3 and report["status"] == "completed"
    assert ElementTree.parse(tmp_path / "dyn-yu.svg").getroot().tag.endswith("svg")

    def table(folder):
        with (folder / "dyn-yu.csv").open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    current = table(tmp_path)
    published = table(BOOK / "data/reproduction")
    assert len(current) == len(published) == 3
    for row, original in zip(current, published, strict=True):
        assert row["pycme"] == __version__
        for key in ("group", "backend", "state", "modes", "steps", "samples", "period_reason"):
            assert row[key] == original[key]
        if original["period_T"]:
            assert float(row["period_T"]) == pytest.approx(float(original["period_T"]), rel=1e-6)
        else:
            assert not row["period_T"]
