"""Exercise final ZIP delivery independently of PyInstaller and the Windows SDK."""

import hashlib
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

import pytest

from pycme.version import __version__


def test_python_notices_cover_embedded_libraries_and_check_all_inputs():
    from tools.windows_notices import REVIEWED, TEXTS

    assert TEXTS.keys() == REVIEWED.keys()
    assert {"CPython-3.12.13-license.rst", "liblzma-5.8.1.txt", "libffi-3.4.2.txt",
            "OpenSSL-3.5.6.txt", "Expat-2.7.4.txt", "zlib-1.3.1.txt"} <= TEXTS.keys()


def test_notice_download_keeps_the_pinned_reference_if_the_raw_host_is_down(monkeypatch):
    from io import BytesIO
    from urllib.error import HTTPError
    from tools import windows_notices

    requests = []

    def get(request, timeout):
        requests.append(request)
        if len(requests) == 1:
            raise HTTPError(request, 503, "Service unavailable", {}, None)
        return BytesIO(b"same source")

    monkeypatch.setattr(windows_notices, "urlopen", get)
    url = "https://raw.githubusercontent.com/python/cpython/v3.12.13/Doc/license.rst"
    assert windows_notices.read_notice(url) == b"same source"
    assert requests[1].full_url == (
        "https://api.github.com/repos/python/cpython/contents/Doc/license.rst?ref=v3.12.13")
    assert requests[1].get_header("Accept") == "application/vnd.github.raw+json"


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
    for name in ("test-gpu.ps1", "windows-readme.txt", "windows-gpu.txt", "windows-notice.txt",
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

    def run(content):
        build = tmp_path / "windows" / "work"
        app = build / "dist" / "pyCME"
        (app / "_internal").mkdir(parents=True, exist_ok=True)
        (app / "_internal" / "resource.txt").write_bytes(b"resource")
        (app / "pyCME.exe").write_bytes(content)
        (app / "binaries.json").write_bytes(b"{}")
        info = {"version": __version__, "cuda": {}, "default_backend": "cpu"}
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


def test_package_lands_in_repository_dist_across_build_directories(tmp_path, package):
    package(b"universal")
    path = tmp_path / "repo" / "dist" / f"pyCME-{__version__}-windows-x64.zip"
    with ZipFile(path) as archive:
        assert archive.read("pyCME/pyCME.exe") == b"universal"
        assert b"--self-test-gpu" in archive.read("pyCME/test-gpu.ps1")
        en = archive.read("pyCME/README.txt").decode()
        zh = archive.read("pyCME/使用说明.txt").decode()
        for readme in (en, zh):
            assert readme.splitlines()[0] == f"pyCME {__version__} · Windows x64"
            assert "guide" in readme and "NOTICE.txt" in readme
        notice = archive.read("pyCME/NOTICE.txt").decode()
        assert "LGPL" in notice and "libffi 3.4.2" in notice
        assert "cuda-bindings" in notice and "cudart_static" not in notice
        assert "Microsoft" in archive.read("pyCME/COMPONENTS.txt").decode()
        checks = archive.read("pyCME/licenses/Qt-6.12.1-SHA256SUMS.txt").decode()
        assert checks.count(".tar.xz") == 5
        assert not any("mesa-" in f.lower() for f in archive.namelist())
        sources = json.loads(archive.read("pyCME/licenses/sources.json"))
        assert sources["libffi-3.4.2.txt"].endswith("16fad4855b3d8c03b5910e405ff3a04395b39a98/LICENSE")
        assert "PSF-3.7.0.txt" in sources
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert path.with_suffix(".zip.sha256").read_text() == f"{digest}  {path.name}\n"
    assert not (tmp_path / "windows" / path.name).exists()


def test_rebuild_updates_only_the_matching_package_and_checksum(tmp_path, package):
    package(b"first")
    folder = tmp_path / "repo" / "dist"
    output, = folder.glob("*.zip")
    personal = folder / "my-project.json"
    personal.write_bytes(b"saved input")
    package(b"second")
    with ZipFile(output) as archive:
        assert archive.read("pyCME/pyCME.exe") == b"second"
    assert output.with_suffix(".zip.sha256").read_text().split()[0] == hashlib.sha256(
        output.read_bytes()).hexdigest()
    assert personal.read_bytes() == b"saved input"


def test_mismatched_local_package_is_left_untouched(tmp_path, package):
    package(b"first")
    folder = tmp_path / "repo" / "dist"
    output, = folder.glob("*.zip")
    checksum = output.with_suffix(".zip.sha256")
    original = checksum.read_bytes()
    output.write_bytes(b"local changes")
    with pytest.raises(FileExistsError):
        package(b"second")
    assert output.read_bytes() == b"local changes"
    assert checksum.read_bytes() == original
    assert set(folder.iterdir()) == {output, checksum}


@pytest.mark.skipif(sys.platform != "win32", reason="Windows denies replacing open files")
def test_open_zip_keeps_its_original_checksum_on_windows(tmp_path, package):
    package(b"first")
    folder = tmp_path / "repo" / "dist"
    output, = folder.glob("*.zip")
    original = {f.name: f.read_bytes() for f in folder.iterdir()}
    with output.open("rb"), pytest.raises(PermissionError):
        package(b"second")
    assert {f.name: f.read_bytes() for f in folder.iterdir()} == original


def test_qt_bundle_has_five_unchanged_archives_and_a_manifest(tmp_path, monkeypatch):
    from tools import windows_sources as qt

    sources = tmp_path / "sources"
    sources.mkdir()
    fake = {name: hashlib.sha256(name.encode()).hexdigest() for name in qt.ARCHIVES}
    monkeypatch.setattr(qt, "ARCHIVES", fake)
    for name in fake:
        (sources / name).write_bytes(name.encode())
    bundle = tmp_path / "qt-sources.zip"
    qt.bundle_sources(sources, bundle)
    qt.verify_bundle(bundle)
    with ZipFile(bundle) as archive:
        assert set(archive.namelist()) == set(fake) | {qt.CHECKSUMS}
        assert archive.read(qt.CHECKSUMS).decode() == qt.checksums()
    with ZipFile(bundle, "a") as archive:
        archive.writestr("unexpected.txt", "do not upload")
    with pytest.raises(ValueError, match="source"):
        qt.verify_bundle(bundle)
    with pytest.raises(ValueError, match="source"):
        qt.bundle_sources(sources, bundle)


def test_release_requires_only_the_verified_universal_package_and_sources(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import check_windows_release as release
    import windows_sources as qt

    bundle = tmp_path / f"pyCME-{__version__}-qt-sources.zip"
    monkeypatch.setattr(qt, "ARCHIVES", {"a.tar.xz": hashlib.sha256(b"a").hexdigest()})
    with ZipFile(bundle, "w") as archive:
        archive.writestr("a.tar.xz", b"a")
        archive.writestr(qt.CHECKSUMS, qt.checksums())
    path = tmp_path / f"pyCME-{__version__}-windows-x64.zip"
    kernels = {f"sm_{k}": hashlib.sha256(k.encode()).hexdigest() for k in ("75", "86", "89", "120")}

    def write(*, wrong=False, omit=None):
        included = {arch: digest for arch, digest in kernels.items() if arch != omit}
        info = dict(version=__version__, application_revision="1"*40, python="3.12.13",
                    architecture="Windows x64", default_backend="cpu", signed=False, msvc="14.44.35211",
                    cuda=dict(kernels=included, toolkit="12.8.1"))
        with ZipFile(path, "w") as archive:
            for name in ("pyCME.exe", "test-gpu.ps1", "LICENSE", "NOTICE.txt", "COMPONENTS.txt", "README.txt",
                         "使用说明.txt", "binaries.json", "licenses/sources.json",
                         "licenses/Qt-6.12.1-notices.txt", "_internal/examples/guide/zh/index.html",
                         "_internal/examples/guide/en/index.html"):
                archive.writestr("pyCME/" + name, "content")
            archive.writestr("pyCME/BUILD.json", json.dumps(info))
            archive.writestr("pyCME/licenses/" + qt.CHECKSUMS, qt.checksums())
            for arch in included:
                number = arch[3:]
                data = "89" if wrong and number == "120" else number
                archive.writestr(f"pyCME/_internal/pycme_sm{number}.cubin", data)
            for name in ("driver", "cydriver", "_internal/driver", "_internal/utils"):
                archive.writestr(f"pyCME/_internal/cuda/bindings/{name}.pyd", b"driver")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        path.with_suffix(".zip.sha256").write_bytes(f"{digest}  {path.name}\n".encode())

    write()
    release.verify_assets(tmp_path, "1"*40)
    with pytest.raises(ValueError, match="metadata"):
        release.verify_assets(tmp_path, "2"*40)
    for arch in kernels:
        write(omit=arch)
        with pytest.raises(ValueError, match="kernel inventory"):
            release.verify_assets(tmp_path, "1"*40)
    write(wrong=True)
    with pytest.raises(ValueError, match="sm_120"):
        release.verify_assets(tmp_path, "1"*40)
    (tmp_path / "unexpected.log").touch()
    with pytest.raises(ValueError, match="three"):
        release.verify_assets(tmp_path, "1"*40)
