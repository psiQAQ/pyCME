"""E11. Independently construct the per-mode detuning and the ideal port."""
import math

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from pycme import Project, run_project
from pycme.dark import efficiency
from pycme.shift import PRESETS, controls, example, helgason

B = (20e-27 * .0014313) * (2*math.pi/1.e-11)**2 / .00628
RATE = .00628/2.e-11


def test_pump_term_only_and_fixed_preparation():
    p = helgason("B", modes=7)
    q = helgason("B", s=0., modes=7)
    assert np.array_equal(p.initial, q.initial)
    np.testing.assert_allclose(p.model.linear/RATE, -1-1j*(
        5.32+B*p.model.mu**2-5*(p.model.mu == 0)), atol=1e-14, rtol=0)
    np.testing.assert_allclose((p.model.linear-q.model.linear)/RATE,
                               5j*(q.model.mu == 0), atol=1e-14)
    assert q.model.d2 == pytest.approx(B*2*RATE)
    assert p.model.dint[3] == 0.
    assert np.array_equal(p.initial, helgason("B", delta=5.1, s=-4.8, x=.37, modes=7).initial)
    assert p.model.drive*np.sqrt(2*np.pi/RATE)/RATE == pytest.approx(np.sqrt(.32))
    for preset in PRESETS:
        original = example(preset)
        restored = Project.from_json(original.to_json(include_analysis=True))
        assert restored.preset == preset
        assert restored.postprocess_eta == 1.
        assert restored.same_calculation(original)
        a = controls(restored)
        assert a.delta_p == pytest.approx(a.delta+a.s)
        np.testing.assert_allclose(a.bare, B*original.model.mu**2)
        np.testing.assert_allclose(a.effective, a.bare-a.s*(original.model.mu != 0), atol=1e-13)


def test_seven_mode_direct_dop853_and_coherent_port():
    p = helgason("B", modes=7, step=.001, finish=.4, samples=41)
    scale = np.sqrt(2*np.pi/RATE)
    mu = np.arange(-3, 4)
    i, j, k = np.indices((7, 7, 7)).reshape(3, -1)
    indices = [mu[i]+mu[j]-mu[k] == line for line in mu]

    def derivative(t, u):
        triples = u[i]*u[j]*np.conj(u[k])
        linear = -(1+1j*(5.32+B*mu**2-5*(mu == 0)))*u
        return linear + 1j*np.array([triples[mask].sum() for mask in indices]) + np.sqrt(.32)*(mu == 0)

    t = p.time_s*RATE
    ref = solve_ivp(derivative, (0, t[-1]), p.initial*scale, method="DOP853",
                    t_eval=t, rtol=1e-13, atol=1e-14).y.T
    result = run_project(p)
    assert result.status == "completed"
    error = np.linalg.norm(result.amplitudes*scale-ref, axis=1)/np.linalg.norm(ref, axis=1)
    assert error.max() < 1e-8
    port = efficiency(p, result.amplitudes[-1])
    outgoing = np.sqrt(.32)*(mu == 0)-2*ref[-1]
    assert port.external == pytest.approx(np.sum(abs(outgoing[mu != 0])**2)/.32, abs=1e-9)
    assert port.residual == pytest.approx(abs(outgoing[3])**2/.32, abs=1e-9)


@pytest.mark.parametrize("kwargs", [{"reference": "C"}, {"x": -1}, {"s": np.nan}, {"modes": 6}])
def test_invalid_shift_parameter(kwargs):
    with pytest.raises(ValueError):
        helgason(**kwargs)
