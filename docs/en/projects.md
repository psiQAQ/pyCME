# Managing inputs, dispersion and scans

[简体中文](../projects.md) · **English** · [Analyze existing results and run case studies](dynamics.md)

## Two input conventions with a common solver

Choose **File → New project** (Ctrl+N) to start with a device or an independent normalized model. Set the mode count and select a sweep or a fixed operating point. During a sweep the device holds incident power P constant. The normalized model holds X = |F|² constant. Detuning still changes in both.

The new project dialog uses the default backend in global preferences. Enter a CPU mode count or choose a GPU window from the list. With saved defaults selected, the template fixes the mode count and protocol. If the GPU cannot use that window, the project keeps its input. Select CPU or explicitly choose a compatible window after opening it.

| Panel quantity | Input convention |
|---|---|
| Center frequency, FSR, second-order dispersion | THz, GHz and MHz, respectively, each after division by 2π |
| Single-photon shift, intrinsic loss, external coupling | g₀/2π in Hz/photon, κ₀/2π and κₑₓ/2π in MHz |
| Pump power, detuning and phase | mW, MHz and fraction of a cycle. A phase of 0.25 means π/2. Red detuning is positive |
| Slow time and RK4 step size | μs and ps. The dimensionless time is T = κt/2 |
| Normalized input | α = 2Δ₀/κ, d₂ = D₂/κ, X = 8g₀κₑₓP/(κ³ℏωₚ), with κ the total linewidth of the pumped mode |

The **Device** and **Normalized** buttons at the top left select independent sets of inputs, results and sample positions. The first switch from a valid device copies the inputs once and evaluates X at the starting pump frequency. Switch back to recover the original device. On later visits, keep the normalized draft (the default), convert again, use defaults or cancel. A normalized file with no device draft starts the device side from defaults. Normalized values never overwrite device parameters.

For example, both versions of the fixed-power sweep go from α = −2 to 3.1. With fixed P, X changes by about 2.636 ppm as the photon energy changes. See the [fixed-power example](fixed-power.md) for the constant-X approximation and the differences between the trajectories. For a normalized intensity plot alone, change the fast-time ordinate in the current device. Switching input systems selects a separate calculation.

Use **File → Save project as** (Ctrl+Shift+S) to write the active side's inputs to a new JSON file. After an edit, the dispersion preview shows the current input. Other result plots, HDF5 exports and spectrum CSV files still refer to the last run. Press F5 to run the new inputs before exporting their results. To use these parameters in new projects, choose **Settings → Use current parameters for new projects**. Open projects, literature presets and past results retain their original parameters. Save each side separately to keep both. Closing or replacing an edited draft prompts you to handle its changes.

In an uncalibrated model, the internal scales serve only to reuse the same CME integrator. Run this example in an environment containing pyCME to reconstruct dimensionless time and the complex modal field.

```python
from pathlib import Path
from pycme.normalized import normalized_project, scales
from pycme.grid import GridSpec, run_grid, save_grid, load_grid, hold_points

p = normalized_project(modes=97, stop=.05, finish=.1, samples=21)
rate, factor = scales(p.model)
r = p.run()
T, u = r.time * rate, r.amplitudes * factor

spec = GridSpec((-2, 0, 2), (2, 3), duration_s=.1/rate, samples=21,
                units="normalized", mode="scan")
scan = run_grid(p, spec)
path = Path("six-points.h5")
save_grid(path, scan)
loaded = load_grid(path)
held = hold_points(loaded, [0, 3], duration_s=.05/rate, samples=11)
print(len(loaded.points), len(held.points), held.status)
```

The first run should print `6 2 completed`. Change the path before saving again. This short example checks data flow. The 11 hold samples are insufficient for classification. The Python scan API measures duration in the solver’s internal seconds, so divide dimensionless time by rate. The desktop uses T directly.

## Sweep from noise to soliton extinction

The source launcher opens [Soliton formation and extinction](../../examples/soliton_sweep.json) with 97 modes and the complex initial field for seed 54. Press **F5** to integrate. Reopen the project under **Examples**. Run the defaults first.

