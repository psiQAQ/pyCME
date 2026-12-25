"""Short physical vs dimensionless scans. Requires the actual CUDA component."""

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME, Project, Scan, cuda
from pycme.normalized import normalized_project


@pytest.mark.parametrize("nonlinear", ["fft", "fft-split"])
def test_cuda_fixed_x_scan_against_direct_sum(nonlinear):
    model = CME(mu=np.arange(-3, 4), kappa0=1, kappa_ex=1, d1=1, g0=1, omega0=10,
                power=10*hbar, phase=.31, d2=.1)
    scan = Scan(start_s=.071, stop_s=.611, end_rad_s=5.)
    times = np.linspace(0, .8, 17)
    initial = np.array([0, 0, .2j, .1+.2j, .15, 0, 0])

    def make(normalized, mode):
        return Project(model, initial, times, scan=scan, method="RK4", step=.001,
                       normalized=normalized, nonlinear=mode)

    for fixed_x in (True, False):
        reference = make(fixed_x, "direct").run()
        result = cuda.run(make(fixed_x, nonlinear))
        assert result.status == reference.status == "completed"
        assert result.steps == reference.steps
        error = np.max(np.linalg.norm(result.amplitudes-reference.amplitudes, axis=1))
        print(result.runtime["device"], nonlinear, "fixed X", fixed_x, "max L2", error)
        assert error <= 1e-8
    with pytest.raises(ValueError, match="pump"):
        cuda.run_group([make(True, nonlinear), make(False, nonlinear)])


@pytest.mark.parametrize("modes", [97, 257])
def test_cuda_short_normalized_group_and_reversed_order(modes):
    projects = [normalized_project(modes=modes, start=.01, stop=.35, finish=.4, samples=17,
                                   step=.001, seed=seed) for seed in (42, 43)]
    outputs = cuda.run_group(projects)
    reversed_outputs = cuda.run_group(reversed(projects))
    for p, actual, replay in zip(projects, outputs, reversed(reversed_outputs), strict=True):
        expected = p.run()
        assert actual.status == expected.status == replay.status == "completed"
        assert actual.steps == expected.steps
        np.testing.assert_array_equal(actual.amplitudes, replay.amplitudes)
        error = np.linalg.norm(actual.amplitudes-expected.amplitudes, axis=1)
        relative = np.max(error / np.linalg.norm(expected.amplitudes, axis=1))
        print(modes, p.perturbation.seed, "max relative L2", relative)
        assert relative <= 1e-6
