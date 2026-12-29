import numpy as np
import pytest


@pytest.mark.parametrize("sign", [1, 0, -1])
def test_prepared_spectrum_and_fixed_drive(sign):
    from pycme.project import Project
    from pycme.radiation import example

    names = {1: "plus", 0: "zero", -1: "minus"}
    preset = f"E12-{names[sign]}-v1"
    project = Project.from_json(example(preset).to_json())
    m = project.model
    mu = np.arange(-512, 513)
    k = m.kappa[m.pump_index]
    assert project.preset == preset and project.normalized and m.fixed_x
    assert project.scan is None and project.perturbation is None
    np.testing.assert_array_equal(m.mu, mu)
    np.testing.assert_allclose(project.time_s*k/2, np.linspace(0, 20, 201))
    np.testing.assert_allclose(2*m.linear/k, -1-1j*(10+.01*mu**2+sign*.000025*mu**3))
    assert np.sqrt(8*m.g0/k**3)*m.drive == pytest.approx(4.1)
    u = project.initial*np.sqrt(2*m.g0/k)
    phase = np.arccos(np.sqrt(80)/(np.pi*4.1))
    pulse = np.exp(1j*phase)*np.sqrt(.005)/np.cosh(np.pi/2*mu*np.sqrt(.001))
    np.testing.assert_allclose(u[mu != 0], pulse[mu != 0], atol=1e-21)
    cw = u[512] - pulse[512]
    assert abs(cw)**2 < 1
    assert (1+1j*(10-abs(cw)**2))*cw == pytest.approx(4.1)
    assert project.solver["step"]*k/2 == pytest.approx(.0003125)


@pytest.mark.parametrize("name,b,d3,modes,step", [
    ("weak", .004, 0, 513, .0025),
    ("strong", .07, 0, 257, .00125),
    ("herrplus", .04, .0024, 257, .000625),
    ("herrminus", .04, -.0024, 257, .000625),
])
def test_scan_uses_a_prepared_pulse_and_three_intervals(name, b, d3, modes, step):
    from pycme.project import Project
    from pycme.radiation import example

    preset = f"E12-{name}-v1"
    project = Project.from_json(example(preset).to_json())
    m = project.model
    k = m.kappa[m.pump_index]
    assert project.preset == preset and project.normalized and m.fixed_x
    assert project.perturbation is None and abs(project.initial[0]) > 0
    assert len(m.mu) == modes
    np.testing.assert_allclose(2*m.dint/k, b*m.mu**2+d3*m.mu**3/3, atol=1e-12)
    assert 8*m.g0*abs(m.drive)**2/k**3 == pytest.approx(30)
    assert project.solver["step"]*k/2 == pytest.approx(step)
    for time, alpha in [(0, 10), (10, 10), (60, 27.5), (110, 45), (130, 45)]:
        assert 2*project.detuning_at(time*2/k)/k == pytest.approx(alpha)
    assert project.time_s[-1]*k/2 == pytest.approx(130)


def test_formula_units_signs_zero_and_window_controls():
    from pycme.radiation import cherenkov, example, herr_scan, theory

    for sign in (-1, 1):
        prediction = theory(10., .01, sign*.0075)
        assert prediction.root == pytest.approx(sign*-400)
        assert prediction.center == pytest.approx(sign*-404.91595)
        assert prediction.width == pytest.approx(.5)
        assert prediction.recoil == pytest.approx(sign*2.5)
        assert prediction.speed == pytest.approx(sign*.025)
        assert prediction.speed_z == pytest.approx(sign*np.sqrt(2)/8)
    baseline = theory(10., .01, 0.)
    assert baseline.center is baseline.width is baseline.root is None
    assert baseline.recoil == baseline.speed == baseline.speed_z == 0.
    wide = cherenkov(.008, alpha=20, modes=1281)
    assert wide.solver["step"]*wide.model.kappa[0]/2 == pytest.approx(.00015625)
    assert herr_scan(modes=385, duration=200., hold=40.).model.mu[-1] == 192
    with pytest.raises(ValueError, match="linearly unstable"):
        cherenkov(step=.001)
    for bad in (None, "E12-missing-v1"):
        with pytest.raises(ValueError):
            example(bad)
    with pytest.raises(ValueError):
        cherenkov(modes=1024)
    with pytest.raises(ValueError):
        herr_scan(duration=0.)


def test_raw_spectral_readings_with_pump_and_asymmetric_spectral_window():
    from dataclasses import replace
    from pycme.radiation import cherenkov, measure

    # General measured dispersion. No formula for the D2/D3 zero applies.
    m = cherenkov().model
    mu = np.arange(-511, 401)
    m = replace(m, mu=mu, d2=None, d3=None, dint_rad_s=20.*mu**2 + mu**4,
                kappa0=m.kappa0[0], kappa_ex=m.kappa_ex[0])
    power = 3*np.exp(-.01*(mu-1.3)**2)
    power[mu == 0] = 100.
    power[mu <= -300] = 2e-10
    power[mu == -405] = 8e-9
    y = measure(m, np.sqrt(power)*np.exp(.11j*mu))
    assert y.moment == pytest.approx(sum(mu*power)/sum(power))
    assert y.main_mu == 1
    assert y.main_interp == pytest.approx(1.3)
    assert y.main_power == pytest.approx(3*np.exp(-.0009))
    assert y.left.visible and y.left.mu == -405
    assert y.left.power == pytest.approx(8e-9, abs=1e-22)
    assert y.left.background == pytest.approx(2e-10, abs=1e-22)
    assert y.left.relative == pytest.approx(8e-9/y.main_power, abs=1e-22)
    assert y.right.visible is None and y.right.mu is None


