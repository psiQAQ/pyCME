"""Independent slow-time signals and rotating modal fields."""
import numpy as np
import pytest

from pycme.oscillations import oscillation, slow_spectrum


def test_resolve_fundamental_with_a_stronger_second_harmonic():
    time = np.arange(2000)*.01
    trace = 7 + np.cos(2*np.pi*time) + 2*np.cos(4*np.pi*time)
    frequency, amplitude = slow_spectrum(time, trace)
    assert frequency[amplitude.argmax()] == pytest.approx(2)
    assert max(amplitude) == pytest.approx(2, abs=.001)
    reading = oscillation(time, trace)
    assert reading.period == pytest.approx(1, abs=.001)
    assert reading.cycles >= 17
    assert reading.jitter < .001


def test_unresolved_and_decaying_signals_are_not_persistent():
    t = np.arange(400)*.01
    for trace in (np.ones_like(t), 1+1e-10*np.cos(100*t),
                  2+np.exp(-2*t)*np.sin(60*t), 3+np.sin(110*t), 2+np.sin(2*t)):
        assert oscillation(t, trace).period is None
    missing = np.delete(t, 83)
    assert oscillation(missing, np.sin(13*missing)).reason == "sampling"
    with pytest.raises(ValueError, match="uniform"):
        slow_spectrum(missing, np.sin(13*missing))


def test_power_phase_is_referenced_to_the_same_frequency_not_optical_phase():
    from pycme.oscillations import band_phase
    time = np.arange(2001)*.01
    a = 3+np.cos(2*np.pi*2.3*time-.1)
    b = 7+2*np.cos(2*np.pi*2.3*time+.35)
    angle, correlation = band_phase(time, a, b, 2.3)
    assert angle == pytest.approx(.45, abs=1e-6)
    assert correlation == pytest.approx(np.cos(.45), abs=.001)
    assert band_phase(time, a, b*0, 2.3) == (None, None)
    assert band_phase(time, a, b, 7.2)[0] is None


@pytest.mark.parametrize("speed", [-.74, .52])
def test_rotating_pulse_crosses_the_origin_without_an_artificial_jump(speed):
    from pycme.oscillations import track_rotation
    t = np.arange(100)*.5
    angle = 2.8+speed*t
    mu = np.arange(-10, 11)
    field = np.exp(-.1*mu**2-1j*np.outer(angle, mu))
    rotation = track_rotation(t, field, angle % (2*np.pi))
    assert rotation.speed == pytest.approx(speed, abs=1e-12)
    assert rotation.peak_speed == pytest.approx(speed, abs=1e-12)
    assert rotation.residual < 1e-12
    np.testing.assert_allclose(rotation.angle, angle, atol=1e-12)
    field[:, mu % 2 == 1] = 0
    assert track_rotation(t, field, angle).speed is None
    field[:] = 0
    assert track_rotation(t, field, angle).speed is None


def test_a_window_ending_during_the_last_descent_keeps_the_full_cycles():
    # The last crest has only ~30% two-sided prominence at the right edge.
    t = np.arange(-25, 1046)*.01
    y = 1+.3*np.sin(2*np.pi*t)
    for n in (1068, 1069, 1071):
        assert oscillation(t[:n], y[:n]).period == pytest.approx(1.)
    y[t > 9.] = 1.
    assert oscillation(t, y).reason == "transient"
