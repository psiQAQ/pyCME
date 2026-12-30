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

## J.2 Base projects, presets and studies

There are 78 entries. Press `/` and search by ID, Chinese or English name, or author. Choose a link below to reach a parameter row containing both names. In pyCME choose Examples → Find a textbook example… and paste or type the ID. Use `F1` or the offline guide button to return to the book.

- Three base projects and 56 versioned presets open calculation inputs. Confirm the model, initial state and timing before starting.
- [Single-soliton stability](#run-sweep-stability) requires a computed field with a stable single soliton. [Single-soliton capture](#run-sweep-capture) starts from the initial field and repeats the path for each trial.
- `E03-study` and `E04-study` open the statistics and classification tabs. Check existing settings when returning. Record your own E04 decisions before expanding the comparison.
- Another 15 schemes belong to E09, E10, E11 and E12. The finder selects a study for you to start. A displayed report may be from another scheme. Check its name first.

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
| [18.6](#step-18-6), [20.5](#step-20-5), [25.6](#step-25-6) | Per backend, one 4761-frame sweep, 19 recovery and 83 capture trials including controls | `python -m tools.guide.soliton_data measured.json --compute` writes a new file and needs both CPU and CUDA. For just the main scan use `python -m examples.soliton_sweep --run` |
| [24](#sensitivity) | 401 times from the stop, local and continuous half steps | `python -m examples.guide.data.restart` replaces `restart.json` |
| [31](#goals) | Two seeds with four CPU runs each | `python -m examples.guide.data.controlled` prints the comparison. Add `--write-traces` to replace `controlled.json` |
| [32](#evidence) | Numerical checks and separate paired scans | `python -m examples.guide.data.scanrate` replaces `scanrate.json` |

### E01–E05 data

- [E01](#E01) has two controlled frames, five noise frames and the largest non-pump intensity at 201 times. `python -m examples.guide.data.sidebands` replaces `sidebands.json`. Modal intensities retain ten significant figures.
- [E02](#E02) uses a locally completed schedule. Both solvers retain mean intensity and energy for 1001 frames. DOP853 saves eight complex frames each for seeds 42 and 43. RK4 saves thirteen each on CPU and GPU with seed 42, including frame 913. Real and imaginary parts run from mode −50 to 50. Reconstruction uses 1024 points. `python -m examples.guide.data.staircase` replaces `staircase.json`. Adding `--rk4` replaces only `staircase-rk4.json` and needs a working GPU.
- [E03](#E03) uses the existing GPU counts and paired summaries in `histograms.json` and `seed-transitions.json`. Recompute the margins and cumulative differences with the [count table](#checkCounts). These tables lack full trajectories for per-frame convergence checks.
- [E04](#E04) shares the [device conventions](#ringUnits) with E03. `python -m examples.guide.data.points` replaces only the four exercises in `points.json`. `python -m examples.guide.data.atlas` replaces the 289 grid points and 51 additional points in `atlas.json`. Both require a configured CUDA environment.
- [E05](#E05) prints six prepared cases with `python -m examples.guide.data.scaling`. Supply a new output filename to write a table. `scaling.json` covers only the stated preparations and intensities around each core.
- The [GPU window table](#gpuWindows) stores median times in milliseconds in `windows.json`. `python -m benchmarks.mode_cost --batches 1 8 32 64` prints window measurements. Match step count, batch size and device.

### E06–E12 data

[E06](#E06), [E07](#E07) and [E08](#E08) share `darkCases.json`. `python -m examples.guide.data.dark_cases` uses the CPU for 21 presets, five matched windows, three additional widths and three onset controls and replaces this table. Only the required profiles and readings are stored.

Figures use late trajectories for Yu and Bao in [E09](#E09), 64 pairs and one train control in [E10](#E10), 22 shift controls and two 9 × 9 grids in [E11](#E11), and three fixed-detuning presets in [E12](#E12). Each spectrum sets 0 dB at its strongest non-pump line and uses −120 dB only as a display floor. Waveforms display 256 evenly spaced samples out of 4096. Band measurements, peak locations and velocities precede this subsampling.

From the source root, run `python -m tools.guide.dynamics_data measurements.json` to reproduce the data in a new file on CPU. The bundled data use CUDA only for the 64 pairs of E10. Add `--selection-backend cuda` to reproduce that choice. The book reports observables from local protocols. For a published curve, check the cited figure, inputs, normalization and graph-reading precision in the relevant chapter.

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
