"""Independent linearized pair and finite-amplitude checks for the literature example."""

import numpy as np
import pytest


def test_godey_gain_agrees_with_independent_pair_eigenvalues():
    from pycme.instability import gain, drive_squared

    rho = 1.2
    assert drive_squared(1, rho) == pytest.approx(1.248, abs=1e-14)
    modes = np.arange(1, 49)
    actual = gain(modes, alpha=1, beta=-.04, rho=rho)
    pump = np.sqrt(1.248) / (1 - .2j)
    for mu, rate in zip(modes, actual):
        diagonal = -1 + 1j*(1.4 - .02*mu**2)
        coupling = 1j*pump**2
        matrix = [[diagonal, coupling], [coupling.conjugate(), diagonal.conjugate()]]
        assert rate == pytest.approx(np.linalg.eigvals(matrix).real.max(), abs=1e-12)
    assert modes[actual.argmax()] == 8
    assert actual.max() == pytest.approx(.1939849245279439, abs=1e-12)


def test_strong_pump_does_not_mask_errors_in_weak_sidebands():
    from pycme import CME, kerr_direct, rhs

    mu = np.arange(-8, 9)
    model = CME(mu=mu, omega0=100, d1=1, kappa0=0, kappa_ex=0, g0=1)
    a = np.zeros(mu.size, complex)
    a[8] = 1 + .25j
    a[0] = 1e-11j
    a[-1] = 2e-11
    reference = kerr_direct(mu, a)
    computed = rhs(0, a, model, nonlinear="fft-split") / 1j
    assert max(abs(computed-reference)) <= 1e-12*max(1, max(abs(reference)))
    assert np.linalg.norm(computed-reference) < 1e-11*np.linalg.norm(reference)
    side = mu != 0
    assert np.linalg.norm((computed-reference)[side]) <= 1e-11*np.linalg.norm(reference[side])


@pytest.mark.parametrize("lo,hi", [(-2, 1), (-3, 5), (0, 5), (-4, 0), (0, 0)])
def test_split_includes_all_cubic_terms_without_wrapping(lo, hi):
    from pycme import CME, kerr_direct, rhs

    mu = np.arange(lo, hi+1)
    model = CME(mu=mu, omega0=100, d1=1, kappa0=0, kappa_ex=0, g0=1)
    rng = np.random.default_rng(1729)
    a = rng.normal(size=len(mu)) + 1j*rng.normal(size=len(mu))
    for state in (a, np.zeros_like(a), np.eye(len(a))[0], np.eye(len(a))[-1]):
        expected = kerr_direct(mu, state)
        actual = rhs(0, state, model, nonlinear="fft-split") / 1j
        assert max(abs(actual-expected)) <= 1e-12*max(1, max(abs(expected)))
        if np.any(expected):
            assert np.linalg.norm(actual-expected) <= 1e-11*np.linalg.norm(expected)
    a[mu != 0] = 0
    assert not np.any(rhs(0, a, model, nonlinear="fft-split")[mu != 0])


def test_si_scales_recover_cw_and_pair_growth_on_either_side_of_threshold():
    from pycme.instability import godey, gain, pair_slope

    for rho, expected_mu, grows in ((.98, 7, False), (1.0001, 7, False),
                                    (1.0003, 7, True), (1.02, 7, True), (1.2, 8, True)):
        for linewidth in (2*np.pi*200e6, 2*np.pi*50e6):
            p = godey(rho=rho, kappa=linewidth)
            m = p.model
            assert abs(m.drive)**2 * 8*m.g0/linewidth**3 == pytest.approx(rho*(1+(rho-1)**2))
            assert m.detuning*2/linewidth == pytest.approx(1.)
            assert m.dint[-1]*2/linewidth == pytest.approx(.02*m.mu[-1]**2)
            assert np.linalg.norm(p.initial[m.pump_index])**2 * 2*m.g0/linewidth == pytest.approx(rho)
            result = p.run()
            assert result.status == "completed"
            mu = m.mu[m.mu > 0][np.argmax(abs(p.initial[m.mu > 0]))]
            assert mu == expected_mu
            measured = pair_slope(p, result, mu)
            assert measured == pytest.approx(gain(mu, alpha=1, beta=-.04, rho=rho), abs=1e-6)
            assert (measured > 0) == grows


@pytest.mark.parametrize("algorithm,crossing", [("PCG64-normal-pairs-v1", 51.),
                                                ("PCG64-center-out-v2", 49.)])
def test_noise_project_reopens_with_its_protocol_and_measured_lines(tmp_path, algorithm, crossing):
    from pycme.archive import load_result, save_result
    import h5py
    from pycme.instability import godey, dominant_pairs, first_sidebands

    p = godey(noise=True, algorithm=algorithm)
    path = tmp_path / "小噪声.h5"
    save_result(path, p, p.run())
    replay, result = load_result(path)
    assert result.status == "completed"
    np.testing.assert_array_equal(result.time, p.time_s)
    with h5py.File(path, "r") as f:
        assert f.attrs["fft_length"] >= 193 and f.attrs["fft_norm"] == "backward"
    when, modes = first_sidebands(replay, result)
    assert when == pytest.approx(crossing, abs=1e-13) and modes == (-8, 8)
    assert replay.perturbation.algorithm == algorithm
    assert replay.preset == "E01-noise-v1"
    assert replay.perturbation.seed == 42
    assert dominant_pairs(replay.model, result.amplitudes[-1]) == (8, 16, 24)
    one_sided = result.amplitudes[-1].copy()
    one_sided[replay.model.mu < 0] = 0
    assert dominant_pairs(replay.model, one_sided) == ()
    assert dominant_pairs(replay.model, np.zeros_like(replay.initial)) == ()


@pytest.mark.parametrize("invalid", [np.inf, True, np.array([8+2j]), np.ma.masked])
def test_invalid_gain_inputs_are_not_printed_as_physical_rates(invalid):
    from pycme.instability import gain, godey

    with pytest.raises(ValueError):
        gain(invalid, alpha=1, beta=-.04, rho=1.2)
    with pytest.raises(ValueError):
        godey(noise="False")
