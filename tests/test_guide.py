"""Check the numerical examples visible in the offline textbook."""

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from pycme import kerr_direct, kerr_fft
from pycme.cuda_plan import RADICES
from pycme.fourier import fft_length
from pycme.herr import herr, herr_rk4
from pycme.observables import cavity_energy, pulse_metrics


def test_export_commands_select_the_backend_used_for_the_book_figures():
    root = Path("examples/guide")
    catalog = json.loads((root/"scripts/catalog.json").read_text(encoding="utf-8"))
    for entry in catalog["scripts"]:
        if not entry.get("table"):
            continue
        args = entry["args"]
        backend = args[args.index("--backend")+1] if "--backend" in args else "cpu"
        with (root/entry["table"]).open(encoding="utf-8", newline="") as source:
            recorded = {row["backend"] for row in csv.DictReader(source)}
        # These studies retain both backends, including the CPU control.
        expected = {"cpu", backend} if entry["id"] in ("E02-steps", "sweep-sensitivity") else {backend}
        assert recorded == expected, entry["id"]


def test_sweep_diagnostic_keeps_one_rotation_and_preserves_global_phase():
    from examples.guide.scripts.trajectory import compare_fields, fit_turns, relative

    mu = np.arange(-4, 5)
    a = np.exp(-0.2*mu**2).astype(complex)
    turns = -.47321991
    b = a*np.exp(-2j*np.pi*mu*turns)
    displacement = fit_turns(a, b, mu)
    assert abs(displacement-turns) < 1e-14
    fixed = np.exp(2j*np.pi*mu*displacement)
    assert relative(a, b*fixed) < 1e-14
    assert relative(a, 1j*b*fixed) == pytest.approx(np.sqrt(2))
    shifted = np.array([b, b, b*np.exp(.2j*mu)])
    base = np.tile(a, (3, 1))
    t = np.array([192., 197., 202.])
    result, data = compare_fields(t, mu, base, shifted, np.ones(3), np.ones(3), True)
    assert result["stable"]["turns"] == pytest.approx(turns)
    assert result["stable"]["max_aligned"] > 0.1  # Last frame has drifted.
    assert result["stable"]["max_modal"] < 1e-14
    assert data["aligned_L2"][1] < 1e-14 and data["raw_L2"][1] > 1
    # No pulse fit when either backend misses the single-soliton criterion.
    result, data = compare_fields(t, mu, base, base, np.ones(3), np.ones(3), False)
    assert result["stable"] is None and result["first_above_1e_6_T"] is None
    assert all(v is None for v in data["aligned_L2"])


