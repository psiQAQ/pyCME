from dataclasses import replace

import numpy as np
import pytest


def test_profiles_do_not_change_the_science_or_reuse_an_exploratory_sample():
    from pycme.study import Study, representatives, grid

    quick = Study()
    assert quick.seeds == (42, 43)
    official = Study(seed=10000, count=1000)
    assert len(official.seeds) == 1000 and official.seeds[-1] == 10999
    assert set(quick.seeds).isdisjoint(official.seeds)
    assert quick.estimate()[1] < replace(quick, full=True).estimate()[1]
    assert official.estimate()[1] < replace(official, full=True).estimate()[1]
    assert representatives().retained == (0, 1, 2, 3)
    sweep = grid(0, 4.8, 3, 6.3, 10.5, 3, keep=(4,))
    assert sweep.targets[4] == pytest.approx((2.4, 8.4))
    assert set(sweep.retained) == {0, 2, 4, 8}
    with pytest.raises(ValueError):
        grid(2, 1, 4, 3, 9, 2)
    with pytest.raises(ValueError):
        Study(keep=(3,))


def test_actual_stored_inputs_govern_statistics_and_review(tmp_path):
    import csv
    from pycme import Project
    from pycme.ensemble import run_batch
    from pycme.jaramillo import fixed_power
    from pycme.study import summarize, export, review

    def short(seed):
        p = fixed_power(seed)
        return Project(p.model, p.perturbation, [0., 1e-12, 2e-12], preset=p.preset, **p.solver)

    path = tmp_path/"sample"
    run_batch(path, [short(42), short(43), short(42)], window_s=0)
    report = summarize(path)
    assert report.distribution is None
    assert report.rows[0].status == "completed"
    assert report.rows[0].seed == 42
    with pytest.raises(ValueError):
        review(path, 1, "CW")
    csv_path = tmp_path/"table.csv"
    export(csv_path, report)
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        data = list(csv.DictReader(handle))
    assert len(data) == 3 and data[1]["seed"] == "43"
    assert float(data[1]["end_s"]) == 2e-12


def test_blind_review_reopens_without_revealing_target_or_changing_suggestion(tmp_path):
    from pycme.ensemble import run_batch
    from pycme.jaramillo import jump, prepare
    from pycme.study import summarize, review

    path = tmp_path/"set"
    seed = prepare(radius=3, step=2e-11)
    start = seed.run()
    jobs = [jump(seed, start, 4.8, 6.3, times=[2.001e-7])]
    run_batch(path, jobs, window_s=0, preparation=(seed, start))
    report = summarize(path, recommend=False)
    assert report.rows[0].diagnosis.candidate is None
    assert report.rows[0].paper is None
    review(path, 0, "CW")
    review(path, 0, "UMI")
    row = summarize(path).rows[0]
    assert row.human == "UMI" and row.paper == "SCS"
    assert row.diagnosis.candidate == "?"


def test_histogram_and_review_audit_are_separate_from_the_paper_targets():
    from pycme.study import Row, Report, audit
    from pycme.research import Diagnosis

    def row(index, suggestion, opinion):
        d = Diagnosis(1, 1., 1., 1., 1., 0., 0., 1., .1, 0., suggestion)
        return Row(index, "completed", diagnosis=d, human=opinion, paper="UMI")

    report = Report([row(0, "SCS", "SCS"), row(1, "?", "SMI"),
                     row(2, "CW", "SMI"), row(3, "CW", None),
                     Row(4, "failed")], True, None)
    check = audit(report)
    assert check["coverage"] == .75 and check["undecided"] == 1
    assert check["confusion"] == {("SCS", "SCS"): 1, ("SMI", "?"): 1, ("SMI", "CW"): 1}
    assert check["agreements"] == 1 and check["disagreements"] == 1


def test_archived_review_is_bound_to_the_ordered_projects_and_preparation(tmp_path):
    from pycme.ensemble import run_batch
    from pycme.jaramillo import jump, prepare
    from pycme.study import summarize, review, export_chart_data

    source = prepare(radius=3, step=2e-11)
    prepared = source.run()
    jobs = [jump(source, prepared, d, x, times=[2.001e-7]) for d, x in [(0., 6.3), (4.8, 6.3)]]
    path = tmp_path/"batch"
    run_batch(path, jobs, window_s=0, preparation=(source, prepared))
    review(path, 0, "SMI")
    original = summarize(path)
    assert original.rows[0].human == "SMI"
    replacement = tmp_path/"other"
    run_batch(replacement, jobs[::-1], window_s=0, preparation=(source, prepared))
    for i in (0, 1):
        for extension in ["json", "h5"]:
            name = f"{i:06d}.{extension}"
            (path/name).write_bytes((replacement/name).read_bytes())
    changed = summarize(path)
    assert all(row.status == "completed" for row in changed.rows)
    assert changed.rows[0].human is None and changed.rows[1].human is None
    with pytest.raises(ValueError, match="输入"):
        review(path, 0, "UMI", expected=original.archive_identity)
    with pytest.raises(ValueError, match="输入"):
        export_chart_data(path, path/"changed", original, "label")
    assert not (path/"changed").exists()
