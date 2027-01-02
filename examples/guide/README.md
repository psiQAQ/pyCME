# From optical microcavities to dissipative solitons

[简体中文](README_zh.md) · [Read in English](https://notes.psiqaq.cn/pyCME/guide/en/) · [中文教材](https://notes.psiqaq.cn/pyCME/guide/zh/)

Press **F1** in the desktop application or open `_internal/examples/guide/en/index.html` in the extracted Windows distribution. Each edition contains the entire text, diagrams, teaching data, controls, mathematical fonts and scripts. Copy either HyperText Markup Language (HTML) file for offline reading. Keep the adjacent `en` and `zh` directories to switch languages at the same chapter or equation. Following a digital object identifier (DOI) requires a connection.

In the current online book and a fresh offline build, the first use of an abbreviation gives its full name. Hover over a dotted term, focus it with the keyboard or tap it to read a definition. Press Escape to close it. The books inside the original v1.0.0 archives predate these reading aids.

## Where to start

**Follow one field through a complete sweep.** Start with [Section 18.6](en/chapters/18.md), identifier (ID) `soliton_sweep`. Compare the single soliton at frame 3941 with the continuous wave at frame 4761. In [Section 20.5](en/chapters/20.md), `sweep-stability` asks if a captured pulse recovers after a perturbation. In [Section 25.6](en/chapters/25.md), `sweep-capture` asks how often fresh noise leads to another capture. The offline figures use measurements from the central processing unit (CPU) and a graphics processing unit (GPU) using NVIDIA Compute Unified Device Architecture (CUDA). The app opens only the inputs and waits for you to start.

The [preface](en/chapters/preface.md) maps eight parts, 32 chapters, 12 experiments and ten appendices. Each entry gives prerequisites, a question you can answer and a next step. You can also start with an observation such as a step, drift, a dark pulse or an unexpected efficiency. Experiments appear beside the relevant theory. The lookup table below follows their program IDs.

- **Read a trace.** Start with [the optical bench](en/chapters/01.md), [beats](en/chapters/02.md) and [seven modes](en/chapters/03.md). In the [fixed-power sweep](en/chapters/18.md) compare the stop at sample 241 with the final sample, 641.
- **Work through the equations.** Follow [loss](en/chapters/04.md) and [coupling](en/chapters/05.md) through dispersion and the Kerr effect to the [coupled-mode equations](en/chapters/08.md), [round trips](en/chapters/09.md), [mean field and modal projection](en/chapters/10.md) and [units](en/chapters/11.md). Check conventions in [Appendix I](en/appendices/I.md).
- **Check a paper.** Pick an author or observable in [Appendix J](en/appendices/J.md). Compare preparation, measurements and limits. Use [model boundaries](en/chapters/30.md) and [convergence](en/chapters/31.md) to assess the [paired scan-rate experiment](en/chapters/32.md). Check the reasoning behind the six independent tasks and chapter exercises in the [answers](en/appendices/answers.md).

## Move between the book and pyCME

1. Search for `E05.3` to go to the section or `Equation (E05.3)` for the formula. Find `E05-x10d10-v1` and copy its ID or note its title.
2. In the matching source application select **Examples → Find a textbook example…**. Search by ID or name in either language. Check the inputs and press F5. Searching does not start a calculation.
3. Use **F1** or the offline guide button to return to the example row. After edits, check the book conditions, current input and last result separately. Projects without an example start at the preface.

## Download Python and regenerate a figure

Open the local `en/index.html` or `zh/index.html`. Pick a script in Appendix J.2 or press `/` and search for `E09-study-yu`. Click **Download .py**, save the file at the repository root and expand **Environment and commands**. Neither reading nor downloading executes code. The comma-separated values (CSV) file under **Data CSV** provides the local readings for each figure. E04 also includes the 513-mode complex field.

Use the matching pyCME source and project environment. Reading requires no Python. Calculations need neither Qt nor extra plotting libraries. With a checkout, run this CPU example in PowerShell at the repository root. See [installation](../../README.md#installation-from-source) for first use.

```powershell
.\.venv\Scripts\python.exe examples/guide/scripts/dynamics.py --case yu --out results/yu
```

For a downloaded script use `.\dynamics.py` as its path. On macOS or Linux use `./.venv/bin/python`. Success prints JavaScript Object Notation (JSON) with `status` equal to `completed`. Open `results/yu/dyn-yu.svg` and `dyn-yu.csv` and compare nonpump power oscillations with [E09](en/chapters/cases/E09-lab.md). Add `--full` for a 321-mode check and select a fresh output directory. Examples with `--backend cuda` require a matching kernel. Switch to `--backend cpu` if needed.

**For agents** read [script-index.json](script-index.json). Resolve paths from the repository root. Under `chapters`, use `files["en"]` or `files["zh-CN"]` for chapter and lab sources. `examples` has 60 single inputs. `scripts` lists three single calls, two restart and sampling experiments and 28 plotted comparisons with `path`, `args` and applicable `figure`, `table`, `fields` and `trace`. The 16 short programs in `snippets` can also be downloaded above each code block. Review the arguments, run the script independently and retain the exit code, stderr and measurements. Check protocols before comparing against larger historical studies.

**Compare full CPU and GPU trajectories.** Find `sweep-sensitivity` in [Section 18.8](en/chapters/18.md). The [trial table](data/reproduction/trajectory-trials.csv) records stages and observables for each run. The [frame trace](data/reproduction/trajectory.csv) retains all 4,761 raw differences. A fixed-shift result appears only in the stable window when both backends detect one soliton. Look up the files under `table` and `trace` respectively.

Run the [reproduction script](scripts/trajectory.py) from the source root with [CUDA configured](../../docs/en/cuda.md). Select another available GPU with `--device 1`. Omit `--backend cuda` for CPU-only perturbation and growth controls. Omit `--full` to skip the halved step and eight extra fields. Supply a fresh `--out` directory each time.

```powershell
.\.venv\Scripts\python.exe examples/guide/scripts/trajectory.py --backend cuda --full --out results/trajectory
```

This textbook is shared for study and research. [Journal figures](references/papers.json) retain their [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) terms. The program’s Massachusetts Institute of Technology (MIT) licence does not cover those images. See each credit and Appendix J for authors, sources, original figure numbers, permissions and changes. Other comparisons use independent calculations, schematic illustrations or attributed readings.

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

In [Chapter 9](en/chapters/09.md), follow a sample across the coupler, then compare fast time, slow time and the trip index. Change the occupied bandwidth in the mean-field diagnostic. [Appendix C](en/appendices/C.md) derives the Lugiato–Lefever equation (LLE) from the Ikeda map and checks the linear steady state.

Search for a term, author or a LaTeX command. Use a reference backlink to return to the passage. Select **Full book** for continuous reading. Printing uses A4 pages with derivations expanded and the current values of the exercises. The controls in the book affect its illustrations only. Run the solver in pyCME.

## Build both editions

Use Node.js 24 and npm from the repository root. The first command replaces the local builder dependencies from the [lockfile](../../tools/guide/package-lock.json). It needs network access if the cache is empty.

```sh
npm --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
npm --prefix tools/guide run build
npm --prefix tools/guide run validate
npm --prefix tools/guide test
```

After installation the builder works offline. The builder validates both books before writing `examples/guide/en/index.html`, `examples/guide/zh/index.html` and the machine-readable `examples/guide/script-index.json`. Use `node tools/guide/build.mjs --out build/guide` to generate the same directory structure elsewhere. To check an extracted copy, run `node tools/guide/validate.mjs path/to/pyCME/_internal/examples/guide`. The graphical user interface (GUI) in a source checkout can rebuild the book with **Help → Build and open the offline guide**. A failed build reports the cause and leaves validated previews in place when input checks fail. Windows packaging always builds fresh copies.

## Rebuild the sweep figures

Reading and building reuse [soliton.json](data/soliton.json). Use `python -m examples.soliton_sweep --run` to check the sweep. Run `python -m tools.guide.soliton_data measured.json --compute` with CPU and CUDA for all display data. Each backend contributes 4761 frames, 18 recovery trials, 18 initial perturbations and eight independent seeds, plus the original sweep as control.

To reuse measured CSV files, put `sweep-stability.csv`, `sweep-initial.csv` and `sweep-capture.csv` for each backend in `records/cpu` and `records/cuda`. Use `--full` for the first two and the default eight seeds for the third. Run `python -m tools.guide.soliton_data measured.json --records records`. This recomputes the main sweep on each backend. Choose a new output file.

## Replay the dark-pulse studies

Run `python -m examples.guide.data.dark_cases` to create `dark-cases-current.json`. CPU calculations include 21 presets, five matched controls, three width extensions and three startup controls. Reading uses [darkCases.json](data/darkCases.json). The 1024 points in E08 specify the initial rectangle independently of the dealiased fast Fourier transform (FFT) length.

## Data for the dynamics labs

The 15 cases in [dynamics.py](scripts/dynamics.py) each write CSV tables and Scalable Vector Graphics (SVG) plots. To check the older interactive [dynamics.json](data/dynamics.json), start with `python -m tools.guide.dynamics_data new-dynamics.json --small`. Omitting `--small` expands to 128 selection trajectories, 184 conversion points and the longer controls. Add `--selection-backend cuda` for GPU pairs.

## Edit chapters

The [manifest](book.json) defines IDs, sequence, data and scripts. Edit Chinese Markdown under [chapters](chapters/) and [appendices](appendices/). The [English tree](en/) mirrors these files, with a [small catalog](en/book.json) for part titles and captions. Keep heading levels, anchor names, equations, citations and table order synchronized. Validation compares the IDs, link targets, mathematical expressions, scripts and data across editions. Review prose in LaTeX `\text{}` separately.

* Start each chapter with one level-one heading. Link to another source file by relative path. Use `<!-- anchor:name -->` to preserve a named target. For numbered examples begin a heading with “Example” followed by a full-width space.
* Enclose inline mathematics in dollar signs. Place each double-dollar delimiter on its own line for display mathematics. Put `<!-- eq:key -->` above an equation and cite it with `[[eq:key]]`. The renderer uses KaTeX and preserves literal code. Its MIT notice and the font license are embedded in the book.
* Use `<!-- figure:name -->` or `<!-- lab:name -->` for a local SVG or experiment template. Define captions in both catalogs. Link with `[[fig:name]]`, `[[table:chapterID-number]]` or `[[ex:chapterID-number]]`.
* Wrap derivations in `<!-- open:Heading -->` and `<!-- close -->`. A case directive such as `<!-- experiment:E01 -->` includes its companion lab. Appendix J uses `<!-- solutions -->` and `<!-- references -->`.
* Use `<!-- routes:E05.3 -->` for entries from the [example list](lessons.json) and `<!-- paper:name -->` for a reviewed source image and credit. Appendix J collects these with `<!-- directory -->` and `<!-- illustrations -->`. Wrap a blind comparison in `<!-- blind:Heading -->` and `<!-- close -->` to keep its answer out of search previews.
* Use `[@id]` for records in the [shared bibliography](references/bibliography.json). Give figure or equation numbers near each claim. Check reuse rights for any added material.

* Register scripts and plots against existing section routes in [catalog.json](scripts/catalog.json). The builder includes matching Python fences in both editions, checks the downloads and regenerates `script-index.json` without running simulations. See [Appendix J.4](en/appendices/J.md) for data updates.

- [Sidebands](data/sidebands.py) and [staircase](data/staircase.py) supply synchronized measurements for E01 and E02.
- [E03](data/histograms.py) defaults to eight sweeps. `python -m examples.guide.data.histograms --paired 2` compares two noise orders and writes a new `histograms-current.json`. Treat the historical 1000-run sample separately.
- [E04 points](data/points.py) and [grid](data/atlas.py) write `points-current.json` and `atlas-current.json`. The grid uses 3 × 3 plus three cuts. Add `--size 17` to refine it. Both and E03 accept `--backend cpu`.
- [Chapter 31](data/controlled.py) prints CPU comparisons by default. Use `--legacy` for the old ascending mode order or `--write-traces` to replace `controlled.json` with current traces. The options are mutually exclusive.
- [Chapter 32](data/scanrate.py) reserves two pairs for numerical checks and eight more for the teaching comparison. Run `python -m examples.guide.data.scanrate` to replace `scanrate.json` after 28 CPU integrations. See [Appendix J.4](en/appendices/J.md) for the other datasets and their limits.

The [Fig. S10 sensitivity check](data/s10.py) in E07 uses a different ring. Run `python -m examples.guide.data.s10 --seed 42` for the initial-field perturbation on CPU. With a configured GPU, add `--compare-cuda` for both comparisons from the guide. Add `--branches` to keep or remove the shifts and keep or raise the detuning from a common 60 ns field, then compare with a run without shifts from the start. Refine with `--modes 257 --step-ps 0.5`. The script prints measurements only. Long-time outcomes depend on the floating-point environment.
