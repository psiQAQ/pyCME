import numpy as np
import pytest


def test_herr_simulation_parameters_are_distinct_from_the_experiment():
    from pycme.herr import herr

    p = herr()
    m = p.model
    assert p.preset == "E02-ramp-v1"
    assert m.mu.tolist() == list(range(-50, 51))
    assert m.power == .1
    assert m.g0 == pytest.approx(3.980930236e-4)
    np.testing.assert_allclose(m.dint/(2*np.pi), 5000*m.mu**2 - 130*m.mu**3/6, rtol=1e-14)
    np.testing.assert_allclose(m.kappa, 2*np.pi*965000)
    np.testing.assert_allclose(2*m.dint[[0, 50, -1]] / m.kappa[0], [31.519862, 0, 20.293610],
                               rtol=1e-7)
    assert p.detuning_at(p.time_s[0])*2/m.kappa[0] == pytest.approx(-10.)
    assert p.detuning_at(p.time_s[-1])*2/m.kappa[0] == pytest.approx(35.)
    assert p.perturbation.rms**2 == pytest.approx(.5)
    assert np.array_equal(herr(radius=75).initial[25:-25], p.initial)


def test_herr_example_displays_simultaneous_power_and_time_sample():
    from pycme.literature import example, reading

    p = example("E02-ramp-v1")
    result = p.run()
    assert result.status == "completed", result.message
    frame = reading(p, result, index=720)
    assert "23.75" in frame and "归一化平均强度" in frame
    assert reading(p, result, index=480) != frame
