"""Recompute the public demonstration. Use --gallery to refresh the README figures."""

import argparse
import json
import os
from pathlib import Path

import numpy as np

from pycme import Project
from pycme.literature import SCALED_CPU
from pycme.observables import cavity_energy, pulse_metrics, spectrum
from pycme.scaling import FIGURE

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "examples/fixed_power.json"


# Estimated bar heights from Fig. 1(b), not data supplied by the authors.
FIGURE_COUNTS = (6, 12, 38, 117, 277, 312, 194, 37, 7)


def sample(project, result):
    """Plot values only. All diagnostics use the original field and measurement grid."""
    model = project.model
    if (result.status != "completed" or result.steps != 32000 or result.amplitudes.shape != (641, 97)
            or project.perturbation.seed != 42 or result.runtime["backend"] != "cpu"):
        raise ValueError("Expected the complete 97-mode, seed-42 CPU sweep")
    stop = int(np.argmin(abs(result.time-project.scan.stop_s)))
    if stop != 240 or not np.isclose(result.time[stop], project.scan.stop_s, rtol=1e-12, atol=0):
        raise ValueError("Stop point must be sample 241")
    data = {
        "steps": result.steps, "stop": stop, "seed": 42, "modes": model.mu.tolist(),
        "algorithm": project.perturbation.algorithm,
        "time": (result.time * 1e9).round(6).tolist(),
        "detuning": [round(project.detuning_at(t) / (2*np.pi*1e6), 5) for t in result.time],
        "energy": (cavity_energy(model, result.amplitudes) * 1e12).round(7).tolist(),
        "pulse": [], "db": [], "regions": [], "width": [], "peak": [],
    }
    for field in result.amplitudes:
        pulse = pulse_metrics(model, field)
        data["db"].append(spectrum(model, field).db.round(2).tolist())
        data["pulse"].append((pulse.intensity[::4]/1e6).round(3).tolist())
        data["regions"].append(pulse.count)
        data["width"].append(None if pulse.fwhm_s is None else round(pulse.fwhm_s * 1e15, 2))
        data["peak"].append(round(pulse.peak_w, 4))
    return data


