"""Independent controls for local recovery, first-pass capture and pairing."""

from dataclasses import replace

import numpy as np
import pytest

from pycme.normalized import scales
from pycme.sweep import soliton_sweep
from pycme.sweep_study import (capture_plan, field_errors, stability_plan,
                               run_study, StudyResult, compare_capture)


def test_shift_is_allowed_but_overall_pump_phase_is_measurable():
    mu = np.arange(-16, 17)
    control = np.tile(np.exp(-(mu/6)**2), (4, 1)).astype(complex)
    theta = np.array([.4, -1.83, np.pi-.001, 0.])
    field = control*np.exp(-1j*mu*theta[:, None])
    field[-1] *= np.exp(.02j)
    raw, aligned, shift = field_errors(mu, control, field)
    assert raw[:3].min() > .8
    np.testing.assert_allclose(shift, theta, atol=2e-12)
    assert max(aligned[:3]) < 2e-13
    assert aligned[-1] == pytest.approx(2*np.sin(.01), rel=1e-12)


def test_fixed_point_uses_measured_single_frame_and_matched_power():
    from test_sweep_evidence import fixture
    p, r, _ = fixture()
    rate, _ = scales(p.model)
    plan = stability_plan(p, r)
    assert plan.frame == 3940
    base = plan.base
    assert base.scan is None and base.normalized and base.model.detuning/rate == pytest.approx(7.5)
    assert base.model.drive == pytest.approx(p.model.drive)
    np.testing.assert_array_equal(base.initial, r.amplitudes[plan.frame])
    assert len(plan.cases) == 19
    for i, case in enumerate(plan.cases[1:], 1):
        q = plan.project(i)
        assert q.model.detuning == base.model.detuning and q.model.power == base.model.power
        ratio = np.linalg.norm(q.initial-base.initial)/np.linalg.norm(base.initial)
        assert ratio == pytest.approx(case.level, rel=1e-8)
        if case.kind == "phase":
            np.testing.assert_allclose(abs(q.initial), abs(base.initial), rtol=1e-13)
    with pytest.raises(ValueError, match="single"):
        stability_plan(p, r, frame=len(r.time)-1)
    with pytest.raises(ValueError):
        stability_plan(p, replace(r, status="cancelled"))


def test_resume_keeps_the_user_duration_and_exact_output_times(tmp_path):
    from test_sweep_evidence import fixture
    p, r, _ = fixture()
    # A round trip from T to seconds and back gives 22.000000000000004.
    # Rebuilding the sampling grid from that value used to add an extra interval.
    plan = stability_plan(p, r, duration=22)
    record = StudyResult(plan, "cpu", "cancelled", (), {}, "")
    path = tmp_path/"resume.json"
    record.save(path)
    reopened = StudyResult.load(path)
    np.testing.assert_array_equal(reopened.plan.base.time_s, plan.base.time_s)
    assert len(reopened.plan.base.time_s) == 441

def test_capture_trials_perturb_only_the_original_initial_field():
    p = soliton_sweep()
    plan = capture_plan(p)
    assert len(plan.cases) == 83
    assert plan.project(0).to_json() == p.to_json()
    for i, case in enumerate(plan.cases):
        q = plan.project(i)
        np.testing.assert_array_equal(q.time_s, p.time_s)
        assert q.scan == p.scan and q.solver == p.solver
        if i >= 19:
            assert case.seed == q.perturbation.seed == 1000+i-19
            assert not np.array_equal(q.initial, p.initial)
        elif i:
            assert np.linalg.norm(q.initial-p.initial)/np.linalg.norm(p.initial) == pytest.approx(case.level)
    with pytest.raises(ValueError):
        capture_plan(p, first_seed=54, count=1)
    with pytest.raises(ValueError):
        capture_plan(p, levels=(-.1,))
    with pytest.raises(ValueError, match="precision"):
        capture_plan(p, levels=(1e-19,))
    with pytest.raises(ValueError):
        capture_plan(p, count=100000)


def test_cancelled_plan_retains_no_successes_and_can_be_reopened(tmp_path):
    plan = capture_plan(soliton_sweep(), levels=(1.e-4,), count=2)
    result = run_study(plan, cancelled=lambda: True)
    assert result.status == "cancelled" and not result.rows
    assert result.summary("seed", "captured")["pending"] == 2
    path = tmp_path/"cancelled.json"
    result.save(path)
    loaded = StudyResult.load(path)
    assert not loaded.rows and loaded.status == "cancelled"
    assert loaded.plan.base.same_calculation(plan.base)


