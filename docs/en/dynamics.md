# From complex fields to controlled experiments

[中文](../dynamics.md) · [Source setup](../../README.md#installation-from-source) · [Offline guide](../../examples/guide/README.md) · [GPU setup](cuda.md)

Start with a known period. Under **Examples → E09**, choose Yu’s published normalized inputs and press **F5**. When the run finishes, open **Analysis → Time dynamics**. Under **Window and bands**, keep frames 2000 to 4000 and click **Analyze**. This covers $T=\kappa t/2$ from 20 to 40. Both the peak intensity and total power outside the pump should oscillate with a period near 1.3386. Try the steady control at $\Delta=8$ over the same interval. The two observables no longer support a common breathing period.

## Check what the data support

| Data | Available measurements | Limits |
|---|---|---|
| Project JSON | Inspect inputs, prepare the field, run | Inputs alone do not describe the evolution. |
| Single-run HDF5 | Select frames, time windows and modes, measure and save | Analysis cannot increase the sampling rate of the original trajectory. |
| A run's `final_state` | Inspect the final spectrum, complex field and pump phases, or explicitly continue | Request `trajectory` or save one HDF5 run to measure periods and drift |
| CSV and SVG from guide scripts | Compare inputs, readings and trends between runs | Summaries cannot reconstruct the fields. Do not concatenate separate runs for an FFT. |

- Both ends of a time window are included. A separate frame index controls single-frame measurements. Recompute after dragging a selection, changing bands or changing the angular sample count. A denser fast-time grid improves peak sampling but cannot restore omitted physical modes.
 - Select two inclusive mode bands. By default they exclude every tooth driven with positive power anywhere on the path, counted once. The slow-time phase difference is $\arg(C_B C_A^*)$ in radians. The spectral right axis shows field phase in turns at one frame. Relative phase and pump-referenced dB use the cavity mode driven by pump 1.
- Sustained breathing requires a shared fundamental or compatible harmonics in two observables, with adequate sampling and complete cycles. Changing drive, decay or insufficient evidence yields a reason. Check the window length, leakage and adjacent peaks before interpreting a spectral maximum.
- Normalized readings use $T$ and cycles per $T$. With a calibrated reference-mode linewidth $\kappa_r$ in rad/s, the physical frequency is $f_T\kappa_r/2$. Lucas plots show kHz and the CSV also gives Hz. Available powers depend on coupling information. Do not replace errors, missing values or unresolved results with zero.

## Reproduce a result from the command line

Run these commands in PowerShell at the repository root after setting up the project environment. Use new output names under existing parent directories. Add `--lang zh-CN` or `--lang en` to any command.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pycme example E09-yu-v1 yu.json
& $py -m pycme run yu.json --output yu.h5 --backend cpu
& $py -m pycme analyze yu.h5 --first 2000 --last 4000 --size 4096 --output window.json --csv curves.csv
& $py -m pycme analyze yu.h5 --record window.json
```

`window.json` records the source, selection and readings separately. Reopening checks the trajectory and recomputes the measurements. Keep the original HDF5. Use either `--record` or a new selection. `curves.csv` is a long-form table of measurements, units, validity, reasons and sampled curves.

| Options | Meaning |
|---|---|
| `--first`, `--last`, `--frame` | Zero-based start, end and independent frame indices |
| `--bands -5 -1 -15 -6` | Inner and outer bands on the same side in Bao. Use `--include-pump` to retain the pump when selected. |
| `--order 8 --threshold-db -30` | Test an eight-mode lattice. Recheck weak lines at other thresholds. |
| `--main-radius 80 --far-window 360 440` | Main radius and absolute mode range on both sides for Cherenkov. Herr scans use 30 and 55…80. |

## Keep the original data in Python

```python
from pycme import analyze, example, run_project

project = example("E09-yu-v1")
result = run_project(project, backend="cpu")
if result.status != "completed":
    raise RuntimeError(result.message)
report = analyze(project, result, first=2000, last=4000, size=4096)
print(report.metrics["period"], report.metrics["reason"])
report.save("yu-analysis.json")
report.export_csv("yu-curves.csv")
```

The coordinate in `report.traces` is `time`. For `report.spectra` it is `frequency`. Only curves supported by the data are present. For an existing run, `pycme.archive.load_result(path)` returns `(project, result)`. Reopen a saved selection with `pycme.analysis.replay_analysis(project, result, path)`.

## Reproduce a literature comparison

The guide's `dynamics.py` calls the single-run solver once per case. For E10, export the script in the state-selection lesson or use the same source in the repository. Run this PowerShell command in the repository root with `$py` from above. The script creates the output directory and stops on an existing result file.

```powershell
& $py examples/guide/scripts/dynamics.py --case selection --out results/selection
```

Open `dyn-selection.svg` and inspect `dyn-selection.csv`. Seeds 42, 43 and 44 each have a free and a prepared run, differing only by the ±8 preparation. Each arm has three trials including unresolved outcomes. Read `inputs` for preparation and controls and `parent` for continuation. Retain a trajectory in the individual solve if you need the complex fields.

The table counts actual solves in the guide plots, including each continuation segment. `--full` expands selected controls or grids. Use the matching pyCME source when moving to a new machine.

| Case and `--case` | Runs | First check |
|---|---:|---|
| E09 `yu` | 3 | Printed inputs, SI conversion and steady control |
| E09 `lucas44`, `lucas-fine`, `lucas90` | 12, 6, 6 | Independent and inherited frequency curves. Low detuning can remain unresolved. |
| E09 `bao` | 1 | Mirror bands in phase, outer minus inner band on one side near 3.04 rad |
| E10 `selection` | 6 | Two preparations at each paired noise seed |
| E10 `branch`, `instability` | 10, 5 | Continuation path and finite dwell time |
| E10 `alternating` | 10 | Split eight equally spaced probes into even and odd groups. Compare neighbors and the full ring. |
| E11 `shift` | 4 | Keep the B initial field and include the zero-shift control. |
| E11 `map-a`, `map-b` | 9 each | Candidate states, external efficiency and storage. Extend unsettled points. |
| E12 `radiation`, `detuning` | 3 each | Track drift and distant peaks as the cubic term changes sign. Compare measured and analytical speeds. |
| E12 `herr` | 4 | Compare at maximum peak-to-mean ratio. Report scan speed and hold protocol. |

## When to refine

An earlier double-precision RK4 comparison of 23 v1 presets found a maximum relative field L2 difference of about $7.6\times10^{-12}$ between CPU and an RTX 40 series GPU at identical resolution. Eleven teaching grids exceeded $10^{-6}$ on step halving or window extension. These historical values apply only to those inputs and grids. Use `example(preset, refined=True)` or the commands below to prepare refined runs. Recheck custom projects independently.

| Preset | Refined N | Normalized step | Backends |
|---|---:|---:|---|
| `E09-bao-v1` | 513 | 0.000625 | CPU, CUDA |
| `E09-lucas90-v1` | 1537 | $\pi/6400$ | CPU |
| `E11-a-v1`, `E11-b-v1`, `E11-off-v1`, `E11-s49-v1`, `E11-s51-v1` | 1025 | 0.00125 | CPU, CUDA |
| `E12-weak-v1` | 2049 | 0.0003125 | CPU |
| `E12-strong-v1` | 513 | 0.0003125 | CPU, CUDA |
| `E12-herrplus-v1`, `E12-herrminus-v1` | 385 | 0.00015625 | CPU, CUDA |

```powershell
& $py -m pycme example E11-b-v1 b-fine.json --refined
& $py -m pycme run b-fine.json --output b-fine.h5 --backend cuda
& $py -m pycme analyze b-fine.h5
```

The refined B efficiency should be about 80.68%. All eleven refined configurations passed their respective time-step and mode-window comparisons. Width tests use a common stable step. Bao’s 513 to 769 comparison uses 3001 frames on both grids. Lucas’s 1537 to 1793 comparison uses $\pi/12800$ on both. Local maps, long continuation runs and points near bifurcations require independent checks. Field discrepancies remain at the low-detuning edge of the high-drive E09 scan, in the unperturbed alternating control of E10 and on E11 map A. Keep unresolved states and report the observation window and reproducible observables.
