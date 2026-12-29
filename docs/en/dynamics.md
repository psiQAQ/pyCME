# From complex fields to controlled experiments

[中文](../dynamics.md) · [Source setup](../../README.md#installation-from-source) · [Offline guide](../../examples/guide/README.md) · [GPU setup](cuda.md)

Start with a known period. Under **Examples → E09**, choose Yu’s published normalized inputs and press **F5**. When the run finishes, open **Analysis → Time dynamics**. Under **Window and bands**, keep frames 2000 to 4000 and click **Analyze**. This covers $T=\kappa t/2$ from 20 to 40. Both the peak intensity and total power outside the pump should oscillate with a period near 1.3386. Try the steady control at $\Delta=8$ over the same interval. The two observables no longer support a common breathing period.

## Check what the data support

| Data | Available measurements | Limits |
|---|---|---|
| Project JSON | Inspect inputs, prepare the field, run | Inputs alone do not describe the evolution. |
| Single-run HDF5 | Select frames, time windows and modes, measure and save | Analysis cannot increase the sampling rate of the original trajectory. |
| Grid endpoint or study snapshot | Spectrum, spatial structure, power | Replay a full trajectory before measuring a period or drift. |
| Retained batch frames or a stop-and-hold segment | Analyze the available contiguous record | Sparse records disable temporal analysis. Uneven samples are excluded from a uniform FFT. |

- Both ends of a time window are included. A separate frame index controls single-frame measurements. Recompute after dragging a selection, changing bands or changing the angular sample count. A denser fast-time grid improves peak sampling but cannot restore omitted physical modes.
- Select two inclusive mode intervals. The pump at $\mu=0$ is excluded by default. The phase lag between slow power oscillations is $\arg(C_B C_A^*)$ in radians. The right axis of the instantaneous cavity spectrum shows optical field phase in turns.
- Sustained breathing requires a shared fundamental or compatible harmonics in two observables, with adequate sampling and complete cycles. Changing drive, decay or insufficient evidence yields a reason. Check the window length, leakage and adjacent peaks before interpreting a spectral maximum.
- Normalized time is $T$, with frequency in cycles per $T$. Given the pump linewidth $\kappa$ in rad/s, the physical frequency is $f_T\kappa/2$. Lucas study tables show kHz and their CSV files include Hz. Port measurements depend on the available coupling information. Keep missing and unresolved values distinct from zero.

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

## Run a controlled comparison

On an E09–E12 page, open **Analysis → Case study** and choose a study, mode and backend. Studies use their own protocols. Editing a single-run project leaves those inputs intact. Start in an empty directory. Click a plotted point or a row, then **View full run**. This recomputes the trajectory if only its endpoint is stored. Use **Analyze selection** to inspect the available data.

The table counts tasks with default settings, including each continuation segment. Research mode increases the number or range of comparisons. Check the convergence of individual runs separately.

| Case and command name | Teaching | Research | First check |
|---|---:|---:|---|
| E09 `yu` | 3 | 4 | Printed inputs, device conversion and steady control. Research adds 321 modes. |
| E09 `lucas44`, `lucas-fine`, `lucas90` | 6 each | 46, 42, 34 | Read independent preparation and continuation separately. The low-detuning edge may be unresolved. |
| E09 `bao` | 1 | 2 | Mirror bands in phase, same-side outer minus inner about 3.04 rad. Use one CPU worker. |
| E10 `selection` | 6 | 128 | Paired fields differ only by the ±8 preparation. The denominator is 3 or 64 pairs. |
| E10 `branch`, `instability` | 10, 5 | 36, 9 | Continuation and finite dwell time. Extending the instability study also refines its research grid. |
| E10 `alternating` | 6 | 50 | Compare even and odd sets of eight stationary probes with the ring average. |
| E11 `shift` | 4 | 22 | Use the same initial B field, including a control with the shift turned off. |
| E11 `map-a`, `map-b` | 9 each | 81 each | Read candidate state, external efficiency and storage separately. Extend unsettled points. |
| E12 `radiation`, `detuning` | 3, 3 | 11, 6 | Drift and the far peak both reverse with third-order dispersion. Compare measured and analytical speeds against detuning. |
| E12 `herr` | 4 | 4 | Measure at the largest peak-to-mean ratio. Distinguish scan rate changes from longer holds. |

These commands run a free and a seeded case for each of 42, 43 and 44. Task 2 retrieves or recomputes the seeded member of pair 42. CLI task numbers start at 1, Python indices at 0.

```powershell
& $py -m pycme case-study selection pairs --mode teaching --seed-start 42 --pairs 3 --workers 2 --backend cpu --csv pairs.csv
& $py -m pycme case-study selection pairs --inspect
& $py -m pycme case-study selection pairs --task 2 --output seeded.h5
```

```python
from pycme.case_study import load_case_study

study = load_case_study("pairs")
print(study.statistics)
project, result = study.replay(1)
```

You can also start a separate study with `pycme.run_case_study("selection", folder="new-pairs", mode="research", backend="cpu")` in Python. Guard a Windows multiprocessing entry point with `if __name__ == "__main__":`.

- `--seed-start` and `--pairs` apply to `selection` only, for 1–512 consecutive pairs. The efficiency maps alone take `--grid-size`, `--delta-span` and `--power-span`. Choose an odd side length from 3 to 31, a detuning half-width and a relative power half-width. A CLI value of `0.1` means 10% in the interface.
- CPU runs take 1, 2 or 4 workers. CUDA uses one host process and groups runs within the working budget. Continuation requires the preceding endpoint. Reduce CPU workers if the estimate exceeds 1 GiB. Check workload and sampling before using `--extended`.
- Paired studies keep seeds, preparation, environment, replay identifiers and readings. Other studies also keep endpoint fields. Add `--full` for a separate HDF5 per run. Retain the entire folder. After interruption, add `--resume` to the same configuration, choosing a new CSV name or omitting the export. `--inspect` and `--task` take their settings from the archive. A changed environment can still read summaries or stored full results. For a new computation in that environment, start a separate study.

## When to refine

For the 23 v1 projects, double-precision RK4 with matching inputs and outputs on CPU and an RTX 4070 Ti SUPER gave a maximum relative field L2 difference of about $7.6\times10^{-12}$. Eleven teaching grids exceeded $10^{-6}$ when halving the step or widening the window. For the presets below, use **Analysis → Case study → Refine preset in a new tab** or `example(preset, refined=True)`. This starts from the original preparation. Recheck any custom inputs separately.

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
