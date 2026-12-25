"""Build only reviewed source while leaving the developer's bytecode alone."""

import sys

import pytest

from tools.build_windows import check_inputs


def test_untracked_interpreter_caches_are_not_package_inputs():
    cache = f"?? pycme/__pycache__/desktop.{sys.implementation.cache_tag}.pyc\0".encode()
    check_inputs(cache)
    for change in (b"M  pycme/desktop.py", b" M examples/guide/index.html",
                   b"?? pycme/unknown.py", b"?? pycme/__pycache__/other.py",
                   b"?? pycme/injected.pyc", b" M pycme/__pycache__/tracked.pyc"):
        with pytest.raises(SystemExit, match="clean checkout"):
            check_inputs(cache + change + b"\0")


def test_cpu_and_cuda_builds_reject_crossed_or_unverified_components(tmp_path):
    from tools.build_windows import verify_target

    image = tmp_path / "pycme_sm89.cubin"
    image.write_bytes(b"test image")
    internal = tmp_path / "_internal"
    internal.mkdir()
    verify_target(internal, None)
    with pytest.raises(ValueError, match="GPU"):
        verify_target(internal, image)
    packaged = internal / image.name
    packaged.write_bytes(image.read_bytes())
    with pytest.raises(ValueError, match="CPU"):
        verify_target(internal, None)
    with pytest.raises(ValueError, match="GPU"):
        verify_target(internal, image)
    for name in ("cupy/_core/core", "cupy_backends/cuda/api/runtime", "cuda/bindings/cydriver"):
        extension = (internal / name).with_suffix(".pyd")
        extension.parent.mkdir(parents=True)
        extension.touch()
    with pytest.raises(ValueError, match="GPU"):
        verify_target(internal, image)
    (internal / "cupy/cuda").mkdir()
    for module in ("function", "stream", "memory", "device"):
        (internal / "cupy/cuda" / f"{module}.pyd").touch()
    (internal / "cupy_backends/cuda/api/driver.pyd").touch()
    (internal / "cuda/bindings/cyruntime.pyd").touch()
    for directory in ("cupy_cuda12x.libs", "cuda_bindings.libs"):
        (internal / directory).mkdir()
        (internal / directory / "msvcp140-test.dll").touch()
    with pytest.raises(ValueError, match="GPU"):
        verify_target(internal, image)
    (internal / "cupy/_core/_header_cache_keys.json").write_text("{}", encoding="utf-8")
    verify_target(internal, image)
    packaged.write_bytes(b"other file")
    with pytest.raises(ValueError, match="GPU"):
        verify_target(internal, image)
    packaged.unlink()
    with pytest.raises(ValueError, match="CPU"):
        verify_target(internal, None)
    packaged.write_bytes(image.read_bytes())
    for name in ("nvcuda.dll", "cudart64_12.dll", "nvrtc64_120_0.dll", "curand64_10.dll"):
        driver = internal / name
        driver.touch()
        with pytest.raises(ValueError, match="NVIDIA"):
            verify_target(internal, image)
        driver.unlink()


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
