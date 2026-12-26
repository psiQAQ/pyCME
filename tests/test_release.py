"""Release metadata is shared by CLI, projects, binaries and source installs."""

import tomllib
from pathlib import Path
from urllib.parse import urlsplit

from pycme.version import __version__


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
