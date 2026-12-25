import csv
import json

import h5py
import numpy as np
import pytest
from scipy.constants import hbar
from scipy.integrate import solve_ivp

from pycme import CME, Project, Scan, through_port


def test_locked_project_roundtrips_without_changing_legacy_inputs():
    old = Project.load("examples/seven_modes.json")
    assert old.physical and not old.normalized and old.locks == ()
    assert old.to_dict()["version"] == 1
    p = Project(old.model, old.initial, old.time_s, normalized=True, calibrated=True,
                locks=["power", "detuning"], **old.solver)
    record = json.loads(p.to_json())
    assert record["version"] == 2
    assert record["model_si"] == old.to_dict()["model_si"]
    reopened = Project.from_json(p.to_json())
    assert reopened.normalized and reopened.physical and reopened.calibrated
    assert reopened.locks == ("detuning", "power")
    np.testing.assert_array_equal(old.run().amplitudes, reopened.run().amplitudes)


@pytest.mark.parametrize("method", ["RK4", "DOP853"])
def test_fixed_x_ramp_matches_dimensionless_single_mode_equation(method):
    # κ=2 and g0=1 make T=t and u=a. Halving the pump frequency doubles
    # X for fixed watts, while fixed X halves the input power.
    model = CME(mu=[0], kappa0=1, kappa_ex=1, d1=1, g0=1, omega0=10,
                power=10*hbar, phase=.3)
    scan = Scan(start_s=.1, stop_s=.6, end_rad_s=5.)
    times = np.linspace(0, .8, 17)
    times[12] = .6
    solver = {"step": .00025} if method == "RK4" else {}
    p = Project(model, [0], times, scan=scan, method=method, normalized=True,
                calibrated=True, nonlinear="direct", **solver)
    physical = Project(model, [0], times, scan=scan, method=method, nonlinear="direct", **solver)
    assert p.power_at(.8) / model.power == pytest.approx(.5)
    assert physical.power_at(.8) == model.power
    for project in (p, physical):
        def dimensionless(t, u):
            delta = min(5., max(0., 10*t - 1.))
            drive = 1. if project.normalized else np.sqrt(10/(10-delta))
            return (-1 - 1j*delta + 1j*abs(u)**2)*u + drive*np.exp(.3j)

        result = Project.from_json(project.to_json()).run()
        # Stop the independent integrator exactly at both derivative corners.
        expected = [0j]
        for section in (times[:3], times[2:13], times[12:]):
            reference = solve_ivp(dimensionless, (section[0], section[-1]), [expected[-1]],
                                  t_eval=section, method="DOP853", rtol=1e-13, atol=1e-15,
                                  max_step=.001)
            expected.extend(reference.y[0, 1:])
        assert result.status == "completed"
        np.testing.assert_allclose(result.amplitudes[:, 0], expected, rtol=1e-10, atol=1e-12)
    for d in (0., 2.5, 5.):
        np.testing.assert_allclose(through_port(p.model, [0], detuning=d), [np.exp(.3j)],
                                   rtol=1e-14)


def test_dimensionless_preset_has_reproducible_noise_and_a_single_equivalent_scale():
    from pycme.normalized import normalized_project

    p = normalized_project()
    m = p.model
    k = 2*np.pi*200e6
    assert not p.physical and p.normalized and not p.calibrated
    assert set(p.locks) == {"power", "detuning", "end_rad_s", "d2", "kappa0", "kappa_ex",
                            "start_s", "stop_s", "finish_s", "rms", "step"}
    assert len(p.time_s) == 641 and m.mu.tolist() == list(range(-48, 49))
    np.testing.assert_allclose(m.kappa, k)
    np.testing.assert_allclose(m.kappa_ex, k/2)
    np.testing.assert_allclose(m.dint*2/k, .12*m.mu**2)
    np.testing.assert_allclose(p.time_s*k/2, np.linspace(0., 160., 641))
    assert p.scan.stop_s*k/2 == pytest.approx(60)
    assert p.scan.end_rad_s*2/k == pytest.approx(3.1)
    assert p.solver["step"]*k/2 == pytest.approx(.005)
    assert p.perturbation.rms*np.sqrt(2*m.g0/k) == pytest.approx(1e-6)
    assert 2*m.detuning/k == pytest.approx(-2.)
    assert abs(2*m.drive/k*np.sqrt(2*m.g0/k))**2 == pytest.approx(3.)
    np.testing.assert_array_equal(p.initial, normalized_project().initial)
    assert Project.from_json(p.to_json()).to_json() == p.to_json()
    point = normalized_project(modes=8, end_alpha=None, finish=.2, samples=3, rms=0., x=0.)
    assert point.scan is None and "end_rad_s" not in point.locks
    assert point.model.mu.tolist() == list(range(-4, 4))
    np.testing.assert_array_equal(point.run().amplitudes, np.zeros((3, 8)))


