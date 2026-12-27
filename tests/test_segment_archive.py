"""Archive and measurements must use the active resonances, including at switches."""

import csv
from dataclasses import replace

import h5py
import numpy as np
import pytest
from scipy.constants import hbar

from pycme import Project
from pycme.archive import export_spectrum, load_result, save_result
from pycme.dark import fronts
from pycme.normalized import scales
from pycme.observables import (circulating_power, circulating_trace, pulse_metrics, relative_output,
                                through_port, through_power, waveform)
from pycme.xue import excitation


def short_path():
    p = excitation(1, modes=7, noise_radius=3, reference="shifted")
    rows = tuple(replace(row, start_s=row.start_s/1000) for row in p.protocol.rows)
    return Project(p.model, p.initial, np.linspace(0., 180.e-12, 10),
                   protocol=replace(p.protocol, rows=rows), **p.solver)


def test_each_frame_uses_the_correct_port_and_effective_axes(tmp_path):
    p = short_path()
    r = p.run()
    path = tmp_path/"跳变结果 甲.h5"
    save_result(path, p, r)
    q, s = load_result(path)
    assert q.same_calculation(p) and q.protocol.reference == "shifted"
    np.testing.assert_array_equal(q.requested_time_s, p.requested_time_s)
    np.testing.assert_array_equal(r.amplitudes, s.amplitudes)
    inside = circulating_trace(q, s.time, s.amplitudes)
    outside = through_power(q, s.time, s.amplitudes)
    watts = through_power(q, s.time[::-1], s.amplitudes[::-1])
    with h5py.File(path) as f:
        assert f.attrs["format_version"] == 3
        assert f["cold_omega"].shape == f["reference_omega"].shape == (3, 7)
        assert f["segment_index"].shape == (len(q.time_s),)
        for k, (t, a) in enumerate(zip(s.time, s.amplitudes)):
            m = q.model_at(t)
            segment = np.searchsorted([row.start_s for row in q.protocol.rows], t, side="right")-1
            assert f["segment_index"][k] == segment
            np.testing.assert_array_equal(f["cold_omega"][segment], m.omega)
            omega = m.pump_omega()+m.mu*m.d1
            np.testing.assert_array_equal(f["reference_omega"][segment], omega)
            power = abs(through_port(m, a))**2*hbar*omega
            assert watts.total[-1-k] == pytest.approx(power.sum(), rel=2.e-14)
            assert outside.comb[k] == pytest.approx(power[m.mu != 0].sum(), rel=1.e-12, abs=1.e-25)
            assert inside.total[k] == pytest.approx(circulating_power(m, a).total, rel=2.e-14)
            pulse = pulse_metrics(m, a)
            assert waveform(q, pulse, "watts", time=t).max() == pytest.approx(pulse.peak_w, rel=1.e-14)
            out = tmp_path/f"光谱 {k}.csv"
            export_spectrum(out, q, s, k)
            with out.open(encoding="utf-8-sig") as stream:
                lines = list(csv.DictReader(stream))
            np.testing.assert_array_equal([float(row["cold_rad_s"]) for row in lines], m.omega)
            np.testing.assert_array_equal([float(row["reference_rad_s"]) for row in lines], omega)
    with pytest.raises(FileExistsError):
        save_result(path, p, r)


def test_normalized_switch_keeps_both_drive_levels_and_valid_prefix(tmp_path):
    p = fronts(2, modes=33, change="drive", step=.02, finish=35., samples=71).with_analysis_eta(.6)
    r = p.run()
    path = tmp_path/"driven.h5"
    save_result(path, p, r)
    with h5py.File(path) as f:
        assert f.attrs["format_version"] == 3 and f.attrs["pump_control"] == "piecewise_X"
        np.testing.assert_allclose(f["drive_x"], [6.5025, 6.0025])
        assert f["segment_index"][66] == 1
    q, s = load_result(path)
    measurements = relative_output(q, s.amplitudes, q.postprocess_eta, times=s.time)
    for k in (65, 66, 67):
        file = tmp_path/f"out{k}.csv"
        export_spectrum(file, q, s, k)
        with file.open(encoding="utf-8-sig") as stream:
            row = next(csv.DictReader(stream))
        assert float(row["X"]) == pytest.approx(6.0025 if k >= 66 else 6.5025)
        m = q.model_at(s.time[k])
        expected = -2*.6*scales(m)[0]*s.amplitudes[k]/m.drive
        expected[m.pump_index] += 1
        assert measurements.total[k] == pytest.approx(np.sum(abs(expected)**2), rel=1.e-13)
    with pytest.raises(ValueError, match="time"):
        relative_output(q, s.amplitudes, .6)
    assert s.steps == r.steps and q.postprocess_eta == .6
    partial = p.run(cancelled=lambda: True)
    path = tmp_path/"cancelled.h5"
    save_result(path, p, partial)
    _, prefix = load_result(path)
    assert len(prefix.time) == 1 and prefix.status == "cancelled"


@pytest.mark.parametrize("bad", ["index", "axis", "units", "version", "omission"])
def test_segment_archive_rejects_damaged_metadata(tmp_path, bad):
    p = short_path()
    path = tmp_path/"test.h5"
    save_result(path, p, p.run())
    with h5py.File(path, "r+") as f:
        if bad == "index":
            f["segment_index"][p.parts[1][0]] = 0
        elif bad == "axis":
            f["reference_omega"][1, 0] += 100.
        elif bad == "units":
            f["cold_omega"].attrs["units"] = "Hz"
        elif bad == "version":
            f.attrs["format_version"] = 1
        else:
            del f["segment_index"]
    with pytest.raises(ValueError):
        load_result(path)


def test_legacy_batch_and_hold_do_not_strip_prescribed_shifts(tmp_path):
    from pycme.ensemble import run_batch, analyze_record
    from pycme.jaramillo import at_switch

    p = short_path()
    r = p.run()
    with pytest.raises(ValueError, match="segment"):
        at_switch(p, r, detuning=1.e8, watts=.3, times=[200.e-12])
    with pytest.raises(ValueError, match="segment"):
        analyze_record(p, r)
    destination = tmp_path/"old batch"
    with pytest.raises(ValueError, match="segment"):
        run_batch(destination, [p], window_s=50.e-12)
    assert not destination.exists()
