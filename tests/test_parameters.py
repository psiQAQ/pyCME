"""A device defines one normalized initial value problem at the start of its ramp."""

import json

import numpy as np
import pytest
from scipy.constants import hbar

from pycme import CME, Project, Scan, Dispersion, configure_modes, dispersion_curve
from pycme.normalized import scales


def device():
    from examples.fixed_power import make_project

    q = make_project()
    full = np.arange(-50, 51)
    curve = Dispersion(full, 12e6*full**2, metadata={"omega0_hz":193.5e12, "d1_hz":1e11})
    return configure_modes(q, curve=curve, modes=33)


def test_one_way_projection_keeps_exact_fields_and_uses_the_initial_pump_frequency():
    from pycme.normalized import from_device

    p = device()
    original = p.to_json()
    q = from_device(p)
    assert q.normalized and not q.physical and not q.calibrated
    assert p.to_json() == original and not p.normalized
    with pytest.raises(ValueError, match="device"):
        from_device(q)
    assert not q.same_calculation(p)
    rate, factor = scales(q.model)
    np.testing.assert_array_equal(p.initial, q.initial)
    np.testing.assert_array_equal(q.initial_full, p.initial_full)
    assert q.perturbation == p.perturbation
    u = dispersion_curve(q)
    assert u.normalized and u.values[51] == pytest.approx(.12)
    assert u.active_window == (-16,16) and u.mu.size == 101
    assert "omega0_hz" not in u.to_dict()
    assert q.postprocess_eta == .5
    np.testing.assert_allclose(rate*q.time_s, np.linspace(0,160,641))
    assert q.solver["step"]*rate == pytest.approx(.005)
    for T, alpha in ((0,-2), (30,.55), (60,3.1), (140,3.1)):
        t = T/rate
        assert p.detuning_at(t)/rate == pytest.approx(alpha)
        assert q.detuning_at(t)/rate == pytest.approx(alpha)
        flux = q.power_at(t)/(hbar*(q.model.omega0-alpha*rate))
        x = q.model.kappa_ex[16]*flux*factor**2/rate**2
        assert x == pytest.approx(2.999996899228, abs=3e-12)
    assert p.power_at(p.time_s[-1]) == p.model.power
    assert q.power_at(q.time_s[-1]) < q.model.power
    assert Project.from_json(q.to_json()).same_calculation(q)
    edited = configure_modes(q, curve=Dispersion(u.mu, u.values*1.25, True))
    assert dispersion_curve(edited).values[51] == pytest.approx(.15)
    assert dispersion_curve(p).values[51] == 12e6
    assert p.to_json() == original


def test_nonuniform_losses_are_not_replaced_by_critical_coupling():
    from pycme.normalized import from_device
    from pycme.observables import relative_output

    table = ("mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv\n"
             "-1,1,1,2\n0,0,2,1\n1,2,3,1\n2,4,1,4")
    m = CME(mode_table_csv=table, omega0=1e4, d1=600, g0=.015, power=2e-30, phase=.6)
    p = Project(m, [1,2,3,4j], [0,.1,.2], method="RK4", step=.01)
    q = from_device(configure_modes(p, modes=3))
    assert q.postprocess_eta is None
    with pytest.raises(ValueError, match="uniform"):
        relative_output(q, q.initial, .5)
    np.testing.assert_array_equal(q.model.kappa0, [1,2,3])
    np.testing.assert_array_equal(q.model.kappa_ex, [2,1,1])
    np.testing.assert_array_equal(q.run().amplitudes, configure_modes(p, modes=3).run().amplitudes)
    np.testing.assert_array_equal(dispersion_curve(q).values, np.array([1,0,2,4])/1.5)
    with pytest.raises(ValueError, match="g0"):
        from_device(Project(CME(mu=[0], omega0=1, d1=1, kappa0=1, kappa_ex=0), [0], [0,1]))


