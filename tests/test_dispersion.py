"""Mode-resolved checks independent of the solver's FFT representation."""

import json
from math import tau

import numpy as np
import pytest

from pycme import CME, Project, rhs


def five(**kwargs):
    return CME(mu=[-2,-1,0,1,2], omega0=1e5, d1=1e3, kappa0=1., kappa_ex=.25,
               detuning=-.4, g0=.8, power=1e-29, **kwargs)


@pytest.mark.parametrize("key,hz,end", [("d3",6,8),("d4",24,16),("d5",120,32)])
def test_high_orders_have_angular_frequency_units_and_factorials(key, hz, end):
    m = five(**{key:tau*hz})
    sign = 1 if key == "d4" else -1
    np.testing.assert_allclose(m.dint/tau, [sign*end, sign, 0, 1, end], rtol=2e-15)
    p = Project(m, np.arange(5), [0, .01])
    assert p.to_dict()["version"] == 3
    np.testing.assert_array_equal(Project.from_json(p.to_json()).model.dint, m.dint)
    with pytest.raises(ValueError, match="unstable"):
        Project(m, np.arange(5), [0, .1], method="RK4", step=.1)


def test_four_coefficients_and_independent_offsets_have_the_same_rhs():
    m = five(d2=tau*2, d3=tau*6, d4=tau*24, d5=tau*120)
    # At mu = -2, the four contributions in Hz are 4, -8, 16 and -32.
    expected = np.array([-20., 0., 0., 4., 60.])*tau
    a = np.arange(5)/3+1j*np.array([.5, -.1, .2, 0, .7])
    reference = (-.625-1j*(expected-.4))*a
    reference[2] += m.drive
    for j in range(5):
        for k in range(5):
            for l in range(5):
                out = j-k+l
                if 0 <= out < 5:
                    reference[out] += 1j*.8*a[j]*a[k].conjugate()*a[l]
    for model in (m, five(dint_rad_s=expected)):
        assert not model.dint.flags.writeable
        for method in ("direct", "fft", "fft-split"):
            got = rhs(0., a, model, nonlinear=method)
            assert np.isfinite(got).all()
            assert max(abs(got-reference)) <= 1e-12*max(1., max(abs(reference)))
            assert np.linalg.norm(got-reference)/np.linalg.norm(reference) <= 1e-11
    np.testing.assert_array_equal(five(d2=.3).dint, five(d2=.3, d3=0, d4=0, d5=0).dint)
    with pytest.raises(ValueError, match="dint_rad_s"):
        five(dint_rad_s=expected, d5=0)
    with pytest.raises(ValueError):
        five(dint_rad_s=[0, 0, 1, 0, 0])
    invalid = Project(m, a, [0, 1]).to_dict()
    invalid["version"] = 2
    with pytest.raises(ValueError):
        Project.from_json(json.dumps(invalid))


def test_fifth_power_does_not_overflow_int64():
    mu = np.arange(-16383, 16384)
    m = CME(mu=mu, d5=1e-20, d1=1., omega0=2e4, kappa0=1., kappa_ex=.1)
    assert m.dint[-1] == pytest.approx(1e-20*16383**5/120, rel=1e-15)
    assert m.dint[0] == pytest.approx(-m.dint[-1], rel=1e-15)


def curve_data():
    return dict(format="pycme-dispersion", version=1, representation="physical",
                unit="Hz", mu=[-2,-1,0,1,2], dint_hz=[48e6,12e6,0,12e6,48e6],
                active_window=[-1,1], source="polynomial", notes="实测样例")


