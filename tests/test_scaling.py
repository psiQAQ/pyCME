import numpy as np
import pytest


def test_periodic_single_pulse_measurement_matches_a_continuous_fourier_sum():
    from pycme.scaling import coen, measure
    from scipy.optimize import brentq

    p = coen(10, 10)
    model = p.model
    assert 8*model.g0*abs(model.drive)**2/model.kappa[0]**3 == pytest.approx(10.)
    assert 2*model.detuning/model.kappa[0] == pytest.approx(10.)
    u = p.initial*np.sqrt(2*model.g0/model.kappa[0])

    def intensity(angle):
        return abs(np.dot(u, np.exp(1j*angle*model.mu)))**2

    right = brentq(lambda t: intensity(t) - intensity(0)/2, 0, 1)
    metrics = measure(model, p.initial)
    assert metrics.count == 1
    assert metrics.peak == pytest.approx(intensity(0), rel=1e-12)
    assert metrics.width == pytest.approx(2*right, abs=2e-6)
    assert measure(model, np.zeros_like(u)).width is None
    with pytest.raises(ValueError):
        coen(10, 14)


def test_scaling_reference_survives_project_roundtrip():
    from pycme import Project
    from pycme.literature import example, reading

    p = example("E05-x10d10-v1")
    restored = Project.from_json(p.to_json())
    result = restored.run()
    assert result.status == "completed"
    assert "1.693" in reading(restored, result)
    assert "2.109" in reading(restored, result)


def test_a_single_frame_or_an_incompatible_scan_cannot_validate_stationarity():
    from pycme import Project, Scan
    from pycme.literature import example, reading

    p = example("E05-x10d10-v1")
    for scan in (None, Scan(start_s=0, stop_s=p.time_s[1], end_rad_s=p.model.detuning)):
        short = Project(p.model, p.initial, p.time_s[:2], scan=scan, preset=p.preset, **p.solver)
        assert "不适用" in reading(short, short.run())