def test_physical_and_dimensionless_parameter_files_are_mutually_exclusive(tmp_path):
    from pycme.parameters import load_parameters, save_parameters
    from pycme.normalized import from_device

    p = device()
    for case in (p, from_device(p)):
        path = tmp_path/f"测试 参数 {case.normalized}.json"
        save_parameters(case, path)
        q = load_parameters(path, normalized=case.normalized)
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        assert data["format"] == "pycme-parameters"
        with pytest.raises(ValueError, match="representation"):
            load_parameters(path, normalized=not case.normalized)
        with pytest.raises(ValueError, match="parameters"):
            Project.load(path)
        with pytest.raises(FileExistsError):
            save_parameters(case, path)
        if not case.normalized:
            assert q.to_json() == p.to_json()
            continue
        assert data["representation"] == "dimensionless"
        assert not any(k in text for k in ("omega0", "model_si", "power_w", "dint_hz", "time_s"))
        n = data["input"]
        rows = n["pumps"][0]["nodes"]
        assert rows[0]["detuning"] == pytest.approx(-2.)
        assert rows[0]["power"] == pytest.approx(2.999996899228)
        assert rows[-1]["time"] == pytest.approx(160.)
        assert n["solver"]["step"] == pytest.approx(.005)
        assert rows[-1]["detuning"] == pytest.approx(3.1)
        assert q.postprocess_eta == case.postprocess_eta
        assert q.perturbation.seed == 42 and q.perturbation.algorithm == case.perturbation.algorithm
        np.testing.assert_array_equal(q.initial_full*scales(q.model)[1],
                                      case.initial_full*scales(case.model)[1])
        np.testing.assert_array_equal(q.model.mu, case.model.mu)
        np.testing.assert_allclose(q.model.dint/scales(q.model)[0], case.model.dint/scales(case.model)[0])
        assert dispersion_curve(q).to_dict() == dispersion_curve(case).to_dict()
        assert Project.from_json(q.to_json()).to_json() == q.to_json()
        assert q.with_noise(seed=44, rms=.1).perturbation.seed == 44
        n["initial"]["real"][38] += 1e-3
        path.write_text(json.dumps(data), encoding="utf8")
        with pytest.raises(ValueError, match="perturbation"):
            load_parameters(path, normalized=True)


def test_dimensionless_exchange_matches_across_loss_and_polynomial_profiles(tmp_path):
    from pycme.parameters import save_parameters, load_parameters
    from pycme.normalized import from_device

    model = CME(mu=[-1,0,1], omega0=100., d1=1., kappa0=[1,1.5,1], kappa_ex=[.5,1.,.5],
                d2=.01, d3=.002, d4=-.0003, d5=.0001, detuning=-2., power=2e-32, g0=.3, phase=.6)
    p = Project(model, [1j,.5,.2], np.linspace(0.,1.,10),
                scan=Scan(start_s=.1, stop_s=.8, end_rad_s=2.), rtol=1e-12, atol=1e-13)
    q = from_device(p)
    path = tmp_path/"normalized.json"
    save_parameters(q, path)
    r = load_parameters(path, normalized=True)
    np.testing.assert_allclose(r.model.kappa_ex/2, model.kappa_ex/2.5)
    assert r.model.phase == model.phase
    np.testing.assert_allclose(r.model.dint, model.dint/1.25, rtol=1e-14)
    assert r.solver["atol"] == pytest.approx(p.solver["atol"]*scales(p.model)[1], abs=1e-25)
    np.testing.assert_allclose(r.run().amplitudes, q.run().amplitudes*scales(q.model)[1],
                               rtol=1e-11, atol=1e-12)


def test_table_export_preserves_each_loss_and_original_normalized_offsets(tmp_path):
    from pycme import load_parameters, save_parameters
    from pycme.herr import herr_rk4
    from pycme.normalized import from_device

    path = tmp_path/"E02.parameters.json"
    p = from_device(herr_rk4())
    save_parameters(p, path)
    q = load_parameters(path, normalized=True)
    assert q.preset == "E02-rk4-v1"
    assert q.modal_data.source == "table"
    np.testing.assert_array_equal(dispersion_curve(p).values, dispersion_curve(q).values)
    assert q.postprocess_eta == .5
    data = json.loads(path.read_text(encoding="utf8"))
    for bad in ({"X":-1}, {"source":"unknown"}, {"coefficients":[1,2,3,4]},
                {"losses":dict(data["input"]["losses"], intrinsic=[.4]*101)}):
        invalid = dict(data, input=dict(data["input"], **bad))
        path.write_text(json.dumps(invalid), encoding="utf8")
        with pytest.raises(ValueError):
            load_parameters(path, normalized=True)


