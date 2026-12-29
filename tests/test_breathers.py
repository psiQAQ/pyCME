"""Independent projections and control protocols for the E09 bright pulses."""

import math

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp

from pycme import Project
from pycme.breathers import PRESETS, bao, example, lucas, lucas_grid, yu
from pycme.normalized import scales


@pytest.mark.parametrize("source,x,c3,c4", [
    ("printed", 8.7, .003, 9e-6),
    ("si", 8.26388888888889, .00029840877085661433, 8.986047119563444e-6),
])
def test_yu_dispersion_and_pure_sech_projection(source, x, c3, c4):
    p = yu(source=source)
    m = p.model
    rate, scale = scales(m)
    assert rate == pytest.approx(.0018/5e-12)
    assert m.d1 == pytest.approx(2*np.pi*200e9)
    assert m.detuning/rate == pytest.approx(4.5)
    assert abs(m.drive*scale/rate)**2 == pytest.approx(x)
    length = 26.593487520457096
    frequency = 2*np.pi*m.mu/length
    np.testing.assert_allclose(m.dint/rate, frequency**2-c3*frequency**3-c4*frequency**4,
                               rtol=3e-15, atol=1e-14)
    # Project the real-space ansatz by quadrature without assuming a Fourier pair.
    for mode in (-23, -1, 0, 9, 17):
        def integrand(t):
            return 3*np.cos(2*np.pi*mode*t/length)/np.cosh(np.sqrt(4.5)*t)

        expected = quad(integrand, -length/2, length/2, epsabs=1e-13, epsrel=1e-13)[0]/length
        assert p.initial[m.pump_index+mode]*scale == pytest.approx(expected, abs=2e-13, rel=0)
    assert not np.any(p.initial.imag)


def test_lucas_slices_and_common_modes_in_the_even_window():
    for f, fine, start, end, spacing, size in [
            (4.4, False, 5.2, 9.6, .2, 23),
            (4.4, True, 5.6, 6.6, .05, 21),
            (9., False, 12.8, 16.8, .25, 17)]:
        points = lucas_grid(f, fine=fine)
        assert len(points) == size
        assert points[0] == start and points[-1] == end
        np.testing.assert_allclose(np.diff(points), spacing)
    assert set(lucas_grid(4.4)) & set(lucas_grid(4.4, fine=True)) == {5.6, 5.8, 6., 6.2, 6.4, 6.6}
    even = lucas(4.4, 6.4, modes=1024)
    odd = lucas(4.4, 6.4)
    np.testing.assert_array_equal(even.model.mu, np.arange(-512, 512))
    np.testing.assert_array_equal(even.initial, odd.initial[:-1])
    rate, scale = scales(odd.model)
    assert odd.time_s[-1]*rate == pytest.approx(15*math.pi)
    assert odd.solver["step"]*rate == pytest.approx(math.pi/3200)
    assert odd.model.d2 == pytest.approx(2*math.pi*1960)
    assert rate == pytest.approx(math.pi*250e3)
    assert odd.model.drive*scale/rate == pytest.approx(4.4)
    # Lucas Eq. (3) at the pulse centre and on the flat background.
    u = odd.initial*scale
    b = math.sqrt(2*6.4)
    phase = np.arccos(2*b/(np.pi*4.4))
    assert u.sum() == pytest.approx(-1j*4.4/6.4 + b*np.exp(1j*phase), abs=1.e-10)
    assert (u*(-1.)**odd.model.mu).sum() == pytest.approx(-1j*4.4/6.4, abs=1.e-10)


def test_lucas_neighbor_passes_the_actual_complex_field_only_when_requested():
    short = dict(modes=33, samples=5, finish=.04)
    prepared = lucas(9., 13.55, **short).run()
    assert prepared.status == "completed"
    continued = lucas(9., 13.8, initial=prepared.amplitudes[-1], **short)
    separate = lucas(9., 13.8, **short)
    assert not np.array_equal(continued.initial, separate.initial)
    restored = Project.from_json(continued.to_json())
    np.testing.assert_array_equal(restored.run().amplitudes[0], prepared.amplitudes[-1])
    assert restored.model.detuning/scales(restored.model)[0] == pytest.approx(13.8)
    doubled = lucas(9., 13.8, samples=3001, finish=30*math.pi)
    np.testing.assert_allclose(doubled.time_s[:1501], lucas(9., 13.8).time_s)


