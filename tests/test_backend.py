"""Explicit backend selection never implies a precision or method conversion."""

import json

import numpy as np
import pytest

from pycme import Project, run_project
from pycme.__main__ import main


def test_cpu_default_and_reject_unknown_or_missing_components(monkeypatch, capsys):
    path = "examples/seven_modes.json"
    p = Project.load(path)
    expected = p.run()
    for r in (run_project(p), run_project(p, backend="cpu")):
        assert r.runtime["backend"] == "cpu"
        np.testing.assert_array_equal(r.amplitudes, expected.amplitudes)
    with pytest.raises(ValueError, match="backend"):
        run_project(p, backend="automatic")
    monkeypatch.setenv("PYCME_CUDA_IMAGE", "missing.cubin")
    assert main(["run", path, "--backend", "cuda"]) == 2
    problem = capsys.readouterr()
    assert "CUDA" in problem.err and json.loads(problem.out)["status"] == "error"
    assert main(["cuda-info"]) == 2
    assert "CUDA" in capsys.readouterr().err
    assert main(["run", path]) == 0
    assert json.loads(capsys.readouterr().out)["summary"]["runtime"]["backend"] == "cpu"
