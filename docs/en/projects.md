# Managing inputs, dispersion and scans

[简体中文](../projects.md) · **English** · [Analyze a trajectory and reproduce figures](dynamics.md) · [Script index](../../examples/guide/script-index.json)

## Two input conventions with a common solver

Choose **File → New project** (Ctrl+N) for a device or an independent normalized project. Start with a fixed point or ramp and edit each laser under **Pumps and sweep paths**. Use power for a device and X = |F|² for normalized inputs.

The new project dialog uses the default backend in global preferences. Enter a CPU mode count or choose a GPU window from the list. With saved defaults selected, the template fixes the mode count and protocol. If the GPU cannot use that window, the project keeps its input. Select CPU or explicitly choose a compatible window after opening it.

| Panel quantity | Input convention |
|---|---|
| Center frequency, FSR, second-order dispersion | THz, GHz and MHz, respectively, each after division by 2π |
| Single-photon shift, intrinsic loss, external coupling | g₀/2π in Hz/photon, κ₀/2π and κₑₓ/2π in MHz |
| Pump power, detuning and phase | mW, MHz and fraction of a cycle. A phase of 0.25 means π/2. Red detuning is positive |
| Slow time and RK4 step | μs and ps. Normalized slow time T = κᵣt/2 |
| Normalized input | α = 2Δ/κᵣ, d₂ = D₂/κᵣ, X = 8g₀κₑₓP/(κᵣ³ℏωₚ). κᵣ is the loaded linewidth of the common reference mode and κₑₓ the coupling rate of the driven mode |

**Device** and **Normalized** keep separate inputs, results and frame positions. Conversion maps each explicit power node to X at the laser frequency at that instant, then connects the new values according to the power column. Return to the device to recover the original inputs. Subsequent switches can reuse the copy or regenerate it. Dimensionless inputs alone cannot determine a device uniquely.

For example, both versions of the fixed-power sweep go from α = −2 to 3.1. With fixed P, X changes by about 2.636 ppm as the photon energy changes. See the [fixed-power example](fixed-power.md) for the constant-X approximation and the differences between the trajectories. For a normalized intensity plot alone, change the fast-time ordinate in the current device. Switching input systems selects a separate calculation.

Use **File → Save project as** (Ctrl+Shift+S) to write the active side's inputs to a new JSON file. After an edit, the dispersion preview shows the current input. Other result plots, HDF5 exports and spectrum CSV files still refer to the last run. Press F5 to run the new inputs before exporting their results. To use these parameters in new projects, choose **Settings → Use current parameters for new projects**. Open projects, literature presets and past results retain their original parameters. Save each side separately to keep both. Closing or replacing an edited draft prompts you to handle its changes.

## Edit several pumps

Open the [multi-pump project](../../examples/multi_pump.json) and click **Edit nodes**. Pump 1 drives μ = 0, pumps 2 and 3 share μ = 2. Complex drives on a shared mode add before taking intensity. Compare the cavity and port readings at half a turn of relative phase with an in-phase input.

1. Use − and + by the total to remove the selected pump or append one. The arrows beside its number change selection. Numbering starts at one and closes gaps after removal. Each laser can target any retained mode. Curves follow surviving pumps. Reselect a source when its pump is removed.
2. Time starts at zero with both detuning and power specified. Later rows can define either quantity or both. Grey italic values preview independent interpolation and remain blank on export. Committing a decimal time sorts the whole row. Each pump needs distinct times.
3. Each target has its own arrival rule. The default is linear. For an abrupt switch-off set power to zero and select **Hold then jump** for power. Detuning has an independent rule. Each column holds its final value through the latest node of any pump. The preview follows the current laser by default, with solid detuning on the left and dashed power on the right. Expand the group list for several pumps or select all.
4. Enter phase in turns. Files store radians. Fixed phases keep the input, locked random phases keep the draw until redrawn, and per-run random phases are drawn on submission. Preserve the realized initial field and all phases for replay. Viewing a result never redraws them.

**Display and locking.** Positive detuning places the laser below the reference. Switching the display between the driven cold resonance and the equidistant grid preserves the laser path. On a device edit, the default cold-detuning lock follows the resonance. Alternatively lock absolute laser frequency after calibration or normalized grid offset without calibration. The common reference defaults to μ = 0 and may be any retained mode with positive linewidth. Read-only local α uses each driven mode’s own linewidth.

**Exchange paths.** Export all pumps to UTF-8 JSON for complete node metadata or UTF-8 CSV for editing rows. Keep headers, units, pump numbers and repeated per-pump fields consistent. Use decimal points. Import replaces the paths in the dialog. Apply to update the project. Save the entire project for replay because a path file omits the device, initial field and solver.

