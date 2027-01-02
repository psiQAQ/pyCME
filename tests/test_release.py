"""Release metadata is shared by CLI, projects, binaries and source installs."""

import tomllib
from pathlib import Path
from urllib.parse import urlsplit

from pycme.version import __version__


def test_web_sweep_matches_the_book_and_the_default_project():
    from base64 import b64decode
    import json

    import numpy as np

    from pycme import Project
    from pycme.normalized import scales
    from tools.sweep import sample

    examples = Path(__file__).resolve().parents[1] / "examples"
    project = Project.load(examples / "soliton_sweep.json")
    record = json.loads((examples / "guide/data/soliton.json").read_text("utf-8"))
    data = sample()
    cpu = record["cpu"]
    rate, _ = scales(project.model)
    assert data["seed"] == project.perturbation.seed == 5
    assert data["steps"] == 95200 and data["target"] == 3940
    assert data["modes"] == len(project.model.mu) == 97
    assert len(project.time_s) == 4761
    np.testing.assert_allclose(project.time_s*rate, np.arange(4761)*data["dt"], atol=1e-10, rtol=0)
    for key in ("total", "side", "alpha", "spectrum", "intensity", "stages"):
        assert data[key] == cpu[key]
    for key, count in (("intensity", 128), ("spectrum", 97)):
        assert len(b64decode(data[key], validate=True)) == count*4761
    for stage in data["stages"]:
        i = stage["frame"]
        assert stage["first"] <= i <= stage["last"]
        np.testing.assert_allclose(data["alpha"][i], project.detuning_at(project.time_s[i])/rate)
    assert data["side"][-1] / data["total"][-1] < 1e-8
    assert "trials" not in data and "profiles" not in data


def test_public_lock_matches_build_version_and_pypi():
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]
    import pycme
    assert pycme.__version__ == __version__
    entries = tomllib.loads((root / "uv.lock").read_text("utf-8"))["package"]
    public = [p for p in entries if p["name"] == project["name"]]
    assert [p["version"] for p in public] == [project["version"]] == [__version__]
    for entry in entries:
        if "registry" in entry["source"]:
            assert entry["source"]["registry"] == "https://pypi.org/simple"
            for asset in entry.get("wheels", []) + ([entry["sdist"]] if "sdist" in entry else []):
                assert urlsplit(asset["url"]).hostname == "files.pythonhosted.org"
                assert asset["hash"].startswith("sha256:")


def test_update_check_accepts_only_well_formed_final_releases():
    import json
    import pytest
    from pycme.updates import release_status

    def body(tag, **flags):
        return json.dumps({"tag_name": tag, "prerelease": False, "draft": False, **flags}).encode()

    assert release_status(200, body(f"v{__version__}")) == ("current", __version__)
    assert release_status(200, body("v1.0.0"), "0.1.0") == ("new", "1.0.0")
    assert release_status(200, body("v0.1.10"), "0.1.9") == ("new", "0.1.10")
    assert release_status(200, body("v0.1.0"), "0.1.0") == ("current", "0.1.0")
    assert release_status(200, body("v0.1.0"), "0.2.0") == ("ahead", "0.1.0")
    assert release_status(404, b"") == ("empty", None)
    for code in (403, 429):
        assert release_status(code, b"") == ("limit", None)
    for data in (b"{}", b"not json", body("v0.1.1-rc.2"), body("v0.2.0", draft=True),
                 body("v0.2.0", prerelease=True), body("v0.1.1\n")):
        with pytest.raises(ValueError):
            release_status(200, data)
