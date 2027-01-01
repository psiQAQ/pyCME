# Windows x64 portable builds · v1.0.0

[简体中文](../windows.md) · **English**

Start with the [v1.0.0 Windows downloads](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0). Choose the central processing unit (CPU) package for general use or the graphics processing unit (GPU) package for a [compatible NVIDIA device](cuda.md). Both are unsigned. Use a trusted source and keep system security checks enabled. The 256-bit Secure Hash Algorithm (SHA-256) checks file integrity. It cannot authenticate the publisher.

Before using or redistributing a portable build, read the [component terms](../../tools/windows-components.txt). The terms for Microsoft's runtime and the optional NVIDIA Compute Unified Device Architecture (CUDA) libraries apply only to their respective components. For Qt and its Python bindings, the same file explains how to get the matching source archives and replace the shared libraries. The original pyCME sources retain the [Massachusetts Institute of Technology (MIT) license](../../LICENSE).

## Where to find the portable builds

Download **one Windows ZIP and its matching `.zip.sha256` file**. The Qt and PySide/Shiboken source archives, their checksum list and GitHub’s source snapshots are for inspecting or rebuilding the software. The desktop already contains the required libraries. [Skip to the first run](#extract-and-run-a-first-check).

If you built the app yourself, open `dist\` at the repository root. Both CPU and GPU packages go there. Each ZIP has a matching `.zip.sha256` checksum file. Choose the package by the filename suffix and extract it manually into a separate folder. Rebuilding leaves previously extracted applications as they were.

To build from source, first prepare Node.js and the typesetting tools using the [guide build instructions](../../examples/guide/README.md). By default, `tools/build_windows.py` creates a timestamped directory under `build\cpu\`. Adding `--gpu` selects `build\gpu\`. To specify a directory, choose a new path under `build\` in the repository. Each build regenerates and verifies `guide\zh\index.html` and `guide\en\index.html` there. A failure stops the build without falling back to a source preview. The build directory holds intermediate files, `guide.log` for the guide, `build.log` for PyInstaller and `nvcc.log` for the GPU build. Pass this build directory and the reviewed license directory to `tools/package_windows.py`. The files in `dist\` at the repository root are updated only after verification succeeds.

### Building the archives yourself

Use PowerShell at the root of a clean Git checkout on Windows x64. Install Git, uv, Python 3.12.13 and Node.js 24 first. The build checks the exact component versions. It reads the original x64 Microsoft v14 runtime from the installed 14.44.35211 package cache or from a folder specified by `PYCME_CRT_DIR`. That folder must contain the five reviewed dynamic-link libraries (DLLs) listed in [windows_runtime.py](../../tools/windows_runtime.py). Check your right to redistribute the components before distributing a binary.

The following commands prepare both targets in a dedicated checkout. Omit `--extra gpu` for a CPU-only environment. The first command retains other packages. The build itself expects the environment to match the lock, so use a fresh checkout if the check finds extra packages. The npm command replaces `tools/guide/node_modules`. The last two commands retrieve missing source archives and notices without replacing local copies.

```powershell
uv sync --locked --inexact --python 3.12.13 --extra gui --extra gpu --group build
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe -B tools/windows_sources.py --fetch
.\.venv\Scripts\python.exe -B tools/windows_notices.py build/notice-inputs
```

Review the notices, then run each command only after the previous one succeeds. Choose new build directories each time. Packaging replaces the same version and edition in `dist` after verification. Preserve the ZIP and its checksum first if older simulations depend on that exact build.

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py build/cpu/v1.0.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/cpu/v1.0.0 build/notice-inputs
```

For the optional GPU edition, use an x64 Visual Studio 2022 developer PowerShell with Microsoft Visual C++ (MSVC) 14.39 and `CUDA_PATH` set to CUDA Toolkit 12.3.2. See [GPU requirements](cuda.md).

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py --gpu build/gpu/v1.0.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/gpu/v1.0.0 build/notice-inputs
```

Check the ZIP, verify the extracted app as described below, and keep the five unmodified source archives and checksums in `build/redistribution` with any binary distribution.

## Choosing a package

The fixed-step fourth-order Runge–Kutta method (RK4) can evaluate Kerr mixing with a fast Fourier transform (FFT). For adaptive stepping with the Dormand–Prince 8(5,3) method (DOP853) or for direct summation, choose CPU.

| Filename suffix | Requirements | On startup |
|---|---|---|
| `-cpu.zip` | Windows x64. No separate Python or CUDA installation required | CPU with direct summation, FFT, pump-split FFT and DOP853 available |
| `-gpu.zip` | Windows x64, NVIDIA device 0 with compute capability exactly 8.9 and a driver that can load the bundled kernels. Tested on a GeForce RTX 4070 Ti SUPER | GPU by default, with double-precision RK4 and both FFT methods. E02 runs RK4 on the GPU. Switch to CPU for DOP853 |

The GPU build includes the CPU implementation and precompiled device kernels. The CPU build omits the CuPy runtime. Both archives contain a folder named `pyCME`, so extract them into different new directories if you try both. For supported mode counts, algorithm constraints and troubleshooting, see [GPU computing](cuda.md).

## Extract and run a first check

Open PowerShell in the folder containing the ZIP and its checksum file. The example below checks the CPU package. For the GPU package, replace the filename on the first line with `pyCME-1.0.0-windows-x64-gpu.zip`. If the command fails or the hashes differ, stop using the file.

```powershell
$zip = '.\pyCME-1.0.0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP checksum mismatch'
}
'ZIP checksum verified'
```

1. Right-click the ZIP, select **Extract All** and choose a new destination. Keep `pyCME.exe` alongside its `_internal` subfolder and the runtime libraries inside it.
2. Open `pyCME.exe`. Press **F5** to run the default single-soliton sweep. Expect 95,200 steps and 4,761 frames. For a shorter check choose **Examples → Seven-mode check** and press F5 for 81 frames after 80 steps. **Examples → Fixed-power sweep** opens the [separate fixed-power experiment](fixed-power.md).
3. Use **File → Save project as** to save the inputs. In **File → Export**, save the trajectory in Hierarchical Data Format version 5 (**Result HDF5**) or the selected spectrum as comma-separated values (**Current spectrum CSV**). Choose new filenames outside the application folder. If you stop a run, you can export the frames already computed.
4. After closing the application, you can remove the extracted `pyCME` folder. Keep the projects and results you saved separately.

## Language, preferences and updates

On the first launch, the application uses your system language to select the interface. Use **Settings → Language** to switch between Simplified Chinese and English. **Preferences** controls the display and computation options. **Use current parameters for new projects** saves separate defaults for physical devices and independent normalized models. In the source desktop, load measured data with **File → Import → Mode table CSV** and see the [project and scan guide](projects.md).

The current source version supports ten projects or examples per workspace. F5 queues one run. Shift+F5 withdraws or cancels it. Use Ctrl+Shift+D to duplicate a tab for comparison. Run the guide scripts from the source environment for repeated trials. Older extracted packages retain their original interface and file formats. Use a matching project and kernel.

**Help → About pyCME** shows the version and build information. The application queries GitHub for a stable release only when you click **Help → Check for updates**. It skips automatic checks at startup and during simulations. If a newer version is available, download it manually, verify the checksum and extract it to a new directory. Simulations and the guide remain available offline.

## Checking the application

Open PowerShell in the extracted `pyCME` folder. The command below creates “Self-test results” next to the application folder. Choose a new directory name if that folder already exists.

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\Self-test results"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

Exit code 0 and a `report.json` file with `status` set to `passed` mean the check compared the seven-mode trajectory with direct summation and tested cancellation, a fresh run and result readback for the fixed-power sweep. A complete sweep should have 641 samples and 32000 steps. The number of samples retained on cancellation depends on scheduling.

Also check `runtime.backend`. Expect `cpu` in the CPU package and `cuda` in the GPU package. The latter also records the device, CuPy version, driver application programming interface (API), runtime version and kernel identifier. The GPU check needs real hardware. Without a compatible GPU, use the CPU package for the check.

Use `--self-test-panel` and a new directory to check normalization, three pump paths, reopening and continuation from the final field. Expect `pumps` of 3 and `hold_steps` of 10 in `report.json`. Use File → Open project to reopen one HDF5 run.

For exit code 1, inspect `error` in the report. For exit code 2, check the argument count, paths, existing directories with the same name and write permissions. If the application fails to start, first verify the ZIP checksum and the contents of the extracted directory. To investigate environment differences, consult `BUILD.json` for the source commit, Python and build environment, and `binaries.json` for the relative paths of the bundled libraries at build time. GPU dependencies may be present in the CPU build environment even though the extracted CPU package omits CuPy and device kernels.

## Literature examples and guide scripts

Open **Help → Offline guide** or press F1. Read about modal amplitudes, normalization, numerical methods and observables before choosing E01 through E12. On an example tab, F1 and the bottom-right **Offline guide** button open the matching chapter. If the browser association fails, go to the extracted `pyCME` folder and open `_internal\examples\guide\zh\index.html` or `_internal\examples\guide\en\index.html`. Each HyperText Markup Language (HTML) file works independently offline with equations, exercises and data included. Links to the papers require separate access. Press slash to search for terms, equations and authors. Printing the full guide on A4 expands the derivations and selected answers at the back. The online guide has [Chinese](https://notes.psiqaq.cn/pyCME/guide/zh/) and [English](https://notes.psiqaq.cn/pyCME/guide/en/) editions. Hover, focus or tap a dotted term there for a short explanation. The books bundled in v1.0.0 predate these hints.

To inspect the plots without computing a trajectory, choose an observation time in E03 and select **Load counts for 1000 runs**. Switch to **Cumulative fraction** to see the maximum difference between the measured distribution and estimates read from the paper. After the classification exercise, E04 shows four cross sections with markers for regions the program left undecided. Both activities use data embedded in the guide. Opening the page starts no simulations.

To calculate your own results, open E03 or E04 in the current guide and click **Download .py**. Run the file in the configured source environment, or follow the [project guide](projects.md#e03-and-e04-scripts) to run the same code from the checkout. The portable program supports reading and individual runs. The scripts require a separate Python environment.

### Optional literature preset self-test

Run this command inside the extracted `pyCME` directory. It opens the built-in E01–E12 presets individually and checks both languages, the run and the HDF5 round trip. This may take a while. Adaptive E02 uses CPU. Other presets use the selected backend. Allow room for each archive and choose a new output directory.

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\Example checks"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

The exit codes are the same as above. In the new directory, inspect `report.json`. Each entry in `presets` lists steps, frames, backend, archive name and `reopened`. Check `worker_stopped` is `true`. The test covers the workflow and data consistency. Convergence, soliton stability and literature comparisons require separate checks.