## Integration and sampling

For RK4 set the step h and positive integer K. For endpoint t the step count is n = floor(t/h) and the terminal time is nh. Save the initial frame and every Kth step, at frequency 1/(Kh), for 1 + floor(n/K) frames. Discard the substep remainder. All whole steps after the last sample still contribute to the terminal state. The derived readings are read-only.

With h = 0.1, K = 4 and t = 1.05, ten steps reach 1.0 and only 0, 0.4 and 0.8 are saved. A node at 0.13 is red because it misses a step, 0.2 is blue because it hits an unsampled step, and 0.4 is green. Hover to inspect the nearest step and sample. Snap one row or all rows of the selected pump. Conflicting rows keep their times. Moving the last node can change the planned duration.

Without snapping, RK4 queries the paths at its stage times and does not split a step at a node. A jump takes its new value at the target time. Short changes can be missed. Reduce h to check integration and K to check observation. With fixed realized inputs on one backend, changing K alone preserves shared RK4 frames and the terminal state. CPU DOP853 chooses steps by tolerance, segments at nodes and samples at the specified output interval. There is no fixed step to align to.

## Sweep from noise to soliton extinction

The source launcher loads [Soliton formation and loss](../../examples/soliton_sweep.json), 97 modes with seed 5. Press F5 to start a continuous run of 95200 steps.

1. Read slow time T along the evolution map. Detuning α is marked above the observation windows. Switch between intensity and spectrum without losing the current frame. Click a time to move all three plots together. The color scale stays fixed throughout each view.
2. Visit the primary comb, irregular MI, breather, single soliton and final continuous wave. If a stable single soliton is detected, the display opens in that window. The reference run has 4761 frames and selects frame 3941. The pump remains on after extinction. Changing the inputs may remove a stage. Use **Evidence** and the stage CSV for the measured windows, criteria and readings.
3. Try holds and reversals in the node table. With identical initial conditions, steps and phases, compare K = 20 and K = 80 on the original path. These give 4761 and 1191 frames. The coarser output leaves several windows including breathing unresolved because there are too few observations.
4. Save the project and export a result HDF5. The project retains nodes. The result stores the fields at saved times and the realized inputs.

### Does a captured soliton recover?

Run the [sweep script](../../examples/guide/scripts/sweeps.py) with `--case sweep-stability`. Start the control and perturbed runs from the same representative single-soliton frame. Hold detuning and power and check recovery. Add `--full` for three kick sizes.

### Does another initial field lead to capture?

Use `--case sweep-initial --full` to perturb a common launch and `--case sweep-capture` for independent noise, eight seeds by default. Retain unresolved outcomes. Count single-soliton capture separately from observing all five stages. See the [script directory](../../examples/guide/README.md) for commands, figures and CSV.

## Compare runs in tabs

- Open a project or example in a new tab. Up to ten tabs can be open at once.
- Use **Duplicate** (Ctrl+Shift+D) to copy both input drafts. Edit the copy and press F5. The application runs one request at a time in submission order. Both waiting and running requests lock the source inputs. Shift+F5 withdraws the selected waiting job or requests a stop for the selected running job. Results stay with the submitting tab.
- Ctrl+W closes the current tab. Click a section heading to collapse it or drag to reorder it. F1 and the **Offline guide** button at the lower right open the relevant chapter. Source users can also rebuild the guide from **Help**.

## Select dispersion and the mode window

1. Choose **Polynomial** to set D₂ through D₅. The program evaluates Dᵢₙₜ(μ) = Σ Dⱼ μʲ/j!. In Device, enter Dⱼ/(2π) in the units on the right of each field. In Normalized, enter dⱼ = Dⱼ/κ, giving qμ = 2Σ dⱼ μʲ/j!. Set unused orders to zero.
2. Choose **Import JSON** or **File → Import → Dispersion JSON**. Check the units, reference frequencies, available span and active window. The curve leaves loss rates, center frequency and FSR intact. Add an **Integrated dispersion** plot. Device offers the spectrum’s horizontal coordinates and MHz or kHz. Normalized shows μ and qμ. Check whether the plot describes the current inputs or a computed frame.
3. **Preset** on a literature tab restores just the original dispersion. Explore alternatives in place. Where the mode indices agree and the curves differ, a dashed line shows the preset. **Edit → Restore loaded parameters and initial state** returns to the loaded file. **Examples → Restore literature preset** restores the full reference conditions.
4. A regular centered CPU window accepts 1 to 32767 modes. An even entry advances to the next odd count. The GPU lists only [compiled windows](cuda.md), and cases with required mode counts lock the field. Input tables, the initial field and memory can impose narrower limits. Existing asymmetric tables can keep or restore their original span.
5. Reducing a 101-mode table to 97 modes selects −48 through 48. The full table stays available and is the default export. You can also export just the active window. A request for 129 modes would lack 14 modes on each side. Supply the missing data or reduce the window. The program never interpolates or extrapolates.

