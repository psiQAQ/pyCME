# Windows x64 portable application · 1.1.0

[简体中文](../windows.md) · **English**

[Download 1.1.0](https://github.com/psiQAQ/pyCME/releases/tag/v1.1.0). The download is 102.56 mebibytes (MiB). It supports both the central processing unit (CPU) and graphics processing unit (GPU). First launch selects CPU. The program is unsigned. Keep Windows security checks enabled. Use the 256-bit Secure Hash Algorithm (SHA-256) to verify file integrity.

**1.1.0 verification.** We ran the [source checks](cuda.md) on one NVIDIA GeForce consumer GPU from each of the RTX 20, 40 and 50 series. All three passed. The same ZIP passed [GitHub Actions checks](https://github.com/psiQAQ/pyCME/actions/runs/53274040519) and the RTX 20 series test on Windows 10 and RTX 40 series test on Windows 11. The RTX 50 series test covered source only. The RTX 30 series kernel is included. Testing will follow when hardware is available.

Before using or redistributing a portable build, read the [component terms](../../tools/windows-components.txt). The terms for Microsoft's runtime and the optional NVIDIA Compute Unified Device Architecture (CUDA) libraries apply only to their respective components. For Qt and its Python bindings, the same file explains how to get the matching source archives and replace the shared libraries. The original pyCME sources retain the [Massachusetts Institute of Technology (MIT) license](../../LICENSE).

## Where to find the portable builds

The first two files are sufficient to run and check 1.1.0. GitHub also lists the project source automatically.

| File | Purpose |
|---|---|
| `pyCME-1.1.0-windows-x64.zip` | Desktop, four kernels, bilingual offline textbook and GPU check script |
| `pyCME-1.1.0-windows-x64.zip.sha256` | Download integrity check |
| `pyCME-1.1.0-qt-sources.zip` | Five original Qt, PySide and Shiboken source archives and their checksum manifest |

[Extract and run](#extract-and-run-a-first-check) without installing Python. Local builds produce files in `dist\`. Each build uses a fresh folder under `build\windows\` for `guide.log`, `build.log` and `nvcc.log`. Packaging regenerates and checks both offline editions.

### Building the archives yourself

Use PowerShell at the root of a clean Git checkout on Windows x64. Install Git, uv, Python 3.12.13 and Node.js 24 first. The build checks the exact component versions. It reads the original x64 Microsoft v14 runtime from the installed 14.44.35211 package cache or from a folder specified by `PYCME_CRT_DIR`. That folder must contain the five reviewed dynamic-link libraries (DLLs) listed in [windows_runtime.py](../../tools/windows_runtime.py). Check your right to redistribute the components before distributing a binary.

Prepare the [textbook tools](../../examples/guide/README.md). In an x64 Visual Studio 2022 Developer PowerShell, use Microsoft Visual C++ (MSVC) 14.39 or 14.29. Point `CUDA_PATH` to CUDA Toolkit 12.8.1 and check `nvcc --version` for V12.8.93. The first command retains extra packages. The builder checks the locked environment, so a clean checkout is best. npm replaces `tools/guide/node_modules`. The last two commands fetch missing sources and notices.

```powershell
uv sync --locked --inexact --python 3.12.13 --extra gui --extra gpu --group build
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe -B tools/windows_sources.py --fetch
.\.venv\Scripts\python.exe -B tools/windows_notices.py build/notice-inputs
```

Review the notices, then run each command only after the previous one succeeds. Choose new build directories each time. Packaging replaces the same version and edition in `dist` after verification. Preserve the ZIP and its checksum first if older simulations depend on that exact build.

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py build/windows/v1.1.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/windows/v1.1.0 build/notice-inputs
.\.venv\Scripts\python.exe -B tools/check_windows_release.py dist
```

The last command expects exactly those three files. Work in a separate checkout to keep other releases and research files untouched.

### Checking two hardware reports against one ZIP

GitHub Actions uses `--exercise` to run the CPU self-test, three-pump and continuation checks, 56 presets and the five-stage sweep. It also verifies that GPU requests fail explicitly without a usable driver. For 1.1.0 hardware checks, [run the GPU self-test](#checking-the-application) with the same ZIP on the two designated RTX 20 and 40 series cards. The release checker requires the specific devices used for acceptance. Keep the two `report.json` files outside `dist`. Run the following command from the Git revision that built the ZIP, substituting the actual report paths.

```powershell
$series20 = '.\reports\rtx-20\report.json'
$series40 = '.\reports\rtx-40\report.json'
.\.venv\Scripts\python.exe -B tools/check_windows_release.py dist --reports $series20 $series40
```

Either order works. The checker verifies the ZIP digest, commit, GPU model, kernel and numerical results. Exit code 0 means both reports passed. It rejects source runs, duplicate models and reports from other builds. Retest both cards if the ZIP changes. Keep machine reports local.

## Choosing a compute device

The fixed-step fourth-order Runge–Kutta method (RK4) can evaluate Kerr mixing with a fast Fourier transform (FFT). For adaptive stepping with the Dormand–Prince 8(5,3) method (DOP853) or for direct summation, choose CPU.

First launch selects CPU, which needs no NVIDIA driver. With a [compatible card](cuda.md), choose **Simulation → Compute backend → GPU · CUDA**. Confirm the model and the zero-based device index. CUDA supports double-precision RK4 with either FFT method. An unavailable kernel, driver or device produces an error. Check the device or explicitly select CPU.

## Extract and run a first check

Open PowerShell in the directory with the ZIP and checksum. This example uses 1.1.0. For an earlier release, substitute the actual filename. Stop if the command fails or the digests differ.

```powershell
$zip = '.\pyCME-1.1.0-windows-x64.zip'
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

On the first launch, the application uses your system language to select the interface. Use **Settings → Language** to switch between Simplified Chinese and English. **Preferences** controls the display and computation options. **Use current parameters for new projects** saves separate defaults for physical devices and independent normalized models. Load measured data with **File → Import → Mode table CSV** and see the [project and scan guide](projects.md).

Version 1.1.0 supports ten projects or examples per workspace. F5 queues one run. Shift+F5 withdraws or cancels it. Use Ctrl+Shift+D to duplicate a tab for comparison. Run the guide scripts from the source environment for repeated trials. Older extracted packages retain their original interface and file formats. Use a matching project and kernel.

**Help → About pyCME** shows the version and build information. The application queries GitHub for a stable release only when you click **Help → Check for updates**. It skips automatic checks at startup and during simulations. If a newer version is available, download it manually, verify the checksum and extract it to a new directory. Simulations and the guide remain available offline.

## Checking the application

Open PowerShell in the extracted `pyCME` folder. The command below creates “Self-test results” next to the application folder. Choose a new directory name if that folder already exists.

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\Self-test results"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

Exit code 0 and a `report.json` file with `status` set to `passed` mean the check compared the seven-mode trajectory with direct summation and tested cancellation, a fresh run and result readback for the fixed-power sweep. A complete sweep should have 641 samples and 32000 steps. The number of samples retained on cancellation depends on scheduling.

The default `--self-test` uses CPU. Verify `runtime.backend` is `cpu`. To check a GPU, keep the original program ZIP and open PowerShell in the extracted `pyCME` directory. Adjust the ZIP path. Choose a new output directory outside the application.

```powershell
.\test-gpu.ps1 -Device 0 -Archive ..\pyCME-1.1.0-windows-x64.zip -Output "..\GPU 0"
```

The script checks the extracted files, kernel, seven-mode reference, cancellation and reopening, multiple pumps, continuation, 30 window and algorithm combinations and the five-stage sweep. It runs a CPU reference as well. Inspect `summary.md` and `report.json` for `device_index`, `compute`, driver interface, bindings, kernel and ZIP digest. Compare `trajectory.svg` and `trajectory.csv` to locate trajectory separation. A long-run crossing of 10⁻⁶ is diagnostic only. [Numerical acceptance](cuda.md#numerical-acceptance-and-trajectory-sensitivity) checks short holds and observables separately. If a local policy blocks scripts, use the `--self-test-gpu` executable command in the bundled README.txt.

Use `--self-test-panel` and a new directory to check normalization, three pump paths, reopening and continuation from the final field. Expect `pumps` of 3 and `hold_steps` of 10 in `report.json`. Use File → Open project to reopen one HDF5 run.

For exit code 1, inspect `error` in the report. For exit code 2, check the argument count, paths, existing directories with the same name and write permissions. If the application fails to start, first verify the ZIP checksum and the contents of the extracted directory. To investigate environment differences, consult `BUILD.json` for the source commit, Python and build environment, and `binaries.json` for the relative paths of the bundled libraries at build time.

## Literature examples and guide scripts

Open **Help → Offline guide** or press F1. Read about modal amplitudes, normalization, numerical methods and observables before choosing E01 through E12. On an example tab, F1 and the bottom-right **Offline guide** button open the matching chapter. If the browser association fails, go to the extracted `pyCME` folder and open `_internal\examples\guide\zh\index.html` or `_internal\examples\guide\en\index.html`. Each HyperText Markup Language (HTML) file works independently offline with equations, exercises and data included. Links to the papers require separate access. Press slash to search for terms, equations and authors. Printing the full guide on A4 expands the derivations and selected answers at the back. The online guide has [Chinese](https://notes.psiqaq.cn/pyCME/guide/zh/) and [English](https://notes.psiqaq.cn/pyCME/guide/en/) editions. In both the 1.1.0 offline books and the online editions, hover over a dotted term, focus it with the keyboard or tap it for a short explanation. The books bundled in v1.0.0 predate these hints.

To inspect the plots without computing a trajectory, choose an observation time in E03 and select **Load counts for 1000 runs**. Switch to **Cumulative fraction** to see the maximum difference between the measured distribution and estimates read from the paper. After the classification exercise, E04 shows four cross sections with markers for regions the program left undecided. Both activities use data embedded in the guide. Opening the page starts no simulations.

To calculate your own results, open E03 or E04 in the current guide and click **Download .py**. Run the file in the configured source environment, or follow the [project guide](projects.md#e03-and-e04-scripts) to run the same code from the checkout. The portable program supports reading and individual runs. The scripts require a separate Python environment.

### Optional literature preset self-test

Run this command inside the extracted `pyCME` directory. It opens the built-in E01–E12 presets individually and checks both languages, the run and the HDF5 round trip. This may take a while. Adaptive E02 uses CPU. Other presets default to CPU. Append `--device 0` to the arguments to select GPU 0. Allow room for each archive and choose a new output directory.

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\Example checks"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

The exit codes are the same as above. In the new directory, inspect `report.json`. Each entry in `presets` lists steps, frames, backend, archive name and `reopened`. Check `worker_stopped` is `true`. The test covers the workflow and data consistency. Convergence, soliton stability and literature comparisons require separate checks.
