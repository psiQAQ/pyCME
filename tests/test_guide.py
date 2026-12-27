"""Check the numerical examples visible in the offline textbook."""

import json
from pathlib import Path

import numpy as np
import pytest

from pycme import kerr_direct, kerr_fft
from pycme.cuda_plan import RADICES
from pycme.fourier import fft_length
from pycme.herr import herr, herr_rk4
from pycme.observables import cavity_energy, pulse_metrics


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
    ("42", [4.058, 2.613, 2.795, 2.496, 1.104, 1.220, .628], [15, 6, 6, 5, 2, 2, 1]),
    ("43", [4.292, 3.160, 2.795, 2.030, 1.623, 1.220, .628], [16, 7, 6, 4, 3, 2, 1]),
    ("cpu", [3.805, 3.060, 2.797, 2.021, 2.136, 1.161, 1.183, 1.184, 1.183, .732, .696, .628, .628],
     [14, 7, 6, 4, 4, 2, 2, 2, 2, 1, 1, 1, 1]),
    ("cuda", [4.059, 3.037, 2.352, 2.498, 1.623, 1.163, 1.187, 1.188, 1.193, 1.198, 1.200, 1.220, .628],
     [15, 7, 5, 5, 3, 2, 2, 2, 2, 2, 2, 2, 1]),
])
def test_linked_staircase_frames_match_the_scan_observables_and_published_table(key, means, counts):
    rk4 = key in ("cpu", "cuda")
    root = Path("examples/guide/data")
    path = root / ("staircase-rk4.json" if rk4 else "staircase.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["algorithm"] == herr().perturbation.algorithm
    series = data[key]
    frames = [481, 721, 769, 817, 865, 961, 1001]
    if rk4:
        frames[5:5] = [913, 933, 934, 938, 942, 944]
        assert series["regions_913_961"] == [
            1 if key == "cpu" and j >= 941 else 2 for j in range(913, 962)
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
