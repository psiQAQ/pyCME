"""Public preparations, language and archived calculation provenance."""
import json

import numpy as np
import pytest

from pycme import Project, example, messages, run_project
from pycme.__main__ import main
from pycme.literature import TITLES, observation, preset_title, references


def test_all_dynamics_examples_are_versioned_localizable_and_round_trip(monkeypatch):
    keys = [key for key in TITLES if int(key[1:3]) >= 9]
    assert len(keys) == 23
    for key in keys:
        p = example(key)
        q = Project.from_json(p.to_json(include_analysis=True))
        assert q.preset == key and q.same_calculation(p)
        assert q.postprocess_eta == p.postprocess_eta
        monkeypatch.setattr(messages, "language", "zh-CN")
        assert TITLES[key] == preset_title(key)
        ref = references(key)
        assert len(ref) == 3 and all(ref)
        monkeypatch.setattr(messages, "language", "en")
        text = preset_title(key)+" ".join(references(key))
        assert key[:3] in text
        assert not any("\u4e00" <= s <= "\u9fff" for s in text)
        assert ref != references(key)


def test_snapshot_in_a_new_results_file_is_reusable_without_running_again(tmp_path, capsys):
    from pycme.archive import save_result
    from pycme.shift import helgason

    p = helgason("B", modes=7, finish=.25, samples=51)
    result = run_project(p)
    assert "η" in observation(p, result)
    path = tmp_path/"离线复核.h5"
    record = tmp_path/"选择.json"
    save_result(path, p, result)
    code = main(["analyze", str(path), "--first", "2", "--last", "45", "--frame", "21",
                 "--bands", "-3", "-1", "1", "3", "--output", str(record), "--lang", "zh-CN"])
    assert code == 0
    one = json.loads(capsys.readouterr().out)
    assert one["selection"]["frame"] == 21
    assert main(["analyze", str(path), "--record", str(record)]) == 0
    assert json.loads(capsys.readouterr().out) == one
    assert main(["analyze", str(path), "--record", str(record), "--first", "10"]) == 2
    assert main(["analyze", str(path), "--first", "-1"]) == 2
    assert main(["analyze", str(path), "--output", str(record)]) == 2
    assert np.isfinite(one["metrics"]["external"])


def test_legacy_import_still_uses_physical_power_without_eta():
    from pycme.analysis import analyze_frame
    from pycme.observables import through_port
    p = example("E03-ramp-v1")
    a = analyze_frame(p, p.initial, p.time_s[0])
    pump = p.model.pump_index
    expected = abs(through_port(p.model, p.initial)[pump]/p.model.incident)**2
    assert a.metrics["residual_pump"] == pytest.approx(expected)
    assert a.metrics["eta"] is None
