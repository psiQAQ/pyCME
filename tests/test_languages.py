"""Language affects the presentation, never the simulation contract."""

import json

import pytest

from pycme.__main__ import main


def test_command_language_keeps_json_and_exit_codes(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--lang", "zh-CN", "--help"])
    assert stop.value.code == 0
    assert "检查工程" in capsys.readouterr().out
    outputs = []
    for lang in ("zh-CN", "en"):
        assert main(["--lang", lang, "validate", "examples/seven_modes.json"]) == 0
        outputs.append(json.loads(capsys.readouterr().out))
    assert outputs[0] == outputs[1]
    assert outputs[0]["samples"] == 81
    assert main(["--lang", "zh-CN", "run", "examples/seven_modes.json",
                 "--output", "same.h5", "--csv", "same.h5"]) == 2
    assert "路径" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["--lang", "zh-CN", "replay", "abc", "--task", "2", "--all"])
    error = capsys.readouterr().err
    assert error.endswith("\n") and "--all" in error and "--task" in error
    assert "not allowed" not in error
