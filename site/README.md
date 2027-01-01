# Building the pyCME website

Run the commands below from the repository root in PowerShell with Git, uv, Python 3.12 and Node.js 24. A checkout of the main repository is sufficient. The reference submodules, a graphics processing unit (GPU) and Qt are optional for this build.

```powershell
uv sync --locked --inexact --python 3.12
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
npm.cmd --prefix tools/guide test
uv run --no-sync python -m tools.sweep
npm.cmd --prefix tools/guide run site
npm.cmd --prefix tools/guide run test:site
```

`--inexact` keeps optional packages already present in the Python environment. `npm ci` replaces `tools/guide/node_modules` with the locked dependencies. Skip that command if the locked set is already installed.

Open `build/site/index.html` or `build/site/zh/index.html` in a browser. Keep all four pages under the same root for relative links and language switching. The books at `guide/en/index.html` and `guide/zh/index.html` also work individually. Everything runs from local files, including equations, plots and fonts. Following external links to papers, source code or downloads requires internet access.

## Where the figures come from

- `illustrations.mjs` draws the original microring and four-wave mixing schematics. The split layout takes inspiration from [Story](https://html5up.net/story). The page uses its own source and styles.
- `tools/sweep.py` exports the central processing unit (CPU) record in `examples/guide/data/soliton.json` to `build/sweep.json` and prepares `build/comparisons.json`. Chapter 18 and the two home pages share all 4,761 frames and the five measured observation windows. The display arrays use a single scale per sweep. Stage detection uses the original complex field.
- To regenerate the desktop screenshots and five-stage illustrations, use `uv run --no-sync python -m tools.sweep --gallery` with the desktop dependencies installed. This reruns the default 97-mode project on the CPU and checks that the desktop opens the single-soliton frame before capturing both languages. The separate 641-frame experiment stays in Chapter 18.
- The E01–E04 controls read the same data as the textbooks. E03 compares the selected GPU observation time with the fixed paper histogram at 2 µs. E05 uses the desktop reference measurements and paper data. See [the textbook sources](../examples/guide/) for experimental limits.
- `en.json` and `zh.json` hold the prose and labels. The renderer uses `plots.mjs` for the initial no-script view and all interactive redraws. The paired textbooks and both home pages share the locked KaTeX installation.

## Deployment

The [Pages workflow](../.github/workflows/pages.yml) tests the desktop source, books, solver data and site on Windows. The Windows packages have their own workflow. Pushes and pull requests only run checks. A maintainer can choose GitHub Actions as the Pages source and manually run **Textbooks and website** from `main` with **Deploy** selected. Only `build/site` is uploaded. The deployment job depends on the build and requests the [Pages permissions](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) separately. Generated HTML stays outside Git.