def test_absence_ties_and_a_shallow_ripple_are_not_radiation():
    from pycme.radiation import cherenkov, measure

    m = cherenkov().model
    y = measure(m, np.zeros(m.mu.size))
    assert y.moment is y.main_mu is y.main_interp is y.left.relative is None
    assert not y.left.visible and not y.right.visible
    power = np.ones(len(m.mu))
    power[m.mu == 405] = 1.01
    y = measure(m, np.sqrt(power))
    assert y.main_mu is y.main_interp is None
    assert not y.right.visible and y.right.mu is None
    assert y.right.power == pytest.approx(1.01)
    assert y.right.background == pytest.approx(1.)
    power[m.mu == -410] = 30.
    power[m.mu == -411] = 30.
    assert not measure(m, np.sqrt(power)).left.visible
    with pytest.raises(ValueError):
        measure(m, power, window=(440, 360))
    with pytest.raises(ValueError):
        measure(m, np.full(len(m.mu), np.nan))


def test_mirror_readings_and_a_noncentral_quadratic_fit():
    from pycme.radiation import herr_scan, measure

    m = herr_scan().model
    power = np.exp(-.02*(m.mu-4.2)**2)
    power[m.mu == -71] = 2.
    left, right = [measure(m, np.sqrt(s), main_radius=30, window=(55, 80))
                   for s in (power, power[::-1])]
    assert left.left.visible and right.right.visible
    assert left.left.mu == -71 and right.right.mu == 71
    assert left.main_mu == 4 and right.main_mu == -4
    assert left.main_interp == pytest.approx(4.2)
    assert left.main_interp == pytest.approx(-right.main_interp)
    assert left.moment == pytest.approx(-right.moment)


def test_herr_peak_to_mean_and_fwhm_wrap_the_periodic_seam():
    from pycme.radiation import herr_scan, herr_metrics

    m = herr_scan().model
    # 1 + exp(iθ) has peak intensity 4, mean 2 and angular FWHM π.
    ratio, width = herr_metrics(m, np.isin(m.mu, [0, 1]).astype(float))
    assert ratio == pytest.approx(2.)
    assert width == pytest.approx(np.pi)
    assert herr_metrics(m, np.zeros(m.mu.size)) == (None, None)
    assert herr_metrics(m, (m.mu == 0).astype(float)) == (1., None)


def test_general_dispersion_roots_are_only_reported_inside_the_measured_window():
    from dataclasses import replace
    from pycme.radiation import cherenkov, dispersion_roots

    m = cherenkov(modes=9).model
    assert dispersion_roots(m) == ()
    tabulated = replace(m, d2=None, d3=None,
                        dint_rad_s=[0., -1., 3., 1., 0., 0., 0., 2., 0.])
    assert dispersion_roots(tabulated) == (-4., -2.75, 4.)
    assert dispersion_roots(cherenkov().model) == pytest.approx((-400.,))
    assert dispersion_roots(cherenkov(0.).model) == ()


def test_seven_modes_during_preparation_scan_and_hold_match_explicit_sum():
    from scipy.integrate import solve_ivp
    from pycme.radiation import herr_scan

    p = herr_scan(modes=7, step=.00005, prepare=.01, duration=.04, hold=.01, samples=13)
    k = p.model.kappa[3]
    factor = np.sqrt(2*p.model.g0/k)
    mu = np.arange(-3, 4)

    def rhs(t, a):
        alpha = 10 + 35*min(1., max(0., (t-.01)/.04))
        da = -(1+1j*(alpha+.04*mu**2+.0008*mu**3))*a
        for i, x in enumerate(a):
            for j, y in enumerate(a):
                for k3, z in enumerate(a):
                    index = i-j+k3
                    if 0 <= index < 7:
                        da[index] += 1j*x*y.conjugate()*z
        da[3] += np.sqrt(30.)
        return da

    result = p.run()
    assert result.status == "completed"
    ref = solve_ivp(rhs, (0., .06), p.initial*factor, t_eval=np.linspace(0, .06, 13),
                    method="DOP853", atol=1e-13, rtol=1e-12)
    assert ref.success
    delta = np.linalg.norm(result.amplitudes*factor-ref.y.T, axis=1)
    assert np.max(delta/np.linalg.norm(ref.y.T, axis=1)) < 1e-8


def test_background_fluctuations_follow_pulse_and_flip_with_dispersion():
    from pycme.analysis import analyze_frame
    from pycme.radiation import example

    p = example("E12-herrplus-v1")
    mu = p.model.mu
    size = 4096
    # A narrow peak on the wrap boundary with a small displaced satellite.
    lines = np.exp(-.001*mu**2)*(1+.15*np.exp(-.7j*mu))
    theta = np.arange(size)*2*np.pi/size
    intensity = abs(np.exp(1j*theta[:, None]*mu) @ lines)**2
    arc = (theta >= .3) & (theta <= 1.2)
    pos = intensity[arc].std()/intensity.max()
    neg = intensity[(-np.flatnonzero(arc)) % size].std()/intensity.max()
    assert pos > .001 and neg < 1e-12
    for sign in (1, -1):
        field = lines[::sign]*np.exp(-1j*mu*theta[-13])
        m = analyze_frame(p, field, p.time_s[20], size=size).metrics
        assert m["ripple_positive"] == pytest.approx(pos if sign == 1 else neg, abs=1e-12)
        assert m["ripple_negative"] == pytest.approx(neg if sign == 1 else pos, abs=1e-12)

    for field in (mu == 0, lines*(1+(-1.)**mu), np.exp(-.08*mu**2)):
        m = analyze_frame(p, field.astype(complex), 0.).metrics
        assert m.get("ripple_negative") is None and m.get("ripple_positive") is None
