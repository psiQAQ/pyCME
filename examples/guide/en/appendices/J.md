# Experiment index and sources

Start with a question in the [experiment index](#example-index) or look up an ID in [projects and studies](#step-J-2). Use the [figure list](#step-J-3) to find a plot. Check the [data notes](#step-J-4) before recomputing. After practice, use the [independent checks](#reader-check), [answers](#answers) or [bibliography](#bibliography).

<!-- anchor:example-index -->

## J.1 Find an experiment by phenomenon, author or code

The rows follow reading order. The author column identifies a starting paper. Each experiment opens with its research question and relevant figures. Bracketed numbers point to bibliography entries. Chapter numbers after an entry return to its citations.

| Experiment | Question | Look up the paper | Background |
|---|---|---|---|
| [E01](#E01) | Which sidebands grow first? | Herr, Godey [@cav-herr2012] [@sol-godey] | [13](#threshold) |
| [E05](#E05) | How does width scale with detuning? | Coen & Erkintalo [@sol-coen] | [19](#pulse) |
| [E09](#E09) | Is a single pulse breathing? | Yu, Lucas, Bao [@sol-yu] [@case-lucas2017] [@case-bao2016] | [20](#stability) |
| [E02](#E02) | How many pulses lie on a step? | Herr, Guo [@cav-herr2014] [@sol-guo-switch] | [21](#multiple) |
| [E12](#E12) | Why does the peak drift? | Cherenkov, Herr [@sol-cherenkov] [@sol-herr-mode] | [22](#recoil) |
| [E03](#E03) | What does a thousand-run distribution count? | Jaramillo-Villegas [@sol-jaramillo] | [25](#statistics) |
| [E04](#E04) | How do we classify an operating point? | Jaramillo-Villegas, Qi [@sol-jaramillo] [@case-qi2019] | [26](#grid) |
| [E10](#E10) | Does gain determine the final period? | Qi [@case-qi2019] | [14](#turing) |
| [E06](#E06) | How many notch widths can persist? | Xue, Parra-Rivas [@sol-xue-dark] [@sol-parra-fronts] | [27](#states) |
| [E07](#E07) | How do shifts change onset? | Xue [@sol-xue-dark] | [28](#crossing) |
| [E08](#E08) | Where do we measure the new lines? | Xue [@sol-xue-efficiency] | [29](#conversion) |
| [E11](#E11) | Does shifting only the pump help? | Helgason [@case-helgason2023] | [29](#conversion) |

Follow one sweep in the default [soliton formation and extinction](#run-soliton_sweep) project. For practice reading one frame, try the [seven-mode check](#run-seven_modes). For evolution after a ramp ends, open the [fixed-power scan](#run-fixed_power). For dimensions and conversions use [Appendix I](#I).

## J.2 Choose a project or a script

**Read the results.** Follow a title below to the discussion, computed figures and captions. The book works offline. Reading and downloading never execute code.

**Run once in the desktop.** Four basic projects and 56 literature presets are listed here. Use `/` to search by author or title. Copy an ID into “Examples → Find a textbook example…”. Press F5 to run and F1 to return to the inputs. Try [independent pump paths](#run-multi_pump) for two sources on one tooth.

**Regenerate a figure.** The [script directory](#script-index) lists three single runs, two experiments on [restart error](#script-controlled-restart) and [sampling intervals](#script-controlled-grid), and 28 local comparisons with plots and CSV files. The 33 entries share seven Python files. Choose **Download .py**, open **Environment and commands** and use the arguments for that entry. You only need one copy of each file. [Recovery](#script-sweep-stability) starts from a formed soliton, [initial perturbations](#script-sweep-initial) modify one initial field, and [capture](#script-sweep-capture) uses fresh noise draws. Count each group separately. Short examples can also be downloaded directly from the text.

**Working with an agent.** Read UTF-8 `examples/guide/script-index.json` from the repository root. Select an entry by `id` in `scripts` and match its `chapter` to an `id` in `chapters`. The lists `files["zh-CN"]` and `files["en"]` locate chapter and lab sources. Use `anchor` in the offline HyperText Markup Language (HTML) document. Entries in `examples` supply a project `path` or a `preset`. Each item in `snippets` includes its short program as `source`.

For example, choose `E04-study`. Read `purpose` and `caption`, then use `table` for energy and labels and `fields` for complex amplitudes. The `figure` is the Scalable Vector Graphics (SVG) file embedded in the book. To recompute, review the script at `path` and its `args`. Invoke the script with the project interpreter and the argument array. Preserve the exit code, standard error, actual backend, records and unresolved outcomes. Use a fresh output directory for each run. These files let you work directly with numerical data.

**Environment.** Use a matching pyCME source tree with Python 3.12 or later. Work in the repository root. With an existing project environment go straight to the import check. For a new setup where dependency installation is allowed, use the project lockfile for a CPU environment.

```text
uv sync --frozen --no-dev
```

In Windows PowerShell, check the environment and run the seven-mode example.

```powershell
.\.venv\Scripts\python.exe -c "import pycme, numpy, scipy, h5py"
.\.venv\Scripts\python.exe -m pycme run examples/seven_modes.json
```

On macOS or Linux substitute `./.venv/bin/python`. Look for `completed`, 80 steps and 81 samples. CUDA requires the device and kernel described in [backend selection](#gpuWindows). Remove `--backend cuda` for CPU. If an import fails check the working directory and interpreter. If output files already exist use a fresh directory to preserve the previous result.

<!-- directory -->

## J.3 Figures, source locations and reuse

**This book is made available for study and research.** This book explains each study’s question, method and findings in its own words. Quotation marks set off brief phrases from the papers, with the source and page alongside. The surrounding analysis, counterexamples and conversions are part of the lesson. Authors’ conclusions, readings from plots, local computations and teaching assumptions are identified separately. Check the edition, figure, axes, preparation and time window before comparing values.

| Type | How this book identifies it | What you can cite |
|---|---|---|
| Published result | Authors, figure number, original parameters and reference number | The authors’ conclusions in that version |
| Analytic derivation | Reference frame, omitted terms, boundary conditions and units | The formula or asymptotic relation under the stated assumptions |
| Estimate from a figure | Where the value was read, rounding and uncertainty | Differences resolvable at the precision of the reading |
| pyCME calculation | Preset, device, seed, numerical settings and observation time | Inputs and metrics covered by the test |
| Teaching illustration | Analytic curve, hypothetical example or interactive demonstration | A way to understand a relationship or design an experiment. Keep it distinct from measured data. |

### Using the journal figures

Nineteen journal figures from nine papers appear under the stated [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. Each credit gives authors, title, original figure number, source, licence and processing. The reading notes are original to this book. Four figures by Guo et al. are rendered from the published PDF with all panels and labels. Click a figure or focus it and press Enter for detail. Press Esc to return.

When reusing these figures, retain the relevant attribution, source and licence link and identify your modifications. The study notice leaves each item's licence intact. Where redistribution permission is unclear, the text provides locations, reading instructions and independent illustrations. The [step experiment](#E02) interprets the Herr paper and uses a local scan. The [dark-notch experiment](#E06) constructs its own field from two continuous-wave solutions. Complete papers, page scans and private annotations are excluded.

### Figures and interactive plots

Numbers belong to this book. Entries with a journal figure number and licence lead to original figures. The others lead to diagrams, measurements, calculations and exercises.

<!-- illustrations -->

## J.4 Data and conditions for recomputation

Only this language's HTML file is needed for reading. Controls use analytical expressions or stored arrays and leave desktop projects untouched. Start new experiments from the preset rows. Record edited parameters, versions, solver, backend, initial field, seed, time grid, modal window and run status separately.

The commands below are for readers with a source checkout. Run from the repository root in a configured project Python environment. Commands marked “replace” update the named teaching data in `examples/guide/data/`. Run them on a separate working copy to retain the original values. Regeneration leaves already built HTML files unchanged.

| Readout | Data and conditions | Command and output |
|---|---|---|
| [3](#seven) | 81 frames of seven complex modes, teaching input | `python -m examples.seven_modes` prints JSON, stored as `seven.json` |
| [18.1](#step-18-1) | Fixed-power sweep. 97 modes, 641 frames, 32,000 steps, complex fields for seven selected frames | `python -m examples.guide.data.scan` replaces `scan.json` |
| [18.6](#step-18-6), [20.5](#step-20-5), [25.6](#step-25-6) | Per backend, a 4761-frame sweep, 18 recovery records and 27 capture records (one baseline, 18 initial perturbations and eight new noise draws) | `python -m tools.guide.soliton_data measured.json --compute` writes a new file and requires both backends. Use `python -m examples.soliton_sweep --run` for the main case alone |
| [18.8](#step-18-8) | 4,761 paired frames, seven CPU restarts with controls, eight growth estimates and 36 sweeps including seed 5 | [Download the script and both tables](#script-sweep-sensitivity). Keep the demonstration outside the eight-field sample. In `trajectory.csv` a blank `aligned_L2` means no translation was applied. |
| [24](#sensitivity) | 401 times from the stop, local and continuous half steps | `python -m examples.guide.data.restart` replaces `restart.json` |
| [31](#goals) | Two seeds with four CPU runs each | `python -m examples.guide.data.controlled` prints the comparison. Add `--write-traces` to replace `controlled.json` |
| [32](#evidence) | Numerical checks and separate paired scans | `python -m examples.guide.data.scanrate` replaces `scanrate.json` |

### E01–E05 data

- [E01](#E01) has two controlled frames, five noise frames and the largest non-pump intensity at 201 times. `python -m examples.guide.data.sidebands` replaces `sidebands.json`. Modal intensities retain ten significant figures.
- [E02](#E02) adds a local scan schedule to the device data. `python -m examples.guide.data.staircase --out steps` runs CPU DOP853 (seeds 42 and 43) and RK4 (42). Add `--backend cuda` to include GPU RK4 (42). Each trajectory has 1001 frames. The CSV and SVG appear in `steps` and two JSON files retain selected complex fields.
- [E03](#E03) retains historical counts and pair summaries in `histograms.json` and `seed-transitions.json`. Run `python -m examples.guide.data.histograms --paired 2` for two seeds under both orders, or omit `--paired 2` for eight runs with the current order. The script writes `histograms-current.json`. Summaries cannot support a framewise convergence check.
- [E04](#E04) uses the same [device conventions](#ringUnits) as E03. `python -m examples.guide.data.points` writes four points to `points-current.json`. `python -m examples.guide.data.atlas` writes `atlas-current.json`, by default a 3 × 3 grid plus three cuts. Use `--size 17` for the historical 289 cells and 51 extra points. All three E03 and E04 commands default to CUDA and accept `--backend cpu` and `--out` with a fresh filename.
- [E05](#E05) prints six prepared cases with `python -m examples.guide.data.scaling`. Supply a new output filename to write a table. `scaling.json` covers only the stated preparations and intensities around each core.
- The [GPU windows](#gpuWindows) file `windows.json` records historical batch medians in milliseconds. `python -m benchmarks.mode_cost --modes 97 --batches 1` measures current single calls. Larger counts run sequentially. Their times are not directly comparable to the old batches.

### E06–E12 data

[E06](#E06), [E07](#E07) and [E08](#E08) share `darkCases.json`. `python -m examples.guide.data.dark_cases` runs 21 presets, five same-window controls, three width extensions and three startup controls on CPU. It writes the selected waveforms and measurements to `dark-cases-current.json`.

Figures use late trajectories for Yu and Bao in [E09](#E09), 64 pairs and one train control in [E10](#E10), 22 shift controls and two 9 × 9 grids in [E11](#E11), and three fixed-detuning presets in [E12](#E12). Each spectrum sets 0 dB at its strongest non-pump line and uses −120 dB only as a display floor. Waveforms display 256 evenly spaced samples out of 4096. Band measurements, peak locations and velocities precede this subsampling.

At the repository root, `python -m tools.guide.dynamics_data measurements.json --small` tests three pairs and 3 × 3 maps on CPU. Omit `--small` for the earlier density. Only the 64 E10 pairs used CUDA in the historical table. Add `--selection-backend cuda` to repeat that choice. The new SVG and CSV files come from the smaller experiments in the [script directory](#script-index). Check the captions against the paper's panels, parameters, normalization and reading precision.

Evaluate teaching inputs in `dynamics.json` separately from refined settings. Eleven of 23 teaching inputs missed the full-field criterion. The eleven refined inputs have separate step and window results and do not validate the original runs retroactively.

## J.5 Independent checks, answers and bibliography

<!-- anchor:reader-check -->

### Complete a short study independently

Start without the key. If new to microcavities, read the pump change in the seven-mode plot and try tasks 1 and 4. With an optics background try 2 and 3. To audit a paper try 5 and 6. Use stored readings offline and report any new runs separately.

First record your software version, device, preset and the fields you modified. Keep a figure, a derivation or a verifiable number for each question. Give your notes to a colleague. Can they tell what you measured and which step needs more evidence?

| Task | Record to share with a colleague |
|---|---|
| Run a first trajectory | Use the fixed-power sweep and identify the sweep stop and the simulation end. Keep a segment of the final trace and explain whether one peak region establishes a stable soliton. |
| Derive the LLE from the CME | Write the index relation for one four-wave mixing term. Project loss, second-order dispersion, Kerr nonlinearity and the pump into the angular domain one by one. State the transform direction and approximations. |
| Make two independent estimates | Find the integer mode pair of maximum gain at $\rho=1.2$ in E01. Separately, take $D_1/2\pi=100$ GHz, $d_2=0.12$ and $\alpha=3.1$ and estimate the intensity FWHM of a narrow pulse core. These are two different parameter sets. |
| Explain identical spectra with different fields | Construct two solutions with identical modal photon-number spectra and different complex fields. Then give a change in an observable that a global translation cannot explain. |
| Compare two sweep rates | Specify the single-soliton criterion, how you pair seeds, when you measure after stopping and how you report unknowns and failures. Estimate sampling uncertainty and check discretization error separately. |
| Choose an appropriate model | A paper attributes steps during a reverse sweep to thermal feedback. List controls you can run without thermal effects and the mechanisms that such a model cannot identify. |

Record where you first got stuck. If you had to look something up, identify the formula or figure that helped you revise your judgment. Finally check the [self-assessment guide](#reader-key) and try again with another set of parameters.

[Go directly to selected exercise solutions](#answers)

<!-- solutions -->

<!-- anchor:bibliography -->

### References

Sources appear in order of first citation. Backlinks lead to each occurrence. External papers are optional for further checking.

<!-- references -->