### Four kinds of files

| Operation | File | Contents |
|---|---|---|
| Save project as and Open project | Project JSON | Replay snapshot with the initial field, solver settings and complete tables as needed |
| Import and export parameters | `*.parameters.json` | `pycme-parameters` v1. Device uses `physical` and `SI`. Normalized uses `dimensionless` and `1`, with T, X, α and u |
| Import and export dispersion | `*.dispersion.json` | `pycme-dispersion` v1. Device uses `physical`, `Hz` and `dint_hz`. Normalized uses `dimensionless`, `1` and `dint_normalized` |
| Import and export paths | JSON or CSV | All pumps, units, locks and explicit nodes. JSON uses `pycme-pumps` v1 |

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
| Compare frames | The default dB reference is one photon or unit normalized modal intensity. You can switch to linear units or choose a 0 dB reference per frame. Pump-referenced dB and relative phase use the cavity mode driven by pump 1. The strongest line can also set 0 dB. Zooming preserves the reference. |
| How do I compare phases? | Use **φ** to choose the raw field phase or phase relative to the intracavity pump. Multiply turns by 2π to get radians. Initially all nonzero modes have phase points. Enable the threshold and enter `-40` dB to hide phases more than 40 dB below the strongest line. A line exactly at the threshold stays visible. |
| Why is a point missing? | A zero amplitude has no phase or finite dB value. A zero pump cannot serve as a reference. Choose fixed dB and raw phase to inspect the remaining modes. Rounding can affect the phases of very weak lines. |
| How do I follow a switch? | Enter a nonzero integer speed. The default is 20 fps. Use `-20` for reverse playback. **Every frame** displays all samples in order, slowing down when rendering takes longer. **Keep pace** follows elapsed time and may skip a switch. **Loop** resumes at the opposite end. Dragging, switching tabs and exporting pause playback. |

One frame is a saved complex field. To check a jump, use **Every frame** or focus the slider and step with the arrow keys. **File → Export → Current spectrum CSV** saves all modes at the selected frame. `phase_rad` is in radians and remains blank at zero amplitude. Display thresholds and references leave the file unchanged. CLI `run --csv` exports the terminal state. Use **Result HDF5** for all samples and the terminal state.

## Reading power and saving eta

Open the multi-pump project with a fast-time waveform, cavity power and through power. Each evolution plot has independent selectors. The left axis is required and the right can be **None**. For cavity and port choose total, comb, pumped modes or one signed mode number. Input power and detuning use pump numbers, independently on each side. Link the scales when units match.

- With time on the horizontal axis, put power on the left and detuning on the right. Switching the horizontal axis to any pump’s detuning removes detuning from both vertical lists. Waterfalls stay in time order.
- Reversals and holds keep chronological order. Click a curve for the nearest frame, cycle through repeated crossings, or expand **Local time**. Turns and jumps use real samples. The plots share the selected frame.
- The default pumped set counts each mode with any positive input along the path once. **Dynamic pumped modes** counts only modes with positive input at that instant. After the last laser driving a mode switches off, that mode joins the comb. Coherent cancellation does not count as switching off. The two groups sum to the total and changing classification does not reintegrate.

| Plot | Device | Uncalibrated normalized project |
|---|---|---|
| Fast-time waveform | θ/2π in turns, with a ps option. Start with normalized intensity or switch to envelope intensity or instantaneous circulating power in W | θ/2π and normalized intensity. Only valid scales are shown |
| Cavity | Round-trip mean power in W against time in μs. Divide by the FSR in Hz to recover energy in J | Mean normalized intensity against T |
| Waveguide | Mean through power in mW, using modal reference frequencies | Normalized output power `X_out` requires η. Divide by X for the relative photon flux with one active pump |

Fast time covers −0.5 to +0.5 turns with zero in the middle. The endpoint is included only once. A pulse wrapping across it counts as one region. Normalization requires positive g₀ and a positive reference linewidth.

Keep one to three panels with **+ Add plot** and **−**. You can display the same waveform twice at different zoom levels. **Reset zoom** at the upper right affects only its own plot. The app remembers plot types, order and options separately for physical and independently normalized projects. Adding reference scales to the latter keeps its layout. **Settings → Show hover help** is on by default. Pause over an axis, field or option to read its definition. On first loading an older layout, the spectrum keeps its horizontal axis and starts in fixed-reference dB with raw phase. Reselect a linear scale once if preferred.

