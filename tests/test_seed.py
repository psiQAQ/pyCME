import json

import numpy as np
import pytest

from pycme import CME, Project, Perturbation


def example(n, seed=42, rms=.01):
    model = CME(mu=np.arange(n) - n//2, omega0=1000, d1=10, kappa0=1, kappa_ex=0)
    noise = Perturbation(seed=seed, rms=rms, mu_min=-2, mu_max=2)
    return Project(model, noise, [0,1])


def test_replay_uses_the_actual_initial_field_and_one_seeded_draw():
    p = example(5)
    data = json.loads(p.to_json())
    noise = data["initial"]["perturbation"]
    assert noise["seed"] == 42 and noise["rms"] == .01
    assert noise["numpy_version"] == np.__version__
    assert "PCG64" in noise["algorithm"]
    np.testing.assert_array_equal(p.initial, example(9).initial[2:7])
    np.testing.assert_array_equal(2*p.initial, example(5, rms=.02).initial)
    assert not np.array_equal(p.initial, example(5, seed=101).initial)
    np.testing.assert_array_equal(p.initial.real, data["initial"]["real"])
    np.testing.assert_array_equal(p.initial.imag, data["initial"]["imag"])
    replay = Project.from_json(p.to_json())
    np.testing.assert_array_equal(replay.run().amplitudes, p.run().amplitudes)
    assert replay.to_json() == p.to_json()


@pytest.mark.parametrize("key,value", [("seed",-1),("seed",True),("rms",-1),("mu_min",-5)])
def test_perturbations_reject_invalid_parameters(key, value):
    data = example(5).to_dict()
    data["initial"]["perturbation"][key] = value
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(data))


def test_fixed_power_project_records_a_weak_seed_and_hold_and_agrees_with_file():
    from examples.fixed_power import make_project

    p = make_project()
    case = Project.load("examples/fixed_power.json")
    assert p.to_json() == case.to_json()
    assert p.scan.start_s == p.time_s[0] and p.scan.stop_s < p.time_s[-1]
    assert p.model.power > 0 and p.perturbation.seed == 42
    assert np.max(np.abs(p.initial)) < .04
    assert np.all(p.initial[np.abs(p.model.mu)>32] == 0)


def test_older_numpy_metadata_cannot_override_known_zero_amplitudes():
    data = example(9).to_dict()
    noise = data["initial"]["perturbation"]
    noise["numpy_version"] = "1.26.4"
    np.testing.assert_array_equal(Project.from_json(json.dumps(data)).initial, example(9).initial)
    data["initial"]["real"][0] = 2
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(data))
    data["initial"]["real"][0] = 0
    noise["rms"] = 0
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(data))
    noise.update(rms=.01, numpy_version="")
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(data))
