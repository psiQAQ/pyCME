import json

import numpy as np
import pytest

from pycme import CME, Project, Perturbation


def example(n, seed=42, rms=.01):
    model = CME(mu=np.arange(n) - n//2, omega0=1000, d1=10, kappa0=1, kappa_ex=0)
    noise = Perturbation(seed=seed, rms=rms, mu_min=-2, mu_max=2)
    return Project(model, noise, [0,1])


def test_center_out_noise_keeps_the_same_draws_as_the_window_grows():
    from pycme.normalized import normalized_project

    for seed in (42, 43):
        narrow = normalized_project(modes=33, seed=seed)
        for n in (65, 97, 101):
            p = normalized_project(modes=n, seed=seed)
            np.testing.assert_array_equal(p.initial[np.abs(p.model.mu) <= 16], narrow.initial)
        pairs = np.random.Generator(np.random.PCG64(seed)).standard_normal((5, 2))
        expected = narrow.perturbation.rms*(pairs[:, 0] + 1j*pairs[:, 1])/np.sqrt(2)
        np.testing.assert_array_equal(narrow.initial[[16, 17, 15, 18, 14]], expected)
        assert narrow.perturbation.algorithm == "PCG64-center-out-v2"
        assert Project.from_json(narrow.to_json()).to_json() == narrow.to_json()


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


@pytest.mark.parametrize("algorithm", ["PCG64-normal-pairs-v1", "PCG64-center-out-v2"])
@pytest.mark.parametrize("n,small", [(97, 33), (101, 97)])
def test_crop_retains_actual_draws_across_reopen_and_reseed(tmp_path, algorithm, n, small):
    from dataclasses import replace

    wide = example(n).model
    noise = Perturbation(algorithm=algorithm, seed=42, rms=.01, mu_min=-(n//2), mu_max=n//2)
    p = Project(wide, noise, [0, 1])
    q = p.with_model(example(small).model)
    path = tmp_path/"裁剪 复核.json"
    q.save(path)
    restored = Project.load(path)
    inside = abs(wide.mu) <= small//2
    np.testing.assert_array_equal(restored.initial, p.initial[inside])
    assert restored.perturbation == noise
    assert restored.with_model(wide).to_json() == p.to_json()
    for rms in (0., .02):
        edited = restored.with_noise(seed=43, rms=rms)
        expected = replace(noise, seed=43, rms=rms).field(wide.mu)
        np.testing.assert_array_equal(edited.initial, expected[inside])
        np.testing.assert_array_equal(edited.with_model(wide).initial, expected)
    data = q.to_dict()
    data["initial"]["real"][0] += 1.
    with pytest.raises(ValueError, match="seeded perturbation"):
        Project.from_json(json.dumps(data))


def test_crop_preserves_an_explicit_initial_and_cannot_invent_new_modes():
    p = Project(example(9).model, np.arange(9)+1j, [0, 1])
    q = Project.from_json(p.with_model(example(5).model).to_json())
    assert q.perturbation is None
    np.testing.assert_array_equal(q.initial, p.initial[2:-2])
    np.testing.assert_array_equal(q.with_model(p.model).initial, p.initial)
    with pytest.raises(ValueError, match="initial"):
        q.with_model(example(11).model)
    with pytest.raises(ValueError, match="explicit"):
        q.with_noise(seed=43, rms=.01)


def test_cli_first_frame_matches_the_windowed_api_after_saving(tmp_path, capsys):
    from pycme.__main__ import main
    from pycme.archive import load_result

    narrow = CME(mu=[-1, 0, 1], omega0=1000, d1=10, kappa0=1, kappa_ex=0)
    p = example(9).with_model(narrow)
    source, target = tmp_path/"有 外侧初场.json", tmp_path/"内窗.h5"
    p.save(source)
    assert main(["run", str(source), "--output", str(target)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    q, result = load_result(target)
    np.testing.assert_array_equal(result.amplitudes[0], p.initial)
    np.testing.assert_array_equal(q.initial_full, p.initial_full)
    np.testing.assert_array_equal(result.amplitudes, p.run().amplitudes)
