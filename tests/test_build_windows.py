"""Build only reviewed source while leaving the developer's bytecode alone."""

import sys

import pytest

from tools.build_windows import check_inputs


def test_embedded_python_inventory_rejects_undeclared_packages():
    from tools.windows_runtime import reviewed_imports

    cpu = ["os", "platform", "pycme.desktop", "_pyi_rth_utils", "numpy", "h5py", "scipy.fft"]
    included = cpu + ["cuda.bindings", "cuda.pathfinder"]
    assert reviewed_imports(included) == ["_pyi_rth_utils", "cuda", "h5py", "numpy", "pycme", "scipy"]
    for unexpected in ("setuptools._vendor", "packaging.version", "_pytest.outcomes", "unreviewed",
                       "cupy", "cupyx", "cupy_backends", "cuda.core", "nvmath"):
        with pytest.raises(ValueError, match="Unreviewed"):
            reviewed_imports(included + [unexpected])


def test_windows_icon_contains_small_and_high_dpi_images(tmp_path):
    pytest.importorskip("PySide6.QtSvg")
    from PySide6.QtGui import QImageReader
    from tools.windows_runtime import application_icon

    icon = application_icon(tmp_path)
    reader = QImageReader(str(icon))
    sizes = []
    for frame in range(reader.imageCount()):
        assert reader.jumpToImage(frame)
        image = reader.read()
        assert not image.isNull()
        assert image.pixelColor(0, 0).alpha() == 0
        assert image.pixelColor(image.width() // 2, image.height() // 2).alpha() == 255
        sizes.append(image.width())
    assert {16, 24, 32, 48, 64, 128, 256}.issubset(sizes)


def test_reviewed_microsoft_runtime_covers_wheel_aliases_and_rejects_mismatches(tmp_path):
    from tools.windows_runtime import runtime_origin, verify_runtime_dll

    assert runtime_origin("PySide6/MSVCP140.dll") == "msvcp140.dll"
    assert runtime_origin("shiboken6/VCRUNTIME140_1.dll") == "vcruntime140_1.dll"
    assert runtime_origin("numpy.libs/msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll") == "msvcp140.dll"
    assert runtime_origin("cuda_bindings.libs/msvcp140-19e7201c25bff372ad918022fb62814a.dll") is None
    assert runtime_origin("PySide6/Qt6Gui.dll") is None
    with pytest.raises(ValueError, match="runtime"):
        runtime_origin("vendor/msvcp140-unknown.dll")
    dll = tmp_path / "MSVCP140.dll"
    dll.write_bytes(b"unverified Microsoft DLL")
    with pytest.raises(ValueError, match="runtime"):
        verify_runtime_dll(dll)


def test_qt_packages_keep_replaceable_libraries_and_exclude_software_opengl(tmp_path):
    from tools.windows_runtime import verify_qt

    for name in ("PySide6/__init__.py", "shiboken6/__init__.py", "PySide6/Qt6Core.dll",
                 "PySide6/translations/qtbase_zh_CN.qm", "PySide6/QtWidgets.pyd",
                 "PySide6/pyside6.abi3.dll", "shiboken6/shiboken6.abi3.dll"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(b"standalone")
    verify_qt(tmp_path)
    (tmp_path / "PySide6/opengl32sw.dll").touch()
    with pytest.raises(ValueError, match="Mesa"):
        verify_qt(tmp_path)
    (tmp_path / "PySide6/opengl32sw.dll").unlink()
    (tmp_path / "PySide6/__init__.py").unlink()
    with pytest.raises(ValueError, match="PySide6"):
        verify_qt(tmp_path)


def test_each_build_keeps_its_own_target_directory(tmp_path, monkeypatch):
    from datetime import datetime
    from tools import build_windows

    class FrozenClock:
        @staticmethod
        def now():
            return datetime(2027, 1, 1, 12, 51, 54, 989138)

    monkeypatch.setattr(build_windows, "datetime", FrozenClock)

    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.setattr(build_windows, "ROOT", root)
    monkeypatch.chdir(tmp_path)
    first = build_windows.create_build_directory()
    assert first.parent == root / "build" / "windows"
    (first / "build.log").write_bytes(b"first")
    again = build_windows.create_build_directory()
    assert again.is_dir() and again.parent == first.parent and again != first
    assert (first / "build.log").read_bytes() == b"first"


def test_custom_build_path_cannot_overwrite_or_leave_build(tmp_path, monkeypatch):
    from tools import build_windows

    monkeypatch.setattr(build_windows, "ROOT", tmp_path)
    target = tmp_path / "build" / "cpu" / "trial"
    assert build_windows.create_build_directory(target) == target
    with pytest.raises(FileExistsError):
        build_windows.create_build_directory(target)
    with pytest.raises(ValueError, match="inside"):
        build_windows.create_build_directory(tmp_path / "build" / ".." / "dist")


def test_ignored_cache_still_cannot_hide_unreviewed_sources(tmp_path, monkeypatch):
    from tools import build_windows

    monkeypatch.setattr(build_windows, "ROOT", tmp_path)
    cache = tmp_path / "pycme" / "__pycache__"
    cache.mkdir(parents=True)
    (cache.parent / "app.py").touch()
    (cache / f"app.{sys.implementation.cache_tag}.pyc").touch()
    check_inputs(b"")
    (cache / "other.py").touch()
    with pytest.raises(SystemExit, match="clean checkout"):
        check_inputs(b"")


def test_untracked_interpreter_caches_are_not_package_inputs():
    cache = f"?? pycme/__pycache__/desktop.{sys.implementation.cache_tag}.pyc\0".encode()
    check_inputs(cache)
    for change in (b"M  pycme/desktop.py", b" M examples/guide/chapters/01.md",
                   b"M  tools/guide/build.mjs",
                   b"?? pycme/unknown.py", b"?? pycme/__pycache__/other.py",
                   b"?? pycme/injected.pyc", b" M pycme/__pycache__/tracked.pyc"):
        with pytest.raises(SystemExit, match="clean checkout"):
            check_inputs(cache + change + b"\0")


def test_universal_build_needs_all_four_images_and_only_driver_bindings(tmp_path):
    from tools.build_windows import verify_target, image_record
    from tools.windows_runtime import GPU_ALIAS

    internal = tmp_path / "_internal"
    internal.mkdir()
    native = tmp_path / "native"
    native.mkdir()
    for arch in ("75", "86", "89", "120"):
        name = f"pycme_sm{arch}.cubin"
        (native / name).write_bytes(arch.encode())
        (internal / name).write_bytes(arch.encode())
    assert set(image_record(native)["kernels"]) == {"sm_75", "sm_86", "sm_89", "sm_120"}
    with pytest.raises(ValueError, match="CUDA"):
        verify_target(internal, native)
    for name in ("driver", "cydriver", "_internal/driver", "_internal/utils"):
        path = internal / f"cuda/bindings/{name}.cp312-win_amd64.pyd"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    alias = internal / "cuda_bindings.libs" / GPU_ALIAS
    alias.parent.mkdir()
    with pytest.raises(ValueError, match="msvcp140"):
        verify_target(internal, native)
    alias.touch()
    verify_target(internal, native)
    runtime = internal / "cuda/bindings/runtime.cp312-win_amd64.pyd"
    runtime.touch()
    with pytest.raises(ValueError, match="unexpected.*runtime"):
        verify_target(internal, native)
    runtime.unlink()
    packaged = internal / "pycme_sm120.cubin"
    packaged.unlink()
    with pytest.raises(ValueError, match="CUDA"):
        verify_target(internal, native)
    packaged.write_bytes(b"wrong file")
    with pytest.raises(ValueError, match="CUDA"):
        verify_target(internal, native)
    packaged.write_bytes(b"120")
    for name in ("nvcuda.dll", "cudart64_12.dll", "nvrtc64_120_0.dll", "curand64_10.dll",
                 "cupy/_core/core.pyd", "cuda/bindings/cyruntime.pyd", "other.cubin"):
        extra = internal / name
        extra.parent.mkdir(exist_ok=True, parents=True)
        extra.touch()
        with pytest.raises(ValueError, match="NVIDIA|CUDA|CuPy"):
            verify_target(internal, native)
        extra.unlink()
    verify_target(internal, native)


def test_build_version_matches_the_application():
    from tools.build_windows import project_version
    from pycme.version import __version__

    assert project_version() == __version__


def test_gpu_windows_match_the_compiled_radix_order():
    from pathlib import Path
    import math
    import re
    from pycme.cuda_plan import RADICES
    from tools.build_cuda import check_windows

    text = Path("native/cme.cu").read_text(encoding="utf-8")
    check_windows(text)
    entries = re.findall(r"^WINDOW\((.+)\)$", text, flags=re.M)
    assert len(entries) == len(RADICES)
    for row in entries:
        n, size, threads, *radices = map(int, row.split(","))
        assert threads == (n//64+1)*32
        assert size == math.prod(radices)
        assert tuple(radices) == RADICES[n]
    with pytest.raises(ValueError):
        check_windows(text.replace("1029, 288", "1025, 288"))


def test_packaging_uses_freshly_generated_guide_and_rejects_stale_copy(tmp_path, monkeypatch):
    from tools import build_windows

    root = tmp_path / "源码目录"
    guide = root / "examples/guide/zh/index.html"
    guide.parent.mkdir(parents=True)
    guide.write_bytes(b"old")
    script = root / "tools/guide/build.mjs"
    script.parent.mkdir(parents=True)
    # The CPU-only suite needs no Node installation. The real builder is
    # exercised by the desktop fixtures and the standalone Node tests.
    popen = build_windows.subprocess.Popen

    def builder(command, **kwargs):
        assert command[:3] == ["node", script, "--out"]
        assert kwargs["cwd"] == root
        return popen([sys.executable, *command[1:]], **kwargs)

    monkeypatch.setattr(build_windows.subprocess, "Popen", builder)
    script.write_text("raise SystemExit(2)", encoding="utf-8")
    monkeypatch.setattr(build_windows, "ROOT", root)
    out = root / "build/cpu"
    out.mkdir(parents=True)
    with pytest.raises(SystemExit, match="guide"):
        build_windows.build_guide(out)
    assert not (out / "guide/zh/index.html").exists()
    assert guide.read_bytes() == b"old"
    script.write_text(
        "from pathlib import Path\nimport sys\n"
        "for lang in ('zh','en'):\n"
        "    out = Path(sys.argv[2],lang,'index.html')\n    out.parent.mkdir(parents=True)\n"
        "    out.write_bytes(b'recompiled-'+lang.encode())\n", encoding="utf-8")
    another = root / "build/gpu"
    another.mkdir()
    generated = build_windows.build_guide(another)
    assert (generated / "zh/index.html").read_bytes() == b"recompiled-zh"
    internal = another / "dist/pyCME/_internal"
    delivered = internal / "examples/guide/zh/index.html"
    delivered.parent.mkdir(parents=True)
    delivered.write_bytes(guide.read_bytes())
    with pytest.raises(ValueError, match="guide"):
        build_windows.verify_guide(internal, generated)
    delivered.write_bytes((generated / "zh/index.html").read_bytes())
    with pytest.raises(ValueError, match="en"):
        build_windows.verify_guide(internal, generated)
    other = internal / "examples/guide/en/index.html"
    other.parent.mkdir()
    other.write_bytes((generated / "en/index.html").read_bytes())
    build_windows.verify_guide(internal, generated)
