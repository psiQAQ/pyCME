# Windows x64 portable builds · v0.1.0 release candidate

[简体中文](../windows.md) · **English**

These instructions apply to the local v0.1.0 candidate builds. Check [the latest GitHub release](https://github.com/psiQAQ/pyCME/releases/latest) for the actual public version and available CPU and GPU assets. The candidates are unsigned. Obtain both the ZIP and its checksum from a trusted source and keep system security checks enabled. SHA-256 verifies file integrity. It cannot authenticate the publisher.

Before using or redistributing a portable build, read the [component terms](../../tools/windows-components.txt). The terms for Microsoft's runtime and the optional CUDA libraries apply only to their respective components. For Qt and its Python bindings, the same file explains how to get the matching source archives and replace the shared libraries. The original pyCME sources retain the [MIT license](../../LICENSE).

## Where to find the portable builds

After a local build, open `dist\` at the repository root. Both CPU and GPU packages go there. Each ZIP has a matching `.zip.sha256` checksum file. Choose the package by the filename suffix and extract it manually into a separate folder. Rebuilding leaves previously extracted applications as they were.

To build from source, first prepare Node.js and the typesetting tools using the [guide build instructions](../../examples/guide/README.md). By default, `tools/build_windows.py` creates a timestamped directory under `build\cpu\`. Adding `--gpu` selects `build\gpu\`. To specify a directory, choose a new path under `build\` in the repository. Each build regenerates and verifies `guide\zh\index.html` and `guide\en\index.html` there. A failure stops the build without falling back to a source preview. The build directory holds intermediate files, `guide.log` for the guide, `build.log` for PyInstaller and `nvcc.log` for the GPU build. Pass this build directory and the reviewed license directory to `tools/package_windows.py`. The files in `dist\` at the repository root are updated only after verification succeeds.

### Building the archives yourself

Use PowerShell at the root of a clean Git checkout on Windows x64. Install Git, uv, Python 3.12.13 and Node.js 24 first. The build checks the exact component versions. It reads the original x64 Microsoft v14 runtime from the installed 14.44.35211 package cache or from a folder specified by `PYCME_CRT_DIR`. That folder must contain the five reviewed DLLs listed in [windows_runtime.py](../../tools/windows_runtime.py). Check your right to redistribute the components before distributing a binary.

The following commands prepare both targets in a dedicated checkout. Omit `--extra gpu` for a CPU-only environment. The first command retains other packages. The build itself expects the environment to match the lock, so use a fresh checkout if the check finds extra packages. The npm command replaces `tools/guide/node_modules`. The last two commands retrieve missing source archives and notices without replacing local copies.

```powershell
uv sync --locked --inexact --python 3.12.13 --extra gui --extra gpu --group build
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe -B tools/windows_sources.py --fetch
.\.venv\Scripts\python.exe -B tools/windows_notices.py build/notice-inputs
```

Review the notices, then run each command only after the previous one succeeds. Choose new build directories each time. Packaging replaces the same version and edition in `dist` after verification. Preserve the ZIP and its checksum first if older simulations depend on that exact build.

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py build/cpu/v0.1.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/cpu/v0.1.0 build/notice-inputs
```

For the optional GPU edition, use an x64 Visual Studio 2022 developer PowerShell with MSVC 14.39 and `CUDA_PATH` set to CUDA Toolkit 12.3.2. See [GPU requirements](cuda.md).

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py --gpu build/gpu/v0.1.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/gpu/v0.1.0 build/notice-inputs
```

Check the ZIP, verify the extracted app as described below, and keep the five unmodified source archives and checksums in `build/redistribution` with any binary distribution.

## Choosing a package

| Filename suffix | Requirements | On startup |
|---|---|---|
| `-cpu.zip` | Windows x64. No separate Python or CUDA installation required | CPU with direct summation, FFT, pump-split FFT and DOP853 available |
| `-gpu.zip` | Windows x64, NVIDIA device 0 with compute capability 8.9 and a driver that can load the bundled kernels. The local acceptance target is an RTX 4070 Ti SUPER | GPU by default, with double-precision RK4 and both FFT methods. E02 runs RK4 on the GPU. Switch to CPU for DOP853 |

The GPU build includes the CPU implementation and precompiled device kernels. The CPU build omits the CuPy runtime. Both archives contain a folder named `pyCME`, so extract them into different new directories if you try both. For supported mode counts, algorithm constraints and troubleshooting, see [GPU computing](cuda.md).

## Extract and run a first check

Open PowerShell in the folder containing the ZIP and its checksum file. The example below checks the CPU package. For the GPU package, replace the filename on the first line with `pyCME-0.1.0-windows-x64-gpu.zip`. If the command fails or the hashes differ, stop using the file.

```powershell
$zip = '.\pyCME-0.1.0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP checksum mismatch'
}
'ZIP checksum verified'
```

1. Right-click the ZIP, select **Extract All** and choose a new destination. Keep `pyCME.exe` alongside its `_internal` subfolder and the runtime libraries inside it.
2. Double-click `pyCME.exe`, choose **Examples → Seven-mode check**, then select **Run** or press F5. Expect 81 samples and 80 steps. Choose **Examples → Fixed-power sweep** to run the [full example](fixed-power.md).
3. Use **File → Save project as** for current inputs. In the source desktop, open **File → Export** and choose **Result HDF5** for the computed trajectory or **Current spectrum CSV** for the selected frame. Earlier portable builds list **Export HDF5** and **Export spectrum** directly. Use new filenames outside the application directory. After stopping a run, you can export the samples already computed.
4. After closing the application, you can remove the extracted `pyCME` folder. Keep the projects and results you saved separately.

## Language, preferences and updates

On the first launch, the application uses your system language to select the interface. Use **Settings → Language** to switch between Simplified Chinese and English. **Preferences** controls the display and computation options. **Use current parameters for new projects** saves separate defaults for physical devices and independent normalized models. In the source desktop, load measured data with **File → Import → Mode table CSV** and see the [project and scan guide](projects.md).

The source workspace holds ten project or example tabs, plus one each for scans, multi-seed statistics and map review. Simulations run in submission order. Press F5 to submit or Shift+F5 to withdraw or cancel the current job. Use Ctrl+Shift+D to edit a copy. Previously extracted builds keep their original interface.

**Help → About pyCME** shows the version and build information. The application queries GitHub for a stable release only when you click **Help → Check for updates**. It skips automatic checks at startup and during simulations. If a newer version is available, download it manually, verify the checksum and extract it to a new directory. Simulations and the guide remain available offline.

## Checking the application

Open PowerShell in the extracted `pyCME` folder. The command below creates “Self-test results” next to the application folder. Choose a new directory name if that folder already exists.

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\Self-test results"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

Exit code 0 and a `report.json` file with `status` set to `passed` mean the check compared the seven-mode trajectory with direct summation and tested cancellation, a fresh run and result readback for the fixed-power sweep. A complete sweep should have 641 samples and 32000 steps. The number of samples retained on cancellation depends on scheduling.

Also check `runtime.backend`. Expect `cpu` in the CPU package and `cuda` in the GPU package. The latter also records the device, CuPy version, driver API, runtime version and kernel identifier. The GPU check needs real hardware. Without a compatible GPU, use the CPU package for the check.

Replace the self-test option with `--self-test-panel` and specify a new output directory to check one-way conversion from a device to an independent normalized model, two-dimensional scans and continuation at fixed detuning. On success, `report.json` should record both `grid_points` and `hold_points` as 4. Use **File → Open project** in the main window to reread a single-run HDF5 file and **File → Open results** in the **Two-dimensional scan** tab for a scan or a hold.

For exit code 1, inspect `error` in the report. For exit code 2, check the argument count, paths, existing directories with the same name and write permissions. If the application fails to start, first verify the ZIP checksum and the contents of the extracted directory. To investigate environment differences, consult `BUILD.json` for the source commit, Python and build environment, and `binaries.json` for the relative paths of the bundled libraries at build time. GPU dependencies may be present in the CPU build environment even though the extracted CPU package omits CuPy and device kernels.

## Literature examples and replay manifests

Open **Help → Offline guide** or press F1. Read about modal amplitudes, normalization, numerical methods and observables before choosing E01 through E05. On an example tab, F1 and the bottom-right **Offline guide** button open the matching chapter. If the browser association fails, go to the extracted `pyCME` folder and open `_internal\examples\guide\zh\index.html` or `_internal\examples\guide\en\index.html`. Each HTML file works independently offline with equations, exercises and data included. Links to the papers require separate access. Press slash to search for terms, equations and authors. Printing the full guide on A4 expands the derivations and selected answers at the back. The online guide has [Chinese](https://psiqaq.github.io/pyCME/guide/zh/) and [English](https://psiqaq.github.io/pyCME/guide/en/) editions.

To inspect the plots without computing a trajectory, choose an observation time in E03 and select **Load counts for 1000 runs**. Switch to **Cumulative fraction** to see the maximum difference between the measured distribution and estimates read from the paper. After the classification exercise, E04 shows four cross sections with markers for regions the program left undecided. Both activities use data embedded in the guide. Opening the page starts no simulations.

In the source desktop, try two seeds under **Examples → E03 → Multi-seed statistics** or the four points under **Examples → E04 → Operating map and review**. By default, the new folder contains only `seeds.json`. Closing the window leaves a manifest of the inputs and environment. On reopening, select **Replay selected** or **Replay all**. Export the statistics before closing if you want to inspect them later without rerunning. The manifest depends on the original environment, so keep that portable build’s ZIP and checksum together. Avoid overwriting it with a newer build of the same name.

### Optional check of all five examples

Run this from the extracted `pyCME` folder. The check previews the 1000 research tasks and executes only the teaching workloads. The CPU package uses 2 workers for E03 and 4 for E04. The GPU package runs batches in a single host process and checks both E02 presets, DOP853 on the CPU and RK4 on the GPU. Both check cancellation, replay, reopening and trajectory agreement. This can take several minutes or longer. Choose a directory that does not yet exist.

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\Example checks"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

Exit codes have the same meanings as above. On completion, open `report.json` in “Example checks” and inspect the manifests under E03 and E04. The fields `batch_cancelled`, `replay_equal` and `worker_stopped` should all be `true`. They indicate that cancellation took effect, the E03 complex field replayed from the manifest matched the parallel result element by element, and the worker thread stopped. The check cannot establish statistical convergence, soliton stability or the level of agreement with a paper.
