"""A single calculation and its observations never require batch scheduling."""
import subprocess
import sys

import numpy as np
import pytest

from pycme import Project, run_project


def test_headless_import_and_curve():
    check = """
import sys
from pycme import Project, run_project, analyze
from pycme.sweep import classify_sweep
from pycme.case_metrics import measure_point
r = run_project(Project.load('examples/seven_modes.json'))
assert r.status == 'completed' and r.steps == 80
assert r.amplitudes.shape == (81, 7)
for mod in ('PySide6', 'cupy', 'pycme.ensemble', 'pycme.study', 'pycme.grid', 'pycme.case_study'):
    assert mod not in sys.modules, mod
"""
    subprocess.run([sys.executable, "-B", "-c", check], check=True)


def test_hold_one_frame_keeps_the_complex_field():
    p = Project.load("examples/seven_modes.json")
    result = run_project(p)
    dt = p.solver["step"]
    held = p.hold(result, frame=40, duration=40*dt)
    np.testing.assert_array_equal(held.initial, result.amplitudes[40])
    assert held.time_s[0] == 0
    assert held.time_s[-1] == pytest.approx(40*dt, abs=1e-25)
    assert held.run().status == "completed"
    with pytest.raises(ValueError):
        p.hold(result, frame=100, duration=dt)
