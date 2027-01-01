"""Export the textbook sweep for the website. Use --gallery to rerun the desktop example."""

import argparse
from base64 import b64decode
import json
import os
from pathlib import Path

from pycme.literature import SCALED_CPU
from pycme.scaling import FIGURE

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "examples/soliton_sweep.json"


# Estimated bar heights from Fig. 1(b), not data supplied by the authors.
FIGURE_COUNTS = (6, 12, 38, 117, 277, 312, 194, 37, 7)


def sample():
    """Use exactly the same CPU trajectory, scale and display bytes as the offline book."""
    book = json.loads((ROOT / "examples/guide/data/soliton.json").read_text(encoding="utf-8"))
    data = {key: book[key] for key in ("criteria", "seed", "modes", "angles", "dt")}
    data.update({key: book["cpu"][key] for key in (
        "steps", "stages", "target", "top", "total", "side", "alpha", "spectrum", "intensity")})
    return data


def animation(data, english):
    """Five real frames at fixed scales. All curves stay visible without animation."""
    names = (["Primary comb", "Modulation instability", "Breather", "Single soliton", "After extinction"]
             if english else ["主梳", "调制不稳定", "呼吸孤子", "稳定单孤子", "孤子消失后"])
    title = "One sweep, five stages" if english else "一次连续扫频中的五个阶段"
    wave = "Fast-time intensity" if english else "快时间强度"
    power = "Mean normalized intensity" if english else "归一化平均强度"
    time = "Slow time" if english else "慢时间"
    teeth = "Spectrum" if english else "频谱"
    trace = b64decode(data["intensity"])
    spectrum = b64decode(data["spectrum"])
    plots = []
    for k, stage in enumerate(data["stages"]):
        i = stage["frame"]
        x = 64 + k*222
        intensity = trace[i*128:(i+1)*128]
        freqs = spectrum[i*97:(i+1)*97]
        curve = " ".join(f"{x+j*1.5:.1f},{236-104*data['top']/24*(v/255)**2:.2f}"
                         for j, v in enumerate(intensity+intensity[:1]))
        bars = "".join(f"M{x+j*2} 363v{-v*98/255:.2f}" for j, v in enumerate(freqs) if v)
        cx = 64+1080*i/(len(data["total"])-1)
        cy = 557-121*data["total"][i]/6
        highlight = ";".join("1" if j == k else "0" for j in range(5))
        plots.append(f"""<g>
<rect x="{x-12}" y="67" width="216" height="326" rx="8" fill="#e8f3f1"/>
<text x="{x+96}" y="94" class="name">{names[k]}</text>
<text x="{x+96}" y="118" class="reading">#{i+1} · α = {data["alpha"][i]:g}</text>
<path d="M{x} 132h192m-192 104h192m-192 29h192m-192 98h192" stroke="#b6cfce"/>
<polyline points="{curve}" fill="none" stroke="#0b7065" stroke-width="2.4"/>
<path d="{bars}" stroke="#285ca2" stroke-width="1.52"/>
<text x="{x+96}" y="385" class="reading">T = {i*data["dt"]:g}</text>
<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" stroke="white" fill="#774214"/>
<g class="highlight" opacity="{int(i==data['target'])}">
<rect x="{x-12}" y="67" width="216" height="326" rx="8" stroke="#ae581d" stroke-width="2.5" fill="none"/>
<path d="M{cx:.1f} 432V557" stroke="#ae581d" stroke-dasharray="4 4"/>
<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="#ae581d" stroke="#fff"/>
<animate attributeName="opacity" dur="12s" calcMode="discrete" values="{highlight}" repeatCount="indefinite"/>
</g></g>""")
    series = " ".join(f"{64+1080*i/(len(data['total'])-1):.1f},{557-121*v/6:.1f}"
                      for i, v in enumerate(data["total"]))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1196 610" role="img" aria-labelledby="title">
<title id="title">{title}</title>
<style>text{{font:16px system-ui,sans-serif;fill:#16394a}}.name{{font-weight:600;text-anchor:middle}}.reading{{text-anchor:middle;fill:#40586a}}@media(prefers-reduced-motion:reduce){{.highlight{{display:none}}}}</style>
<rect width="1196" height="610" fill="#fbfaf5" rx="12"/>
<text x="52" y="41" style="font-size:23px;font-weight:bold">{title}</text>
<text x="640" y="40" style="fill:#0b7065">{wave} |u|²</text>
<text x="915" y="40" style="fill:#285ca2">{teeth} (dB)</text>
<g text-anchor="end"><text x="45" y="142">24</text><text x="45" y="240">0</text>
<text x="45" y="271">0</text><text x="45" y="365">−80</text>
<text x="45" y="442">6</text><text x="45" y="560">0</text></g>
<text x="62" y="425">{power} Σ |uμ|²</text>
<path d="M64 436H1144M64 557H1144" fill="none" stroke="#b6cfce"/>
<polyline points="{series}" fill="none" stroke="#a4511f" stroke-width="1.65"/>
{"".join(plots)}
<text x="64" y="585">0</text><text x="600" y="585" text-anchor="middle">{time} T</text>
<text x="1144" y="585" text-anchor="end">238</text>
</svg>
"""


def capture_desktop(data):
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
    if (page.result.steps != data["steps"] or page.project.perturbation.seed != data["seed"]
            or page.sample_slider.value() != data["target"] or not page.hold.report.complete):
        raise RuntimeError("The desktop did not reproduce the default five-stage sweep")
    print("Desktop stages", [(s.name, s.frame+1) for s in page.hold.report.stages], flush=True)
    print("Normalized peak", page.hold.intensity[:, data["target"]].max(), flush=True)
    for language, name in (("en", "en"), ("zh-CN", "zh")):
        window.set_language(language)
        QtTest.QTest.qWait(150)
        window.grab()
        app.processEvents()
        if not window.grab().save(str(directory / f"desktop-{name}.png")):
            raise OSError("Unable to save desktop screenshot")
    window.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gallery", action="store_true")
    args = parser.parse_args()
    print(f"Website data PID {os.getpid()}", flush=True)
    data = sample()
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
        capture_desktop(data)
        for name, english in (("sweep.svg", True), ("sweep-zh.svg", False)):
            (ROOT / "docs/assets" / name).write_text(animation(data, english), encoding="utf-8", newline="\n")
    print("Sweep", data["steps"], "steps,", len(data["total"]), "samples")


if __name__ == "__main__":
    main()
