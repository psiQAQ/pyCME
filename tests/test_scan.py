import json

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME, Project, Scan, rhs, solve


@pytest.mark.parametrize("controls", [{}, {"method":"RK4", "step": .001}])
def test_linear_scan_matches_the_integrated_phase_and_retains_a_constant_hold(controls):
    m = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
    times = np.array([0, .25, .5, .75, 1, 1.25])
    initial = 1+.5j
    scan = Scan(start_s=0, stop_s=1, end_rad_s=3)
    result = solve(m, [initial], times, scan=scan, **controls)
    phase = times + times**2
    phase[-1] = 2 + 3*.25
    reference = initial * np.exp(-times-1j*phase)
    assert result.status == "completed"
    error = np.max(np.abs(result.amplitudes[:,0] - reference))
    print(controls, "scan absolute error", error)
    assert error <= 1e-8


def test_scan_updates_pump_photon_energy_without_changing_watts_or_phase():
    m = CME(mu=[0], omega0=100, d1=10, kappa0=0, kappa_ex=4, detuning=1,
            power=3*hbar, phase=.7)
    scan = Scan(start_s=.2, stop_s=.8, end_rad_s=5)
    for time, delta in [(0, 1), (.5, 3), (.8, 5), (1, 5)]:
        predicted = 2*np.sqrt(3/(100-delta))*np.exp(.7j)
        assert rhs(time, [0], m, scan=scan)[0] == pytest.approx(predicted, rel=1e-13)
        assert rhs(time, [1], m, scan=scan)[0] == pytest.approx(predicted-2-1j*delta)


def test_unobserved_ramp_corners_and_json_replay_are_exactly_aligned():
    m = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
    times = [0, .4, .8, 1]
    scan = Scan(start_s=.25, stop_s=.75, end_rad_s=3)
    p = Project(m, [1], times, scan=scan)
    replay = Project.from_json(p.to_json())
    assert replay.scan == scan
    result = replay.run()
    phase = [.0, .4 + 2*.15**2, 1.4, 2.]
    np.testing.assert_allclose(result.amplitudes[:,0],
                               np.exp(-np.array(times)-1j*np.array(phase)), rtol=0, atol=1e-8)
    np.testing.assert_array_equal(result.time, times)
    np.testing.assert_allclose(replay.detuning_at(.8), 3)
    np.testing.assert_array_equal(result.amplitudes, p.run().amplitudes)


@pytest.mark.parametrize("start,stop,end", [(0,0,2),(-1,1,2),(0,2,2),(0,1,100),(0,1,80)])
def test_invalid_ramp_domain_and_unstable_final_detuning(start, stop, end):
    m = CME(mu=[0], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
    with pytest.raises(ValueError):
        Project(m, [1], [0,1], scan=Scan(start_s=start,stop_s=stop,end_rad_s=end),
                method="RK4", step=.1)


def test_export_axes_follow_the_scan_instead_of_freezing_the_pump(tmp_path):
    import csv
    import h5py
    from pycme.archive import save_result, load_result, export_spectrum

    m = CME(mu=[0,1], omega0=100, d1=10, kappa0=2, kappa_ex=0, detuning=1)
    p = Project(m, [1,0], [0,.5,1,1.2], scan=Scan(start_s=0, stop_s=1, end_rad_s=3))
    path = tmp_path / "scan.h5"
    save_result(path, p, p.run())
    with h5py.File(path) as f:
        np.testing.assert_array_equal(f["reference_omega"], [[99,109],[98,108],[97,107],[97,107]])
    restored, result = load_result(path)
    export_spectrum(tmp_path / "scan.csv", restored, result, index=1)
    with (tmp_path / "scan.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert float(rows[0]["reference_rad_s"]) == 98
    assert float(rows[1]["cold_rad_s"]) == 110
    assert rows[1]["phase_rad"] == ""


def test_inverse_drive_conversion_uses_the_current_pump_frequency():
    m = CME(mu=[0], omega0=100, d1=10, kappa0=0, kappa_ex=4, detuning=1,
            power=3*hbar, phase=.7)
    scan = Scan(start_s=0, stop_s=1, end_rad_s=5)
    for t in [0, .25, .75, 1]:
        drive = rhs(t, [0], m, scan=scan)[0]
        assert m.pump_power(drive, detuning=scan.at(t, 1)) == pytest.approx(m.power, rel=1e-13, abs=0)


@pytest.mark.parametrize("detuning", [100, 101, np.nan, [1, 2], True])
def test_scalar_spectral_quantities_require_one_physical_pump_frequency(detuning):
    from pycme import spectrum, through_port

    m = CME(mu=[0], omega0=100, d1=10, kappa0=0, kappa_ex=4)
    for function in (spectrum, through_port):
        with pytest.raises(ValueError, match="detuning"):
            function(m, [1], detuning=detuning)


def test_preflight_checks_the_actual_ramp_intervals_even_if_they_are_not_outputs():
    m = CME(mu=[0], omega0=100, d1=1, kappa0=0, kappa_ex=0, detuning=3)
    scan = Scan(start_s=.25, stop_s=.75, end_rad_s=3.5)
    outputs = solve(m, [1], [0,1], scan=scan, method="RK4", step=1)
    explicit = solve(m, [1], [0,.25,.75,1], scan=scan, method="RK4", step=1)
    assert outputs.status == explicit.status == "completed"
    assert outputs.max_step == .5 and outputs.steps == 3
    np.testing.assert_array_equal(outputs.amplitudes[-1], explicit.amplitudes[-1])
