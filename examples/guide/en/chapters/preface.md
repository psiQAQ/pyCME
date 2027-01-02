# What can I learn from this spectrum?

[Start with Chapter 1](#model) · [Watch a single soliton form and disappear](#step-18-6) · [Try seven modes](#firstRun) · [Find a phenomenon](#symptoms) · [Detailed contents](#overview) · [Look up a program identifier (ID)](#example-index)

## Introduction · Why turn a continuous laser into a frequency ruler?

Imagine one narrow line on an optical spectrum analyser. At 193 THz the field oscillates about 193 trillion times per second. How much higher in frequency is another laser of a slightly different colour? Insert a row of lines of known spacing between them. Count the intervals, then measure the remaining difference frequency. An optical frequency comb supplies these marks. [@comb-nist]

Now turn on just one laser. Send light along a waveguide next to a ring and split the output. Send one part to an optical spectrum analyser to see which frequencies carry energy. Use a photodetector and an oscilloscope or radio-frequency analyser on the other part to look for fluctuations. Many optical lines can coexist with a flat oscilloscope trace. First check detector bandwidth. Even if you resolve a beat, a power spectrum alone cannot tell you when all the lines are in phase.

**Where do the new frequencies come from?** Del’Haye and colleagues drove a microcavity with one continuous pump and compared spacings over a broad spectrum [@comb-delhaye]. Which modes light up first depends on the phase acquired each turn, the energy lost and the change of refractive index under intense illumination. Chapters 1–14 put those contributions into coupled-mode equations (CME). In [E01](#E01) you will predict the first sidebands.

**How can a pulse persist?** Herr and colleagues saw steps while tuning the laser and used spectral and temporal measurements to investigate solitons [@cav-herr2014]. Chapters 15–26 turn a complex field into comparable readings and distinguish a persistent peak, a breather and a drifting pulse. A second difficulty arises when two experiments end at the same dial settings but in different states.

**How much new comb light can leave the device?** Pump fields can cancel at the through port. A large intracavity fraction in new frequencies can coexist with little output. Chapters 27–29 follow the dark-pulse and efficiency studies of Xue and colleagues [@sol-xue-dark] [@sol-xue-efficiency] and a shifted pump resonance [@case-helgason2023] to account for the same watt of input. The last three chapters ask you to choose controls and write a conclusion that others can check and a later experiment could overturn.

## Three ways to read the same chapter

| Goal | Start here | Try independently |
|---|---|---|
| Read the observations | [Chapter 1](#model) to [Chapter 3](#seven), then continue to [E01](#E01). Follow axes, line styles, worked examples and closing questions. | Name the instrument and observable, estimate a beat and locate the same instant in the seven-mode waveform. |
| Derive the equations | Check units and signs in [Chapter 4](#cavity) through [Chapter 7](#kerr). Continue from [Chapter 8](#cme) to [Chapter 14](#turing), with longer arguments in [Appendix A](#A) through [E](#E). | Go from input power to a field equation. Test the gain of each integer mode, then check [summation](#numerics) and [time stepping](#integration). |
| Review a study | Enter via the [experiment index](#example-index) or F1. Check version, preparation, observation window and definition. Use prerequisites below, then [Chapters 30–32](#limits). | Explain discrepancies between estimates from a graph, analytic approximations and independent runs. Design a counterexample test. |

To find out whether detuning narrows a pulse, first read the separation of the two dots on the [width plot](#fig-scaling). Next follow the [conversion in Chapter 19](#step-19-4). In [E05.4](#step-E05-4) separate approximation, graph reading and numerical errors. You can stop after any of these questions.

**Start with the default project.** The source application loads the inputs and waits. Press F5, open the [Chapter 18 evolution plot](#fig-solitonPath) and compare frame 3941 with the final frame. How large a disturbance can one pulse survive? In [Chapter 20](#step-20-5) perturb a formed soliton at fixed detuning. Will a new noise draw still produce one? In [Chapter 25](#step-25-6) compare eight independent sweeps. All three interactive figures use stored runs and work offline.

## Your first trip between book and program

1. Open the [seven-mode readings](#fig-seven). Select the pump mode and move from frame 1 to 81. Its photon number changes from 1 to about 0.88485. Book controls inspect stored data or evaluate illustrations. You can read the entire book offline without installing pyCME.
2. Copy `seven_modes` from the [row in 3.3](#run-seven_modes). In pyCME choose Examples → Find a textbook example… and search by ID or either language’s name. Open it, then start the simulation. Existing projects stay open. You can type the ID if the clipboard is unavailable.
3. Check for completion, choose photon number and read the same frame. Use the guide button or F1 to return to its row. An ordinary project starts here. After edits, distinguish the original preset from the current input and the last completed result.

**To make your own plots or work with an agent**, pick a question in the [script directory](#script-index), read the caption and download the Python source and data. The environment and commands appear alongside the script. The repository file `examples/guide/script-index.json` also lists chapters, inputs, arguments and results.

<!-- anchor:symptoms -->

## Start with the plot or question in front of you

| Question | Go to | Review |
|---|---|---|
| First sidebands | [E01 and gain](#E01) | [continuous wave (CW)](#cw), [mirror modes](#threshold) |
| A smaller step changes the trajectory | [Common-state restarts](#sensitivity) | [Aliasing](#numerics), [integration](#integration) |
| Power steps | [E02](#E02) | [Through port](#ports), [multiple pulses](#multiple) |
| Peaks oscillate or move | [E09 breathing](#E09), [E12 radiation](#E12) | [Stability](#stability), [moving frame](#recoil) |
| Different peak counts after repeated scans | [E03](#E03), [E04](#E04), [E10](#E10) | [Preparation](#control), [statistics](#statistics), [maps](#grid) |
| A dark notch in normal dispersion | [E06](#E06), [E07](#E07) | [Two fronts](#states), [local shifts](#crossing) |
| Efficiency differs from a paper | [E08](#E08), [E11](#E11) | [Power denominators](#conversion), [model limits](#limits) |

<!-- anchor:overview -->

## Detailed contents

Expand a part for prerequisites, the question you can answer and where to go next. Experiments keep their program IDs and appear in teaching order. The contents list the sections of the current chapter and highlight your position as you read. On a small screen, tap Contents to open the list. Use Contents or press `/` to search for a chapter, author or example ID. Press `Esc` to clear the search.

Numbers can refer to different objects. Search for [E05.3](#step-E05-3) to reach the section first, or [Equation (E05.3)](#eq-case-e05-lle) for the equation. [Figure E05.1](#fig-scaling) and [Table E05.1](#table-E05-1) also have separate numbers. Open a journal image or an enlargable plot to inspect its labels.

<!-- open:Part 1 · From the spectrum analyser to the ring -->

- **[1　Instruments and frequency rulers](#model)**　Count intervals and distinguish optical and radio-frequency (RF) readings. Prerequisites · frequency, wavelength and power  →  [2](#beats)
- **[2　Beating of two waves](#beats)**　Locate a crest from phase and convert watts to photon flux. Prerequisites · [1](#model)  →  [3](#seven)
- **[3　Seven-mode experiment](#seven)**　Synthesize a spectrum and a waveform from one complex frame. Prerequisites · [2](#beats)  →  [4](#cavity)
- **[4　Switch-off and linewidth](#cavity)**　Infer the lifetime and number of round trips from one resonance. Prerequisites · [2](#beats)  →  [5](#ports)
- **[5　Through-port dips](#ports)**　Calculate complex transmission and separate two couplings with the same dip. Prerequisites · [2](#beats), [4](#cavity)  →  [6](#dispersion)

<!-- close -->

<!-- open:Part 2 · Equations for a driven ring -->

- **[6　Cold-cavity dispersion](#dispersion)**　Remove a linear grid from measured modes and verify a five-mode table. Prerequisites · [2](#beats), [4](#cavity)  →  [7](#kerr)
- **[7　Third-order polarization](#kerr)**　Identify self- and cross-phase terms and new frequencies. Prerequisites · [2](#beats), [4](#cavity), [6](#dispersion)  →  [8](#cme)
- **[8　Coupled modes](#cme)**　Track one mixing term, its sign and energy transfer. Prerequisites · [5](#ports)–[7](#kerr)  →  [9](#lle)
- **[9　Propagation around the ring](#lle)**　Average a round-trip map and test when it loses information. Prerequisites · [4](#cavity)–[8](#cme)  →  [10](#transform)
- **[10　Fields and modes](#transform)**　Project in both directions and locate the truncation. Prerequisites · [3](#seven), [8](#cme), [9](#lle)  →  [11](#units)
- **[11　Normalization](#units)**　Convert device and program inputs both ways and compare fixed watts with fixed drive. Prerequisites · [4](#cavity)–[10](#transform)  →  [12](#cw)

<!-- close -->

<!-- open:Part 3 · Where the first sidebands come from -->

- **[12　CW folds](#cw)**　Find steady roots and phases and test their stability separately. Prerequisites · [5](#ports), [8](#cme), [11](#units)  →  [13](#threshold)
- **[13　Pair gain](#threshold)**　Compare integer modes, mismatch, loss and threshold. Prerequisites · [6](#dispersion)–[8](#cme), [11](#units), [12](#cw)  →  [14](#turing)
- **[14　Seeds and patterns](#turing)**　Predict threshold crossing and identify what selects a pattern. Prerequisites · [12](#cw), [13](#threshold)  →  [E01](#E01)
- **[E01　First sidebands](#E01)**　Test field gain from a power ratio and compare with growth from noise. Prerequisites · [12](#cw)–[14](#turing)  →  [15](#numerics)

<!-- close -->

<!-- open:Part 4 · Computing and reading a trajectory -->

- **[15　Aliasing and padding](#numerics)**　Construct an alias and check the fast Fourier transform (FFT) against direct summation. Prerequisites · [8](#cme), [10](#transform)  →  [16](#integration)
- **[16　Time stepping](#integration)**　Separate amplitude and phase errors on one decaying mode. Prerequisites · [4](#cavity), [8](#cme), [15](#numerics)  →  [17](#observations)
- **[17　Observables](#observations)**　Read spectrum, width, output and phase from one frame. Prerequisites · [3](#seven), [5](#ports), [10](#transform), [15](#numerics)  →  [18](#start)
- **[18　Fixed-power sweep](#start)**　Locate the stop and final frame, then [compare fields from the same initial state frame by frame](#step-18-8). Prerequisites · [11](#units), [14](#turing), [16](#integration), [17](#observations)  →  [19](#pulse)

<!-- close -->

<!-- open:Part 5 · How long can a bright pulse survive? -->

- **[19　Bright soliton](#pulse)**　Use the core shape and power budget to predict peak and width. Prerequisites · [10](#transform)–[12](#cw), [17](#observations)  →  [E05](#E05)
- **[E05　Detuning and width](#E05)**　Compare six independently prepared states and recover seconds. Prerequisites · [11](#units), [12](#cw), [17](#observations), [19](#pulse)  →  [20](#stability)
- **[20　Stability and breathing](#stability)**　Distinguish ringing, sustained oscillation and translation. Prerequisites · [12](#cw)–[14](#turing), [16](#integration), [17](#observations), [19](#pulse)  →  [E09](#E09)
- **[E09　Measuring a period](#E09)**　Measure periods and phase with peak, comb power and bands. Prerequisites · [20](#stability), [E05](#E05)  →  [21](#multiple)
- **[21　Multiple pulses](#multiple)**　Relate spacing to spectral fringes and estimate a step. Prerequisites · [5](#ports), [10](#transform), [17](#observations), [19](#pulse), [20](#stability)  →  [E02](#E02)
- **[E02　Power steps](#E02)**　Compare power, spectrum and peak count over a common interval. Prerequisites · [5](#ports), [16](#integration)–[19](#pulse), [21](#multiple), [E05](#E05)  →  [22](#recoil)
- **[22　Drift and radiation](#recoil)**　Check phase matching in a moving frame. Prerequisites · [6](#dispersion), [10](#transform), [17](#observations), [19](#pulse)–[21](#multiple)  →  [E12](#E12)
- **[E12　A spectral peak and the centroid](#E12)**　Separate local radiation, recoil and the full first moment. Prerequisites · [22](#recoil), [E05](#E05)  →  [23](#control)

<!-- close -->

<!-- open:Part 6 · Different states at the same final settings -->

- **[23　Accessing solitons](#control)**　Reconstruct tuning, power modulation and backward scans. Prerequisites · [12](#cw), [18](#start)–[21](#multiple)  →  [24](#sensitivity)
- **[24　Amplification of differences](#sensitivity)**　Restart from the same field to isolate input, solver and readout. Prerequisites · [13](#threshold)–[18](#start), [23](#control)  →  [25](#statistics)
- **[25　Probability and pairing](#statistics)**　Set the denominator and counting instant before comparing intervals. Prerequisites · [17](#observations), [18](#start), [23](#control), [24](#sensitivity)  →  [E03](#E03)
- **[E03　Repeated sweeps](#E03)**　Read paired counts and explain disagreements beneath similar histograms. Prerequisites · [23](#control)–[25](#statistics), [E02](#E02)  →  [26](#grid)
- **[26　Operating maps](#grid)**　Separate continuation, independent starts and holds. Prerequisites · [12](#cw)–[14](#turing), [18](#start), [20](#stability), [23](#control)–[25](#statistics)  →  [E04](#E04)
- **[E04　Classify a point blind](#E04)**　Commit to a classification before inspecting the published comparison. Prerequisites · [26](#grid), [E01](#E01), [E03](#E03)  →  [E10](#E10)
- **[E10　Long-term selection](#E10)**　Separate fastest mode, final peak count and fundamental period. Prerequisites · [14](#turing), [20](#stability), [21](#multiple), [25](#statistics), [26](#grid), [E01](#E01), [E05](#E05)  →  [27](#states)

<!-- close -->

<!-- open:Part 7 · Dark pulses and efficient conversion -->

- **[27　Dark-pulse fronts](#states)**　Interpret width and position using two CW branches. Prerequisites · [12](#cw)–[15](#numerics), [19](#pulse), [20](#stability)  →  [E06](#E06)
- **[E06　Notch width](#E06)**　Compare three initial widths and two interventions. Prerequisites · [27](#states)  →  [28](#crossing)
- **[28　Mode crossings](#crossing)**　Use a local shift to predict which pair can grow first. Prerequisites · [6](#dispersion), [13](#threshold), [18](#start), [27](#states)  →  [E07](#E07)
- **[E07　Starting a dark pulse](#E07)**　Test the shift, spacing and number of notches. Prerequisites · [28](#crossing), [E01](#E01), [E06](#E06)  →  [29](#conversion)
- **[29　Power and conversion](#conversion)**　Compute the intracavity fraction and external efficiency for one input. Prerequisites · [5](#ports), [11](#units), [17](#observations), [19](#pulse), [27](#states), [28](#crossing)  →  [E08](#E08)
- **[E08　Bright versus dark](#E08)**　Widen the mode window, then change initial sampling. Prerequisites · [29](#conversion), [E06](#E06)  →  [E11](#E11)
- **[E11　Shifting the pump resonance](#E11)**　Compare two operating points, then switch off just the shift. Prerequisites · [9](#lle), [28](#crossing), [29](#conversion), [E05](#E05), [E08](#E08)  →  [30](#limits)

<!-- close -->

<!-- open:Part 8 · Drawing conclusions that others can check -->

- **[30　Limits of the model](#limits)**　Find an observable that requires additional physics. Prerequisites · [8](#cme)–[10](#transform), [17](#observations), [23](#control)  →  [31](#goals)
- **[31　Predictability and convergence](#goals)**　Distinguish evidence about a frame, a trajectory and a statistic. Prerequisites · [15](#numerics)–[18](#start), [24](#sensitivity), [25](#statistics)  →  [32](#evidence)
- **[32　An independent study](#evidence)**　Design a two-speed sweep, test counterexamples and report the result. Prerequisites · [18](#start), [23](#control)–[26](#grid), [30](#limits), [31](#goals)  →  [J](#J)

<!-- close -->

### Proofs and reference material

[Appendix A](#A) quantization and ports · [B](#B) Kerr coefficient · [C](#C) round-trip map · [D](#D) Fourier projection · [E](#E) stability

[F](#F) soliton phase · [G](#G) multiple pulses · [H](#H) numerical studies · [I](#I) notation and conversions · [J](#J) cases, figures, answers and bibliography

## Before reading a plot

Start with the horizontal axis. A position might represent optical frequency, mode number, position within one turn or elapsed time. Then identify the vertical axis and port. Power might mean circulating power or a through-port reading, with or without the pump. This book subtracts laser frequency from the cold resonance, so red detuning is positive. Ordinary frequency in Hz and angular frequency in rad/s differ by $2\pi$. Compare equations and units when switching conventions.

Original figures retain their own axes. Measurements come from instruments and paper simulations from the authors’ equations. Graph readings have finite resolution. Analytic estimates name the omitted terms, local computations specify inputs and windows, and illustrations show only the stated relationships. Work from the material here, then use the [six independent checks](#reader-check) to test the limits of each conclusion.

**This textbook is publicly available for study and research. Credits, sources, licences and changes for third-party material appear in the captions and Appendix J.** For figures not reproduced here, independent derivations, numerical plots or illustrations explain the result alongside the original page and figure numbers. Each language file includes the text, equations, images and readings. Switching languages needs the companion file and following an external paper link needs a connection.