1. Read slow time T along the evolution map. Detuning α is marked above the observation windows. Switch between intensity and spectrum without losing the current frame. Click a time to move all three plots together. The color scale stays fixed throughout each view.
2. Visit the primary comb, irregular MI, breather, single soliton and final continuous wave. If a stable single soliton is detected, the display opens in that window. The reference run has 4761 frames and selects frame 3941. The pump remains on after extinction. Changing the inputs may remove a stage. Use **Evidence** and the stage CSV for the measured windows, criteria and readings.
3. Use **Edit sweep path** to inspect, insert or remove interior points. Enter T and α in the normalized panel or μs and MHz in the device panel. Set the start, end of the ramp and final simulation time on the main panel. Equal successive detunings make a hold. Other segments are linear. The same field evolves continuously. Stage classification needs four internal holds followed by a final observation window. Insufficient sampling leaves decisions unresolved.
4. Save the inputs as a project JSON. The optional `scan.knots` array stores increasing `[time in s, detuning in rad/s]` pairs strictly between `start_s` and `stop_s`. Omitting it selects a single linear ramp. Export the result HDF5 to retain every complex field. Reopening it runs the window analysis again.

### Can the captured pulse recover?

Keep the completed run open or load its result HDF5. Under **Examples → Single-soliton stability**, select a source, a frame inside the stable window and a duration. The defaults evolve a control and 18 perturbed fields at the pump and detuning of that frame. Select **Run study**, then choose a row to compare the raw and translation-aligned relative errors in the complex field. One soliton must persist throughout the final window and the maximum aligned error must be at most one tenth of the initial perturbation. See [Section 20.5](../../examples/guide/en/chapters/20.md).

### Does a new initial field lead to capture?

Choose **Examples → Single-soliton capture**. Check the project input, first seed, number of trials, perturbation levels, backend and budget. Select **Run study**. The defaults repeat 83 sweeps from the beginning, with one control, 18 nearby initial fields and independent seeds 1000–1063. Read the single-soliton and all-five counts separately. A run can reach a single soliton even when breathing is unresolved. See [Section 25.6](../../examples/guide/en/chapters/25.md).

Start either study separately. Stopping keeps the trials already analyzed. The study JSON stores actual initial fields, settings, runtime information and readings. Stability records include both error traces and shifts. Use **Open trial input** to inspect the conditions or **Replay selected** to recalculate a full trajectory and export its HDF5. In a capture study, **Compare runs** reads another matching JSON, checks the paired initial fields and compares decisions. The CSV keeps one row for every trial, including pending ones.

## Compare runs in tabs

- Opening a project, example or literature preset creates a tab. These share a limit of ten. The 2D scan, seed ensemble and operating-region review each have one additional tab.
- Use **Duplicate** (Ctrl+Shift+D) to copy both input drafts. Edit the copy and press F5. The application runs one request at a time in submission order. Both waiting and running requests lock the source inputs. Shift+F5 withdraws the selected waiting job or requests a stop for the selected running job. Results stay with the submitting tab.
- Ctrl+W closes the current tab. Click a section heading to collapse it or drag to reorder it. F1 and the **Offline guide** button at the lower right open the relevant chapter. Source users can also rebuild the guide from **Help**.

## Select dispersion and the mode window

1. Choose **Polynomial** to set D₂ through D₅. The program evaluates Dᵢₙₜ(μ) = Σ Dⱼ μʲ/j!. In Device, enter Dⱼ/(2π) in the units on the right of each field. In Normalized, enter dⱼ = Dⱼ/κ, giving qμ = 2Σ dⱼ μʲ/j!. Set unused orders to zero.
2. Choose **Import JSON** or **File → Import → Dispersion JSON**. Check the units, reference frequencies, available span and active window. The curve leaves loss rates, center frequency and FSR intact. Add an **Integrated dispersion** plot. Device offers the spectrum’s horizontal coordinates and MHz or kHz. Normalized shows μ and qμ. Check whether the plot describes the current inputs or a computed frame.
3. **Preset** on a literature tab restores just the original dispersion. Explore alternatives in place. Where the mode indices agree and the curves differ, a dashed line shows the preset. **Edit → Restore loaded parameters and initial state** returns to the loaded file. **Examples → Restore literature preset** restores the full reference conditions.
4. A regular centered CPU window accepts 1 to 32767 modes. An even entry advances to the next odd count. The GPU lists only [compiled windows](cuda.md), and cases with required mode counts lock the field. Input tables, the initial field and memory can impose narrower limits. Existing asymmetric tables can keep or restore their original span.
5. Reducing a 101-mode table to 97 modes selects −48 through 48. The full table stays available and is the default export. You can also export just the active window. A request for 129 modes would lack 14 modes on each side. Supply the missing data or reduce the window. The program never interpolates or extrapolates.

