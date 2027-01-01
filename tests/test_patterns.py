"""Qi Fig. 5 preparations, circular observations and seed-paired comparisons."""

import numpy as np
import pytest

from pycme import Project
from pycme.normalized import scales


@pytest.mark.parametrize("case,alpha,f,end,modes,step", [
    ("roll", 1., 1.15, 160., 257, .005), ("free", 1., 1.15, 160., 257, .005),
    ("train", 4.4, 2.3, 80., 385, .0025), ("cw", 4.4, 2.3, 80., 257, .005),
])
def test_qi_projects_keep_published_scales_and_replay_exact_fields(case, alpha, f, end, modes, step):
    from pycme.patterns import PRESETS, example

    key = f"E10-{case}-v1"
    assert len(PRESETS[key]) == 2 and all(PRESETS[key])
    p = example(key)
    assert p.preset == key and p.normalized and not p.physical and p.scan is None
    assert p.same_calculation(Project.from_json(p.to_json()))
    m = p.model
    rate, factor = scales(m)
    mu = np.arange(modes) - modes//2
    np.testing.assert_array_equal(m.mu, mu)
    np.testing.assert_allclose(m.linear/rate, -1-1j*(alpha + (2*np.pi*mu/50)**2), rtol=1e-14)
    assert m.drive*factor/rate == pytest.approx(f, rel=1e-14)
    assert p.solver["step"]*rate == pytest.approx(step)
    np.testing.assert_allclose(p.time_s*rate, np.arange(end+1))


def test_qi_pair_uses_the_same_nonperiodic_noise_on_a_fixed_support():
    from pycme.patterns import qi

    p = qi("free", seed=43)
    q = qi("roll", seed=43, modes=385, step=.0025, end=320.)
    rate, factor = scales(p.model)
    assert q.time_s[-1]*rate == pytest.approx(320.)
    u = p.initial*factor
    assert not u[abs(p.model.mu) > 64].any()
    # Construct the draws by hand in order 0, +1, -1, …, +64, -64.
    order = np.array([0] + [sign*i for i in range(1, 65) for sign in (1, -1)])
    random = np.random.Generator(np.random.PCG64(43)).standard_normal((129, 2))
    noise = 1e-6*(random[:, 0]+1j*random[:, 1])/np.sqrt(2)
    np.testing.assert_allclose(u[128+order[1:]], noise[1:], rtol=1e-14)
    background = u[128]-noise[0]
    assert (1+1j*(1-abs(background)**2))*background == pytest.approx(1.15, abs=1e-14)
    expected = .01*(abs(p.model.mu) == 8)
    np.testing.assert_allclose((q.initial[64:-64]-p.initial)*factor, expected, atol=2e-17)


def test_pulse_train_is_a_periodic_projection_on_the_lower_branch():
    from pycme.patterns import qi

    p = qi("train")
    q = qi("cw")
    assert len(p.model.mu) == 257
    assert p.solver["step"]*scales(p.model)[0] == pytest.approx(.005)
    _, factor = scales(q.model)
    pulses = (p.initial-q.initial)*factor
    assert not pulses[p.model.mu % 8 != 0].any()
    # Independently integrate eight narrow sech pulses on the L=50 ring.
    x = np.arange(8192)*50/8192
    train = sum(np.sqrt(8.8)/np.cosh(np.sqrt(4.4)*(x-j*50/8)) for j in range(-4, 13))
    train = train*np.exp(1j*np.arccos(np.sqrt(8*4.4)/(np.pi*2.3)))
    projected = np.fft.fft(train)/len(train)
    np.testing.assert_allclose(pulses, projected[p.model.mu % len(train)], atol=2e-14)
    cw = qi("cw", rms=0.).initial[128]*factor
    assert 0 < abs(cw)**2 < 1
    assert (1+1j*(4.4-abs(cw)**2))*cw == pytest.approx(2.3, abs=1e-14)


def test_branch_inherits_the_last_physical_field_without_reseeding():
    from pycme.patterns import qi

    parent = qi("train", end=.01, sample=.005)
    result = parent.run()
    assert result.status == "completed"
    child = qi("train", initial=result.amplitudes[-1], alpha=4., f=2.39, seed=123)
    np.testing.assert_array_equal(child.initial, result.amplitudes[-1])
    rate, factor = scales(child.model)
    assert child.model.detuning/rate == pytest.approx(4.)
    assert child.model.drive*factor/rate == pytest.approx(2.39)
    with pytest.raises(ValueError):
        qi("roll", modes=127)
    with pytest.raises(ValueError):
        qi("roll", order=129)
    with pytest.raises(ValueError):
        qi("train", f=.1)
    with pytest.raises(ValueError):
        qi("free", initial=result.amplitudes[-1], modes=385, step=.0025)


@pytest.mark.parametrize("period", [1, 3, 8, 9, 10, 13])
def test_periodic_peaks_include_the_seam_and_use_physical_indices(period):
    from pycme.patterns import pattern_metrics

    mu = np.arange(-35, 29)
    state = (mu == 0) + .2*(abs(mu) == period) + .04*(abs(mu) == 2*period)
    for offset in (0., .1531):
        result = pattern_metrics(mu, state*np.exp(-1j*offset*mu), size=8192)
        assert result.spacing == result.peak_count == result.strongest_pair == period
        np.testing.assert_allclose(result.gaps, 1/period, atol=2/8192)
        assert sum(result.gaps) == pytest.approx(1.)
        assert result.harmonic_ratio == pytest.approx(.04)
        assert result.off_lattice == 0
        assert result.comb_fraction == pytest.approx(.0832/1.0832)


