import json
from pathlib import Path
import subprocess
import sys
import tomllib

import numpy as np

from pycme import CME, Project, solve


def test_seven_mode_example_replays_from_stored_physical_inputs():
    output = subprocess.check_output([sys.executable, "-B", "-m", "examples.seven_modes"])
    data = json.loads(output)
    assert data["synthetic"] is True
    assert data["status"] == "completed"
    assert data["solver"] == {"method": "RK4", "step": 0.0125, "nonlinear": "fft"}
    m = CME(**data["model_si"])
    np.testing.assert_array_equal(m.mu, np.arange(-3, 4))
    a = np.array(data["real"]) + 1j*np.array(data["imag"])
    assert a.shape == (81, 7)
    t = np.linspace(0., 1., 81)
    np.testing.assert_array_equal(data["time_s"], t)
    np.testing.assert_allclose(a[0], [0, 0, 0.2+0.1j, 1, .13-.12j, 0, 0])
    replay = Project.from_json(json.dumps(data["project"])).run()
    np.testing.assert_array_equal(replay.amplitudes, a)
    reference = solve(m, a[0], t, nonlinear="direct", rtol=1e-12, atol=1e-13)
    assert np.max(np.linalg.norm(a-reference.amplitudes, axis=1)) <= 1e-8


def test_example_records_precision_environment_and_executed_steps():
    data = json.loads(subprocess.check_output([sys.executable, "-B", "-m", "examples.seven_modes"]))
    assert data["runtime"]["backend"] == "cpu"
    assert data["runtime"]["dtype"] == "complex128"
    config = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert data["runtime"]["pycme"] == config["project"]["version"]
    assert all(data["runtime"][key] for key in ("python", "pycme", "numpy", "scipy"))
    assert data["steps"] == 80
    assert data["min_step_s"] <= .0125 <= data["max_step_s"]
