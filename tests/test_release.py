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
