"""GPU replay uses the production 2 µs protocol with a small window for CI smoke."""

import json

import numpy as np
import pytest

from pycme.cuda_replay import CudaBatch, open_seed_batch
from pycme.replay import SeedBatch
from pycme.study import Study


@pytest.mark.parametrize("study", [Study(count=3, seed=30000),
                                   Study(count=2, seed=31000, algorithm="PCG64-normal-pairs-v1"),
                                   Study(targets=((0., 6.3), (3.9, 10.5)), seed=32001)])
def test_seed_only_roundtrip_and_isolation(tmp_path, study):
    path = tmp_path / "输入 程序"
    batch = CudaBatch.create(path, study, radius=3, step=5e-10)
    seen = []
    batch.run(completed=lambda i, status: seen.append((i, status)))
    assert seen == [(i, "completed") for i in range(study.tasks)]
    assert batch.last_status == "completed"
    saved = batch.record(1).fields
    assert [x.name for x in path.iterdir()] == ["seeds.json"]
    assert json.loads((path/"seeds.json").read_text())["environment"]["backend"] == "cuda"
    with pytest.raises(ValueError):
        SeedBatch.open(path)
    other = open_seed_batch(path)
    assert other.study == study
    assert isinstance(other, CudaBatch) and other.record(1) is None
    assert other.last_status == "inputs_only" and not other.differences()
    other.run(1)
    assert other.record(0) is None
    np.testing.assert_array_equal(saved, other.record(1).fields)
    if not study.targets:
        from pycme.jaramillo import fixed_power

        p = fixed_power(study.seed+1, radius=3, step=5e-10, algorithm=study.algorithm)
        np.testing.assert_array_equal(p.initial, other.record(1).fields[0])
    assert other.report().rows[1].diagnosis == batch.report().rows[1].diagnosis


def test_drift_and_accidental_cpu_mix(tmp_path):
    args = dict(radius=3, step=5e-10)
    cpu = SeedBatch.create(tmp_path/"cpu", Study(count=2), **args)
    assert type(open_seed_batch(cpu.folder)) is SeedBatch
    with pytest.raises(ValueError):
        CudaBatch.open(cpu.folder)
    path = tmp_path/"gpu"
    batch = CudaBatch.create(path, Study(count=2), **args)
    batch.run(cancelled=lambda: True)
    assert batch.last_status == "cancelled"
    file = path/"seeds.json"
    data = json.loads(file.read_text())
    data["environment"]["cuda_driver"] = "10000"
    file.write_text(json.dumps(data), encoding="utf-8")
    other = open_seed_batch(path)
    assert other.differences() == ["cuda_driver"]
    with pytest.raises(ValueError, match="cuda_driver"):
        other.run(0)
    data["protocol"]["rng"] = "unknown"
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="algorithm"):
        open_seed_batch(path)

def test_overwritten_kernel_after_first_group_is_not_accepted(tmp_path, monkeypatch):
    import os
    from pathlib import Path
    from pycme import cuda
    from pycme.cuda_replay import GROUP_SIZE

    image = tmp_path/"device.cubin"
    image.write_bytes(Path(os.environ["PYCME_CUDA_IMAGE"]).read_bytes())
    monkeypatch.setenv("PYCME_CUDA_IMAGE", str(image))
    batch = CudaBatch.create(tmp_path/"changed", Study(count=GROUP_SIZE+1),
                             radius=3, step=5e-10)
    def switch(index, status):
        if index == GROUP_SIZE-1:
            with image.open("ab") as f:
                f.write(bytes(8))
    with pytest.raises(cuda.CudaError, match="kernel"):
        batch.run(completed=switch)
    assert batch.last_status == "failed"
    assert batch.record(GROUP_SIZE) is None

def test_reject_oversized_step_table_before_writing(tmp_path):
    path = tmp_path/"oversized"
    with pytest.raises(MemoryError, match="schedule"):
        CudaBatch.create(path, Study(count=1), step=1e-14)
    assert not path.exists()

def test_gpu_csv_and_review_do_not_need_a_new_cuda_context(tmp_path, monkeypatch):
    import csv
    from pycme.cuda_replay import export_tasks

    batch = CudaBatch.create(tmp_path/"batch", Study(targets=((0., 6.3),)),
                             radius=3, step=5e-10)
    batch.run()
    monkeypatch.delenv("PYCME_CUDA_IMAGE")
    batch.review(0, "SMI")
    report = batch.report()
    table = tmp_path/"tasks.csv"
    export_tasks(table, report, batch)
    with table.open(encoding="utf-8-sig", newline="") as stream:
        row, = csv.DictReader(stream)
    assert row["backend"] == "cuda" and row["seed_identity"] == report.seed_identity
    assert row["human"] == "SMI" and row["status"] == "completed"
    with pytest.raises(FileExistsError):
        export_tasks(table, report, batch)
    data = batch.folder/"seeds.json"
    data.write_text("{}", encoding="ascii")
    with pytest.raises(ValueError):
        batch.review(0, "CW")
    with pytest.raises(ValueError):
        export_tasks(tmp_path/"bad.csv", report, batch)

def test_replay_cli_chooses_recorded_backend(tmp_path, capsys):
    from pycme.__main__ import main

    batch = CudaBatch.create(tmp_path/"manifest", Study(count=2), radius=3, step=5e-10)
    command = ["replay", str(batch.folder)]
    assert main(command) == 0
    found = json.loads(capsys.readouterr().out)
    assert found["backend"] == "cuda" and found["status"] == "inputs_only"
    csv_path = tmp_path/"table.csv"
    assert main(command+["--all", "--csv", str(csv_path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["backend"] == "cuda" and output["completed"] == 2
    assert csv_path.read_text(encoding="utf-8-sig").count(",cuda,") == 2