def test_two_strict_dispersion_formats_preserve_values_and_metadata(tmp_path):
    from pycme.dispersion import Dispersion

    data = curve_data()
    for normalized in (False, True):
        if normalized:
            data.pop("dint_hz")
            data.update(representation="dimensionless", unit="1",
                        dint_normalized=[.48,.12,0,.12,.48], source="converted")
        curve = Dispersion.from_dict(data)
        path = tmp_path/f"独立 色散 {normalized}.dispersion.json"
        curve.save(path)
        assert Dispersion.load(path, normalized=normalized).to_dict() == data
        with pytest.raises(ValueError, match="representation"):
            Dispersion.load(path, normalized=not normalized)
        with pytest.raises(FileExistsError):
            curve.save(path)
        assert not curve.mu.flags.writeable and not curve.values.flags.writeable
    path.write_text('{"format":"a","format":"b"}', encoding="utf8")
    with pytest.raises(ValueError, match="duplicate"):
        Dispersion.load(path, normalized=False)


@pytest.mark.parametrize("bad", [
    {"format":"project"}, {"version":True}, {"version":2}, {"unit":"rad/s"},
    {"representation":"dimensionless"}, {"dint_normalized":[1,2,0,3,4]},
    {"mu":[-2,-1,.0,1,2]}, {"mu":[-2,-1,0,0,2]}, {"mu":[-2,-1,0,2,3]},
    {"mu":[0,1,2]}, {"mu":[-2,-1,False,1,2]}, {"active_window":[1,2]},
    {"active_window":[-3,1]}, {"active_window":[-1,1.]}, {"active_window":[0,0,0]},
    {"dint_hz":[1,2,3,4,5]}, {"dint_hz":[True,2,0,3,4]}, {"dint_hz":[1,2,0,np.inf,4]},
    {"dint_hz":[1,np.nan,0,3,4]}, {"source":3}, {"d1_hz":-1}, {"path":"here"},
])
def test_curve_reader_rejects_ambiguous_and_invalid_inputs(bad):
    from pycme.dispersion import Dispersion

    with pytest.raises(ValueError):
        Dispersion.from_dict({**curve_data(), **bad})


def test_full_import_survives_crop_reopen_replacement_and_expansion(tmp_path):
    from examples.fixed_power import make_project
    from pycme.dispersion import Dispersion, configure_modes, dispersion_curve

    p = make_project()
    mu = np.arange(-50, 51)
    original = Dispersion(mu, 12e6*mu**2, metadata={"source":"measured"})
    cropped = configure_modes(p, curve=original, modes=96)
    assert cropped.model.mu.size == 97
    np.testing.assert_array_equal(cropped.initial, p.initial)
    assert dispersion_curve(cropped).active_window == (-48, 48)
    assert dispersion_curve(cropped, active_only=True).mu.size == 97
    assert dispersion_curve(cropped).mu.size == 101
    data = original.values.copy()
    data[abs(mu)>48] += 1
    changed = configure_modes(cropped, curve=Dispersion(mu, data))
    assert changed.same_calculation(cropped)
    assert changed.to_dict() != cropped.to_dict()
    out = tmp_path/"复原 模式.json"
    changed.save(out)
    expanded = configure_modes(Project.load(out), modes=101)
    np.testing.assert_array_equal(expanded.model.dint, data*tau)
    np.testing.assert_array_equal(expanded.initial[2:-2], p.initial)
    np.testing.assert_array_equal(expanded.initial[[0,1,-2,-1]], 0)
    with pytest.raises(ValueError, match="left 14, right 14"):
        configure_modes(cropped, modes=129)
    data[abs(mu)==48] += 1
    assert not configure_modes(cropped, curve=Dispersion(mu, data)).same_calculation(cropped)
    for invalid in (0, -1, True, 5., 32768, 65535):
        with pytest.raises(ValueError):
            configure_modes(p, modes=invalid)