**Coupling fraction.** In an uncalibrated single-pump project select **Normalized output power**. At fixed complex drive and cavity field with uniform linewidths, changing η from 0.25 to 0.5 quadruples the comb reading. The total includes residual pump interference. Editing this analysis parameter only recomputes readings. `X_out` still shows leakage after switch-off. Changing device coupling at fixed watts requires a new solve.

The optional η must satisfy 0 < η ≤ 1. Project JSON uses `postprocess.eta` and HDF5 uses `postprocess_eta`. In Python create a copy with `p.with_analysis_eta(0.5)`. For programmatic output select curves such as `through_total` in `Simulation` and inspect `result.units`.

## Run once from a configuration

Activate the project environment and work at the source root. The first command validates input. The second requests stage readings. The third keeps the sampled trajectory and exports the terminal spectrum. Choose new output file names.

```powershell
python -m pycme validate examples/multi_pump.json
python -m pycme run examples/soliton_sweep.json --outputs stage_metrics
python -m pycme run examples/multi_pump.json --output multi.h5 --csv final.csv
```

Run this code at the root. It edits the second laser’s power in memory. JSON arrays and Python lists use zero-based indices. Output requests number pumps from one.

```python
from pycme import Simulation

sim = Simulation.load("examples/multi_pump.json")
sim.config["pumps"][1]["nodes"][0]["power"] = 0.1
sim.config["sample_every"] = 10
sim.project()
result = sim.run(outputs=[
    "cavity_total", "cavity_pump", "cavity_comb",
    {"quantity": "through_mode", "mode": 2, "name": "line"},
    {"quantity": "input_power", "pump": 2, "name": "source"},
    {"quantity": "detuning", "pump": 3, "name": "offset"},
    "final_spectrum",
])
if result.status != "completed":
    raise RuntimeError(result.message)
print(result.summary["steps"], result.summary["samples"])
print(result.curves["time"][-1], result.final_state.time, result.units["time"])
print(result.curves["source"][0], result.units["source"])
print(result.metrics["final_spectrum"])
continued = Simulation(result.hold(duration=1.)).run()
print(continued.status, continued.final_state.time)
```

Expect 2407 steps, 241 samples, a last sample at 12 T, a terminal state at 12.035 T and initial power 0.1 X on pump 2. The last call continues at fixed controls for 1 T. It retains accumulated phases so different lasers can still beat. To start from an intermediate sample, see [Chapter 18](../../examples/guide/en/chapters/18.md) for `result.project.hold(...)` with a full trajectory, zero-based frame and duration in internal seconds.

With the lower-level `Project` API, run `r = p.run()` and retrieve the actual inputs with `actual = p.for_result(r)`. This keeps the phases drawn for that run. Use `actual.run()` to replay them or call `p.run()` again for a fresh draw. A hold, analysis or archive can use the original request and its trajectory if all other inputs still match.

| What to retrieve | Request | Location |
|---|---|---|
| Default | `Simulation(config).run()` or `Simulation.load(path).run()` | `RunResult` fields `status`, `message`, `summary`, `initial_conditions`, `pump_phases`, `final_state` and `units`. No automatic file output |
| Observables | `cavity_` or `through_` with `total`, `comb`, `pump` or `mode`, plus `input_power` and `detuning` | `curves` shares one `time` vector. Names must be unique. Defaults are μ = 0 and pump 1 |
| Metrics | `final_spectrum`, `stage_metrics` | `metrics`. The former gives squared magnitudes in mode order. The latter applies to the five-stage sweep |
| Raw sampled fields | `outputs=["trajectory"]` | `trajectory.time` and `trajectory.amplitudes` use internal solver units. `record()` or `to_json()` converts to project coordinates with real and imaginary parts. Pass `include_trajectory=False` to omit history |
| Files | `output="run.h5"`, `csv="final.csv"` | `artifacts`. Saving a file does not require returning a second full history |

The run configuration can also set `backend` (`cpu` or `cuda`), `outputs` and a boolean `dynamic_pumps`. Explicit method arguments take precedence. CLI overrides include `--backend` and `--outputs`. Check edits with `project()`. Running validates the snapshot again and resolves random phases. Python callers can request cancellation via a `cancelled` callback. Inspect status before counting a successful run. CLI `validate` and `run` emit one JSON record on stdout and diagnostics on stderr. Exit codes are 0 for success, 1 for an incomplete run and 2 for invalid input or invocation.

