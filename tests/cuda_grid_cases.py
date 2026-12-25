"""Run explicitly on a supported GPU with the compiled pyCME CUDA image."""

from dataclasses import replace

import numpy as np
import pytest

from pycme import CME, Project
from pycme.grid import GridSpec, hold_points, run_grid


@pytest.mark.parametrize("mode", ["independent", "branch", "scan", "dwell"])
@pytest.mark.parametrize("normalized", [False, True])
def test_short_gpu_rows_and_holds_match_cpu(mode, normalized):
    m = CME(mu=np.arange(-3, 4), omega0=2*np.pi*193e12, d1=2*np.pi*100e9,
            kappa0=2e8, kappa_ex=2e8, d2=1e7, g0=2., power=.002)
    p = Project(m, np.arange(7)*(.1+.2j), [0., 1e-9], method="RK4",
                step=1e-11, nonlinear="fft-split", normalized=normalized)
    spec = GridSpec([-1., 0., 1.], [.5, 1.], mode=mode, duration_s=2e-10,
                    units="normalized" if normalized else "engineering",
                    samples=11, batch=3, pre_s=1e-10 if mode == "branch" else 0.,
                    direction="roundtrip" if mode in ("dwell", "scan") else "forward")
    cpu = run_grid(p, spec)
    gpu = run_grid(p, replace(spec, backend="cuda"))
    pairs = [(cpu, gpu)]
    if mode == "scan":
        options = dict(duration_s=1e-10, samples=6)
        pairs.append((hold_points(cpu, [0, 2, 7], **options), hold_points(gpu, [0, 2, 7], **options)))
    for reference, actual in pairs:
        assert reference.status == actual.status == "completed"
        assert actual.runtime["backend"] == "cuda"
        errors = [np.linalg.norm(a.field-b.field)/np.linalg.norm(a.field)
                  for a, b in zip(reference.points, actual.points, strict=True)]
        print(mode, normalized, actual.kind, max(errors))
        assert max(errors) < 1e-11