def test_equivalent_coordinates_do_not_change_cuda_stage_drives(tmp_path):
    from pycme import load_parameters, save_parameters
    from pycme.cuda_plan import schedule
    from pycme.normalized import from_device

    path = tmp_path/"短程.parameters.json"
    p = Project(CME(mu=np.arange(-3,4), omega0=10, d1=1, g0=.1, kappa0=.75,
                    kappa_ex=1.25, power=2*hbar, phase=.6), np.zeros(7), [0,.1,.2,.3],
                scan=Scan(start_s=.01, stop_s=.24, end_rad_s=5.), method="RK4", step=.01)
    q = from_device(p)
    save_parameters(q, path)
    r = load_parameters(path, normalized=True)
    fixed_p, fixed_x = schedule(p), schedule(q)
    for i in (2, 5, 8):
        np.testing.assert_array_equal(fixed_x[:, i], fixed_p[:, i])
        drives = fixed_x[:, i+1]+1j*fixed_x[:, i+2]
        np.testing.assert_array_equal(drives, drives[0])
        np.testing.assert_allclose(drives, q.model.drive, rtol=1e-15)
        assert fixed_p[-1, i+1]/fixed_p[0, i+1] == pytest.approx(np.sqrt(2))
    np.testing.assert_allclose(schedule(r)[:, 3::3], fixed_x[:, 3::3]*np.sqrt(.1), rtol=2e-15)
    np.testing.assert_allclose(schedule(r)[:, 4::3], fixed_x[:, 4::3]*np.sqrt(.1), rtol=2e-15)


@pytest.mark.parametrize("noise", [True, False])
def test_existing_calibration_api_rescales_the_full_initial_without_drawing_again(noise):
    from pycme.device import calibrate
    from pycme.normalized import normalized_project

    p = normalized_project()
    if not noise:
        p = Project(p.model, p.initial, p.time_s, normalized=True, scan=p.scan, **p.solver)
    q = configure_modes(p, modes=33)
    r = calibrate(q, omega0=1.2e15, d1=6e11, g0=4.9, kappa0=5e8, kappa_ex=2e8)
    replay = configure_modes(Project.from_json(r.to_json()), modes=97)
    assert replay.calibrated and (replay.perturbation is not None) == noise
    ratio = scales(p.model)[1]/scales(r.model)[1]
    np.testing.assert_array_equal(replay.initial, p.initial*ratio)


def test_conversion_does_not_recompute_inner_offsets_on_crop_or_outer_edits():
    from pycme.normalized import from_device

    p = from_device(configure_modes(device(), modes=97))
    original = dispersion_curve(p)
    u = original.values.copy()
    u[abs(original.mu) > 48] += .001
    changed = configure_modes(p, curve=Dispersion(original.mu, u, normalized=True))
    assert changed.same_calculation(p)
    restored = Project.from_json(configure_modes(changed, modes=7).to_json())
    assert configure_modes(restored, modes=97).same_calculation(p)
    wide = configure_modes(restored, modes=101)
    np.testing.assert_array_equal(wide.model.dint[2:-2], 12e6*np.arange(-48,49)**2*2*np.pi)
    assert configure_modes(wide, modes=97).same_calculation(p)


def test_exchange_does_not_assume_a_physical_fsr_for_normalized_inputs(tmp_path):
    from pycme import load_parameters, save_parameters
    from pycme.normalized import from_device

    m = CME(mu=[-1,0,1], omega0=1e12, d1=3e8, d2=4e8, kappa0=1., kappa_ex=1., g0=1.)
    q = from_device(Project(m, [0,0,0], [0,.1]))
    path = tmp_path/"large-q.json"
    save_parameters(q, path)
    np.testing.assert_array_equal(load_parameters(path, normalized=True).model.dint, m.dint)
