import numpy as np
import pytest


def test_herr_rk4_preserves_ramp_initial_field_and_reference_protocol():
    from pycme import Project, cuda
    from pycme.herr import herr, herr_rk4

    reference = herr(seed=43)
    assert dict(reference.solver) == dict(method="DOP853", nonlinear="fft-split",
                                          rtol=1e-9, atol=1e-10)
    with pytest.raises(ValueError, match="requires RK4"):
        cuda.validate(reference)
    fixed = herr_rk4(seed=43, normalized_step=.0025)
    assert fixed.preset == "E02-rk4-v1"
    assert fixed.solver["method"] == "RK4" and fixed.solver["nonlinear"] == "fft-split"
    assert fixed.solver["step"] * reference.model.kappa[50] / 2 == pytest.approx(.0025)
    cuda.validate(fixed)
    assert fixed.scan == reference.scan and fixed.perturbation == reference.perturbation
    np.testing.assert_array_equal(fixed.initial, reference.initial)
    np.testing.assert_array_equal(fixed.time_s, reference.time_s)
    assert Project.from_json(fixed.to_json()).to_json() == fixed.to_json()
    assert fixed.model.mode_table_csv == reference.model.mode_table_csv
    with pytest.raises(ValueError, match="linearly unstable"):
        herr_rk4(normalized_step=.1)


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
    from benchmarks.herr_rk4 import plateaus
    from pycme.literature import example, reading

    p = example("E02-ramp-v1")
    result = p.run()
    assert result.status == "completed", result.message
    frame = reading(p, result, index=720)
    assert "23.75" in frame and "归一化平均强度" in frame
    assert reading(p, result, index=480) != frame
    windows = plateaus(p, result.amplitudes)
    assert [w["T"] for w in windows] == list(range(120, 241, 12))
    a = result.amplitudes[764:769]
    mean = np.sum(abs(a)**2, axis=1)*2*p.model.g0/p.model.kappa[50]
    assert windows[6]["intensity"] == pytest.approx(np.median(mean))
    with pytest.raises(ValueError, match="1001"):
        plateaus(p, result.amplitudes[:-1])


def test_power_steps_do_not_select_for_peak_agreement():
    from benchmarks.herr_rk4 import intervals, summarize

    windows = [
        dict(T=120, intensity=2.5, power=85., span=.04, peaks=[5, 5]),
        dict(T=132, intensity=2., power=68., span=.01, peaks=[4, 4]),
        dict(T=144, intensity=1.5, power=51., span=.01, peaks=[4, 4]),
        dict(T=156, intensity=1., power=34., span=.01, peaks=[2, 3]),
        dict(T=168, intensity=.5, power=17., span=.2, peaks=[1, 1]),
    ]
    cases = intervals(windows)
    assert [d["drop"] for d in cases] == [True, True, True, None]
    assert [d["lost"] for d in cases] == [1, 0, None, None]
    assert cases[0]["delta_w"] == -17.
    assert cases[0]["delta_i"] == pytest.approx(-.5)
    assert intervals(windows, threshold=.30)[0]["drop"] is False
    study = summarize([dict(windows=windows)])
    assert study["nonflat"] == 1 and study["trajectories_with_loss"] == 1
    assert study["drops"] == dict(fewer=1, same=1, more=0, unresolved=1)
    assert summarize([dict(windows=windows)], threshold=.30)["other"]["fewer"] == 1
    windows[1]["peaks"] = [0, 0]
    counts = summarize([dict(windows=windows)])
    assert counts["drops_with_zero"] == 2
    assert counts["drops"]["more"] == 1


def test_power_drop_heights_separate_sweep_intervals_and_count_changes():
    from benchmarks.herr_rk4 import drop_heights

    def trace(middle, peaks):
        return dict(windows=[
            dict(T=192, intensity=3., power=90., span=.01, peaks=[4, 4]),
            dict(T=204, intensity=2., power=middle, span=.01, peaks=peaks),
            dict(T=216, intensity=1., power=30., span=.01, peaks=[2, 2]),
        ])

    rows = drop_heights([trace(70., [3, 3]), trace(60., [3, 3]),
                         trace(50., [2, 2]), trace(55., [2, 3])])
    assert rows == [
        dict(start=192, end=204, lost=1, count=2, median_drop_w=25.),
        dict(start=192, end=204, lost=2, count=1, median_drop_w=40.),
        dict(start=204, end=216, lost=0, count=1, median_drop_w=20.),
        dict(start=204, end=216, lost=1, count=2, median_drop_w=35.),
    ]


def test_rk4_steps_converge_before_the_nonlinear_sweep():
    from benchmarks.herr_rk4 import errors
    from pycme import Project, Scan
    from pycme.herr import herr_rk4

    p = herr_rk4()
    times = p.time_s[:41]
    scan = Scan(start_s=0., stop_s=times[-1], end_rad_s=p.detuning_at(times[-1]))

    def short(**solver):
        run = Project(p.model, p.initial, times, scan=scan, nonlinear="fft-split", **solver).run()
        assert run.status == "completed"
        return run.amplitudes

    reference = short(rtol=1e-13, atol=1e-15)
    previous = None
    for h in (.01, .005, .0025):
        a = short(method="RK4", step=h*2/p.model.kappa[50])
        current = errors(a, reference)["short"]
        if h == .005:
            assert current < 1e-6
        if previous is not None:
            assert 3.5 <= np.log2(previous/current) <= 4.5
        previous = current
    assert current < 1e-6


def test_distinct_rk4_example_explains_its_backend_and_follows_actual_data():
    from pycme.literature import example, reading, references
    from pycme.solve import Trajectory

    p = example("E02-rk4-v1")
    assert p.preset == "E02-rk4-v1" and p.solver["method"] == "RK4"
    assert p.solver["step"] * p.model.kappa[50]/2 == pytest.approx(.005)
    assert all(word in reading(p) for word in ("CPU", "GPU", "RK4"))
    assert "RK4" in references(p.preset)[2]
    assert references(p.preset)[:2] == references("E02-ramp-v1")[:2]
    states = np.zeros((2, 101), complex)
    states[0, 50] = states[1, 50] = 1
    states[1, 53] = 1
    result = Trajectory(p.time_s[:2], states, "completed")
    assert "半高峰区 0" in reading(p, result, 0)
    assert "半高峰区 3" in reading(p, result, 1)
