# From optical microcavities to dissipative solitons

[简体中文](README_zh.md) · [Read in English](https://psiqaq.github.io/pyCME/guide/en/) · [中文教材](https://psiqaq.github.io/pyCME/guide/zh/)

Press **F1** in the desktop application or open `_internal/examples/guide/en/index.html` in the extracted Windows distribution. Each edition contains the entire text, diagrams, teaching data, controls, mathematical fonts and scripts. Copy either HTML file for offline reading. Keep the adjacent `en` and `zh` directories to switch languages at the same chapter or equation. Following a DOI requires a connection.

## Where to start

**Follow one field through a complete sweep.** Start with [Section 18.6](en/chapters/18.md), ID `soliton_sweep`. Compare the single soliton at frame 3941 with the continuous wave at frame 4761. In [Section 20.5](en/chapters/20.md), `sweep-stability` asks if a captured pulse recovers after a perturbation. In [Section 25.6](en/chapters/25.md), `sweep-capture` asks how often fresh noise leads to another capture. The offline figures use measurements from both CPU and CUDA. The app opens only the inputs and waits for you to start.

The [preface](en/chapters/preface.md) maps eight parts, 32 chapters, 12 experiments and ten appendices. Each entry gives prerequisites, a question you can answer and a next step. You can also start with an observation such as a step, drift, a dark pulse or an unexpected efficiency. Experiments appear beside the relevant theory. The lookup table below follows their program IDs.

- **Read a trace.** Start with [the optical bench](en/chapters/01.md), [beats](en/chapters/02.md) and [seven modes](en/chapters/03.md). In the [fixed-power sweep](en/chapters/18.md) compare the stop at sample 241 with the final sample, 641.
- **Work through the equations.** Follow [loss](en/chapters/04.md) and [coupling](en/chapters/05.md) through dispersion and the Kerr effect to the [coupled-mode equations](en/chapters/08.md), [round trips](en/chapters/09.md), [mean field and modal projection](en/chapters/10.md) and [units](en/chapters/11.md). Check conventions in [Appendix I](en/appendices/I.md).
- **Check a paper.** Pick an author or observable in [Appendix J](en/appendices/J.md). Compare preparation, measurements and limits. Use [model boundaries](en/chapters/30.md) and [convergence](en/chapters/31.md) to assess the [paired scan-rate experiment](en/chapters/32.md). Check the reasoning behind the six independent tasks and chapter exercises in the [answers](en/appendices/answers.md).

## Move between the book and pyCME

1. Search for `E05.3` to go to the section or `Equation (E05.3)` for the formula. Find `E05-x10d10-v1` and copy its ID or note its title.
2. In the matching source build, choose **Examples → Find a textbook example…**. Use the ID or a title in either language. Check the input, then press F5 for a regular preset. Start a study from its own panel. Opening an example submits no jobs. Existing E03 and E04 study tabs retain their settings.
3. Press **F1** or use the offline guide button to return to that row. In a case study, focus on the settings for the selected protocol or on a report for the protocol that produced it. After editing, compare the original conditions, current inputs and last completed result separately. Projects without a known source open the preface. For earlier releases, consult the book included with the download.

This textbook is shared for study and research. [Journal figures](references/papers.json) retain their [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms. The program’s MIT licence does not cover those images. See each credit and Appendix J for authors, sources, original figure numbers, permissions and changes. Other comparisons use independent calculations, schematic illustrations or attributed readings.

| Experiment | Theory | Reproduction protocol |
|---|---|---|
| E01 | [Which sidebands grow?](en/chapters/cases/E01.md) | [Gain and onset](en/chapters/cases/E01-lab.md) |
| E02 | [Energy steps](en/chapters/cases/E02.md) | [Inspect a synchronized frame](en/chapters/cases/E02-lab.md) |
| E03 | [Capture statistics](en/chapters/cases/E03.md) | [A discrepancy study](en/chapters/cases/E03-lab.md) |
| E04 | [Preparation and multistability](en/chapters/cases/E04.md) | [Review and cuts](en/chapters/cases/E04-lab.md) |
| E05 | [Pulse width](en/chapters/cases/E05.md) | [Six operating points](en/chapters/cases/E05-lab.md) |
| E06 | [Front locking](en/chapters/cases/E06.md) | [Vary initial width](en/chapters/cases/E06-lab.md) |
| E07 | [Starting a dark pulse](en/chapters/cases/E07.md) | [Change individual resonances](en/chapters/cases/E07-lab.md) |
| E08 | [Power conversion](en/chapters/cases/E08.md) | [Compare denominators](en/chapters/cases/E08-lab.md) |
| E09 | [Breathing](en/chapters/cases/E09.md) | [Period, detuning and band phase](en/chapters/cases/E09-lab.md) |
| E10 | [Turing patterns](en/chapters/cases/E10.md) | [Paired seeding and branch history](en/chapters/cases/E10-lab.md) |
| E11 | [Pump shift](en/chapters/cases/E11.md) | [Conversion maps and storage](en/chapters/cases/E11-lab.md) |
| E12 | [Spectral recoil](en/chapters/cases/E12.md) | [Drift and far lines](en/chapters/cases/E12-lab.md) |

In [Chapter 9](en/chapters/09.md), follow a sample across the coupler, then compare fast time, slow time and the trip index. Change the occupied bandwidth in the mean-field diagnostic. [Appendix C](en/appendices/C.md) derives the LLE from the Ikeda map and checks the linear steady state.

Search for a term, author or a LaTeX command. Use a reference backlink to return to the passage. Select **Full book** for continuous reading. Printing uses A4 pages with derivations expanded and the current values of the exercises. The controls in the book affect its illustrations only. Run the solver in pyCME.

## Build both editions

Use Node.js 24 and npm from the repository root. The first command replaces the local builder dependencies from the [lockfile](../../tools/guide/package-lock.json). It needs network access if the cache is empty.

```sh
npm --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
npm --prefix tools/guide run build
npm --prefix tools/guide run validate
npm --prefix tools/guide test
```

After installation the builder works offline. The output files are `examples/guide/en/index.html` and `examples/guide/zh/index.html`. Use `node tools/guide/build.mjs --out build/guide` to generate the same directory structure elsewhere. To check an extracted copy, run `node tools/guide/validate.mjs path/to/pyCME/_internal/examples/guide`. The source GUI can rebuild the book with **Help → Build and open the offline guide**. A failed build reports the cause and leaves validated previews in place when input checks fail. Windows packaging always builds fresh copies.

## Rebuild the sweep figures

Reading and building the HTML reuse [the display data](data/soliton.json). To calculate the sweep alone from the repository root, run `python -m examples.soliton_sweep --run` in the project environment. To reproduce the display data from scratch, run `python -m tools.guide.soliton_data measured.json --compute` with CPU and CUDA available. Each backend runs the main sweep and 102 study trials. Choose a new output filename.

For a faster check, export the default sweep HDF5 and the two study JSON files from each backend. In one folder named `records`, use `sweep-cpu.h5`, `stability-cpu.json` and `capture-cpu.json` and their `-cuda` counterparts. Run `python -m tools.guide.soliton_data measured.json --records records`. The tool checks the project, control, trial inputs and backend before writing. The images use one byte per display sample. Stage decisions and recovery maxima use the original numerical data.

## Replay the dark-pulse studies

Read [E06](en/chapters/cases/E06.md), [E07](en/chapters/cases/E07.md) and [E08](en/chapters/cases/E08.md) with their adjacent `-lab.md` files. With a configured CPU environment, run `python -m examples.guide.data.dark_cases` from the repository root to replace only [darkCases.json](data/darkCases.json). It integrates all 21 presets, five matched E06 controls at the printed dispersion coefficient, three additional E06 widths and three E07 controls. The offline viewer needs no Python. It replays selected profiles and reads the precomputed measurements. The 1024 samples in E08 specify the rectangle, independently of the FFT used by RK4.

## Data for the dynamics labs

From the repository root run `python -m tools.guide.dynamics_data new-dynamics.json` to write teaching measurements to a new file. Use the project Python environment. CPU is the default. Add `--selection-backend cuda` to run the E10 pairs on the GPU as in this edition. The full run includes 128 selection trajectories, 184 conversion points and longer controls where needed. Reading or building the book uses the bundled [dynamics.json](data/dynamics.json). Review the measurements and versions before replacing it.

## Edit chapters

The [manifest](book.json) defines IDs, sequence, data and scripts. Edit Chinese Markdown under [chapters](chapters/) and [appendices](appendices/). The [English tree](en/) mirrors these files, with a [small catalog](en/book.json) for part titles and captions. Keep heading levels, anchor names, equations, citations and table order synchronized. Validation compares the IDs, link targets, mathematical expressions, scripts and data across editions. Review prose in LaTeX `\text{}` separately.

* Start each chapter with one level-one heading. Link to another source file by relative path. Use `<!-- anchor:name -->` to preserve a named target. For numbered examples begin a heading with “Example” followed by a full-width space.
* Enclose inline mathematics in dollar signs. Place each double-dollar delimiter on its own line for display mathematics. Put `<!-- eq:key -->` above an equation and cite it with `[[eq:key]]`. The renderer uses KaTeX and preserves literal code. Its MIT notice and the font license are embedded in the book.
* Use `<!-- figure:name -->` or `<!-- lab:name -->` for a local SVG or experiment template. Define captions in both catalogs. Link with `[[fig:name]]`, `[[table:chapterID-number]]` or `[[ex:chapterID-number]]`.
* Wrap derivations in `<!-- open:Heading -->` and `<!-- close -->`. A case directive such as `<!-- experiment:E01 -->` includes its companion lab. Appendix J uses `<!-- solutions -->` and `<!-- references -->`.
* Use `<!-- routes:E05.3 -->` for entries from the [example list](lessons.json) and `<!-- paper:name -->` for a reviewed source image and credit. Appendix J collects these with `<!-- directory -->` and `<!-- illustrations -->`. Wrap a blind comparison in `<!-- blind:Heading -->` and `<!-- close -->` to keep its answer out of search previews.
* Use `[@id]` for records in the [shared bibliography](references/bibliography.json). Give figure or equation numbers near each claim. Check reuse rights for any added material.

The stored data are sufficient for a normal build. To regenerate a dataset, run its module from the repository root, for example `python -m examples.guide.data.sidebands`. Each generator replaces the adjacent JSON file. Review changes against the protocols and keep paper readings separate from simulation results.

- [Sidebands](data/sidebands.py) and [staircase](data/staircase.py) supply synchronized measurements for E01 and E02.
- [Histograms](data/histograms.py) runs E03 for seeds 10000–10999 on a supported GPU. The five times share the same 1000 trajectories. A change count compares each trajectory to its own final frame. [Atlas](data/atlas.py) also requires a supported GPU and measures 340 distinct E04 coordinates. Both jobs can take a long time. The JSON files retain counts and scalar measurements, without the complex fields.
- Run `python -m examples.guide.data.histograms --paired 2` from the repository root to compare the two initializers on seeds 10000 and 10001. Omit the trailing `2` for all 1000 pairs. This prints histograms, paired transitions and the change in single-region frequency without changing any teaching data. Omit the entire `--paired` option to replace `histograms.json` with the 1000 current trajectories. To refresh the paired table, run `python -m examples.guide.data.histograms --paired 1000 --save-pairs`. This replaces only `seed-transitions.json`. Its three columns give the old count, the new count and the number of seed pairs. Verify the new column totals against the 2.00 µs histogram before rebuilding.
- [Chapter 31](data/controlled.py) prints CPU comparisons by default. Use `--legacy` for the old ascending mode order or `--write-traces` to replace `controlled.json` with current traces. The options are mutually exclusive.
- [Chapter 32](data/scanrate.py) reserves two pairs for numerical checks and eight more for the teaching comparison. Run `python -m examples.guide.data.scanrate` to replace `scanrate.json` after 28 CPU integrations. See [Appendix J.4](en/appendices/J.md) for the other datasets and their limits.

The [Fig. S10 sensitivity check](data/s10.py) in E07 uses a different ring. Run `python -m examples.guide.data.s10 --seed 42` for the initial-field perturbation on CPU. With a configured GPU, add `--compare-cuda` for both comparisons from the guide. Add `--branches` to keep or remove the shifts and keep or raise the detuning from a common 60 ns field, then compare with a run without shifts from the start. Refine with `--modes 257 --step-ps 0.5`. The script prints measurements only. Long-time outcomes depend on the floating-point environment.
