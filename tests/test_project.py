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
    expected = project.run()
    np.testing.assert_array_equal(expected.amplitudes[0], a)
    np.testing.assert_array_equal(expected.time, np.linspace(0, 1, 81))
    reference = solve(project.model, a, np.linspace(0, 1, 81), method="RK4", step=.0125)
    np.testing.assert_allclose(expected.amplitudes, reference.amplitudes, rtol=1e-13)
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
    ("initial.seed", 123, "seed"), ("time_s", [0, 0], "time_s"),
    ("model_si.kappa0", -1, "kappa0"), ("model_si.detuning", 500, "detuning"),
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


def test_unstable_path_fails_before_running():
    data = json.loads(EXAMPLE.read_bytes())
    data["pumps"][0]["nodes"][-1]["detuning"] = 500
    with pytest.raises(ValueError, match="unstable"):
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
    actual = json.loads(cli("run", EXAMPLE, "--outputs", "trajectory", check=True).stdout)
    assert actual["status"] == "completed"
    expected = Project.load(EXAMPLE).run()
    np.testing.assert_array_equal(actual["final_state"]["mu"], np.arange(-3, 4))
    np.testing.assert_array_equal(actual["trajectory"]["time"], expected.time)
    np.testing.assert_array_equal(np.array(actual["trajectory"]["real"])+1j*np.array(actual["trajectory"]["imag"]),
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


def test_optional_eta_is_file_metadata_and_never_part_of_the_integration_snapshot(tmp_path):
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.05, stop=.03, samples=6)
    original = p.to_json()
    for eta in (.25, .5, 1., None):
        q = p.with_analysis_eta(eta)
        path = tmp_path / f"工程 η {eta}.json"
        q.save(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        if eta is None:
            assert "postprocess" not in data
            assert path.read_text(encoding="utf-8") == original
        else:
            assert data["postprocess"] == {"eta": eta}
        loaded = Project.load(path)
        assert loaded.postprocess_eta == eta
        assert loaded.to_json() == loaded.run().project_json == original
        assert p.postprocess_eta is None
    with pytest.raises(ValueError, match="uncalibrated"):
        Project.load(EXAMPLE).with_analysis_eta(.25)


def test_invalid_or_conflicting_analysis_metadata_is_rejected():
    from pycme.normalized import normalized_project

    data = normalized_project(modes=7).to_dict()
    for extra in (None, {"eta": None}, {}, [0.5], {"eta": False}, {"eta": 0}, {"eta": -.01},
                  {"eta": 1.1}, {"eta": "0.5"}, {"eta": np.nan}, {"eta": .1, "other": 1}):
        with pytest.raises(ValueError, match="eta|postprocess"):
            Project.from_json(json.dumps(dict(data, postprocess=extra)))
    raw = json.dumps(dict(data, postprocess={"eta": .25}))
    with pytest.raises(ValueError, match="duplicate"):
        Project.from_json(raw.replace('"eta": 0.25', '"eta": 0.25, "eta": 0.5'))
    for conflict in (dict(data, calibrated=True), dict(data, normalized=False)):
        with pytest.raises(ValueError, match="uncalibrated"):
            Project.from_json(json.dumps(dict(conflict, postprocess={"eta": .25})))