def test_uncalibrated_hdf5_has_one_lossless_internal_field_and_dimensionless_axes(tmp_path):
    from pycme.archive import load_result, save_result
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, finish=.3, stop=.16, samples=13)
    result = p.run()
    path = tmp_path / "无量纲.h5"
    save_result(path, p, result)
    saved, replay = load_result(path)
    assert not saved.physical and saved.to_json() == p.to_json()
    np.testing.assert_array_equal(replay.amplitudes, result.amplitudes)
    np.testing.assert_array_equal(replay.time, result.time)
    assert (replay.min_step, replay.max_step) == (result.min_step, result.max_step)
    with h5py.File(path, "r+") as f:
        assert f.attrs["format_version"] == 2
        assert f.attrs["amplitude_to_u"] == pytest.approx(1e-4)
        assert f.attrs["time_to_T"] == pytest.approx(2*np.pi*1e8)
        assert "reference_omega" not in f and "cold_omega" not in f
        assert "min_step_s" not in f.attrs
        assert f["amplitudes"].attrs["units"] == "internal_field"
        np.testing.assert_array_equal(f["amplitudes"], result.amplitudes)
        np.testing.assert_allclose(f["time"], np.linspace(0., .3, 13))
        np.testing.assert_allclose(f["alpha"], -2+5.1*np.minimum(np.linspace(0., .3, 13)/.16, 1))
        np.testing.assert_allclose(f["dint_normalized"], .12*p.model.mu**2)
        f.attrs["amplitude_to_u"] = 1.
    with pytest.raises(ValueError, match="amplitude_to_u"):
        load_result(path)


def test_unscaled_cli_and_csv_export_only_normalized_observations(tmp_path, capsys):
    from pycme.__main__ import main
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, x=2.5, finish=.3, stop=.16, samples=13)
    source = tmp_path / "归一化.json"
    p.save(source)
    assert main(["run", str(source)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "completed"
    assert "time_s" not in output and "real" not in output
    np.testing.assert_allclose(output["T"], np.linspace(0., .3, 13))
    u = np.array(output["real_u"])+1j*np.array(output["imag_u"])
    np.testing.assert_allclose(u, p.run().amplitudes*1e-4, rtol=1e-14)
    table = tmp_path / "归一化.csv"
    assert main(["run", str(source), "--csv", str(table)]) == 0
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 7
    for row, value in zip(rows, u[-1], strict=True):
        assert not {"time_s", "reference_rad_s", "cold_rad_s", "photons"}.intersection(row)
        assert float(row["T"]) == pytest.approx(.3)
        assert float(row["alpha"]) == pytest.approx(3.1)
        assert float(row["X"]) == pytest.approx(2.5)
        assert float(row["intensity_u"]) == pytest.approx(abs(value)**2, rel=1e-14, abs=0.)
        assert complex(float(row["real_u"]), float(row["imag_u"])) == value


def test_calibrated_table_uses_pumped_mode_scales_and_rejects_conflicting_protocol(tmp_path):
    from pycme.archive import load_result, save_result
    from pycme.normalized import scales

    table = ("mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv\n"
             "-1,.03,.1,.2\n0,0,1,3\n1,.03,.3,.4\n")
    m = CME(mode_table_csv=table, omega0=30., d1=5., g0=.5, power=30*hbar)
    scan = Scan(start_s=0., stop_s=.01, end_rad_s=3.)
    p = Project(m, [0j]*3, [0., .01, .02], scan=scan, normalized=True, calibrated=True)
    assert p.model.mode_table_csv == table and scales(p.model) == (2., .5)
    assert p.power_at(.02)/m.power == pytest.approx(.9)
    path = tmp_path / "calibrated.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as f:
        assert f.attrs["pump_control"] == "fixed_X"
        assert f["time"].attrs["units"] == "s"
        assert f["amplitudes"].attrs["units"] == "sqrt(photon)"
        # A changed protocol is not interchangeable, even with the same
        # detuning schedule, SI units and initial state.
        changed = p.to_dict()
        changed.update(normalized=False, calibrated=False, locks=["detuning"])
        del f["project_json"]
        payload = json.dumps(changed).encode()
        f.create_dataset("project_json", data=np.frombuffer(payload, "u1")).attrs["units"] = "UTF-8"
    with pytest.raises(ValueError, match="pump_control"):
        load_result(path)


def test_legacy_si_batch_rejects_unscaled_jobs_before_creating_files(tmp_path):
    from pycme.ensemble import run_batch
    from pycme.normalized import normalized_project

    p = normalized_project(modes=7, end_alpha=None, finish=.1, samples=3)
    target = tmp_path / "batch"
    with pytest.raises(ValueError, match="physical"):
        run_batch(target, [p], window_s=1e-11)
    assert not target.exists()
