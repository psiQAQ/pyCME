"""All front, excitation and conversion inputs use the same project snapshot."""

import json
import numpy as np
import pytest

from pycme import Project
from pycme.__main__ import main
from pycme.literature import TITLES, example, observation, reading, references


CASES = {
    "E06-w6-v1", "E06-w4-v1", "E06-w2-v1", "E06-detune-v1", "E06-drive-v1",
    "E06-w4detune-v1", "E06-w4drive-v1",
    "E07-two-v1", "E07-one-v1", "E07-shifted-v1",
    "E08-samplebright-v1", "E08-sampledark-v1",
    "E08-bright-v1", "E08-dark-v1", "E08-widebright-v1", "E08-widedark-v1",
}


@pytest.mark.parametrize("key", sorted(CASES))
def test_case_has_a_replayable_protocol_and_separate_reference_values(key):
    assert key in TITLES
    p = example(key)
    assert p.preset == key
    q = Project.from_json(p.to_json(include_analysis=True))
    assert p.same_calculation(q) and q.postprocess_eta == p.postprocess_eta
    assert q.preset == p.preset and p.solver["method"] == "RK4"
    assert reading(p) and all(references(key)) and len(references(key)) == 3


def test_example_cli_creates_a_checked_snapshot_without_replacing_files(tmp_path, capsys):
    path = tmp_path/"双谷 2 FSR.json"
    assert main(["example", "E07-two-v1", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["preset"] == "E07-two-v1"
    assert Project.load(path).same_calculation(example("E07-two-v1"))
    assert main(["example", "E08-dark-v1", str(path)]) != 0
    assert Project.load(path).preset == "E07-two-v1"


def test_short_observations_use_the_selected_frame_and_never_report_a_cancelled_result():
    p = example("E08-dark-v1")
    q = Project(p.model, p.initial, p.time_s[:3], preset=p.preset, normalized=True,
                **p.solver).with_analysis_eta(1.)
    result = q.run()
    assert observation(q, result, 0) != observation(q, result, 1)
    assert "%" in reading(q, result, 1)
    alternative = q.with_analysis_eta(.5)
    assert observation(q, result, 1) != observation(alternative, result, 1)
    np.testing.assert_array_equal(q.initial, alternative.initial)
    with pytest.raises(ValueError):
        observation(q, q.run(cancelled=lambda: True))


def test_references_distinguish_projection_from_sampling():
    assert references("E08-widebright-v1") != references("E08-samplebright-v1")
    assert "2.50%" in references("E08-samplebright-v1")[-1]


def test_frame_cannot_be_relabelled_as_another_path():
    p = example("E07-one-v1")
    q = example("E07-shifted-v1")
    r = p.run(cancelled=lambda: True)
    from dataclasses import replace
    with pytest.raises(ValueError):
        reading(q, replace(r, status="completed"), 0)


def test_desktop_readings_use_the_same_grid_and_units_as_the_dark_labs():
    from pycme.dark import notches
    from pycme.fourier import reconstruct

    p = example("E06-w4-v1")
    q = Project(p.model, p.initial, p.time_s[:2], normalized=True, preset=p.preset, **p.solver)
    r = q.run()
    expected = notches(abs(reconstruct(q.model, r.amplitudes[-1], 4096)[1])**2)
    label = reading(q, r)
    assert f"{32*expected.widths[0]:.3f}" in label
    assert f"{expected.widths[0]:.2%}" in label
    p = example("E08-dark-v1")
    q = Project(p.model, p.initial, p.time_s[:2], normalized=True, preset=p.preset,
                **p.solver).with_analysis_eta(1.)
    r = q.run()
    assert "dB" in reading(q, r)
    assert "dB" not in reading(q.with_analysis_eta(None), r)
