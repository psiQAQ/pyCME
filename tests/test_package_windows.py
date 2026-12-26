"""Exercise final ZIP delivery independently of PyInstaller and the Windows SDK."""

import hashlib
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

import pytest


def test_corresponding_sources_must_match_the_reviewed_release(tmp_path):
    from tools.windows_sources import ARCHIVES, verify_sources

    assert {name.split("-everywhere-")[0] for name in ARCHIVES} == {
        "qtbase", "qtsvg", "qtimageformats", "qttranslations", "pyside-setup"}
    with pytest.raises(FileNotFoundError):
        verify_sources(tmp_path)
    for name in ARCHIVES:
        (tmp_path / name).write_bytes(b"not a source archive")
    with pytest.raises(ValueError, match="SHA-256"):
        verify_sources(tmp_path)


@pytest.fixture
def package(tmp_path, monkeypatch):
    tools = Path(__file__).resolve().parents[1] / "tools"
    monkeypatch.syspath_prepend(str(tools))
    import package_windows

    root = tmp_path / "repo"
    (root / "tools").mkdir(parents=True)
    for name in ("windows-readme.txt", "windows-gpu.txt", "windows-notice.txt",
                 "windows-readme-en.txt", "windows-gpu-en.txt", "windows-components.txt"):
        shutil.copyfile(tools / name, root / "tools" / name)
    shutil.copyfile(tools.parent / "LICENSE", root / "LICENSE")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(package_windows, "ROOT", root)
    monkeypatch.setattr(package_windows, "verify_build", lambda app: (
        json.loads((app / "BUILD.json").read_text(encoding="utf-8")), {}))
    monkeypatch.setattr(package_windows, "license_files", lambda texts, components: {})
    monkeypatch.setattr(package_windows, "qt_sources", lambda texts: {})
    monkeypatch.setattr(package_windows, "verify_qt_sources", lambda folder: None)

    def run(target, content):
        build = tmp_path / target / "work"
        app = build / "dist" / "pyCME"
        (app / "_internal").mkdir(parents=True, exist_ok=True)
        (app / "_internal" / "resource.txt").write_bytes(b"resource")
        (app / "pyCME.exe").write_bytes(content)
        (app / "binaries.json").write_bytes(b"{}")
        info = {"version": "0.1.0"}
        if target == "gpu":
            info["cuda"] = {"compute": "sm_89"}
        (app / "BUILD.json").write_text(json.dumps(info), encoding="utf-8")
        package_windows.package(build, tmp_path)

    return run


def test_unfinished_archive_stays_in_build_until_validated(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import package_windows

    monkeypatch.setattr(package_windows, "ROOT", tmp_path)
    with pytest.raises(OSError, match="interrupted"):
        with package_windows.staged_zip("pyCME-test.zip") as staged:
            staged.write_bytes(b"unfinished")
            assert staged.is_relative_to(tmp_path / "build")
            assert not list((tmp_path / "dist").iterdir())
            raise OSError("interrupted")
    assert not staged.exists()
    assert not list((tmp_path / "dist").iterdir())


def test_packages_land_in_repository_dist_across_build_directories(tmp_path, package):
    package("cpu", b"CPU")
    package("gpu", b"GPU")
    for target in ("cpu", "gpu"):
        path = tmp_path / "repo" / "dist" / f"pyCME-0.1.0-windows-x64-{target}.zip"
        with ZipFile(path) as archive:
            assert archive.read("pyCME/pyCME.exe") == target.upper().encode()
            en = archive.read("pyCME/README.txt").decode()
            zh = archive.read("pyCME/使用说明.txt").decode()
            for readme in (en, zh):
                assert "0.1.0" in readme and target.upper() in readme.splitlines()[0]
                assert "guide" in readme and "NOTICE.txt" in readme
            notice = archive.read("pyCME/NOTICE.txt").decode()
            assert "LGPL" in notice and "libffi 3.4.2" in notice
            assert ("cudart_static" in notice) == (target == "gpu")
            assert "Microsoft" in archive.read("pyCME/COMPONENTS.txt").decode()
            checks = archive.read("pyCME/licenses/Qt-6.12.1-SHA256SUMS.txt").decode()
            assert checks.count(".tar.xz") == 5
            assert not any("mesa-" in f.lower() for f in archive.namelist())
            sources = json.loads(archive.read("pyCME/licenses/sources.json"))
            assert sources["libffi-3.4.2.txt"].endswith("16fad4855b3d8c03b5910e405ff3a04395b39a98/LICENSE")
            assert "PSF-3.7.0.txt" in sources
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert path.with_suffix(".zip.sha256").read_text() == f"{digest}  {path.name}\n"
        assert not (tmp_path / target / path.name).exists()


def test_rebuild_updates_only_the_matching_package_and_checksum(tmp_path, package):
    package("gpu", b"first")
    folder = tmp_path / "repo" / "dist"
    output, = folder.glob("*.zip")
    personal = folder / "my-project.json"
    personal.write_bytes(b"saved input")
    package("gpu", b"second")
    with ZipFile(output) as archive:
        assert archive.read("pyCME/pyCME.exe") == b"second"
    assert output.with_suffix(".zip.sha256").read_text().split()[0] == hashlib.sha256(
        output.read_bytes()).hexdigest()
    assert personal.read_bytes() == b"saved input"


def test_mismatched_local_package_is_left_untouched(tmp_path, package):
    package("cpu", b"first")
    folder = tmp_path / "repo" / "dist"
    output, = folder.glob("*.zip")
    checksum = output.with_suffix(".zip.sha256")
    original = checksum.read_bytes()
    output.write_bytes(b"local changes")
    with pytest.raises(FileExistsError):
        package("cpu", b"second")
    assert output.read_bytes() == b"local changes"
    assert checksum.read_bytes() == original
    assert set(folder.iterdir()) == {output, checksum}


@pytest.mark.skipif(sys.platform != "win32", reason="Windows denies replacing open files")
def test_open_zip_keeps_its_original_checksum_on_windows(tmp_path, package):
    package("gpu", b"first")
    folder = tmp_path / "repo" / "dist"
    output, = folder.glob("*.zip")
    original = {f.name: f.read_bytes() for f in folder.iterdir()}
    with output.open("rb"), pytest.raises(PermissionError):
        package("gpu", b"second")
    assert {f.name: f.read_bytes() for f in folder.iterdir()} == original