### Three JSON formats

| Operation | File | Contents |
|---|---|---|
| Save project as and Open project | Project JSON | Replay snapshot with the initial field, solver settings and complete tables as needed |
| Import and export parameters | `*.parameters.json` | `pycme-parameters` v1. Device uses `physical` and `SI`. Normalized uses `dimensionless` and `1`, with T, X, α and u |
| Import and export dispersion | `*.dispersion.json` | `pycme-dispersion` v1. Device uses `physical`, `Hz` and `dint_hz`. Normalized uses `dimensionless`, `1` and `dint_normalized` |

Dispersion files require consecutive increasing integer `mu` including 0, with one finite value per mode and zero dispersion at mode 0. The inclusive `active_window` endpoints must lie inside the table and span 0. Optional metadata include `source`, `notes`, `date`, `case` and `description`. Device files can also record `omega0_hz` and `d1_hz`. The two representations cannot be interchanged. The four-column CSV described below imports both dispersion and losses. A headerless two-column CSV is unsupported. See the [five-mode examples](../../examples/guide/en/chapters/06.md).

Run the following from the checkout root with unused output names. Index 51 (zero based) corresponds to μ = +1. Dividing 12 MHz by the 100 MHz half-linewidth gives 0.12. Expect `97 (-48, 48)`.

```python
from pathlib import Path
import numpy as np
from pycme import (Project, Dispersion, configure_modes, dispersion_curve,
                   save_parameters, load_parameters)
from pycme.normalized import from_device

p = Project.load("examples/fixed_power.json")
device = configure_modes(p, modes=101)
path = Path("full.dispersion.json")
dispersion_curve(device).save(path)
curve = Dispersion.load(path, normalized=False)
small = configure_modes(device, curve=curve, modes=97)
assert dispersion_curve(small).mu.size == 101
again = configure_modes(small, modes=101)
np.testing.assert_array_equal(again.initial, device.initial)
np.testing.assert_allclose(again.model.dint, device.model.dint, rtol=1e-15)
q = from_device(small)
np.testing.assert_allclose(dispersion_curve(q).values[51], 0.12)
save_parameters(q, "sweep.parameters.json")
copy = load_parameters("sweep.parameters.json", normalized=True)
print(len(copy.model.mu), dispersion_curve(copy).active_window)
```

## Spectrum and playback

Run **Examples → Fixed-power sweep**. The slider ends on frame 641. Click **First frame** to its left, press play and pause near frame 241. The pump stops sweeping here. The pulse and power can still change.

| Question | What to do and what to look for |
|---|---|
| How do I read both traces? | Hover over a mode in **Spectrum**. Green intensity uses the left scale. Purple phase points use the right scale, fixed at ±0.5 turns. Switch off either **Intensity** or **Phase** to isolate one series. Horizontal zoom affects both. |
| Which frames are comparable? | The default fixed dB reference is one photon in device units or unit modal intensity in normalized units. You can select a linear scale, or set 0 dB to the cavity pump mode or strongest line of the current frame. Both references use the whole spectrum even when zoomed in. |
| How do I compare phases? | Use **φ** to choose the raw field phase or phase relative to the intracavity pump. Multiply turns by 2π to get radians. Initially all nonzero modes have phase points. Enable the threshold and enter `-40` dB to hide phases more than 40 dB below the strongest line. A line exactly at the threshold stays visible. |
| Why is a point missing? | A zero amplitude has no phase or finite dB value. A zero pump cannot serve as a reference. Choose fixed dB and raw phase to inspect the remaining modes. Rounding can affect the phases of very weak lines. |
| How do I follow a switch? | Enter a nonzero integer speed. The default is 20 fps. Use `-20` for reverse playback. **Every frame** displays all samples in order, slowing down when rendering takes longer. **Keep pace** follows elapsed time and may skip a switch. **Loop** resumes at the opposite end. Dragging, switching tabs and exporting pause playback. |

