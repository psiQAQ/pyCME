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

After installation the builder works offline. The output files are `examples/guide/en/index.html` and `examples/guide/zh/index.html`. Use `node tools/guide/build.mjs --out build/guide` to generate the same directory structure elsewhere. To check an extracted copy, run `node tools/guide/validate.mjs path/to/pyCME/_internal/examples/guide`. The source GUI can rebuild the book from the Examples menu. A failed build reports the cause and leaves validated previews in place when input checks fail. Windows packaging always builds fresh copies.

## Edit chapters

The [manifest](book.json) defines IDs, sequence, data and scripts. Edit Chinese Markdown under [chapters](chapters/) and [appendices](appendices/). The [English tree](en/) mirrors these files, with a [small catalog](en/book.json) for part titles and captions. Keep heading levels, anchor names, equations, citations and table order synchronized. Validation compares the IDs, link targets, mathematical expressions, scripts and data across editions. Review prose in LaTeX `\text{}` separately.

* Start each chapter with one level-one heading. Link to another source file by relative path. Use `<!-- anchor:name -->` to preserve a named target. For numbered examples begin a heading with “Example” followed by a full-width space.
* Enclose inline mathematics in dollar signs. Place each double-dollar delimiter on its own line for display mathematics. Put `<!-- eq:key -->` above an equation and cite it with `[[eq:key]]`. The renderer uses KaTeX and preserves literal code. Its MIT notice and the font license are embedded in the book.
* Use `<!-- figure:name -->` or `<!-- lab:name -->` for a local SVG or experiment template. Define captions in both catalogs. Link with `[[fig:name]]`, `[[table:chapterID-number]]` or `[[ex:chapterID-number]]`.
* Wrap derivations in `<!-- open:Heading -->` and `<!-- close -->`. A case directive such as `<!-- experiment:E01 -->` includes its companion lab. Appendix J uses `<!-- solutions -->` and `<!-- references -->`.
* Use `[@id]` for records in the [shared bibliography](references/bibliography.json). Give figure or equation numbers near each claim. Check reuse rights for any added material.

The stored data are sufficient for a normal build. To regenerate them, run the modules [sidebands](data/sidebands.py), [staircase](data/staircase.py) or [atlas](data/atlas.py) from the repository root, for example `python -m examples.guide.data.sidebands`. These commands replace their respective local datasets. The atlas needs a supported GPU. [controlled](data/controlled.py) only prints comparisons. Review changes against the protocols and keep observations from the original papers separate.