def test_bao_uses_total_roundtrip_field_loss_and_explicit_power_step():
    p = bao()
    rate, factor = scales(p.model)
    assert p.normalized and p.protocol is not None
    assert p.model.d1 == pytest.approx(2*np.pi/4.5e-12)
    assert p.model.d2/(2*rate) == pytest.approx(.035435744777485505)
    assert rate == pytest.approx(.0014/4.5e-12)
    assert len(p.time_s) == 6001
    assert p.time_s[3000]*rate == pytest.approx(30.)
    for frame, delta, x in [(2999, .022, 18.13514126562038), (3000, .014, 29.6756857073788)]:
        m = p.model_at(p.time_s[frame])
        assert m.detuning*4.5e-12 == pytest.approx(delta)
        assert abs(m.drive*factor/rate)**2 == pytest.approx(x)
    # An off-grid switch must carry the former field to the new working point.
    short = bao(modes=33, switch=.035, finish=.08, samples=9)
    result = Project.from_json(short.to_json()).run()
    assert result.status == "completed"
    assert len(result.time) == 10
    assert result.time[4]*rate == pytest.approx(.035)
    before = Project(short.model, short.initial, result.time[:5], normalized=True, **short.solver).run()
    after = Project(short.model_at(result.time[4]), before.amplitudes[-1], result.time[4:],
                    normalized=True, **short.solver).run()
    np.testing.assert_allclose(result.amplitudes[:5], before.amplitudes, atol=1e-12, rtol=1e-13)
    np.testing.assert_array_equal(result.amplitudes[4:], after.amplitudes)


def test_preset_projects_keep_their_actual_fields_and_protocols():
    assert set(PRESETS) == {"E09-yu-v1", "E09-yusi-v1", "E09-yustable-v1", "E09-yufine-v1",
                            "E09-lucas44-v1", "E09-lucas90-v1", "E09-bao-v1"}
    for key, (zh, en) in PRESETS.items():
        assert zh and en
        p = example(key)
        assert p.preset == key and p.normalized and not p.physical
        assert p.solver["method"] == "RK4"
        assert p.initial.dtype == np.complex128
        data = p.to_json()
        assert Project.from_json(data).to_json() == data
    with pytest.raises(ValueError):
        example("E09-unlisted-v1")


@pytest.mark.parametrize("case", ["yu", "lucas", "bao"])
def test_seven_modes_against_dimensionless_direct_convolution(case):
    """Compare all complex samples across independently normalized equations."""
    settings = dict(modes=7, finish=.02, samples=9, step=.00025)
    mu = np.arange(-3, 4)
    if case == "yu":
        p = yu(**settings)
        omega = mu*2*np.pi/26.593487520457096
        q = omega**2-.003*omega**3-9e-6*omega**4
        stages = [(0, 8, 4.5, np.sqrt(8.7))]
    elif case == "lucas":
        p = lucas(9., 14.8, **settings)
        q = .00784*mu**2
        stages = [(0, 8, 14.8, 9.)]
    else:
        p = bao(switch=.01, **settings)
        q = .035435744777485505*mu**2
        stages = [(0, 4, 110/7, np.sqrt(18.13514126562038)),
                  (4, 8, 10., np.sqrt(29.6756857073788))]
    rate, scale = scales(p.model)
    actual = p.run()
    assert actual.status == "completed"
    times = actual.time*rate
    initial = p.initial*scale
    for begin, end, alpha, drive in stages:
        def rhs(t, u):
            cubic = np.convolve(np.convolve(u, u), u[::-1].conj())[6:13]
            du = -(1+1j*(alpha+q))*u + 1j*cubic
            du[3] += drive
            return du

        reference = solve_ivp(rhs, (times[begin], times[end]), initial, method="DOP853",
                              t_eval=times[begin:end+1], rtol=1e-12, atol=1e-14)
        assert reference.success
        initial = reference.y[:, -1]
        errors = np.linalg.norm(actual.amplitudes[begin:end+1]*scale-reference.y.T, axis=1)
        assert np.max(errors/np.linalg.norm(reference.y.T, axis=1)) < 1.e-8


def test_invalid_preparations_are_rejected():
    with pytest.raises(ValueError):
        yu(source="nominal")
    with pytest.raises(ValueError):
        lucas(4.4, 6., initial=np.zeros(1024))
    with pytest.raises(ValueError):
        lucas(1., 6.)
    with pytest.raises(ValueError):
        lucas_grid(9., fine=True)
    with pytest.raises(ValueError):
        lucas_grid(4.4, fine="False")
    with pytest.raises(ValueError):
        bao(switch=60.)