**Selecting a GPU by index.** With `"backend": "cuda"` at the top level, you can set `"device": 1` to select the second visible card. Check the order with `python -m pycme cuda-info --list` and test the chosen device and compiled kernel with `python -m pycme cuda-info --device 1`. CUDA defaults to device 0. The command-line arguments `--backend cuda --device 1` and Python call `simulation.run(backend="cuda", device=1)` override the configuration. Supplying an explicit device index on CPU raises an error. The index is a runtime option and leaves the physical project unchanged.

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
from pycme import CME, Node, Project, Pump, Simulation

model = CME.from_csv("modes.csv", omega0=1000, d1=10, g0=0.1)
pump = Pump((Node(0., detuning=0.4, power=1e-33),
             Node(0.5, detuning=1.), Node(1., detuning=1.)))
project = Project(model, [0, 0.2j, 1, 0.1, 0], pumps=[pump],
                  method="RK4", step=0.01, sample_every=25)
project.save("five.json")
result = Simulation(project).run(outputs=["trajectory"], output="five.h5")
print(result.status, result.trajectory.amplitudes.shape)  # completed (5, 5)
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

A node project uses JSON version 5. `model_si` describes the device, `initial` stores the field and applicable noise rules, `pumps` stores all paths and `units` records their coordinates. Device paths use s, rad/s and W. Normalized paths use T, α and X. Phases are radians. The RK4 step under `solver` follows the time coordinate. Top-level `sample_every` is a positive integer. DOP853 uses `output_interval`.

Single-run HDF5 version 4 stores `project_json`, `initial`, `mu`, `time`, `amplitudes` (sample by mode), `pump_detuning` and `pump_power` (laser by sample), with separate `final_field`, `final_time` and `final_phase`. Read each dataset’s unit. Fields use complex128. Uncalibrated raw fields use internal scales. Multiply by the second factor from `pycme.normalized.scales` to obtain u.

The root `backend` attribute distinguishes CPU and CUDA. CPU environments can read GPU results. Check `status` first. For a failure or cancellation, analyze only the saved interval. Existing output files and mismatched inputs are rejected. CSV alone cannot reconstruct the complete field history.

Version 1.1.0 records `device_index`, the device name `device`, architecture `compute`, driver interface version `cuda_driver`, Python binding version `cuda_bindings` and kernel digest `kernel`. Earlier CUDA results remain readable with their original `cupy` and `cuda_runtime` fields. A missing historical device index remains absent.

## Replaying a literature preset

Select E01 from the desktop **Examples** menu. First run **Small-signal gain** and compare the logarithmic slopes of the field amplitudes in modes ±8. Then run **Growth from weak noise** and examine the primary comb spacing. Press F1 on the case tab to open the [bundled offline lab guide](../../examples/guide/en/chapters/cases/E01.md). Sliders in that guide change only the analytic prediction.

The optional `preset` field in a saved project identifies the original preset and its version, for example `E01-noise-v1`. It records provenance. The actual SI parameters and initial arrays in the project determine the calculation. Older projects without this identifier use the conditions at load time as the comparison reference. The project JSON in HDF5 preserves the identifier. Spectrum CSV files exported from tagged projects include a `preset` column. CUDA results also append `backend` and `device` columns. Read columns by name. **Save project as** saves edited inputs, while the spectrum and HDF5 exports refer to the completed computation. Reopening a modified preset lists the changes. Choose **Restore literature preset** to recover the original conditions.

### Rebuild a frame at a jump

The interventions in [E06](../../examples/guide/en/chapters/cases/E06-lab.md) and [E07](../../examples/guide/en/chapters/cases/E07-lab.md) use timed nodes. Run the E07 1-FSR bare-pump preset and inspect 0.105 µs. The switch has one sample displaying the target settings. Duplicate the tab with Ctrl+Shift+D, change the switch to 0.120 µs and compare. Save a complete project to preserve frequency shifts, locks and nodes.

### E03 and E04 scripts

From the project root run these commands in the project environment. The first demonstrates fixed-power counts with two seeds. The second copies the same prepared field into four independent holds. Both produce CSV and SVG. The latter also saves four final complex fields. CPU is the default. Add `--backend cuda` for a configured GPU.

```powershell
python examples/guide/scripts/sweeps.py --case E03-study --count 2 --out results/e03
python examples/guide/scripts/sweeps.py --case E04-study --out results/e04
```

Keep configurations, seeds, noise distributions, realized phases, device and version information. Summarize each numerical setting separately. Check peak counts, observation windows and unresolved cases before comparing labels.