def test_published_sweep_trace_and_paired_counts_match_chapter_18():
    # Audit this particular data set. New hardware has no required crossing or seed count.
    folder = Path("examples/guide/data/reproduction")
    data = np.genfromtxt(folder/"trajectory.csv", delimiter=",", names=True)
    np.testing.assert_allclose(data["T"], np.arange(4761)*.05, rtol=0, atol=1e-12)
    for name in ("raw_L2", "modal_L2", "relative_energy"):
        assert np.isfinite(data[name]).all() and np.all(data[name] >= 0)
    raw = data["raw_L2"]
    assert raw[0] == 0
    assert data["T"][raw > 1e-6][0] == pytest.approx(51.15)
    assert data["T"][raw.argmax()] == pytest.approx(90.25)
    assert raw.max() == pytest.approx(1.59710, rel=5e-6)
    stable = np.isfinite(data["aligned_L2"])
    np.testing.assert_array_equal(np.flatnonzero(stable), np.arange(3840, 4041))
    assert raw[stable].max() == pytest.approx(.193145, rel=1e-5)
    assert data["aligned_L2"][stable].max() == pytest.approx(1.124e-11, abs=1e-14)

    with (folder/"trajectory-trials.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 36
    for k, backend, missed, complete in [(20, "cpu", {1002, 1006}, 5), (20, "cuda", {1001}, 4),
                                          (40, "cpu", {1002}, 5), (40, "cuda", {1000, 1004}, 3)]:
        trials = {int(r["seed"]): r for r in rows if int(r["K"]) == k and r["backend"] == backend}
        assert trials.keys() == {5, *range(1000, 1008)}
        assert trials.pop(5)["complete"] == "1"
        assert {s for s, r in trials.items() if r["single"] != "detected"} == missed
        assert sum(int(r["complete"]) for r in trials.values()) == complete
        for r in trials.values():
            assert float(r["h"])*k == pytest.approx(.05)
            assert int(r["steps"]) == 4760*k and int(r["frames"]) == 4761
            assert bool(int(r["captured"])) == (r["single"] == "detected")
            stages = ("primary", "mi", "breather", "single", "off")
            assert bool(int(r["complete"])) == all(r[name] == "detected" for name in stages)


def test_scan_rate_example_pairs_initial_fields_and_hold_clocks():
    from examples.guide.data.scanrate import prepare, single_region

    a = prepare(32_000, 1)
    b = prepare(32_000, 2)
    assert a.scan.end_rad_s == b.scan.end_rad_s
    assert b.scan.stop_s == 2 * a.scan.stop_s
    np.testing.assert_array_equal(a.initial, b.initial)
    for run in (a, b):
        elapsed = run.time_s[-801:] - run.scan.stop_s
        np.testing.assert_allclose(elapsed, np.arange(801) * 0.5e-9, rtol=0, atol=2e-22)
    wider = prepare(32_000, 2, "window")
    np.testing.assert_array_equal(wider.initial[16:-16], a.initial)
    assert not np.any(wider.initial[np.abs(wider.model.mu) > 32])
    assert single_region([2] * 100 + [1] * 701)
    assert not single_region([2] * 101 + [1] * 700)
    assert not single_region([1] * 800 + [0])
    with pytest.raises(ValueError):
        single_region([1] * 800)


def test_saved_scan_rate_counts_use_the_left_endpoint_and_exclude_pilot_pairs():
    data = json.loads(Path("examples/guide/data/scanrate.json").read_bytes())
    pairs = data["pairs"]
    assert [p["seed"] for p in pairs if p["pilot"]] == [42, 64]
    sample = [p for p in pairs if not p["pilot"]]
    assert [p["seed"] for p in sample] == list(range(32_000, 32_008))
    for pair in pairs:
        for arm in ("A", "B"):
            rows = pair[arm]
            expected = ["base", "half", "window"] if pair["pilot"] else ["base"]
            assert [r["resolution"] for r in rows] == expected
            for r in rows:
                assert r["status"] == "completed" and len(r["counts"]) == 801
                assert r["success"] == r["dense_success"] == (r["counts"][100:] == [1] * 701)
                assert r["dense_changes"] == 0
            # The chapter reports a failed field comparison even where the event agrees.
            for check in rows[1:]:
                assert check["max_l2"] > 1e-6

    def events(first):
        return np.array([[all(n == 1 for n in p[arm][0]["counts"][first:])
                          for arm in ("A", "B")] for p in sample])

    np.testing.assert_array_equal(events(100).sum(axis=0), [0, 5])
    np.testing.assert_array_equal(np.argwhere(events(101) != events(100)), [[0, 0]])
    np.testing.assert_array_equal(events(200).sum(axis=0), [7, 5])
    np.testing.assert_array_equal(events(800).sum(axis=0), [7, 6])


def test_e04_anonymous_traces_recover_the_final_peaks_and_tail_diagnostics():
    points = json.loads(Path("examples/guide/data/points.json").read_bytes())
    assert [(p["delta"], p["x"]) for p in points] == [(0, 6.3), (3.9, 10.5), (4.8, 10.5), (4.8, 6.3)]
    for point, peaks in zip(points, (13, 2, 3, 1), strict=True):
        assert not {"candidate", "label", "paper"} & point.keys()
        profile = np.array(point["wave"])
        energy = np.array(point["energy"])
        assert (len(profile), len(point["db"])) == (4104, 513)
        assert len(energy) == len(point["counts"]) == 141
        high = profile > profile.max() / 2
        assert np.sum(high & ~np.roll(high, 1)) == point["counts"][-1] == peaks
        assert profile.max() / profile.mean() == pytest.approx(point["contrast"], abs=2e-8)
        span = np.ptp(energy) / energy.mean()
        assert span == pytest.approx(point["span"], abs=1e-12)
        if span < 1e-12:
            assert point["periodicity"] == 0
            continue
        power = abs(np.fft.rfft((energy - energy.mean()) * np.hanning(len(energy)))) ** 2
        k = 1 + np.argmax(power[1:])
        share = power[k-1:k+2].sum() / power[1:].sum()
        assert share == pytest.approx(point["periodicity"], abs=1e-12)


def test_six_offline_pulses_recover_the_same_width_and_peak():
    from pycme.literature import SCALING, SCALED_CPU

    data = json.loads(Path("examples/guide/data/scaling.json").read_text(encoding="utf8"))
    assert [row["preset"] for row in data["rows"]] == list(SCALING)
    for row in data["rows"]:
        x, delta = SCALING[row["preset"]]
        assert (x, delta) == (row["x"], row["delta"])
        assert (row["width"], row["height"]) == SCALED_CPU[x, delta]
        y = np.array(row["profile"])
        theta = np.linspace(*data["theta"], len(y))
        assert np.all(y >= 0) and np.allclose(y, y[::-1], atol=1e-6)
        assert y.max()/x == pytest.approx(row["height"], abs=1e-7)
        i, = np.where(np.diff((y > y.max()/2).astype(int)) > 0)[0]
        crossing = np.interp(y.max()/2, y[i:i+2], theta[i:i+2])
        # Display samples are 0.005 rad apart. The archived width used 4096 points per turn.
        assert abs(-2*crossing*np.sqrt(x) - row["width"]) < 0.0005


def test_e05_presets_land_on_the_correct_parameters_in_both_books(guide_file):
    from pycme.literature import SCALING

    for lang in ("zh", "en"):
        html = (guide_file.parents[1] / lang / "index.html").read_text("utf8")
        part = html.split('<section id="E05"', 1)[1].split('</section>', 1)[0]
        steps = part.split('id="step-E05-3"', 1)[1].split('id="step-E05-4"', 1)[0]
        for key, (x, delta) in SCALING.items():
            row = steps.split(f'id="run-{key}"', 1)[1].split("</li>", 1)[0]
            assert f"X = {x}" in row and f"Δ = {delta}" in row and f"<code>{key}</code>" in row
        assert 'id="scaling-profile"' in steps


def test_hand_worked_aliases_and_legitimate_lengths():
    mu = np.arange(-1, 2)
    for last, expected in ((1, {3: [3, 2, 3], 4: [4, 0, 4]}),
                           (1j, {3: [3, -1-1j, 3j], 4: [2, 0, 2j]})):
        state = np.array([1, 0, last], dtype=np.complex128)
        reference = kerr_direct(mu, state)
        np.testing.assert_allclose(reference, [3, 0, 3*last], rtol=0, atol=1e-14)
        for size, target in expected.items():
            # Intentionally bypass padding only here, in the textbook's counterexample.
            a = np.zeros(size, dtype=np.complex128)
            a[mu] = state
            u = np.fft.ifft(a) * size
            aliased = np.fft.fft(abs(u)**2 * u)[mu] / size
            np.testing.assert_allclose(aliased, target, rtol=0, atol=1e-14)
            with pytest.raises(ValueError):
                kerr_fft(mu, state, size)
        for size in (5, 8):
            np.testing.assert_allclose(kerr_fft(mu, state, size), reference, rtol=0, atol=1e-14)


@pytest.mark.parametrize("key, means, counts", [
    ("42", [3.322, 3.016, 1.908, 2.026, 2.144, 1.158, .629, .628], [12, 7, 4, 4, 4, 2, 1, 1]),
    ("43", [3.813, 3.838, 2.788, 2.021, 1.628, 1.717, .630, .628], [14, 9, 6, 4, 3, 3, 1, 1]),
    ("cpu", [4.056, 2.620, 2.371, 2.505, 2.144, 1.158, 1.117, .834, .667, .615, .622, .628, .628],
     [15, 6, 5, 5, 4, 2, 2, 1, 1, 1, 1, 1, 1]),
    ("cuda", [4.049, 2.227, 2.347, 2.021, 1.620, 1.172, 1.187, 1.188, 1.193, 1.197, 1.200, 1.220, .628],
     [15, 5, 5, 4, 3, 2, 2, 2, 2, 2, 2, 2, 1]),
])
def test_linked_staircase_frames_match_the_scan_observables_and_published_table(key, means, counts):
    rk4 = key in ("cpu", "cuda")
    root = Path("examples/guide/data")
    path = root / ("staircase-rk4.json" if rk4 else "staircase.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["algorithm"] == herr().perturbation.algorithm
    series = data[key]
    frames = [481, 721, 769, 817, 865, 913, 961, 1001]
    if rk4:
        frames[6:6] = [933, 934, 938, 942, 944]
        assert series["regions_913_961"] == [
            1 if key == "cpu" and j >= 934 else 2 for j in range(913, 962)
        ]
    assert [f["sample"] for f in series["frames"]] == frames
    project = herr_rk4() if rk4 else herr(seed=int(key))
    model = project.model
    kappa = model.kappa[model.pump_index]
    assert len(series["trace"]) == len(project.time_s) == 1001
    assert len(series["energy_pj"]) == len(series["trace"])
    assert np.all(np.isfinite(series["trace"]))
    assert np.all(np.isfinite(series["energy_pj"])) and min(series["energy_pj"]) >= 0
    for frame, mean, count in zip(series["frames"], means, counts, strict=True):
        sample = frame["sample"] - 1
        real, imaginary = np.array(frame["modes"]).T
        u = real + 1j * imaginary
        observed = series["trace"][sample]
        # Stored trace has seven decimal places. The reprocessed modal fields
        # have eleven and must also reproduce the same half-maximum regions.
        assert abs(np.vdot(u, u).real - observed) <= 5.1e-8
        assert round(observed, 3) == mean
        state = u * np.sqrt(kappa / (2 * model.g0))
        energy = cavity_energy(model, state) * 1e12
        assert abs(series["energy_pj"][sample] - energy) <= 5.1e-9 + 2e-10 * energy
        assert pulse_metrics(model, state).count == frame["count"] == count
        if rk4 and 912 <= sample <= 960:
            assert series["regions_913_961"][sample - 912] == count
        delta = 2 * project.detuning_at(project.time_s[sample]) / kappa
        assert abs(delta - frame["detuning"]) < 1e-11


def test_guide_timings_cover_exactly_the_compiled_windows():
    data = json.loads(Path("examples/guide/data/windows.json").read_text(encoding="utf-8"))
    assert [row["n"] for row in data] == list(RADICES)
    for row in data:
        n = row["n"]
        assert row["radices"] == list(RADICES[n])
        assert row["m"] == np.prod(RADICES[n]) == fft_length(None, 2*n-1)
        assert row["m"] >= 2*n-1
        assert len(row["cuda_ms"]) == 4
        for t in (row["cpu_ms"], *row["cuda_ms"]):
            assert np.isfinite(t) and t > 0


def test_e04_grid_and_exact_cuts_match_the_published_counts_and_68_readings():
    from collections import Counter

    root = Path("examples/guide")
    data = json.loads((root / "data/atlas.json").read_text(encoding="utf-8"))
    assert data["algorithm"] == "PCG64-center-out-v2"
    full, cuts = data["grid"], data["cuts"]
    assert (len(full), len(cuts)) == (289, 51)
    points = {(p["delta"], p["x"]): p for p in full + cuts}
    ds = np.linspace(0, 6.21, 17).round(10)
    xs = np.linspace(0, 10.5, 17)
    assert len(points) == 340
    assert set(points) == {(d, x) for d in [*ds, 2.5, 3.9, 4.8] for x in xs}
    for (_, x), point in points.items():
        assert np.isfinite(point["span"]) and point["span"] >= 0
        assert isinstance(point["peaks"], int) and point["peaks"] >= 0
        if x == 0:
            assert point["candidate"] == "?" and point["energy_pj"] == 0
        else:
            assert np.isfinite(point["energy_pj"]) and point["energy_pj"] > 0

    def frequencies(rows):
        counts = Counter(p["candidate"] for p in rows)
        return [counts[name] for name in ("CW", "SMI", "UMI", "UCS", "SCS", "?")]

    coarse = [points[d, x] for d in ds[::2] for x in xs[::2]]
    assert frequencies(coarse) == [22, 10, 7, 8, 7, 27]
    assert frequencies(full) == [90, 30, 29, 28, 26, 86]
    assert frequencies(cuts) == [17, 2, 6, 5, 6, 15]
    for folder in (root, root / "en"):
        manuscript = (folder / "chapters/cases/E04-lab.md").read_text(encoding="utf-8")
        assert "| 9 × 9 GPU | 72 | 22 | 10 | 7 | 8 | 7 | 18 |" in manuscript
        assert "| 17 × 17 GPU | 272 | 90 | 30 | 29 | 28 | 26 | 69 |" in manuscript
        for x in xs:
            labels = [points[d, x]["candidate"] for d in (0, 2.5, 3.9, 4.8)]
            assert "| " + " | ".join([f"{x:.6g}", *labels]) + " |" in manuscript


def test_fixed_power_replay_keeps_scan_end_and_observables_on_the_same_frame():
    from scipy.constants import hbar
    from pycme import Project

    replay = json.loads(Path("examples/guide/data/scan.json").read_text(encoding="utf-8"))
    project = Project.load("examples/fixed_power.json")
    model = project.model
    assert replay["steps"] == 32_000
    assert replay["stop"] == 240 and len(replay["watts"]) == 641
    assert abs(project.time_s[240] - project.scan.stop_s) < 1e-21
    assert {0, 240, 407, 640} <= {frame["index"] for frame in replay["frames"]}
    for frame in replay["frames"]:
        i = frame["index"]
        a = np.array(frame["re"]) + 1j*np.array(frame["im"])
        np.testing.assert_allclose(frame["ns"], project.time_s[i]*1e9, rtol=1e-9)
        if not i:
            np.testing.assert_allclose(a, project.initial, rtol=1e-9)
        watts = abs(a)**2 * hbar * model.omega * model.d1 / (2*np.pi)
        np.testing.assert_allclose(replay["watts"][i], np.sum(watts), rtol=1e-8)
        np.testing.assert_allclose(replay["comb"][i], np.sum(watts[model.mu != 0]), rtol=1e-8)
        theta = 2*np.pi*np.arange(1024)/1024
        intensity = abs(np.exp(1j*np.outer(theta, model.mu)) @ a)**2
        half = intensity > intensity.max()/2
        assert np.sum(half & ~np.roll(half, 1)) == frame["peaks"]


def test_e01_spectral_growth_threshold_and_principal_harmonics():
    from pycme.instability import gain, godey

    spectra = json.loads(Path("examples/guide/data/sidebands.json").read_text(encoding="utf-8"))
    assert spectra["algorithm"] == godey(noise=True).perturbation.algorithm
    for name in ("pair", "noise"):
        project = godey(noise=name == "noise")
        model = project.model
        scale = 2 * model.g0 / model.kappa[model.pump_index]
        np.testing.assert_allclose(spectra[name]["0"], abs(project.initial)**2 * scale,
                                   rtol=5e-10, atol=0)
    p = model.pump_index
    pair = spectra["pair"]
    for i in (p - 8, p + 8):
        rate = np.log(pair["4"][i] / pair["0"][i]) / 8
        assert abs(rate - gain(8, alpha=1, beta=-.04, rho=1.2)) < 1e-9
    noise = spectra["noise"]
    modes = model.mu != 0
    bright = model.mu[modes][np.argmax(np.array(noise["4"])[modes])]
    assert bright == 6
    history = np.array(spectra["max_nonpump_power"])
    assert history.shape == (201,)
    assert np.flatnonzero(history >= 1e-6)[0] == 98
    for time, frame in noise.items():
        assert history[round(float(time)*2)] == max(np.array(frame)[modes])
    assert history[97] == max(np.array(noise["48.5"])[modes])
    np.testing.assert_array_equal(model.mu[modes & (np.array(noise["49"]) >= 1e-6)], [-8, 8])
    for side in (1, -1):
        indices = np.arange(1, p + 1)
        values = np.array(noise["100"])[p + side * indices]
        np.testing.assert_array_equal(indices[np.argsort(-values)[:3]], [8, 16, 24])


def test_e03_seed_pairs_preserve_transitions_hidden_by_marginal_histograms():
    from examples.guide.data.histograms import compare_pairs, summarize

    samples = np.array([[1, 1, 1, 1, 2], [2, 1, 2, 2, 1], [3, 3, 3, 3, 3]])
    frames = summarize(samples)
    assert frames["1.30"] == {"counts": [0, 1, 1, 1], "changed": 2}
    assert frames["2.00"] == {"counts": [0, 1, 1, 1], "changed": 0}
    paired = compare_pairs(samples[:, 0], samples[:, -1])
    assert paired["transitions"] == [[1, 2, 1], [2, 1, 1], [3, 3, 1]]
    assert paired["same"] == 1
    assert paired["cdf_gap"] == paired["single_difference"] == 0
    low, high = paired["paired_95"]
    assert low < 0 < high
    repeated = compare_pairs(samples[:, -1], samples[:, -1])
    assert repeated["paired_95"] == [0, 0]
    assert repeated["same"] == 3
    # A different batch order must preserve the seeded interval as well as the margins.
    x = [1] * 4 + [3] * 8
    y = [3] * 8 + [1] * 4
    assert compare_pairs(x, y) == compare_pairs(x[::-1], y[::-1])
    shifted = compare_pairs([1, 2, 3], [1, 1, 9])
    assert shifted["single_difference"] == pytest.approx(1 / 3)
    assert shifted["cdf_gap"] == pytest.approx(1 / 3)
    with pytest.raises(ValueError):
        compare_pairs([1, 2, 3], [1, 2])


def test_e03_paired_sample_recovers_both_margins_in_the_textbook():
    from examples.guide.data.histograms import compare_pairs

    root = Path("examples/guide/data")
    pairs = json.loads((root / "seed-transitions.json").read_text(encoding="utf-8"))
    frames = json.loads((root / "histograms.json").read_text(encoding="utf-8"))
    old, new, weights = np.asarray(pairs).T
    assert np.all(weights > 0) and weights.sum() == 1000
    first, second = np.repeat(old, weights), np.repeat(new, weights)
    assert np.bincount(first).tolist() == [0, 11, 34, 139, 231, 300, 202, 71, 12]
    assert np.bincount(second).tolist() == frames["2.00"]["counts"]
    comparison = compare_pairs(first, second)
    assert comparison["transitions"] == pairs
    assert comparison["same"] == 222
    assert comparison["single_difference"] == pytest.approx(-0.001)
    for folder in (root.parent, root.parent / "en"):
        chapter = (folder / "chapters/cases/E03-lab.md").read_text(encoding="utf-8")
        assert "<!-- lab:pairing -->" in chapter
        assert f'D = {comparison["current_paper_gap"]:.3f}' in chapter


def test_controlled_grid_compares_the_same_steps_at_both_sampling_rates():
    report = json.loads(Path("examples/guide/data/controlled.json").read_bytes())
    assert [trial["seed"] for trial in report["data"]] == [42, 64]
    for trial in report["data"]:
        baseline, half, split, sparse = trial["runs"]
        assert baseline["steps"] == split["steps"] == sparse["steps"] == 32_000
        assert half["steps"] == 64_000
        assert sparse["counts"] == baseline["counts"][::2]
        assert sparse["errors"] == [0.] * 321
        assert half["K"] == sparse["K"] == 2 * baseline["K"] == 100
        assert half["max_l2"] > 1e-6 and split["max_l2"] > 1e-6