def test_spacing_is_independent_of_strongest_pair_and_requested_lattice():
    from pycme.patterns import pattern_metrics

    mu = np.arange(-20, 18)
    u = (mu == 0) + .15*(abs(mu) == 5) + .2*(abs(mu) == 10) + .001*(mu == 1)
    u[mu == -10] *= 2
    m = pattern_metrics(mu, u)
    assert (m.spacing, m.strongest_pair) == (5, 10)
    assert m.harmonic_ratio == pytest.approx(.2**2/.15**2)
    assert m.off_lattice == pytest.approx(1e-6/np.sum(u**2))
    other = pattern_metrics(mu, u, order=10)
    assert other.spacing == 5 and other.harmonic_ratio is None
    assert other.off_lattice == pytest.approx((2*.15**2+1e-6)/np.sum(u**2))
    # Neighbouring strong pairs do not establish a full one-FSR comb.
    mixed = pattern_metrics(mu, (mu == 0) + .1*(abs(mu) == 8) + .2*(abs(mu) == 9))
    assert mixed.spacing is None and mixed.strongest_pair == 9


def test_pattern_handles_empty_cw_and_unresolved_inputs_explicitly():
    from pycme.patterns import pattern_metrics

    mu = np.arange(-10, 8)
    for state in (np.zeros(len(mu)), (mu == 0)*1., (mu == 0) + 1e-9*(mu == 3)):
        m = pattern_metrics(mu, state)
        assert m.spacing is m.strongest_pair is m.harmonic_ratio is None
        assert m.peak_count == 0 and not m.gaps
    with pytest.raises(ValueError):
        pattern_metrics(mu, np.zeros(len(mu)), order=0)
    with pytest.raises(ValueError):
        pattern_metrics(mu, np.zeros(len(mu)), size=8)
    with pytest.raises(ValueError):
        pattern_metrics(mu, np.full(len(mu), np.nan))


def test_seed_pairs_keep_unresolved_runs_in_rates_and_transitions():
    from pycme.patterns import paired_statistics, wilson

    before = ["8", "8", "9", "10", "failed", "undetermined"]
    after = ["9", "8", "8", "8", "8", "failed"]
    result = paired_statistics(before, after)
    assert result["n"] == 6 and result["before"]["count"] == 2
    assert result["after"]["rate"] == pytest.approx(4/6)
    assert result["difference"] == pytest.approx(2/6)
    assert result["transitions"]["failed"]["8"] == 1
    assert result["transitions"]["undetermined"]["failed"] == 1
    assert sum(sum(row.values()) for row in result["transitions"].values()) == 6
    assert wilson(0, 10) == pytest.approx((0., .2775327998628892))
    assert wilson(10, 10) == pytest.approx((.7224672001371107, 1.))
    assert result["method"] == "paired-bootstrap"
    assert result == paired_statistics(before, after)
    # Every pair is a tie or a gain. Independent resampling could invent losses.
    paired = paired_statistics(["8", "8", "9", "9"], ["8", "8", "9", "8"])
    assert paired["interval"] == pytest.approx((0., .75))


def test_degenerate_pairs_have_a_conservative_interval_not_false_certainty():
    from pycme.patterns import paired_statistics, wilson

    equal = paired_statistics(["8", "9"]*32, ["8", "9"]*32)
    assert equal["method"] == "bonferroni-clopper-pearson"
    assert equal["difference"] == 0.
    low, high = equal["interval"]
    assert low < 0 < high and low == pytest.approx(-high)
    gains = paired_statistics(["9"]*64, ["8"]*64)
    assert gains["interval"][1] == 1. and 0 < gains["interval"][0] < 1.
    with pytest.raises(ValueError):
        paired_statistics(["8"], ["8", "9"])
    with pytest.raises(ValueError):
        paired_statistics(["8"], [None])
    with pytest.raises(ValueError):
        paired_statistics([], [])
    with pytest.raises(ValueError):
        wilson(4, 3)


@pytest.mark.parametrize("modes", [385, 513, 641])
def test_alternating_width_controls_can_be_prepared_and_continued(modes):
    from pycme import rhs
    from pycme.patterns import qi

    settings = dict(modes=modes, alpha=4., f=2.40, step=.00125, end=200., sample=.05)
    p = qi("alternating", **settings)
    rate, scale = scales(p.model)
    assert len(p.time_s) == 4001
    assert np.max(abs(rhs(0., p.initial, p.model)))*scale/rate < 1.e-11
    assert abs(p.initial[p.model.mu == 8][0])*scale > .01
    assert np.all(p.initial[p.model.mu % 8 != 0] == 0)
    kicked = qi("alternating", kick=1.e-6, **settings)
    np.testing.assert_allclose((kicked.initial-p.initial)*scale,
                               (p.model.mu == 4)*1.e-6, rtol=1.e-14)
    continued = qi("alternating", initial=kicked.initial, **settings)
    np.testing.assert_array_equal(continued.initial, kicked.initial)
