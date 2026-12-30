# pyCME

[简体中文](README_zh.md) · [Website](https://psiqaq.github.io/pyCME/) · [Download for Windows](https://github.com/psiQAQ/pyCME/releases/latest) · [Interactive textbook](https://psiqaq.github.io/pyCME/guide/en/) · [Release notes](CHANGELOG.md)

**Run from source on Windows** · Double-click [start-pyCME.cmd](start-pyCME.cmd) in the repository root. Choose the language and backend by number, or press Enter twice for English and CPU. The desktop loads the editable [soliton sweep](examples/soliton_sweep.json). Press **F5** to start the calculation. [First-time setup](#installation-from-source)

**Simulate Kerr frequency combs in a microresonator, from the first pair of sidebands to a localized pulse.** Follow a frequency sweep in the desktop application, repeat it from Python, or compare many initial fields in a batch.

## From a continuous wave to a soliton

Light circulating in a small optical resonator changes the refractive index through the Kerr effect. When four-wave mixing overcomes loss, sidebands can grow on both sides of the pump. As the field evolves, the resonator can support a comb of regularly spaced optical frequencies. A dissipative Kerr soliton is a localized pulse sustained by the drive in a lossy cavity, with dispersion and nonlinearity shaping the pulse. Its spectrum and waveform are two measurements of the same field.

Microcombs have applications in coherent communications, optical frequency synthesis, metrology and spectroscopy. See [Kippenberg et al., Science (2018)](https://doi.org/10.1126/science.aan8083) for the underlying physics and experiments.

## About pyCME

pyCME solves the classical coupled-mode equations (CME) for one mode family and one coherent pump. The Python API, CLI and bilingual Qt desktop share the project format and the double-precision CPU reference. Use a measured mode table or a dispersion model, work in engineering or normalized units, and inspect what changes when you vary the sweep, the mode window or the initial perturbation.

- Compare direct Kerr summation, de-aliased FFT and a pump-separated FFT. Choose fixed-step RK4 or adaptive DOP853 on CPU.
- Map drive and detuning with independent starts, a common prepared state, continuous sweeps or point-to-point continuation. Stop the sweep at selected points and examine their subsequent evolution.
- Study capture statistics across seeds. Save a replay manifest by default, or keep selected fields or full trajectories in a CPU batch. The optional GPU build uses NumPy, CuPy and specialized CUDA kernels.

## Gallery

The desktop screenshot and interface guide show the current source tree. For a downloaded build, use the offline guide shipped in that ZIP.

![Source desktop at the final frame. Spectrum with intensity and phase, fast-time waveform and mean circulating power](docs/assets/desktop-en.png)

![A CPU calculation of a fixed-power sweep. Left, fast-time intensity. Right, intracavity spectrum. Below, energy versus slow time.](docs/assets/sweep.svg)

The [fixed-power experiment](docs/en/fixed-power.md) uses 97 modes, seed 42 and 32,000 RK4 steps. The animation shows every tenth stored sample, with spectrum clipped below −60 dB relative to one photon. The dashed marker is the end of the sweep. The animation plots energy in pJ. The desktop multiplies that energy by the FSR (100 GHz here) to show mean circulating power in W. [Scrub all 641 frames](https://psiqaq.github.io/pyCME/#sweep) and watch the field reorganize during the hold.

## Download

Read the [Windows component terms](tools/windows-components.txt) before using or redistributing the binaries. Choose an asset listed under [Latest Release](https://github.com/psiQAQ/pyCME/releases/latest). The ZIP files are unsigned. Download the matching `.zip.sha256` file as well.

| Windows x64 ZIP | When to choose it |
|---|---|
| `-cpu.zip` | Start here. Includes the desktop application, both books and the E01–E05 studies. No system Python or CUDA installation required. |
| `-gpu.zip` | Includes CPU plus the optional GPU backend. The tested target is an NVIDIA RTX 4070 Ti SUPER, device 0, compute capability 8.9. E02 offers CPU DOP853 and [CPU or GPU RK4](docs/en/cuda.md#e02). |

In PowerShell, run the following from the folder containing both files. Change the filename if needed. Stop if the checksum differs. SHA-256 checks file integrity. It does not establish the identity of the publisher.

```powershell
$zip = 'pyCME-0.1.0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
```

## Quick start

The controls below follow the [current source version](#installation-from-source). In earlier portable builds, drag the time slider to select a frame and find **Export spectrum** and **Export HDF5** directly under **File**.

1. Extract the entire ZIP into a new folder. Keep `pyCME.exe` and `_internal` together. Start `pyCME\pyCME.exe`. For English, choose **设置 → 语言 → English**.
2. Choose **Examples → Seven-mode check** and press **F5**. Expect 81 frames. Click **First frame** to the left of the slider, then play. Watch the spectrum, waveform and slow-time cursor move together.
3. Choose **Examples → Fixed-power sweep**. Run the supplied inputs on CPU. Compare the pulse shape and spectrum at samples 241 and 641. The sweep has stopped, but the field is still evolving.
4. Choose **File → Export → Current spectrum CSV** to save one frame or **Result HDF5** to save the computed trajectory. Press **Ctrl+Shift+S** to save the current inputs separately. Use new filenames outside the application folder.

Press **F1** for the matching offline book. See the [Windows guide](docs/en/windows.md) for troubleshooting and [projects and scans](docs/en/projects.md) to use your own measurements.

## Installation from source

Use Git, [uv](https://docs.astral.sh/uv/) and Python 3.12. Run these commands from PowerShell. The optional reference submodules are unnecessary for running, testing and building pyCME.

```powershell
git clone https://github.com/psiQAQ/pyCME.git
Set-Location pyCME
uv sync --locked --inexact --python 3.12
uv run --no-sync python -m pycme --lang en validate examples/seven_modes.json
uv run --no-sync python -m pycme run examples/seven_modes.json --output seven.h5 --csv last.csv
```

A successful short run reports `completed` and 81 samples. Existing result files are protected. Pick new paths for another run. The `--inexact` option keeps other installed optional groups.

**Desktop**

Set up the GUI once, then run the second command whenever you want the menu.

```powershell
uv sync --locked --inexact --python 3.12 --extra gui
.\start-pyCME.cmd
```

The launcher uses the repository's `.venv`. From an active project environment, `python pycme_app.py` opens the same menu. Choose **1** for English or **2** for Simplified Chinese, then **1** for CPU or **2** for NVIDIA GPU. Enter **0** at either prompt to quit.

The [default experiment](examples/guide/en/chapters/18.md) follows the same field from noise through a primary comb, irregular modulation instability, breathing, a stable single soliton and extinction. Run it once, then click the stage buttons or the evolution map to move all three plots together. Compare the single soliton at frame 3941 with **Last frame** (4761). Press **F1** for the corresponding textbook section.

Under **Examples**, **Single-soliton stability** perturbs the captured pulse at fixed detuning. **Single-soliton capture** repeats the sweep with different initial fields. **Seven-mode check** remains available for the short 81-frame exercise in Chapter 3, alongside **Fixed-power sweep** and E01–E12. Use **Ctrl+O** to open your own project.

The menu uses separate CPU and GPU profiles in `build/source/`. For GPU mode it checks `PYCME_CUDA_IMAGE` first, then `.venv/cme-device/pycme_sm89.cubin` and `build/gpu/dynamics-sm89/pycme_sm89.cubin` if the variable is unset. A failed CUDA check returns to the menu. See [GPU setup](docs/en/cuda.md#running-from-source). To skip the menu and use the regular desktop preferences, run `uv run --no-sync python -m pycme --lang en gui`.

To build the offline textbook or run the desktop tests, also prepare Node.js 24. The first command reinstalls the locked local builder dependencies. See the [book sources](examples/guide/README.md).

```powershell
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
npm.cmd --prefix tools/guide run build
uv run --no-sync python -m pytest -q -W error
```

**Optional GPU** · Use an x64 Visual Studio developer shell with MSVC 14.39, CUDA Toolkit 12.3, and a compatible NVIDIA driver. Set `CUDA_PATH` to the Toolkit 12.3 directory. Choose a new output directory for each device build.

```powershell
uv sync --locked --inexact --python 3.12 --extra gui --extra gpu
if ($env:CUDA_PATH_V12_3) { $env:CUDA_PATH = $env:CUDA_PATH_V12_3 }
.\.venv\Scripts\python.exe -I -B tools\build_cuda.py .venv\cme-device
$env:PYCME_CUDA_IMAGE = (Resolve-Path .venv\cme-device\pycme_sm89.cubin).Path
uv run --no-sync python -m pycme cuda-info
uv run --no-sync python -m pycme run examples/seven_modes.json --backend cuda --output seven-gpu.h5
```

Set `PYCME_CUDA_IMAGE` again in new terminals. Launch with `uv run --no-sync python -m pycme --lang en gui` and choose **Simulation → Compute backend → GPU · CUDA**. For Python or UI changes, close the window and repeat the launch command. The device image can be reused while the CUDA sources and build settings are unchanged. Check the [GPU guide](docs/en/cuda.md) for supported mode windows, batch replay and diagnostic commands.

**Python**

```python
from pycme import Project
from pycme.observables import pulse_metrics

project = Project.load("examples/fixed_power.json")
result = project.run()
if result.status != "completed":
    raise RuntimeError(result.message)
pulse = pulse_metrics(project.model, result.amplitudes[-1])
print(result.steps, len(result.time), pulse.count, pulse.fwhm_s)
```

## Interface

The [source desktop](#installation-from-source) holds up to ten project or example tabs and one tab for each research tool. Each project keeps its own edits, results and time cursor. Click a section header to collapse it, or drag the header to reorder the controls.

| Task | Control |
|---|---|
| Load or create inputs | **File** opens projects (JSON) and trajectories (HDF5). Use **File → Import** to load a four-column measured mode table (CSV) to create a device, or exchange [parameters and dispersion](docs/en/projects.md) in separate JSON files. **Edit** restores the loaded inputs. |
| Switch models | **Device → Normalized** copies the inputs once. The detuning still sweeps, with drive X fixed at the initial pump frequency. Keep the draft or convert again on a later visit. Switching back leaves the device unchanged. Save each side separately. |
| Inspect dispersion | Select **Polynomial** (D₂ to D₅), import JSON, or use the preset curve in a literature case. Plot **Integrated dispersion** to preview edits. Narrowing a 101-mode table to 97 uses μ = −48…48 and keeps the outer rows. |
| Run and compare | **F5** submits to one application-wide queue. **Shift+F5** withdraws a queued job or requests cancellation. Calculation inputs lock on submission. Use **Ctrl+Shift+D** to edit a copy. Each tab labels results from earlier inputs. |
| Choose plots | Use **+ Add plot** or **−** for one to three panels. Select each plot independently, scroll to zoom, drag to pan and click **Reset zoom** on just that panel. |
| Read and replay | **Spectrum** starts with fixed-reference dB on the left and raw phase in turns on the right. **φ** selects a phase reference and threshold. Fast time uses θ/2π, with ps available for a calibrated device. Playback starts at 20 fps. Enter a negative integer to reverse. See [Spectrum and playback](docs/en/projects.md#spectrum-and-playback) for inspecting switches. |
| Read power | Compare the total (left) and the comb excluding the pump (right) in **Cavity power** (W) or **Through power** (mW). Choose **Link scales** before comparing their heights. [Uncalibrated models](docs/en/projects.md#reading-power-and-saving-eta) give relative output flux after you supply η. |
| Compare many runs | **Simulation → Two-dimensional scan** opens your device scan. Return to an existing scan without resetting it. To replace its inputs, use **Replace scan inputs from this tab…**. Choose a preset or study under **Examples → E03** or **Examples → E04**. |
| Analyze results | **Analysis** measures periods, spectral bands, drift and efficiency from retained fields. In E09–E12 open **Case study** for [controls, scans and paired seeds](docs/en/dynamics.md). |
| Customize and learn | **Settings** stores language, hover help, plot layouts and separate new-project defaults. Press **F1** or use the bottom-right button for the current topic. **Help** also offers a source guide build, version information and a manual update check. No automatic updates or telemetry. |

## Scientific examples

Each case links to its derivation, controls and evidence. The stated scope applies only to the tested observable and protocol.

| Study | What the calculation tests | Evidence and limits |
|---|---|---|
| [E01 · Sideband gain](https://psiqaq.github.io/pyCME/guide/en/#E01) | Which pair grows first? | Quantitative small-signal check. The prepared ±8 mode pair grows at about 0.193985 per normalized time unit. |
| [E02 · Energy steps](https://psiqaq.github.io/pyCME/guide/en/#E02) | How do steps relate to the waveform? | Qualitative association. The 101-mode CPU DOP853 trajectory (seed 42) drops from six half-height regions to five between samples 769 and 817. Use the RK4 preset for CPU/GPU comparisons. |
| [E03 · Capture statistics](https://psiqaq.github.io/pyCME/guide/en/#E03) | How often does one peak remain at 2 µs? | Discrepancy study. In the GPU ensemble 10 of 1,000 runs had one peak. Step and window checks failed to establish trajectory convergence. |
| [E04 · Operating map](https://psiqaq.github.io/pyCME/guide/en/#E04) | How does the prepared state evolve after the pump changes? | Partial reproduction. On the 17 × 17 GPU map, 69 of 272 driven points remained undetermined. |
| [E05 · Pulse scaling](https://psiqaq.github.io/pyCME/guide/en/#E05) | How does detuning affect a prepared single pulse? | Quantitative comparison at six points. Width decreases with detuning. This protocol does not measure capture probability. |

### Dark pulses in the source version

Run these examples from the current source tree and build the [offline book](examples/guide/README.md) for the interactive figures. Earlier portable builds contain E01–E05.

| Study | Experiment | Evidence |
|---|---|---|
| [E06 · Front locking](examples/guide/en/chapters/cases/E06.md) | [Vary the initial width or perturb a breathing state](examples/guide/en/chapters/cases/E06-lab.md) | CW levels agree. The printed equation gives different outcomes. A separate fast-time scale check recovers the five behaviors in Fig. S11. |
| [E07 · Local mode shifts](examples/guide/en/chapters/cases/E07.md) | [Edit the segment table and compare 1 and 2 FSR](examples/guide/en/chapters/cases/E07-lab.md) | Initial gain and final spacing checked. The second family enters only through prescribed frequency shifts. |
| [E08 · Pump conversion](examples/guide/en/chapters/cases/E08.md) | [Compare cavity and through-port comb fractions](examples/guide/en/chapters/cases/E08-lab.md) | The ranking reverses. Dark-pulse efficiency is about 50.3%, compared with 48.9% in Fig. 2. |

### Dynamics and efficiency in the source version

Start with **Examples → E09** and Yu’s published inputs. Press **F5**, then choose **Analysis → Time dynamics**. The [reproduction guide](docs/en/dynamics.md) covers 23 presets and 15 studies, including Python, CLI and desktop workflows.

| Study | Experiment | What to compare |
|---|---|---|
| [E09 · Breathers](examples/guide/en/chapters/cases/E09.md) | [Change detuning and compare spectral slices](examples/guide/en/chapters/cases/E09-lab.md) | The period 1.3386 rounds to Yu’s 1.34. Reconstructing device inputs gives 1.3330. |
| [E10 · Pattern selection](examples/guide/en/chapters/cases/E10.md) | [Pair each random field with and without ±8 seeding](examples/guide/en/chapters/cases/E10-lab.md) | The ±10 pair grows fastest. All 64 seeded runs selected eight periods. Keep the 45 unresolved controls in the denominator. |
| [E11 · Shifted pump](examples/guide/en/chapters/cases/E11.md) | [Move the pump resonance and check the power budget](examples/guide/en/chapters/cases/E11-lab.md) | About 80.7% external conversion at the ideal B point. Removing the shift with the same initial field gives nearly zero. |
| [E12 · Dispersive waves](examples/guide/en/chapters/cases/E12.md) | [Reverse third-order dispersion](examples/guide/en/chapters/cases/E12-lab.md) | The far peak switches between −405 and +405 and drift reverses. The separate Herr scan tests a trend. |

## Theory and tutorials

In the frame rotating with the pump and reference mode spacing, the modal amplitudes obey

$$
\frac{da_\mu}{dt}=-\left(\frac{\kappa_\mu}{2}+i\Delta_\mu\right)a_\mu
+i g_0\sum_{j-k+l=\mu}a_j a_k^* a_l
+\delta_{\mu0}\sqrt{\frac{\kappa_{\mathrm{ex},0}P_{\mathrm{in}}}{\hbar\omega_p}}e^{i\phi}.
$$

Here $|a_\mu|^2$ is photon number and $\Delta_0=\omega_0-\omega_p$ is positive on the red side. [Model and units](docs/en/theory.md) defines the conventions. The [source textbook](examples/guide/README.md) starts with an optical spectrum and interleaves 12 experiments with 32 chapters, plus a preface and ten appendices. Choose a route in the [detailed contents](examples/guide/en/chapters/preface.md) to interpret measurements, derive the equations or check a paper. Chapters 9–10 derive the Lugiato–Lefever equation and project it back onto the cavity modes. Chapters 15–16, 24 and 31 test FFT padding, step size and mode-window convergence.

After building the book, copy an example ID into **Examples → Find a textbook example…**. Try `E05-x10d10-v1` to check the width of a single pulse. Press **F1** to return to its conditions and readings. Appendix J and the individual captions identify the sources and licences of journal figures.

## Repository structure

```mermaid
flowchart LR
    root["pyCME"] --> py["pycme/ · model, solver, GUI, CLI"]
    root --> native["native/ · CUDA kernels"]
    root --> examples["examples/ · projects"]
    examples --> book["guide/ · chapters, labs, teaching data"]
    root --> docs["docs/ · technical guides and gallery"]
    root --> site["site/ · bilingual static website"]
    root --> tools["tools/ · builders and packaging"]
    root --> qa["tests/ and benchmarks/"]
    root --> ci[".github/workflows/ · testing and Pages"]
    root --> refs[".submodules/ · optional references"]
```

## Limitations

The model assumes one pumped mode family and a classical Kerr response. It omits thermal feedback, Raman response, dynamic coupling between mode families and continuously injected quantum noise. A single peak does not prove soliton stability. Check the measurement definition, preparation, observation interval, integration step and retained modes before drawing a conclusion.

For [E02 with 101 modes](docs/en/cuda.md#e02), both RK4 backends ended with one half-height region for each of 32 center-out seeds. **None of the 32 pairs met the full-trajectory complex-field tolerance of $10^{-6}$.** Use short controlled comparisons for numerical verification. For sensitive trajectories, report the measured observable and its variability across the ensemble. Hardware outside the tested GPU configuration remains unverified.

## License and references

pyCME is released under the [MIT License](LICENSE). Bundled third-party components retain their respective licenses. See [Windows distribution](docs/en/windows.md) and [CHANGELOG](CHANGELOG.md). To cite a simulation, include the version and commit, project or preset, initial field or replay manifest, backend and device, and the observable with its time window.

- [Chembo & Yu (2010)](https://doi.org/10.1103/PhysRevA.82.033801) · Modal expansion for Kerr comb generation.
- [Herr et al. (2014)](https://doi.org/10.1038/nphoton.2013.343) · Temporal solitons in microresonators.
- [Coen & Erkintalo (2013)](https://doi.org/10.1364/OL.38.001790) · Scaling laws. See the [shared bibliography](examples/guide/references/bibliography.json) for further reading.
