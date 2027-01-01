# pyCME

[简体中文](README_zh.md) · [Website](https://notes.psiqaq.cn/pyCME/) · [Download for Windows](https://github.com/psiQAQ/pyCME/releases/latest) · [Interactive textbook](https://notes.psiqaq.cn/pyCME/guide/en/) · [Release notes](CHANGELOG.md)

**Run from source on Windows** · Double-click [start-pyCME.cmd](start-pyCME.cmd) in the repository root. Choose the language and backend by number, or press Enter twice for English and the central processing unit (CPU) backend. The desktop loads the editable [soliton sweep](examples/soliton_sweep.json). Press **F5** to start the calculation. [First-time setup](#installation-from-source)

**Follow Kerr comb formation from the first sidebands to a localized pulse in the resonator.** Scrub the desktop timeline to compare a pulse and its spectrum at the same instant. For headless calculations and comparisons by a reader or an agent, start with the [single-run example](examples/guide/scripts/single.py), [script index](examples/guide/script-index.json) and [offline book](examples/guide/README.md).

## From a continuous wave to a soliton

Light circulating in a small optical resonator changes the refractive index through the Kerr effect. When [four-wave mixing](#reading-the-sweep "Two pump photons can generate a pair of sidebands.") overcomes loss, [sidebands](#reading-the-sweep "Spectral lines on either side of the pump.") can grow on both sides of the pump. As the field evolves, the resonator can support a comb of regularly spaced optical frequencies. A dissipative Kerr soliton is a localized pulse sustained by the drive in a lossy cavity, with dispersion and nonlinearity shaping the pulse. Its spectrum and waveform are two measurements of the same field.

Microcombs have applications in coherent communications, optical frequency synthesis, metrology and spectroscopy. See [Kippenberg et al., Science (2018)](https://doi.org/10.1126/science.aan8083) for the underlying physics and experiments.

## About pyCME

pyCME solves the classical Kerr coupled-mode equations (CME) for one mode family and one or more pumps. Python, the command-line interface (CLI) and the bilingual Qt desktop share a project format and a double-precision CPU reference. Start from calibrated device parameters, measured mode data or dimensionless inputs.

- Compare direct Kerr summation with a de-aliased fast Fourier transform (FFT) or a pump-separated FFT. Choose the fixed-step fourth-order Runge–Kutta method (RK4) or the adaptive Dormand–Prince 8(5,3) method (DOP853) on the CPU.
- Edit [detuning](#reading-the-sweep "Cold resonance frequency minus laser frequency.") and power independently for each laser in a shared node table. Reverse, hold or jump. Inject multiple lasers into the same or different modes with independent phases.
- Run one configuration at a time with optional NVIDIA Compute Unified Device Architecture (CUDA) acceleration. Request curves, fields or stage diagnostics. The [book scripts](examples/guide/scripts) organize repeated runs and generate tables and plots. Export Python scripts and comma-separated values (CSV) tables directly from the book.

## Gallery

[Replay all 4,761 frames](https://notes.psiqaq.cn/pyCME/#sweep) or press **F5** in the default desktop project. With 97 modes and seed 5, the simulation takes 95,200 integration steps and stores a frame every 20 steps, including the initial field.

![Default desktop sweep at frame 3,941. The evolution map, spectrum, waveform and power curves share the same time cursor.](docs/assets/desktop-en.png)

**Start at frame 3,941.** The bright stripe in the map is a pulse that stays at one position in the ring. Return to the [breather](#reading-the-sweep "A pulse that repeatedly changes shape or height.") at frame 3,141 and play a few frames to see the peak oscillate. At frame 4,761 the laser is still on, but the pulse and its sidebands have disappeared.

![Five stages of the same sweep, from a primary comb through modulation instability and breathing to a single soliton and its disappearance.](docs/assets/sweep.svg)

Each column shows one round trip in green and its spectrum in blue. All spectra use the strongest line of the entire sweep as a common reference. The orange curve tracks mean normalized intensity. The [textbook](https://notes.psiqaq.cn/pyCME/guide/en/#fig-solitonPath) explains the five observation windows. The separate [fixed-power experiment](docs/en/fixed-power.md) shows what happens after the laser stops scanning.

[Reading the sweep](#reading-the-sweep) explains the plot labels. On the [website](https://notes.psiqaq.cn/pyCME/#sweep) and in the online textbook, hover over a dotted term, focus it with the keyboard or tap it. Press Escape to close the explanation.

## Download

Read the [Windows component terms](tools/windows-components.txt) before using or redistributing the binaries. From the [latest release](https://github.com/psiQAQ/pyCME/releases/latest), download **one Windows ZIP and its matching `.zip.sha256` file**. Both packages are unsigned. The desktop already includes the Qt libraries. You can skip the source archives and their separate checksum list.

| Windows x64 · v1.0.0 | When to choose it |
|---|---|
| [`-cpu.zip`](https://github.com/psiQAQ/pyCME/releases/download/v1.0.0/pyCME-1.0.0-windows-x64-cpu.zip) · [checksum](https://github.com/psiQAQ/pyCME/releases/download/v1.0.0/pyCME-1.0.0-windows-x64-cpu.zip.sha256) | Start here. Includes the desktop application, both books and the E01–E12 studies. No system Python or CUDA installation required. |
| [`-gpu.zip`](https://github.com/psiQAQ/pyCME/releases/download/v1.0.0/pyCME-1.0.0-windows-x64-gpu.zip) · [checksum](https://github.com/psiQAQ/pyCME/releases/download/v1.0.0/pyCME-1.0.0-windows-x64-gpu.zip.sha256) | Includes CPU and optional graphics processing unit (GPU) acceleration. Tested on a GeForce RTX 4070 Ti SUPER. The first NVIDIA device visible to CUDA must have [compute capability](docs/en/cuda.md "The device instruction set required by the bundled kernel.") exactly 8.9. |

Other 8.9 cards such as the RTX 4060, 4070, 4080 and 4090 match the architecture check but have not been tested individually. Use CPU for RTX 20, 30 and 50 series cards. [Check your card and the 15 mode counts](docs/en/cuda.md). E02 supports CPU DOP853 and [CPU or GPU RK4](docs/en/cuda.md#e02).

In PowerShell, run the following from the folder containing both files. Change the filename if needed. Stop if the checksum differs. The 256-bit Secure Hash Algorithm (SHA-256) checks file integrity. It does not establish the identity of the publisher.

```powershell
$zip = 'pyCME-1.0.0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
```

## Quick start

The desktop initially loads only the project parameters.

1. Extract the entire ZIP into a new folder. Keep `pyCME.exe` and `_internal` together. Start `pyCME\pyCME.exe`. For English, choose **设置 → 语言 → English**.
2. Press **F5**. Expect 95,200 steps and 4,761 frames. Select **Single soliton**, then **Last frame** to see the pulse disappear.
3. For a shorter check, choose **Examples → Seven-mode check** and press **F5**. Expect 81 frames. Click **First frame** to the left of the slider, then play. Watch the spectrum, waveform and slow-time cursor move together.
4. Choose **Examples → Fixed-power sweep**. Run the supplied inputs on CPU. Compare the pulse shape and spectrum at samples 241 and 641. The sweep has stopped, but the field is still evolving.
5. Choose **File → Export → Current spectrum CSV** to save one frame or **Result HDF5** to save the trajectory in Hierarchical Data Format version 5 (HDF5). Press **Ctrl+Shift+S** to save the current inputs separately. Use new filenames outside the application folder.

Press **F1** for the matching offline book. For the new term explanations, use the [online edition](https://notes.psiqaq.cn/pyCME/guide/en/) or [build the current book](examples/guide/README.md). See the [Windows guide](docs/en/windows.md) for troubleshooting and [projects, sweeps and sampling](docs/en/projects.md) to use your own measurements.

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

Set up the graphical user interface (GUI) once, then run the second command whenever you want the menu.

```powershell
uv sync --locked --inexact --python 3.12 --extra gui
.\start-pyCME.cmd
```

The launcher uses the repository's `.venv`. From an active project environment, `python pycme_app.py` opens the same menu. Choose **1** for English or **2** for Simplified Chinese, then **1** for CPU or **2** for NVIDIA GPU. Enter **0** at either prompt to quit.

The [default experiment](examples/guide/en/chapters/18.md) follows the same field from noise through a primary comb, irregular modulation instability, breathing, a stable single soliton and extinction. Run it once, then click the stage buttons or the evolution map to move all three plots together. Compare the single soliton at frame 3941 with **Last frame** (4761). Press **F1** for the corresponding textbook section.

Use **Examples** for seven modes, fixed power, multiple pumps or E01–E12. **Ctrl+O** opens your own project. To distinguish recovery after formation from fresh capture, run `sweep-stability`, `sweep-initial` and `sweep-capture` as described in the [book instructions](examples/guide/README.md).

Separate CPU and GPU profiles live in `build/source/`. GPU mode checks `PYCME_CUDA_IMAGE` first, then `build/gpu/paths-sm89/pycme_sm89.cubin` and `.venv/cme-device/pycme_sm89.cubin`. Use the [matching CUDA kernel](docs/en/cuda.md#running-from-source) after switching versions. A failed check returns to the menu. Run `uv run --no-sync python -m pycme --lang en gui` to skip it.

To build the offline textbook or run the desktop tests, also prepare Node.js 24. The first command reinstalls the locked local builder dependencies. See the [book sources](examples/guide/README.md).

```powershell
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
npm.cmd --prefix tools/guide run build
uv run --no-sync python -m pytest -q -W error
```

**Optional GPU** · Use an x64 Visual Studio developer shell with Microsoft Visual C++ (MSVC) 14.39, CUDA Toolkit 12.3, and a compatible NVIDIA driver. Set `CUDA_PATH` to the Toolkit 12.3 directory. Choose a new output directory for each device build.

```powershell
uv sync --locked --inexact --python 3.12 --extra gui --extra gpu
if ($env:CUDA_PATH_V12_3) { $env:CUDA_PATH = $env:CUDA_PATH_V12_3 }
.\.venv\Scripts\python.exe -I -B tools\build_cuda.py .venv\cme-device
$env:PYCME_CUDA_IMAGE = (Resolve-Path .venv\cme-device\pycme_sm89.cubin).Path
uv run --no-sync python -m pycme cuda-info
uv run --no-sync python -m pycme run examples/seven_modes.json --backend cuda --output seven-gpu.h5
```

Set `PYCME_CUDA_IMAGE` again in new terminals. Launch with `uv run --no-sync python -m pycme --lang en gui` and choose **Simulation → Compute backend → GPU · CUDA**. For Python or user interface changes, close the window and repeat the launch command. The device image can be reused while the CUDA sources and build settings are unchanged. Check the [GPU guide](docs/en/cuda.md) for supported mode windows, individual runs and diagnostic commands.

**One headless run**

Run `python -m pycme run examples/multi_pump.json` at the project root for one JavaScript Object Notation (JSON) record containing a summary, realized inputs and the terminal state. In Python, edit the configuration and request only the curves you need.

```python
from pycme import Simulation

simulation = Simulation.load("examples/multi_pump.json")
simulation.config["sample_every"] = 10
result = simulation.run(outputs=[
    {"quantity": "input_power", "pump": 3},
    {"quantity": "through_mode", "mode": 2},
])
if result.status != "completed":
    raise RuntimeError(result.message)
print(result.summary["steps"], result.summary["samples"])
print(result.curves["time"][-1], result.final_state.time)
```

This example takes 2407 steps and samples 241 frames. The final sample is at 12 T and the terminal state at 12.035 T. See [node and result fields](docs/en/projects.md).

## Interface

The desktop opens up to ten project or example tabs. Each retains its inputs, results and playback position. Click a panel heading to collapse it or drag it to reorder.

| Task | Control |
|---|---|
| Load or create inputs | **File** opens projects (JSON) and trajectories (HDF5). Use **File → Import** to load a four-column measured mode table (CSV) to create a device, or exchange [parameters and dispersion](docs/en/projects.md) in separate JSON files. **Edit** restores the loaded inputs. |
| Change units | The first switch from **Device** to **Normalized** converts watts to X using the frequency at each power node. Later switches can reuse or regenerate that copy. Save the two sides separately. |
| Inspect dispersion | Select **Polynomial** (D₂ to D₅), import JSON, or use the preset curve in a literature case. Plot **Integrated dispersion** to preview edits. Narrowing a 101-mode table to 97 uses μ = −48…48 and keeps the outer rows. |
| Run and compare | **F5** submits to one application-wide queue. **Shift+F5** withdraws a queued job or requests cancellation. Calculation inputs lock on submission. Use **Ctrl+Shift+D** to edit a copy. Each tab labels results from earlier inputs. |
| Choose plots | Use **+ Add plot** or **−** for one to three panels. Select each plot independently, scroll to zoom, drag to pan and click **Reset zoom** on just that panel. |
| Read and replay | **Spectrum** starts with fixed-reference decibels (dB) on the left and raw phase in turns on the right. **φ** selects a phase reference and threshold. Fast time uses θ/2π, with picoseconds (ps) available for a calibrated device. Playback starts at 20 frames per second. Enter a negative integer to reverse. See [Spectrum and playback](docs/en/projects.md#spectrum-and-playback) for inspecting switches. |
| Set up lasers | Use **Edit nodes** for mode, phase, power and detuning per pump. Set the step and K in **Integration and sampling**. Red misses a step, blue lands on an unsampled step and green marks a sample. |
| Compare traces | In **Evolution curves**, select cavity, output, mode or laser quantities independently. Overlay detuning against time, or plot against one laser’s detuning. See [frame selection and units](docs/en/projects.md). |
| Analyze a run | Measure periods, band phases, drift and efficiency from saved fields. Use the [E09–E12 scripts](docs/en/dynamics.md) to reproduce comparisons. |
| Customize and learn | **Settings** stores language, hover help, plot layouts and separate new-project defaults. Press **F1** or use the bottom-right button for the current topic. **Help** also offers a source guide build, version information and a manual update check. No automatic updates or telemetry. |

## Scientific examples

Each case links to its derivation, controls and evidence. The stated scope applies only to the tested observable and protocol.

| Study | What the calculation tests | Evidence and limits |
|---|---|---|
| [E01 · Sideband gain](https://notes.psiqaq.cn/pyCME/guide/en/#E01) | Which pair grows first? | Quantitative small-signal check. The prepared ±8 mode pair grows at about 0.193985 per normalized time unit. |
| [E02 · Steps](examples/guide/en/chapters/cases/E02.md) | How does the pattern change across a step? | CPU DOP853, seed 42, frames 721 and 769 give seven and four regions above half maximum. Check step and mode dependence. |
| [E03 · Capture](examples/guide/en/chapters/cases/E03.md) | Do different seeds give the same count? | Eight GPU runs end with four, five or seven regions. This illustrates counting. It cannot establish capture probability or trajectory convergence. |
| [E04 · Operating regions](examples/guide/en/chapters/cases/E04.md) | How does a prepared state respond to a pump change? | Compare final waveforms, spectra and energy at four points. The earlier 17 × 17 grid is reported separately. |
| [E05 · Pulse scaling](https://notes.psiqaq.cn/pyCME/guide/en/#E05) | How does detuning affect a prepared single pulse? | Quantitative comparison at six points. Width decreases with detuning. This protocol does not measure capture probability. |

### Dark pulses

Open these three experiments under **Examples** in the portable or source edition. Press **F1** for the interactive figures. For a source checkout, [build the book](examples/guide/README.md) first.

| Study | Experiment | Evidence |
|---|---|---|
| [E06 · Front locking](examples/guide/en/chapters/cases/E06.md) | [Vary the initial width or perturb a breathing state](examples/guide/en/chapters/cases/E06-lab.md) | Continuous-wave (CW) levels agree. The printed equation gives different outcomes. A separate fast-time scale check recovers the five behaviors in Fig. S11. |
| [E07 · Local mode shifts](examples/guide/en/chapters/cases/E07.md) | [Edit the segment table and compare one and two free spectral ranges (FSR)](examples/guide/en/chapters/cases/E07-lab.md) | Initial gain and final spacing checked. The second family enters only through prescribed frequency shifts. |
| [E08 · Pump conversion](examples/guide/en/chapters/cases/E08.md) | [Compare cavity and through-port comb fractions](examples/guide/en/chapters/cases/E08-lab.md) | The ranking reverses. Dark-pulse efficiency is about 50.3%, compared with 48.9% in Fig. 2. |

### Dynamics and efficiency

Start with **Examples → E09** and Yu’s published inputs. Press **F5**, then choose **Analysis → Time dynamics**. The [reproduction guide](docs/en/dynamics.md) covers 23 presets and 15 studies, including Python, CLI and desktop workflows.

| Study | Experiment | What to compare |
|---|---|---|
| [E09 · Breathers](examples/guide/en/chapters/cases/E09.md) | [Change detuning and compare spectral slices](examples/guide/en/chapters/cases/E09-lab.md) | The period 1.3386 rounds to Yu’s 1.34. Reconstructing device inputs gives 1.3330. |
| [E10 · Pattern selection](examples/guide/en/chapters/cases/E10.md) | [Pair each random field with and without ±8 seeding](examples/guide/en/chapters/cases/E10-lab.md) | The ±10 pair grows fastest. All 64 seeded runs selected eight periods. Keep the 45 unresolved controls in the denominator. |
| [E11 · Shifted pump](examples/guide/en/chapters/cases/E11.md) | [Move the pump resonance and check the power budget](examples/guide/en/chapters/cases/E11-lab.md) | About 80.7% external conversion at the ideal B point. Removing the shift with the same initial field gives nearly zero. |
| [E12 · Dispersive waves](examples/guide/en/chapters/cases/E12.md) | [Reverse third-order dispersion](examples/guide/en/chapters/cases/E12-lab.md) | The far peak switches between −405 and +405 and drift reverses. The separate Herr scan tests a trend. |

## Reading the sweep

| Term on the plot | How to read it |
|---|---|
| Pump and sidebands | The laser drives the pump mode. Four-wave mixing can transfer two pump photons into two other modes. Look for the first symmetric pair of lines. |
| Detuning α | The cold resonance frequency minus the laser frequency, divided by the reference half-linewidth. Positive values place the laser on the red side. |
| Fast and slow time | Read the pulse shape over one round trip on the fast axis. Follow its evolution over many round trips on the slow axis. |
| Primary comb and modulation instability (MI) | Widely spaced lines mark the primary comb. During MI a weak modulation grows. Irregular fluctuations alone do not establish chaos. |
| Breather and single soliton | A breather repeatedly expands and contracts. To assess a stable single pulse, compare its shape, peak and full width at half maximum (FWHM) across the observation window. |
| Power without the pump | Sum the modal powers after excluding the driven modes. Watch this trace approach zero as the soliton disappears. |

## Theory and tutorials

For one laser driving the central mode, the modal amplitudes in a frame rotating with the pump frequency and reference spacing obey

$$
\frac{da_\mu}{dt}=-\left(\frac{\kappa_\mu}{2}+i\Delta_\mu\right)a_\mu
+i g_0\sum_{j-k+l=\mu}a_j a_k^* a_l
+\delta_{\mu0}\sqrt{\frac{\kappa_{\mathrm{ex},0}P_{\mathrm{in}}}{\hbar\omega_p}}e^{i\phi}.
$$

Here $|a_\mu|^2$ is photon number and $\Delta_0=\omega_0-\omega_p$ is positive on the red side. [Model and units](docs/en/theory.md) defines the conventions. The [source textbook](examples/guide/README.md) starts with an optical spectrum and interleaves 12 experiments with 32 chapters, plus a preface and ten appendices. Choose a route in the [detailed contents](examples/guide/en/chapters/preface.md) to interpret measurements, derive the equations or check a paper. Chapters 9–10 derive the Lugiato–Lefever equation and project it back onto the cavity modes. Chapters 15–16, 24 and 31 test FFT padding, step size and mode-window convergence.

After building the book, copy an example identifier (ID) into **Examples → Find a textbook example…**. Try `E05-x10d10-v1` to check the width of a single pulse. Press **F1** to return to its conditions and readings. Appendix J and the individual captions identify the sources and licences of journal figures.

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

The pyCME source code is distributed under the [Massachusetts Institute of Technology (MIT) License](LICENSE). [Journal figures](examples/guide/references/papers.json) retain their [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) license. Each caption gives the authors, source and any changes. Bundled third-party components retain their respective licenses. See [Windows distribution](docs/en/windows.md) and [CHANGELOG](CHANGELOG.md). To cite a simulation, include the version and commit, project or preset, initial field or replay manifest, backend and device, and the observable with its time window.

- [Chembo & Yu (2010)](https://doi.org/10.1103/PhysRevA.82.033801) · Modal expansion for Kerr comb generation.
- [Herr et al. (2014)](https://doi.org/10.1038/nphoton.2013.343) · Temporal solitons in microresonators.
- [Coen & Erkintalo (2013)](https://doi.org/10.1364/OL.38.001790) · Scaling laws. See the [shared bibliography](examples/guide/references/bibliography.json) for further reading.
