# From optical microcavities to dissipative solitons

[简体中文](README_zh.md) · [Read in English](https://psiqaq.github.io/pyCME/guide/en/) · [中文教材](https://psiqaq.github.io/pyCME/guide/zh/)

Press **F1** in the desktop application or open `_internal/examples/guide/en/index.html` in the extracted Windows distribution. Each edition contains the entire text, diagrams, teaching data, controls, mathematical fonts and scripts. Copy either HTML file for offline reading. Keep the adjacent `en` and `zh` directories to switch languages at the same chapter or equation. Following a DOI requires a connection.

Start with [your first simulation](en/chapters/02.md) and [the parameter panel](en/chapters/03.md). Read the [open-cavity model](en/chapters/06.md), [coupled-mode derivation](en/chapters/09.md) and [projection from the LLE](en/chapters/11.md) together. For research, check the [model limits](en/chapters/26.md), [experimental design](en/chapters/31.md) and [numerical controls](en/chapters/32.md) before selecting an observable.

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

In [Chapter 10](en/chapters/10.md), follow a sample across the coupler, then compare fast time, slow time and the trip index. Change the occupied bandwidth in the mean-field diagnostic. [Appendix C](en/appendices/C.md) derives the LLE from the Ikeda map and checks the linear steady state.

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
* Use `[@id]` for records in the [shared bibliography](references/bibliography.json). Give figure or equation numbers near each claim. Check reuse rights for any added material.

The stored data are sufficient for a normal build. To regenerate a dataset, run its module from the repository root, for example `python -m examples.guide.data.sidebands`. Each generator replaces the adjacent JSON file. Review changes against the protocols and keep paper readings separate from simulation results.

- [Sidebands](data/sidebands.py) and [staircase](data/staircase.py) supply synchronized measurements for E01 and E02.
- [Histograms](data/histograms.py) runs E03 for seeds 10000–10999 on a supported GPU. The five times share the same 1000 trajectories. A change count compares each trajectory to its own final frame. [Atlas](data/atlas.py) also requires a supported GPU and measures 340 distinct E04 coordinates. Both jobs can take a long time. The JSON files retain counts and scalar measurements, without the complex fields.
- Run `python -m examples.guide.data.histograms --paired 2` from the repository root to compare the two initializers on seeds 10000 and 10001. Omit the trailing `2` for all 1000 pairs. This prints histograms, paired transitions and the change in single-region frequency without changing any teaching data. Omit the entire `--paired` option to replace `histograms.json` with the 1000 current trajectories. To refresh the paired table, run `python -m examples.guide.data.histograms --paired 1000 --save-pairs`. This replaces only `seed-transitions.json`. Its three columns give the old count, the new count and the number of seed pairs. Verify the new column totals against the 2.00 µs histogram before rebuilding.
- [Controlled](data/controlled.py) prints CPU comparisons. Add `--legacy` to run with the earlier ascending mode order.

The [Fig. S10 sensitivity check](data/s10.py) in E07 uses a different ring. Run `python -m examples.guide.data.s10 --seed 42` for the initial-field perturbation on CPU. With a configured GPU, add `--compare-cuda` for both comparisons from the guide. Add `--branches` to keep or remove the shifts and keep or raise the detuning from a common 60 ns field, then compare with a run without shifts from the start. Refine with `--modes 257 --step-ps 0.5`. The script prints measurements only. Long-time outcomes depend on the floating-point environment.