def animation(data):
    """A small SVG excerpt for Markdown renderers, with the final frame as fallback."""
    frames = [*range(0, 641, 10), *([640] * 10)]
    traces, stems, markers = [], [], []
    for i in frames:
        wave = data["pulse"][i]
        traces.append('M' + ' '.join(f'{54+j*1.75:g},{266-175*y/1400:.1f}'
                                     for j, y in enumerate(wave+[wave[0]])))
        peaks = []
        for k, value in enumerate(data["db"][i]):
            # Clip below -60 dB, preserving exactly dark bins as zero-height stems.
            height = 0 if value is None else 175*max(0, value+60)/150
            peaks.append(f'M{592+k*4.625:g},266v{-height:.1f}')
        stems.append(''.join(peaks))
        markers.append(f'M{54+i*982/640:.1f},344v82')

    def moving_path(values, color, width):
        if len(values) != len(frames):
            raise ValueError("Unequal number of frames")
        return (
            f'<path d="{values[-1]}" stroke="{color}" stroke-width="{width}">'
            f'<animate attributeName="d" dur="12s" repeatCount="indefinite" '
            f'calcMode="discrete" values="{";".join(values)}"/></path>'
        )

    energy = " ".join(f"{54+i*982/640:.1f},{426-82*value/35:.1f}" for i, value in enumerate(data["energy"]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1090 476" role="img" aria-labelledby="title desc">
<title id="title">pyCME · 97 modes · RK4 · seed 42</title>
<desc id="desc">Fast-time intensity in millions, intracavity spectrum in dB relative to one photon and cavity energy in pJ. One frame in ten is shown. The pump stops sweeping at 95.49 ns.</desc>
<style>text{{font:16px system-ui,sans-serif;fill:#475569}}.head{{font-size:19px;font-weight:600;fill:#123548}}.tick{{text-anchor:middle}}.still{{display:none}}@media(prefers-reduced-motion:reduce){{.motion{{display:none}}.still{{display:block}}}}</style>
<rect width="1090" height="476" rx="10" fill="#f6f8fa"/>
<g stroke="#c4d2d9" fill="none"><path d="M54 91v175h448M592 91v175h444M54 344v82h982"/><path d="M54 91h448M592 91h444M54 178h448M592 196h444M54 344h982" stroke-dasharray="4 6"/></g>
<g class="head"><text class="head" x="54" y="51">|A|² / 10⁶</text><text class="head" x="592" y="51">10 log₁₀ |aμ|²  (dB)</text><text class="head" x="54" y="327">U  (pJ)</text></g>
<g text-anchor="end"><text x="46" y="96">1400</text><text x="46" y="270">0</text><text x="584" y="96">90</text><text x="584" y="201">0</text><text x="584" y="270">−60</text><text x="46" y="350">35</text><text x="46" y="431">0</text></g>
<g class="tick"><text x="54" y="288">0</text><text x="278" y="288">τ (ps)</text><text x="502" y="288">10</text>
<text x="592" y="288">−48</text><text x="814" y="288">μ</text><text x="1036" y="288">48</text>
<text x="54" y="450">0</text><text x="422.25" y="450">95.49</text><text x="725" y="450">t (ns)</text><text x="1036" y="450">254.65</text></g>
<g fill="none"><path d="M422.25 344v82" stroke="#ba6732" stroke-width="2" stroke-dasharray="6 4"/>
<polyline points="{energy}" stroke-width="2.3" stroke="#ba6732"/>
<g class="motion">{moving_path(traces, '#06776f', 3)}{moving_path(stems, '#285da3', 2)}{moving_path(markers, '#102e40', 2)}</g>
<g class="still"><path stroke="#06776f" stroke-width="3" d="{traces[-1]}"/><path stroke="#285da3" stroke-width="2" d="{stems[-1]}"/></g></g>
</svg>
"""


def capture_desktop():
    from PySide6 import QtGui, QtTest, QtWidgets
    from pycme.workspace import Workspace

    directory = ROOT / "docs/assets"
    directory.mkdir(exist_ok=True)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    fonts = QtGui.QFontDatabase
    if os.name == "nt" and app.platformName() == "offscreen" and not fonts.families():
        for name in ("msyh.ttc", "msyhbd.ttc", "segoeui.ttf", "segoeuib.ttf", "consola.ttf"):
            fonts.addApplicationFont(str(Path(os.environ["SystemRoot"]) / "Fonts" / name))
    window = Workspace(PROJECT, language="en")
    window.resize(1460, 942)
    window.show()
    page = window.current
    page.splitter.setSizes([485, 937])
    page.run_button.click()
    page.worker.wait()
    app.processEvents()
    if page.status != "completed":
        raise RuntimeError(page.message.text())
    page.scale.setCurrentIndex(1)
    for language, name in (("en", "en"), ("zh-CN", "zh")):
        window.set_language(language)
        QtTest.QTest.qWait(150)
        window.grab()
        app.processEvents()
        if not window.grab().save(str(directory / f"desktop-{name}.png")):
            raise OSError("Unable to save desktop screenshot")
    project, result = page.project, page.result
    window.close()
    return project, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gallery", action="store_true")
    args = parser.parse_args()
    print(f"CPU sweep PID {os.getpid()}", flush=True)
    if args.gallery:
        project, result = capture_desktop()
    else:
        project = Project.load(PROJECT)
        result = project.run()
    data = sample(project, result)
    output = ROOT / "build/sweep.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    studies = {
        "paperCounts": FIGURE_COUNTS,
        "scaling": [
            {"drive": drive, "delta": delta, "paperWidth": width,
             "computedWidth": SCALED_CPU[drive, delta][0]}
            for (drive, delta), (width, _) in FIGURE.items()
        ],
    }
    output.with_name("comparisons.json").write_text(json.dumps(studies), encoding="utf-8")
    if args.gallery:
        (ROOT / "docs/assets/sweep.svg").write_text(animation(data), encoding="utf-8", newline="\n")
    print("Sweep", result.steps, "steps,", len(data["energy"]), "samples. Final width", data["width"][-1], "fs")


if __name__ == "__main__":
    main()
