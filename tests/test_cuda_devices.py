"""Portable device-selection contracts. Hardware checks run in cuda_cases.py."""
import sys

import pytest


def test_images_follow_device_architecture_and_source_override(tmp_path, monkeypatch):
    from pycme import cuda

    monkeypatch.setenv("PYCME_CUDA_IMAGE", str(tmp_path))
    for arch in ("75", "86", "89", "120"):
        path = tmp_path / f"pycme_sm{arch}.cubin"
        path.touch()
        assert cuda.image_path(f"sm_{arch}") == path
    with pytest.raises(cuda.CudaError, match="sm_90"):
        cuda.image_path("sm_90")

    custom = tmp_path / "手动指定.cubin"
    custom.touch()
    monkeypatch.setenv("PYCME_CUDA_IMAGE", str(custom))
    assert cuda.image_path("sm_89") == custom
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert cuda.image_path("sm_120") == path
    path.unlink()
    with pytest.raises(cuda.CudaError, match="sm_120"):
        cuda.image_path("sm_120")


def test_compiler_targets_follow_toolkit():
    from tools.build_cuda import targets

    assert targets("release 12.3, V12.3.107") == ("sm_75", "sm_86", "sm_89")
    assert targets("release 12.8, V12.8.93") == ("sm_75", "sm_86", "sm_89", "sm_120")
    with pytest.raises(SystemExit, match="12.8"):
        targets("release 11.8, V11.8.89")
