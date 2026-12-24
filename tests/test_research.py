import numpy as np
import pytest


def test_distribution_includes_tail_and_zeros_and_keeps_an_explicit_denominator():
    from pycme.research import distribution

    d = distribution([0, 1, 1, 5, 13])
    assert d.samples == 5 and d.mode == (1,)
    assert d.counts[0] == 1 and d.counts[13] == 1
    assert d.cdf[1] == pytest.approx(.6)
    assert d.distance == pytest.approx(.582)
    assert d.interval[0] < .4 < d.interval[1]
    assert distribution([]) is None
    with pytest.raises(ValueError):
        distribution([-1])


def test_candidate_never_requires_a_paper_coordinate_and_checks_sampling():
    from pycme.research import diagnose
    from pycme.jaramillo import prepare

    m = prepare().model
    arm = np.exp(-.5*(m.mu/10)**2).astype(complex)
    t = np.linspace(0, .35e-6, 141)
    cw = np.zeros_like(arm)
    cw[256] = 1
    periodic = arm*(m.mu % 13 == 0)
    flat = np.ones_like(t)
    assert diagnose(m, t, flat, cw).candidate == "CW"
    assert diagnose(m, t, flat, periodic).candidate == "SMI"
    one = diagnose(m, t, flat, arm)
    assert one.candidate == "SCS"
    assert one.width_s > 0 and one.bandwidth_hz > 0
    energy = 1+.3*np.sin(np.arange(len(t))*2*np.pi/10)
    assert diagnose(m, t, energy, arm).candidate == "UCS"
    assert diagnose(m, t, np.linspace(1, 2, len(t)), arm).candidate == "?"
    assert diagnose(m, t, np.ones_like(t)*0, cw*0).candidate == "?"
    assert diagnose(m, t[:20], energy[:20], arm).candidate == "?"
    assert diagnose(m, t, energy, arm, recommend=False).candidate is None