Each frame is one retained field sample. Integration steps and physical time between samples can vary. Inspect a switch with **Every frame** or use the arrow keys on the slider. **File → Export → Current spectrum CSV** freezes the selection when the dialog opens. It includes every mode, with raw phase in radians in `phase_rad` and blanks for zero amplitudes. Display thresholds, phase references and zoom leave the file unchanged. Use **Result HDF5** for the whole computed trajectory.

Scan, hold and batch tabs follow the selected record. A continuous sweep opens at the chosen crossing. Moving the cursor leaves the hold input at that point. A saved tail keeps the original frame indices and times. A single field has no playback controls. For statistics alone, rerun the task or open an archive with fields. E03 uses matching scales for computed and published distributions by default. E04 review notes stay with their operating point.

## Reading power and saving eta

Compare a pulse with two measurement locations at the same frame. Set the three panels to **Fast-time waveform**, **Cavity power** and **Through power**. Select **Total and comb** on both power plots and drag the shared slider. The solid line on the left includes every mode. The dashed line on the right excludes the pump. Scroll over either vertical axis to zoom it independently. Select **Link scales** before comparing heights. A dispersion curve and its reference start with linked scales. At the through port, incident light interferes with the field leaking out of the cavity, so the two totals can move in opposite directions. Compare [two frames of a fixed-power sweep](fixed-power.md) with the [equations](theory.md#reading-the-plots).

| Plot | Device | Uncalibrated normalized project |
|---|---|---|
| Fast-time waveform | θ/2π in turns, with a ps option. Start with normalized intensity or switch to envelope intensity or instantaneous circulating power in W | θ/2π and normalized intensity. Only valid scales are shown |
| Cavity | Round-trip mean power in W against time in μs. Divide by the FSR in Hz to recover energy in J | Mean normalized intensity against T |
| Through port | Average output power in mW, using the reference frequency of each mode | Output photon flux divided by incident photon flux. Enter η first |

The fast-time axis spans −0.5 to +0.5 turns with a fixed central zero. Its ends meet on the ring. The periodic grid has no duplicate endpoint, and a pulse crossing the boundary still counts as one region. Older calibrated normalized files retain their supplied scales and coupling. The program does not infer a device from them. Normalization is undefined if g₀ or the pump linewidth is zero.

Keep one to three panels with **+ Add plot** and **−**. You can display the same waveform twice at different zoom levels. **Reset zoom** at the upper right affects only its own plot. The app remembers plot types, order and options separately for physical and independently normalized projects. Adding reference scales to the latter keeps its layout. **Settings → Show hover help** is on by default. Pause over an axis, field or option to read its definition. On first loading an older layout, the spectrum keeps its horizontal axis and starts in fixed-reference dB with raw phase. Reselect a linear scale once if preferred.

**Vary the coupling fraction.** In an uncalibrated project, select relative output flux and change η from 0.25 to 0.5 after a run. With fixed complex drive F, X = |F|² > 0 and uniform linewidth and coupling across modes, the pump-filtered ratio quadruples. The total also contains a coherent pump term. This change uses the stored field. A physical change of coupling at fixed incident watts would generally change the drive and require another run. Calibration activates the actual device coupling.

**Save the analysis.** Use 0 < η ≤ 1 or clear the field to omit it. Saving a project writes the optional JSON field `postprocess.eta`. Exporting a single result writes the optional HDF5 root attribute `postprocess_eta`. The project contains the current inputs. The result retains the inputs and field of the last run. To share a project with an older reader that rejects the new JSON field, clear η and save to a new file. Older files without η open with a blank value.

In Python, `p = p.with_analysis_eta(0.5)` creates a project copy with the analysis setting. Use `p.save(path)` to save that copy. `p.to_json()` still returns the solver snapshot. Use `p.to_json(include_analysis=True)` to include the analysis setting. In `pycme.observables`, `circulating_power(p.model, r.amplitudes)` and `through_power(p, r.time, r.amplitudes)` both return `.total` and `.comb` in watts for calibrated runs. Use `relative_output(p, r.amplitudes, p.postprocess_eta)` for photon flux ratios in an uncalibrated run.

## General two-dimensional scans

1. Select **Simulation → Two-dimensional scan** from a project or case. The tab records its source and a snapshot of the inputs. Selecting the command again returns to the existing scan. To change its inputs, save the grid and holds, then choose **Simulation → Replace scan inputs from this tab** on the new source. Confirmation replaces the previous grid, holds and unsaved reviews.
2. Set the range and number of points on each axis. **Independent starts** uses the same initial state at every point. **Shared preparation** evolves once before branching. For **Continuous sweep**, enter the duration per row per direction. For **Step and hold**, enter the duration per point. These last two modes allow forward, reverse or round-trip execution. Each row starts independently.
3. Check the step size, sampling, final observation window and resource budget. The CPU can distribute independent tasks across processes. The GPU batches compatible points. A continuous sweep retains the project’s pump protocol and converts to the other coordinate system using the actual parameters at each point. The turning point can be inspected separately in both directions.
4. Click or drag a rectangle on a continuous-sweep layer, or use **Select all** to cover both directions. **Continue at fixed detuning** starts a separate run from the actual complex field at each selected point. Save the original map and the hold results separately. Choose layers such as energy, region count, spectral width or fluctuations. Record the automatic candidate and your assessment separately. A moving sweep alone cannot establish stability.
5. Save and reopen grid HDF5 files in the scan window. The default retains the complex field and statistics at each point. With light storage, replay after reopening to restore the fields. Full storage retains the requested trajectories. Open single-project JSON or single-run HDF5 files in the main window. The E03 and E04 literature batches use a separate seed-manifest workflow.

Existing project versions 1 and 2 remain readable. Higher dispersion orders, extended initial fields and modal data use JSON version 3 as needed. Saved `locks` describe legacy metadata. For an uncalibrated single run, HDF5 version 2 stores time as T. Multiply the internal double-precision complex field by the root attribute `amplitude_to_u` to recover u. CSV and command-line output use dimensionless values. Older calibrated HDF5 files use SI arrays and label the fixed-drive protocol `fixed_X`.

## Starting from measured dispersion and loss

Write the mode index, integrated dispersion and two energy loss rates to a UTF-8 CSV file. These five synthetic modes illustrate the column order and units. Save the contents as `modes.csv`.

```csv
mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv
-2,4,0.1,0.2
-1,1,0.2,0.2
0,0,0.3,0.2
1,1,0.4,0.2
2,4,0.5,0.2
```

The `mu` column must contain consecutive, increasing integers including 0. The second column is integrated dispersion in rad/s relative to a common ω₀ and D₁. It must be exactly zero at the pump. The last two columns are in s⁻¹ and must be nonnegative. If your instrument reports Hz, establish the physical meaning of each column first. Multiply ordinary frequency by 2π to obtain angular frequency. Keep the original measurement and handle instrument errors in a converted copy. The reader rejects missing, duplicate or out-of-order modes and performs no interpolation or fitting.

### Importing in the desktop application

1. Save any changes you wish to keep, then choose **File → Import → Mode table CSV**. Compare the original SI columns with the MHz columns after division by 2π and unit conversion. Replace the example center frequency, FSR, single-photon shift and pump settings. Cold-cavity frequencies must be positive and strictly increasing.
2. Check the PCG64 seed, RMS amplitude, sweep timing, output count and integration settings. After editing, select **Validate and preview**. The perturbation covers the modes in the table that fall within μ = −32…32. Confirm the displayed range. Desktop import uses the pump-split FFT. The five-mode Python example below illustrates the format with a specified complex field, so its initial state differs from this random perturbation.
3. Select **Confirm and create project**, then use **File → Save project as** to write a new JSON file. Select CPU for the five-mode example. If the RK4 linear stability check fails, first verify the units and maximum detuning, then reduce the step size. A successful preflight still calls for time-step and mode-window convergence checks.

### Creating the project in Python

Put this script in the repository root and run it in the project environment. The example uses synthetic frequencies and times chosen to check the formulas. When using a measured table, also change the center frequency, reference spacing, initial state, power and timing.

```python
from pycme import CME, Project, Scan
from pycme.archive import save_result

model = CME.from_csv("modes.csv", omega0=1000, d1=10, g0=0.8,
                     detuning=0.4, power=1e-33)
ramp = Scan(start_s=0, stop_s=0.5, end_rad_s=1.0)
project = Project(model, [0, 0.2j, 1, 0.1, 0], [0, 0.25, 0.5, 0.75, 1], scan=ramp)
project.save("five.json")
result = project.run()
save_result("five.h5", project, result)
print(result.status, result.amplitudes.shape)  # completed (5, 5)
```

Open `five.json` to inspect the project. Both the project and HDF5 file embed the original table text, so replay is independent of the CSV path. The table supplies the mode indices, dispersion and losses together. Supplying a second source such as `d2` is invalid. For an analytic model, see [seven_modes.json](../../examples/seven_modes.json).

## Checking fluctuations after the sweep

First generate `scan.h5` using the [fixed-power case](fixed-power.md). Run the following example in the same directory to examine the last 65 samples. For other files, choose an observation window appropriate to your physical question.

```python
from pycme.archive import export_spectrum, load_result
from pycme.observables import hold_statistics

project, result = load_result("scan.h5")
assert result.status == "completed", result.message
tail = hold_statistics(project, result, start_s=result.time[-65])
print(tail.samples, tail.count_range)  # 65 (1, 1)
export_spectrum("stop.csv", project, result, index=240)
```

The quantities `energy_span_j`, `peak_span_w` and `width_span_s` give the peak-to-peak ranges of intracavity energy, equivalent circulating peak power and full width at half maximum of the main peak, respectively. If any frame lacks a width, the width range is `None`. The statistics function returns `None` when the interval contains fewer than two samples or the project has no sweep.

## Files and errors

Run the following commands from the repository root to check a project without integrating. The options `--lang zh-CN` and `--lang en` change the language of messages and help while keeping the JSON field names intact. The seven-mode project should return `status` set to `valid`, `modes` equal to 7 and `samples` equal to 81.

```powershell
uv run --no-sync python -m pycme --lang zh-CN validate examples/seven_modes.json
uv run --no-sync python -m pycme --lang en validate examples/seven_modes.json
```

Version 1 of the project JSON contains `model_si`, the full initial state `initial.real/imag`, the sampling axis `time_s` and `solver`. The optional `scan` changes the detuning linearly from its initial value to `end_rad_s`, holding the initial value before `start_s` and the final value after `stop_s`. For random initial fields, the project also stores the seed, generator algorithm, NumPy version, mode range and root-mean-square amplitude.

In HDF5 version 1, `amplitudes` stores a complex128 field indexed by [slow-time sample, mode]. For a fixed pump, `reference_omega` is a one-dimensional mode axis. During a sweep the file stores a separate row for each sample time. On reading, the program checks the initial state, coordinates, shape, precision and status. Inspect `status` first. If it is `failed` or `cancelled`, use only the time range actually saved. Checkpoint restart is unavailable.

Export the project and results from the same run. The HDF5 root attribute `backend` distinguishes CPU from CUDA. After loading, inspect `result.runtime["backend"]`. A CPU environment can read GPU results and analyze saved fields. Replaying with `project.run()` uses the CPU. The five-mode example above runs only on the CPU. For GPU use, start with the [seven-mode example](cuda.md#running-from-source) and check supported windows, RK4 and the device environment. The program rejects mismatched trajectory inputs and existing output paths. For more than 100000 complex amplitudes, specify a file output explicitly. A CSV export alone cannot reconstruct the time history.

## Replaying a literature preset

Select E01 from the desktop **Examples** menu. First run **Small-signal gain** and compare the logarithmic slopes of the field amplitudes in modes ±8. Then run **Growth from weak noise** and examine the primary comb spacing. Press F1 on the case tab to open the [bundled offline lab guide](../../examples/guide/en/chapters/cases/E01.md). Sliders in that guide change only the analytic prediction.

The optional `preset` field in a saved project identifies the original preset and its version, for example `E01-noise-v1`. It records provenance. The actual SI parameters and initial arrays in the project determine the calculation. Older projects without this identifier use the conditions at load time as the comparison reference. The project JSON in HDF5 preserves the identifier. Spectrum CSV files exported from tagged projects include a `preset` column. CUDA results also append `backend` and `device` columns. Read columns by name. **Save project as** saves edited inputs, while the spectrum and HDF5 exports refer to the completed computation. Reopening a modified preset lists the changes. Choose **Restore literature preset** to recover the original conditions.

### Read a frame from a segmented project

The [E06](../../examples/guide/en/chapters/cases/E06-lab.md) interventions and [E07](../../examples/guide/en/chapters/cases/E07-lab.md) in the source edition use segments. Choose the E07 single-FSR example with the bare-pump reference. Press F5 and inspect 0.105 µs. There is one frame at the switch. The field carries over from the preceding segment, while frequencies and detuning already follow the third row. Duplicate the tab with Ctrl+Shift+D, change the last switch to 0.120 µs and run the copy for comparison.

- **File → Save project as** stores the complete version 4 JSON. The requested grid in `time_s` is merged with switch times to form the output grid. The detuning reference in `protocol.reference` is `bare` or `shifted`. Each row gives `start_s` in seconds, `detuning` in rad/s and `shifts_hz` as pairs of relative mode index and absolute shift in Hz. Normalized interventions use `drive_x` for drive strength. Convert the µs and MHz shown in the editor before writing these fields.
- **File → Export → Result HDF5** saves the computed result. Segmented files use version 3 and a zero-based `segment_index` per frame. Device arrays `cold_omega` and `reference_omega` use one row per segment. Uncalibrated normalized results store `alpha`, `drive_x` and `dint_normalized` per segment and use T for time. After interruption check the status and the actual sample range first.
- **File → Export → Current spectrum CSV** uses the selected result frame. Save the project to retain a schedule that a static dispersion or parameter file cannot express. For [E08](../../examples/guide/en/chapters/cases/E08-lab.md), changing the analysis value of η updates the readout only. Away from η = 1 the lossless through-port test no longer applies.

## Replaying E03 and E04 from a seed manifest

To repeat a hundred sweeps, you can retain just the starting seed, sample count and conditions needed for replay. Each batch writes one `seeds.json` file. E03 uses consecutive seeds. E04 uses one preparation seed and an ordered list of target coordinates. The file also records the following information.

- Preset version, cavity parameters, pump and detuning protocols, retained modes, padded length, noise modes and amplitude, output time grid, integration method, step size and precision.
- pyCME version and computation identifier, Python, NumPy, SciPy, system, processor and thread settings. The source build derives its identifier from the sources used for computation and analysis. The portable build uses the executable.
- CPU manifests record the process limit. [CUDA manifests](cuda.md) additionally record group size, GPU, driver API, CuPy, runtime, GPU code and actual kernel identifier. Replay uses the backend recorded in the manifest.

**The seed fixes only the starting point of sampling.** To reconstruct the initial state, the program must draw two normal variates for each mode in the same order. Reconstructing a trajectory also requires the same integration steps and sampling times. RK4 shortens the final step of an interval to hit an output time. One integer cannot recover all these conditions. New random initial fields use `PCG64-center-out-v2` to assign independent complex Gaussian draws in the order 0, +1, −1, +2, −2 and so on within the specified band. Stored and integrated modes stay in increasing order. Older `PCG64-normal-pairs-v1` files assigned draws in ascending mode order. Reopening a saved project preserves the actual array. Review any environment or implementation differences before replaying a manifest.

### Recomputing one trajectory from the command line

Use the existing Python environment from the repository root. This example creates an E03 CPU manifest for seeds 42 and 43. Creation and inspection skip integration. Choose a new directory.

```powershell
uv run --no-sync python -c "from pycme.replay import SeedBatch; from pycme.study import Study; SeedBatch.create('two-seeds', Study(seed=42, count=2, workers=2))"
uv run --no-sync python -m pycme replay two-seeds
```

The value `inputs_only` means that only inputs are stored. Check that `differences` is empty, then replay the second task using numbering that starts at 1. With the defaults of 513 modes, 2.5 ps and 801 frames, one trajectory can take several minutes.

```powershell
uv run --no-sync python -m pycme replay two-seeds --task 2
```

After completion, check seed 43, the actual step count `steps`, sample count `samples` and final time `end_s`. This example should have 801 frames and end at 2 µs. In the final frame, `peaks` counts connected half-height regions on a periodic domain. The value `width_s` gives the width at half maximum of the strongest peak, or `null` if crossings are missing. The program also reports intracavity energy `energy_j`, equivalent peak power `peak_w` and the photon-number-weighted standard deviation of frequency `bandwidth_hz`. In E04, `delta` and `x` are the target coordinates after the jump.

E03 keeps the incident power in watts constant. The pump photon energy changes with detuning. In command-line output, `scan_end_delta` gives the planned final detuning of 12.42, and `initial_x` gives the initial normalized pump intensity of about 18.90520. The final X is about 18.90527. The per-task CSV retains the columns `delta` and `x`. In E03 they contain the planned final detuning and initial intensity, respectively. In E04 both refer to the target point.

For statistics on both trajectories, use `--all` to recompute from the beginning. The following command writes no result file.

```powershell
uv run --no-sync python -m pycme replay two-seeds --all
```

First check `status`, `completed` and `failed`. With valid E03 samples, `peak_counts[k]` counts samples with exactly k regions and `peak_cdf[k]` gives the cumulative fraction with at most k regions. Both arrays start at 0 peaks. Verify that the sum of counts equals the completed total. The field `peak_mode` lists all modes of the count distribution, `single_ci_95` gives the exact 95% binomial interval for the single-peak fraction, and `figure_cdf_distance` gives the maximum absolute difference from the cumulative fractions read from Fig. 1(b). The definitions match [E03 in the offline guide](../../examples/guide/en/chapters/cases/E03.md).

To check the arithmetic yourself, select **Export → Copy region counts** in the desktop window or copy the `peak_counts` array from the command above. Open the [offline guide](../../examples/guide/README.md) and paste the array into the E03 count exercise (`#checkCounts`). In the CPU environment used here, seeds 42 and 43 gave `[0, 0, 0, 0, 1, 1, 0, 0, 0]` for the teaching example. With center-out initialization, one trace has four peaks and the other has five. The 95% interval for the single-peak fraction runs from 0 to 84.19%, and the maximum absolute difference in cumulative fraction is 0.2380. A partial run copies only counts already recorded. Check the completed total against the planned total separately. This step requires no result file. In the guide, you can also choose an observation time and click **Load counts for 1000 runs** to inspect the GPU research sample. **Restore CPU example** returns to the two CPU seeds. Both actions replace the contents of the input box and leave desktop data unchanged.

To save per-task statistics at the same time, add `--csv` **before starting the run**. Executing this example separately repeats the calculation. Existing files are protected. If you compute only one trajectory, the remaining rows are marked `not_run`. The E04 command-line CSV includes the program’s candidate and the comparison with the paper. For an independent assessment, use the desktop option to hide these labels.

```powershell
uv run --no-sync python -m pycme replay two-seeds --all --csv two-seeds.csv
```

### Reading the complex field in Python

Python API indices start at 0. Put the following code in a Python script in the repository root. Keep the main-entry guard when a batch uses multiple processes so that child processes cannot relaunch the entire batch.

```python
from pycme.cuda_replay import open_seed_batch

if __name__ == "__main__":
    batch = open_seed_batch("two-seeds")
    batch.run(index=1)
    row = batch.report().rows[1]
    if row.status != "completed":
        raise RuntimeError(row.message or row.status)
    record = batch.record(1)
    print(row.seed, record.fields.shape, record.time[-1])
```

Expect seed 43, a complex-field shape of (801, 513) and a final time of 2 × 10⁻⁶ s. Read the corresponding mode indices from `record.project.model.mu`. On each E04 replay, the program prepares the field from the seed for 200 ns, then jumps separately from that same field to each requested operating point. For a CPU batch, use `from pycme.replay import SeedBatch` and `from pycme.study import representatives`, then create a four-point manifest in a new directory with `SeedBatch.create("four-points", representatives(seed=42))`.

### What you can recover

The current session retains each row’s status and observables and the four most recent trajectories. For older rows, `record(i)` returns `None`. Recompute one using `run(index=i)`. Repeating a row replaces it. Repeating the batch recomputes the statistics. Cancellation, interruption, failure and tasks that never started are shown separately. When you reopen a manifest, all rows return to the unrun state. The manifest cannot tell you how much of the previous run completed. Export statistics or save your independent review explicitly to keep them. Each manual assessment stays tied to the original manifest and target order.

The program blocks replay under the original conditions if it detects environment differences. Run the inspection command without `--task` or `--all`. Compare `current_values` in the output with the matching entries in `seeds.json` under `environment`. If only `settings` differs, check the thread settings and NumPy CPU feature switches in the launch terminal one by one. An unset value is recorded separately from an explicit value of 1. Use the original application and environment and keep the manifest intact. To change environments deliberately, create a separate batch and compare the two independently.

The manifest contains no interpreter, library files or computed results. Identical version labels cannot guarantee bitwise floating-point agreement across machines. **Replay in the same environment, convergence under step refinement and agreement with a paper are three independent checks.**