def test_capture_rates_keep_unresolved_and_mismatched_inputs_out_of_switches(tmp_path):
    import json
    from pycme.sweep_study import TrialResult
    from pycme.patterns import wilson
    from pycme.version import runtime_info
    from pycme.solve import Trajectory

    p = soliton_sweep()
    plan = capture_plan(p, levels=(1.e-4,), count=4)
    yes = ("detected",)*5
    maybe = (*yes[:2], "unresolved", *yes[3:])
    no = (*yes[:3], "absent", "detected")
    status = [yes]*7 + [yes, maybe, no, yes]
    rows = tuple(TrialResult(plan.project(i).initial, "completed", "", s) for i, s in enumerate(status))
    runtime = runtime_info(Trajectory(p.time_s[:1], p.initial[None, :], "cancelled"))
    left = StudyResult(plan, "cpu", "completed", rows, runtime)
    right = replace(left, rows=(*rows[:-4], rows[-3], rows[-2], rows[-1], rows[-1]))
    assert left.summary("seed", "captured")["success"] == 3
    assert left.summary("seed", "complete")["bounds"] == (.5, .75)
    assert left.summary("seed", "complete")["wilson"] == wilson(2, 4)
    assert left.summary("local", "captured")["wilson"] is None
    with pytest.raises(ValueError, match="initial"):
        compare_capture(left, right)
    right = replace(left, rows=tuple(replace(row, checks=other.checks)
                                    for row, other in zip(left.rows, right.rows, strict=True)))
    assert compare_capture(left, right) == dict(both=2, left=1, right=1, neither=0, unknown=0)
    assert compare_capture(left, right, "complete")["unknown"] == 2
    path = tmp_path/"study.json"
    left.save(path)
    read = StudyResult.load(path)
    assert read.summary("seed", "captured") == left.summary("seed", "captured")
    data = json.loads(path.read_text("utf8"))
    data["rows"][-1]["initial"][0][0] += 1
    path.write_text(json.dumps(data), encoding="utf8")
    with pytest.raises(ValueError, match="input"):
        StudyResult.load(path)


def test_study_tabs_use_distinct_sources_and_never_run_on_open(qt_app, tmp_path, monkeypatch):
    from PySide6 import QtWidgets as W
    from pycme.workspace import Workspace
    from pycme import messages
    from pycme.localization import install_language
    from pycme.evolution import evolution
    from test_sweep_evidence import fixture

    previous = messages.language
    desk = Workspace(config_path=tmp_path/"settings.ini", language="en")
    monkeypatch.setattr(W.QMessageBox, "question", lambda *a: W.QMessageBox.Discard)
    try:
        desk.show()
        qt_app.processEvents()
        doc = desk.current
        page = desk.open_lesson("sweep-stability")
        assert not page.run_button.isEnabled() and desk.queue.active is None
        assert desk.guide_section() == "run-sweep-stability"
        capture = desk.open_lesson("sweep-capture")
        assert capture.run_button.isEnabled() and capture.study is None
        assert desk.guide_section() == "run-sweep-capture"
        assert capture.make_plan().base.same_calculation(doc.editor.snapshot())
        desk.tabs.setCurrentWidget(doc)
        p, result, _ = fixture()
        doc.worker.project = p
        doc.worker.result = replace(result, runtime={"backend": "cpu", "device": "test"})
        doc.worker.hold = evolution(p, result)
        doc.show_result()
        assert desk.open_lesson("sweep-stability") is page
        assert page.run_button.isEnabled()
        assert page.make_plan().frame == doc.hold.preferred
        page.frame.setValue(doc.hold.preferred+4)
        page.levels.setText("1e-19")
        assert not page.run_button.isEnabled() and "precision" in page.budget.text()
        page.levels.setText("0, 1")
        assert not page.run_button.isEnabled()
        page.levels.setText("1e-4")
        desk.set_language("zh-CN")
        assert len(page.make_plan().cases) == 7
        assert page.make_plan().frame == doc.hold.preferred+3
        # A path created in the editor is eligible even before saving it.
        from pycme import Project
        linear = Project(p.model, p.perturbation, p.time_s, normalized=True,
                         scan=replace(p.scan, knots=()), **p.solver)
        drafted = desk.add_document(linear, title="Ramp")
        drafted.editor.knots = p.scan.knots
        drafted.editor.edited.emit()
        assert drafted.guide_section() == "run-soliton_sweep"
        desk.open_lesson("sweep-capture")
        capture.source.setCurrentIndex(capture.source.findData(drafted.serial))
        assert capture.document() is drafted
        assert capture.make_plan().base.same_calculation(drafted.editor.snapshot())
        # Capture uses the current draft. Recovery continues from the measured field.
        doc.editor.knots = doc.editor.knots[:-1]
        doc.editor.edited.emit()
        capture.source.setCurrentIndex(capture.source.findData(doc.serial))
        assert not capture.run_button.isEnabled()
        assert desk.open_lesson("sweep-stability").make_plan().source.same_calculation(p)
        page.display(StudyResult(page.make_plan(), "cpu", "cancelled", (), {}), saved=True)
        assert "已取消" in page.status.text()
        assert desk.queue.active is None and not desk.queue.waiting
    finally:
        desk.close()
        desk.deleteLater()
        install_language(previous)
