"""Release metadata is shared by CLI, projects, binaries and source installs."""

import tomllib
from pathlib import Path
from urllib.parse import urlsplit

from pycme.version import __version__


def test_web_sweep_uses_the_same_frames_and_units_as_the_solver():
    from tools.sweep import sample
    from pycme import Project
    from pycme.observables import cavity_energy, pulse_metrics, spectrum
    import numpy as np

    project = Project.load(Path(__file__).resolve().parents[1] / "examples/fixed_power.json")
    result = project.run()
    data = sample(project, result)
    assert data["stop"] == 240 and data["steps"] == 32000
    assert len(data["energy"]) == len(data["pulse"]) == len(data["db"]) == 641
    for i in (0, 217, 240, 438, 640):
        field = result.amplitudes[i]
        pulse = pulse_metrics(project.model, field)
        assert data["regions"][i] == pulse.count
        assert abs(data["time"][i] - result.time[i]*1e9) < 1e-5
        assert abs(data["energy"][i] - cavity_energy(project.model, field)*1e12) < 1e-5
        assert len(data["pulse"][i]) == 256
        np.testing.assert_allclose(data["pulse"][i], pulse.intensity[::4]/1e6, atol=.00051, rtol=0)
        db = spectrum(project.model, field).db
        assert [x is None for x in data["db"][i]] == np.ma.getmaskarray(db).tolist()
        np.testing.assert_allclose([x for x in data["db"][i] if x is not None], db.compressed(), atol=.0051, rtol=0)


def test_public_lock_matches_build_version_and_pypi():
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]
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
