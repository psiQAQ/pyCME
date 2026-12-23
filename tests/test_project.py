import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from pycme import Project, solve


EXAMPLE = Path("examples/seven_modes.json")


def test_versioned_project_replays_an_explicit_initial_state():
    project = Project.load(EXAMPLE)
    assert project.model.mu.tolist() == list(range(-3, 4))
    a = [0, 0, .2+.1j, 1, .13-.12j, 0, 0]
    expected = solve(project.model, a, np.linspace(0, 1, 81), method="RK4", step=.0125)
    replay = Project.from_json(project.to_json())
    assert replay.to_json() == project.to_json()
    actual = replay.run()
    assert actual.status == "completed"
    np.testing.assert_array_equal(actual.amplitudes, expected.amplitudes)
    np.testing.assert_array_equal(actual.time, expected.time)


@pytest.mark.parametrize("key,value,field", [
    ("version", 2, "version"), ("version", True, "version"),
    ("model_si.thermal", True, "thermal"), ("effects", ["thermal"], "effects"),
    ("solver.method", "split", "method"), ("solver.nonlinear", "circular", "nonlinear"),
    ("solver.step", 0, "step"), ("solver.backend", "cuda", "backend"),
    ("initial.imag", [0], "imag"), ("initial.real", [True]+[0]*6, "real"),
    ("initial.seed", 123, "seed"), ("time_s", [0, 0], "times"),
    ("model_si.kappa0", -1, "kappa0"), ("model_si.detuning", 500, "unstable"),
    ("solver", None, "solver"), ("initial", {"real": [0]}, "imag"),
])
def test_invalid_projects_fail_before_running(key, value, field):
    data = json.loads(EXAMPLE.read_bytes())
    group, _, subkey = key.partition(".")
    if subkey:
        data[group][subkey] = value
    else:
        data[group] = value
    with pytest.raises(ValueError, match=field):
        Project.from_json(json.dumps(data))


def test_ambiguous_inputs_and_nonfinite_values_are_rejected():
    with pytest.raises(ValueError, match="version"):
        Project.from_json('{"version":1,"version":1}')
    with pytest.raises(ValueError, match="power"):
        Project.from_json(EXAMPLE.read_text().replace("2.1078781491111376e-32", "NaN"))


def test_adaptive_project_stores_effective_tolerances_and_rejects_excess_output():
    m = Project.load(EXAMPLE).model
    p = Project(m, np.ones(7), [0, .1])
    assert p.solver == dict(method="DOP853", nonlinear="fft", rtol=1e-11, atol=1e-13)
    assert p.run().status == "completed"
    with pytest.raises(ValueError, match="budget"):
        Project(m, np.ones(7), np.arange(600_000))


def cli(*args, **kwargs):
    return subprocess.run([sys.executable, "-B", "-m", "pycme", *args],
                          capture_output=True, text=True, encoding="utf-8", **kwargs)


def test_cli_validate_run_and_failure_use_the_same_cpu_project():
    check = json.loads(cli("validate", EXAMPLE, check=True).stdout)
    assert check["status"] == "valid" and check["samples"] == 81
    actual = json.loads(cli("run", EXAMPLE, check=True).stdout)
    assert actual["status"] == "completed"
    expected = Project.load(EXAMPLE).run()
    np.testing.assert_array_equal(actual["mu"], np.arange(-3, 4))
    np.testing.assert_array_equal(actual["time_s"], expected.time)
    np.testing.assert_array_equal(np.array(actual["real"])+1j*np.array(actual["imag"]),
                                  expected.amplitudes)
    error = cli("validate", "pyproject.toml")
    assert error.returncode != 0 and "error" in error.stderr
    assert "Traceback" not in error.stderr


def test_large_direct_project_discloses_cubic_work_without_switching_methods():
    from pycme import CME

    m = CME(mu=np.arange(129), omega0=100, d1=1, g0=.1, kappa0=0, kappa_ex=0)
    p = Project(m, np.zeros(129), [0, 1], nonlinear="direct")
    assert str(129**3) in p.cost_notice
    assert p.solver["nonlinear"] == "direct"
    assert not Project(m, np.zeros(129), [0, 1]).cost_notice