def test_tabulated_loss_and_explicit_field_are_not_extrapolated_or_averaged():
    from pycme.dispersion import Dispersion, configure_modes, dispersion_curve

    csv = ("mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv\n"
           "-1,1,1,2\n0,0,2,1\n1,2,3,1\n2,4,1,4")
    p = Project(CME(mode_table_csv=csv, omega0=1000, d1=30), [1j,2,3,4j], [0,.01])
    q = configure_modes(p, modes=3)
    np.testing.assert_array_equal(q.model.dint, [1.,0.,2.])
    np.testing.assert_array_equal(dispersion_curve(q).mu, [-1,0,1,2])
    a = configure_modes(q, curve=Dispersion(np.arange(-2,3), [1,1,0,1,1]))
    np.testing.assert_array_equal(a.model.kappa0, [1.,2.,3.])
    np.testing.assert_array_equal(a.model.kappa_ex, [2.,1.,1.])
    with pytest.raises(ValueError, match="loss.*left 1"):
        configure_modes(a, modes=5)
    restored = configure_modes(Project.from_json(a.to_json()), bounds=(-1,2), source="table")
    assert restored.model.mode_table_csv == csv
    assert restored.same_calculation(p)
    poly = configure_modes(a, coefficients=(.5, .1, 0., 0.))
    np.testing.assert_array_equal(poly.model.kappa_ex, [2.,1.,1.])
    assert configure_modes(poly, source="file").same_calculation(a)
    invalid = a.to_dict()
    invalid["model_si"]["kappa0"][0] += 1
    with pytest.raises(ValueError, match="loss"):
        Project.from_json(json.dumps(invalid))


def test_normalized_curves_use_the_loaded_pump_linewidth_and_never_accept_hz():
    from pycme.dispersion import Dispersion, configure_modes, dispersion_curve

    m = CME(mu=[-1,0,1], omega0=2000, d1=100, kappa0=[1,2,3], kappa_ex=[2,5,7], g0=2)
    p = Project(m, [1j,2,3], [0,.1], normalized=True)
    u = Dispersion([-1,0,1], [.4,0,.12], normalized=True)
    q = configure_modes(p, curve=u)
    np.testing.assert_array_equal(q.model.dint, 3.5*np.array([.4,0,.12]))
    assert dispersion_curve(Project.from_json(q.to_json())).to_dict() == u.to_dict()
    with pytest.raises(ValueError, match="representation"):
        configure_modes(q, curve=Dispersion.from_dict(curve_data()))


def test_curve_is_not_a_project_and_cannot_silently_grow_beyond_the_limits(tmp_path):
    from pycme import Dispersion
    from pycme.jsonio import MAX_JSON_BYTES

    with pytest.raises(ValueError, match="Import dispersion"):
        Project.from_json(json.dumps(curve_data()))
    with pytest.raises(ValueError, match="32768"):
        Dispersion(np.arange(32769), np.zeros(32769))
    path = tmp_path/"超出预算.json"
    with path.open("xb") as handle:
        handle.truncate(MAX_JSON_BYTES+1)
    with pytest.raises(ValueError, match="16 MiB"):
        Dispersion.load(path, normalized=False)


def test_incomplete_source_metadata_never_flattens_nonuniform_losses():
    from dataclasses import replace
    from pycme import Dispersion, configure_modes

    m = CME(mu=[-1,0,1], omega0=2000, d1=100, kappa0=[1,2,3], kappa_ex=[2,5,7])
    p = configure_modes(Project(m, [0, 0, 0], [0,1]), curve=Dispersion([-1,0,1], [1,0,2]))
    q = p.with_model(replace(p.model, power=1e-20))
    assert q.modal_data is p.modal_data
    data = p.to_dict()
    del data["modal_data"]["losses"]
    with pytest.raises(ValueError, match="loss"):
        Project.from_json(json.dumps(data))


def test_moving_a_one_sided_window_cannot_make_an_unreadable_project():
    from pycme import Perturbation, configure_modes

    m = CME(mu=np.arange(-16384,1), omega0=2.e4, d1=1, kappa0=1, kappa_ex=.1)
    p = Project(m, Perturbation(seed=42, mu_min=0, mu_max=0, rms=.1), [0.,1.])
    with pytest.raises(ValueError, match="32768"):
        configure_modes(p, bounds=(0, 16384))
