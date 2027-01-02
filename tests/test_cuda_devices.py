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


@pytest.mark.parametrize("index", [-1, 0.5, True, "1", None])
def test_bad_device_in_configuration(index):
    from pycme import Simulation

    config = Simulation.load("examples/seven_modes.json").config
    with pytest.raises(ValueError, match="device"):
        Simulation(dict(config, backend="cuda", device=index))


def test_device_selection_reaches_solver_without_changing_physics(monkeypatch):
    from pycme import Simulation, cuda

    sim = Simulation.load("examples/seven_modes.json")
    original = sim.project().to_json()
    seen = []

    def record(project, *, device, **kwargs):
        seen.append(device)
        return project.run(**kwargs)

    monkeypatch.setattr(cuda, "run", record)
    sim.run(backend="cuda")
    sim.config.update(backend="cuda", device=1)
    assert sim.project().to_json() == original
    sim.run()
    sim.run(device=2)
    sim.run(backend="cpu")
    assert seen == [0, 1, 2]
    with pytest.raises(ValueError, match="device"):
        sim.run(backend="cpu", device=0)


def test_list_and_select_device_cli(monkeypatch, capsys):
    import json
    from pycme import cuda
    from pycme.__main__ import main

    table = [{"index": i, "device": "card", "compute": arch, "supported": True}
             for i, arch in enumerate(["sm_89", "sm_75"])]
    monkeypatch.setattr(cuda, "devices", lambda: table)
    monkeypatch.setattr(cuda, "info", lambda device: table[device])
    assert main(["cuda-info", "--list"]) == 0
    assert json.loads(capsys.readouterr().out) == table
    assert main(["cuda-info", "--device", "1"]) == 0
    assert json.loads(capsys.readouterr().out) == table[1]
    assert main(["run", "examples/seven_modes.json", "--device", "1"]) == 2
    assert "device" in json.loads(capsys.readouterr().out)["message"]


def test_archive_reads_other_architectures_and_legacy_without_driver(tmp_path):
    import h5py
    from pycme import Project
    from pycme.archive import load_result, save_result

    p = Project.load("examples/seven_modes.json")
    path = tmp_path / "archive.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as file:
        file.attrs.update(backend="cuda", device="Test GPU", compute="sm_89", cuda_driver="12080",
                          cuda_runtime="12090", cupy="14.3.0", kernel="a"*64)
    assert "device_index" not in load_result(path)[1].runtime
    for arch in ("sm_75", "sm_86", "sm_89", "sm_120"):
        with h5py.File(path, "r+") as file:
            file.attrs.update(compute=arch, device_index=1)
        saved = load_result(path)[1].runtime
        assert saved["device_index"] == 1 and saved["compute"] == arch
    with h5py.File(path, "r+") as file:
        file.attrs["device_index"] = -1
    with pytest.raises(ValueError, match="device"):
        load_result(path)
    with h5py.File(path, "r+") as file:
        file.attrs.update(compute="sm_90", device_index=0)
    with pytest.raises(ValueError, match="CUDA"):
        load_result(path)


def test_explicit_gpu_unavailable_never_falls_back_to_cpu(monkeypatch):
    from pycme import Simulation, cuda

    monkeypatch.setitem(sys.modules, "cuda.bindings", None)
    job = Simulation.load("examples/seven_modes.json")
    with pytest.raises(cuda.CudaError, match="CUDA"):
        job.run(backend="cuda")
    assert job.run().summary["runtime"]["backend"] == "cpu"


@pytest.fixture
def cuda_driver(monkeypatch):
    from types import ModuleType

    package = ModuleType("cuda")
    bindings = package.bindings = ModuleType("cuda.bindings")
    bindings.__version__ = "test"
    bindings.driver = ModuleType("cuda.bindings.driver")
    monkeypatch.setitem(sys.modules, "cuda", package)
    monkeypatch.setitem(sys.modules, "cuda.bindings", bindings)
    return bindings.driver


def test_repeated_no_device_probes_do_not_reinitialize_driver(cuda_driver):
    from concurrent.futures import ThreadPoolExecutor
    from types import SimpleNamespace

    from pycme import Simulation, cuda

    calls = []

    def cuInit(flags):
        calls.append(flags)
        if len(calls) > 1:
            pytest.fail("A second cuInit after CUDA_ERROR_NO_DEVICE can terminate the process")
        return (SimpleNamespace(name="CUDA_ERROR_NO_DEVICE"),)

    cuda_driver.cuInit = cuInit

    def probe(action):
        with pytest.raises(cuda.CudaError, match="cuInit: CUDA_ERROR_NO_DEVICE"):
            action()

    job = Simulation.load("examples/seven_modes.json")
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(probe, (cuda.devices, cuda.info, lambda: job.run(backend="cuda"))))
    probe(cuda.devices)
    assert calls == [0]
    assert job.run().summary["runtime"]["backend"] == "cpu"


def test_cuda_init_can_retry_other_errors_and_only_caches_initialization(cuda_driver):
    from types import SimpleNamespace
    from pycme import cuda

    statuses = iter((SimpleNamespace(name="CUDA_ERROR_SYSTEM_NOT_READY"), 0))
    counts = []

    def cuInit(flags):
        return (next(statuses),)

    def cuDeviceGetCount():
        counts.append(True)
        return 0, 0

    cuda_driver.cuInit = cuInit
    cuda_driver.cuDeviceGetCount = cuDeviceGetCount
    with pytest.raises(cuda.CudaError, match="CUDA_ERROR_SYSTEM_NOT_READY"):
        cuda.devices()
    assert cuda.devices() == []
    assert cuda.devices() == []
    assert len(counts) == 2


def test_driver_archive_requires_unambiguous_provenance(tmp_path):
    import h5py
    from pycme import Project
    from pycme.archive import load_result, save_result

    p = Project.load("examples/seven_modes.json")
    path = tmp_path / "archive.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as file:
        file.attrs.update(backend="cuda", device="Test GPU", compute="sm_120", cuda_driver="12080",
                          cuda_bindings="12.9.11", device_index=2, kernel="a"*64)
    assert load_result(path)[1].runtime["cuda_bindings"] == "12.9.11"
    with h5py.File(path, "r+") as file:
        file.attrs["cupy"] = "14.3.0"
    with pytest.raises(ValueError, match="CUDA"):
        load_result(path)
    with h5py.File(path, "r+") as file:
        del file.attrs["cupy"]
        del file.attrs["device_index"]
    with pytest.raises(ValueError, match="device"):
        load_result(path)
