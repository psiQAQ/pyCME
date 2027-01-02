# Computing on a graphics processing unit (GPU)

[简体中文](../cuda.md) · **English**

## Getting started

The [Windows 1.1.0 package](windows.md) defaults to the central processing unit (CPU). For GPU calculations, pyCME uses the NVIDIA Compute Unified Device Architecture (CUDA) driver interface and precompiled kernels. A compatible NVIDIA driver is needed for GPU use. CuPy and the CUDA Toolkit are unnecessary for running the packaged program.

**Check compute capability and select a device.** Compute capability identifies the hardware architecture. The [loader](../../pycme/cuda.py) requires a kernel for the exact architecture of the selected visible device. A mismatch raises an error. Indices start at 0. Check the model name on systems with more than one card.

| GeForce series | Compute capability | Compiled kernel | Windows source self-test | Final 1.1.0 ZIP |
|---|---|---|---|---|
| RTX 20 | 7.5 | `sm_75` | Passed, Windows 10, driver 531.79 | Passed |
| RTX 30 | 8.6 | `sm_86` | No hardware test yet | Deferred until hardware is available |
| RTX 40 | 8.9 | `sm_89` | Passed, Windows 11, driver 572.83 | Passed |
| RTX 50 | 12.0 | `sm_120` | Passed, Windows Server 2022, driver 610.47 | Not tested |

The [1.1.0 ZIP](https://github.com/psiQAQ/pyCME/releases/tag/v1.1.0) includes all four kernels. The same archive passed [GitHub Actions](https://github.com/psiQAQ/pyCME/actions/runs/53274040519) and the two hardware checks listed above. Both GPUs passed all 30 mode-window and algorithm combinations and the five-stage sweep. The maximum relative field error across the short holds was 1.77e-08. We tested one NVIDIA GeForce consumer GPU per series with a passing result. The figures below apply to those devices and drivers. [Release 1.0.0](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0) has separate downloads. Its GPU build requires device 0 with compute capability 8.9.

Look up the exact model in [NVIDIA’s device table](https://developer.nvidia.com/cuda/gpus). With the NVIDIA driver installed, run this in PowerShell to list the hardware. CUDA can number visible devices differently on a multi-card system. For a source build, `python -m pycme cuda-info` below checks the actual device and kernel.

```powershell
nvidia-smi --query-gpu=index,name,compute_cap,driver_version --format=csv
```

Open **Examples → Seven-mode check** and press **F5**. Expect 81 frames after 80 steps. The default project is the 97-mode single-soliton sweep. It waits for F5 and produces 4,761 frames. For [source builds](#running-from-source), compile the v3 kernel first and choose the language and NVIDIA GPU by number.

In **Simulation → Compute backend**, select **GPU · CUDA** and choose a card. In the source launcher, menu entries 1, 2, … correspond to GPU 0, GPU 1, … in the visible list. Device 0 is the first device visible to this process. Queued jobs retain the device selected at submission. Saved results can be opened on a machine without a GPU.

If initialization returns `CUDA_ERROR_NO_DEVICE`, pyCME remembers that result for the current process. This prevents a repeated initialization attempt from terminating the program. You can continue on the CPU or reopen saved results. Once the GPU is visible, restart the desktop application or Python interpreter to try again.

### Which solver can run on the device?

Use the fixed-step fourth-order Runge–Kutta method (RK4) with a fast Fourier transform (FFT) and one of the [15 centered mode windows](#mode-windows-and-algorithms). Select CPU for direct summation or the adaptive Dormand–Prince 8(5,3) method (DOP853). Compare the same trajectory with the same initial field. The historical batch timings below measure aggregate throughput. Each guide script calls the solver once per trajectory.

| Workload | Backend |
|---|---|
| [Soliton formation and extinction](projects.md#sweep-from-noise-to-soliton-extinction) | CPU or GPU, seed 5 on both. The scripts check capture and all five stages separately. |
| Seven-mode check, fixed-power sweep, E01, E02 RK4, E03, E04, E05 | CPU or GPU. Use the same initial field, mode window, step size and output times |
| Original E02 reference, direct summation, DOP853, off-center windows | CPU |
| Built-in E06–E12 RK4 presets | CPU or GPU. See [15 script comparisons and their numerical limits](dynamics.md). |
| Lucas with 1537 modes and the 2049-mode weak radiation check in E12 | CPU. Keep the specified window and step sequence. |
| Reading existing Hierarchical Data Format version 5 (HDF5) files and analyzing observables | A CPU environment suffices |

### Comparing the default sweep

The [v1.0.0 comparison](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0) used 97 modes, seed 5 and 95,200 RK4 steps. Both backends reproduced all five stages. For each stage, restart from the **same complex field** and hold the detuning fixed. The largest relative L₂ error across all five holds and the backend, step and mode-window comparisons was 1.77 × 10⁻⁸. Across the uninterrupted sweep, the CPU and GPU fields first differed by more than 10⁻⁶ at normalized time T = 51.15. The maximum relative difference was 1.5971. Compare the stage sequence and observables such as the breathing period separately from pointwise agreement over all 4,761 frames.

### Dark pulses in the source edition

In [E06–E08](projects.md#rebuild-a-frame-at-a-jump), E07 applies prescribed shifts to the same mode family while keeping a continuous field on the GPU. It does not evolve a second family. An earlier comparison of 21 presets on the CPU and an RTX 40 series GPU found a maximum framewise relative field L² difference within 1.36×10⁻¹², without alignment. The table also refers to that earlier version.

Wall times on an i5-13600KF and an RTX 40 series GPU include all segments and result readback from prepared inputs. They exclude plotting and file input/output. Each run used double-precision RK4 with a separate pump term in the FFT calculation. After the first run and one more warm-up, we recorded the median of three runs with one numerical library thread per CPU process. Speedup divides serial CPU time by GPU time for the same row.

| Source preset | N / M | Steps per trajectory | Trajectories | Serial CPU s | GPU s | Speedup |
|---|---|---:|---:|---:|---:|---:|
| E06-w4drive-v1 | 129 / 264 | 32000 | 1 | 3.441 | 1.437 | 2.39 |
| E07-one-v1 | 129 / 264 | 90000 | 1 | 10.196 | 4.013 | 2.54 |
| E08-dark-v1 | 257 / 525 | 32000 | 1 | 4.363 | 2.707 | 1.61 |
| E07-one-v1, seeds 42–49 | 129 / 264 | 90000 | 8 | 78.454 | 4.229 | 18.55 |

The last row measured eight trajectories together in an earlier implementation. A reused pool of eight CPU processes took 12.756 s, giving the GPU a 3.02× advantage. Desktop tabs still share a single queue. The [supplementary Fig. S10 experiment](../../examples/guide/en/chapters/cases/E07-lab.md) uses a different resonator. Its long trajectories failed the 10⁻⁶ field check. An initial change of one floating-point interval also grew on a single GPU. Check step size, mode window and physical observables separately from backend agreement.

### Mode windows and algorithms

The GPU uses `complex128`, fixed-step RK4 and `fft` or `fft-split`. Center the mode window on μ = 0. Each pump can drive any retained mode. Drives on a shared tooth add coherently. M is the de-aliasing length for the cubic term. Increasing M adds no physical modes. Use CPU for other windows.

| N | 7 | 33 | 65 | 81 | 97 | 101 | 129 | 193 | 257 | 321 | 385 | 513 | 769 | 1025 | 1281 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M | 14 | 66 | 132 | 162 | 196 | 210 | 264 | 385 | 525 | 648 | 770 | 1029 | 1540 | 2058 | 2592 |

Rebuild after changing `native/cme.cu`. Earlier images lack the v3 entry points. Edge dispersion at 1281 modes makes the original 8192-step benchmark linearly unstable. The current default is 16384 steps for every window.

The host evaluates detuning, complex drives and mode shifts at RK4 stages on the global step grid. Nodes never split steps. The solver samples every K steps and continues to the last complete step. pyCME calls the CUDA driver through `cuda-bindings`. Each simulation owns its buffers and stream and restores the previous thread context on exit. Each launch advances up to 16 steps. Synchronization covers at most 4096 steps, subject to buffer size. A separate FFT benchmark uses cuFFT.

The device buffer budget is at most one gibibyte (1 GiB) and is bounded by free device memory. Allow separate space for Python, Qt, the driver and runtime. Keep the default `Simulation.run()` outputs when only the final state is needed.

## Choosing a mode count

Open **Help → GPU mode counts and FFT**. The [interactive table](https://notes.psiqaq.cn/pyCME/guide/en/#gpuWindows) shows padding, factorization and batch timings for each window. For a new device, first check convergence under window enlargement. Keep the initial complex field on common modes and set new modes to zero. Use a step stable for all windows. Compare spectral wings, pulse widths and changes in the pulse count. For capture during a sweep, compare statistics over the same set of seeds. Use the CPU if you need an exact N outside the GPU list.

### Physical modes and zero padding

N = 2K + 1 retains modes −K through K. The Kerr index i − j + k ranges from −3K to 3K. Its distance from any retained index is at most 4K. Since FFT indices wrap modulo M, choosing M ≥ 4K + 1 = 2N − 1 prevents out-of-band products from aliasing into the window. Increasing M alone changes the numerical grid and rounding. Increasing N also changes the mixing channels and the largest linear dispersion and can require a smaller time step.

The [CUDA kernel](../../native/cme.cu) fixes N, M, the FFT radices and thread count at compile time. Each block holds the symmetric mode pairs of one trajectory. Before launch, the [host plan](../../pycme/cuda_plan.py) checks the compiled length against the CPU default `next_fast_len(2*N-1)`. Transforms use shared memory with a block barrier at each stage. The radices affect arithmetic and register use. Each RK4 step takes four forward/inverse pairs. A single trajectory occupies one block.

### All 15 windows in the source build

[Chapter 18](../../examples/guide/en/chapters/18.md) uses [measurements of an earlier kernel](../../examples/guide/data/windows.json) for GPU batches of 1, 8, 32 and 64 alongside one CPU trajectory. Relative to the historical experiment below, noise draws start at the center and the step is 1/32768. Medians use three to seven timed calls after warm-up. At 1025 modes one CPU trajectory took 4.63 s, one GPU trajectory took 5.63 s, and a whole batch of 32 GPU trajectories took 5.90 s. The GPU can have higher throughput even when a single trajectory takes longer.

Those parallel measurements used an earlier kernel. Current costs depend on steps, transferred frames and host analysis. Guide continuations explicitly carry the parent's final field. Both the application and scripts keep the selected backend. See [analysis and numerical limits](dynamics.md).

### End-to-end timing at equal step counts

These timings used a 64-bit permuted congruential generator (PCG64) and ascending μ order for the initial perturbation (`PCG64-normal-pairs-v1`). Source benchmarks now draw from the pump outward (`PCG64-center-out-v2`). Append `--legacy` to a window, batch or sweep command to recover the earlier inputs. The distributions agree, but a particular seed generally gives different initial fields.

Windows 11, one thread on an i5-13600KF, one RTX 40 series GPU. Medians of three timed runs after warm-up. With X = 3 and D₂/κ = 0.12, α swept from −2 to 3.1 by T = 0.375 and held until 0.5. Pump-separated FFT and double-precision RK4 with h = 1/16384 gave 8,192 steps and returned 33 frames. Seeds started at 42, with root mean square (RMS) noise amplitude 10⁻⁶ on modes −3 to 3. All times are in ms. The last column is total time for 32 trajectories. Single-trajectory speedup is CPU time divided by GPU time.

| N | M | CPU 1 | GPU 1 | Speedup for 1 | GPU 32 |
|---:|---:|---:|---:|---:|---:|
| 65 | 132 | 878.79 | 291.20 | 3.02× | 352.60 |
| 81 | 162 | 897.61 | 225.98 | 3.97× | 288.53 |
| 97 | 196 | 930.28 | 283.72 | 3.28× | 344.42 |
| 101 | 210 | 930.07 | 307.84 | 3.02× | 372.71 |
| 129 | 264 | 940.26 | 369.32 | 2.55× | 438.00 |
| 257 | 525 | 1194.09 | 699.93 | 1.71× | 794.10 |
| 513 | 1029 | 1572.77 | 1348.63 | 1.17× | 1487.17 |
| 769 | 1540 | 1909.92 | 2085.83 | 0.92× | 2258.25 |
| 1025 | 2058 | 2332.83 | 2802.53 | 0.83× | 3016.18 |

If your observable converges at 65, 81 and wider windows, try 81. The factorization 162 = 2 × 3⁴ only needs small radices. The 132 = 2² × 3 × 11 transform includes heavier 11-point operations. After configuring the environment and one thread, run `python -m benchmarks.mode_cost --batches 1`. Here the count specifies successive independent launches.

### What would general odd windows cost?

One option is to share a legal M and supply N at runtime. In this isolated prototype N = 101 stayed fixed while M and its factorization changed. The device ran the same input and step count as above with 64 threads and 16 steps per launch. CUDA events measured 512 launches on resident arrays. Medians of ten measurements after warm-up exclude transfers and periodic host reads. Do not divide these times by numbers in the previous table.

| M | 210 | 216 | 224 | 225 | 256 |
|---|---:|---:|---:|---:|---:|
| One trajectory / ms | 298.12 | 307.01 | 259.60 | 318.40 | 278.43 |
| 32 trajectories / ms | 298.60 | 307.68 | 260.65 | 319.15 | 279.11 |

With M = 210 and N = 99, 101, 103 or 105, passing N at runtime took 0.22% to 0.45% longer in the sample medians than specialized builds. Variation within some groups exceeded that difference, so these data do not resolve a consistent penalty. Choosing the transform length had a larger effect here, with 224 points taking about 13% less device time than 210. Both observations apply to this prototype. E02 ships with M = 210 on both backends. The GPU build does not offer 99, 103 or 105 modes.

A general implementation needs to select padding and thread layouts, then check mode indexing, direct sums, stability, batch isolation and replay records. Extra padding adds work. The FFT array and pump alone consume 16(M + 1) bytes of shared memory per block. Very large windows would need more than one block or a general batched FFT path with additional memory traffic, scheduling and plan costs to measure. The small-window overhead above cannot predict the cost for arbitrary odd counts.

## Running from source

From a Visual Studio x64 Developer PowerShell, open the repository root. Use Microsoft Visual C++ (MSVC) 14.39 and Python 3.12. CUDA Toolkit 12.8.1 targets all four architectures. The four kernels in the released ZIP and the RTX 50 series source test used Toolkit 12.8.1. The RTX 20 and 40 series source tests used Toolkit 12.3, which builds the first three targets. The first command prepares the graphical user interface (GUI) and driver bindings while retaining existing optional groups.

```powershell
uv sync --locked --inexact --python 3.12 --extra gui --extra gpu
if ($env:CUDA_PATH_V12_8) { $env:CUDA_PATH = $env:CUDA_PATH_V12_8 }
Get-Command cl.exe
& "$env:CUDA_PATH\bin\nvcc.exe" --version
```

Check that `CUDA_PATH` points to your toolkit and that both tools are available. Compile into a new directory. Append `--arch sm_86` to the build command to compile only that target, for example.

```powershell
.\.venv\Scripts\python.exe -I -B tools\build_cuda.py .venv\cme-device
.\.venv\Scripts\python.exe -m pycme cuda-info --list
.\.venv\Scripts\python.exe -m pycme cuda-info --device 0
```

The first diagnostic lists devices without loading a kernel. The second loads the binary, verifies 15 entry points and prints the model, compute capability, driver interface, binding version and kernel identifier. The default directory is `.venv/cme-device/`. For source runs, `PYCME_CUDA_IMAGE` can point to another trusted directory or one matching `.cubin` file. The legacy `build/gpu/paths-sm89/` directory is checked last. Packaged runs use only bundled images.

```powershell
.\.venv\Scripts\python.exe -m pycme run examples/seven_modes.json --backend cuda --device 0 --output seven-gpu.h5
.\.venv\Scripts\python.exe -m pycme gui
```

In Python, `project.run()` always uses CPU. The single-run interface and command line honor explicit arguments, then configuration, then the CPU default. CUDA defaults to device 0. An explicit device index is invalid on CPU. Set `"backend": "cuda", "device": 1` in a configuration or call `simulation.run(backend="cuda", device=1)`. This example compares complex fields frame by frame for the same seven-mode input.

```python
import numpy as np
from pycme import Project, run_project

p = Project.load("examples/seven_modes.json")
cpu = p.run()
gpu = run_project(p, backend="cuda", device=0)
assert cpu.status == gpu.status == "completed"
np.testing.assert_array_equal(cpu.time, gpu.time)
delta = np.linalg.norm(gpu.amplitudes - cpu.amplitudes, axis=1)
print(gpu.runtime["device"], gpu.runtime["backend"], delta.max())
```

### Start from a guide script

Run in the repository root, or export the [guide script](../../examples/guide/scripts/sweeps.py) to that root and adjust the script path. The output directory is created as needed. Existing results with matching names stop the run.

```powershell
.\.venv\Scripts\python.exe examples/guide/scripts/sweeps.py --case E03-study --count 2 --backend cuda --out results/e03-gpu
```

Check seeds, steps, backend and final peak counts in `e03-study.csv`. Open `e03-study.svg`. Two trajectories illustrate the workflow. The eight seeds in the guide illustrate variation across initial fields. See [E03 and E04 scripts](projects.md#e03-and-e04-scripts) for a shared preparation and four final fields.

## Choosing a backend on the same computer

This timing table uses the earlier ascending order. The table reports measurements on one Windows 11 x64 host with an i5-13600KF, the GPU and driver above, Python 3.12.13, NumPy 2.5.5, SciPy 1.18.1 and CuPy 14.3.0. Each CPU process used 1 thread per numerical library. Each group ran in a fresh interpreter, CPU first and GPU second. After the first timing, each backend had one additional warm-up run. There were 3 warm timings, extended to at most 7 when the coefficient of variation exceeded 5%. Times are seconds of wall time for the entire batch, including the solve, return of outputs to the host and synchronization. GUI and file writes are excluded. The first timing includes initial pool dispatch or device initialization. Speedup divides the unrounded warm CPU median by the warm GPU median.

|Workload|CPU processes|CPU first / warm median (s)|GPU first / warm median (s)|Speedup (×)|Maximum full-field relative L₂ difference|
|---|---:|---:|---:|---:|---:|
|97 modes, 1 complete sweep|1|2.658 / 2.682|1.445 / 1.009|2.66|1.640×10⁻³|
|97 modes, 32 complete sweeps|4|24.306 / 23.088|1.693 / 1.270|18.18|9.776×10⁻³|
|513 modes, 1 short run|1|0.186 / 0.188|0.586 / 0.181|1.04|2.006×10⁻¹⁶|
|513 modes, 4 short runs|4|0.899 / 0.186|0.624 / 0.191|0.97|2.006×10⁻¹⁶|
|513 modes, 16 short runs|4|1.430 / 0.735|0.676 / 0.235|3.12|8.269×10⁻¹⁶|
|513 modes, 64 short runs|4|3.773 / 3.047|0.852 / 0.422|7.22|8.269×10⁻¹⁶|

- **Single and multi-seed sweeps.** The [fixed-power example](fixed-power.md) uses 97 modes, M=196, the standard FFT, a normalized step of 0.005, 32000 steps and 641 frames. Both backends used identical inputs with consecutive seeds starting at 42. Every output time contributed to the complex-field error, with the L₂ norm of the CPU field at that time as the denominator. All 32 trajectories agreed in final region count, yet all failed the 10⁻⁶ check over the full trajectory. Speedup alone cannot establish interchangeability. A separate check on center-out seed 42 gave a maximum of 2.031×10⁻³ at sample 400 and 1.152×10⁻⁵ at the last sample. It also failed.
- **Short batches.** The 513-mode test covers only the first 2.5 ns of the zero-detuning preparation in E03, with 180 mW, M=1029, a separate pump mode, a 2.5 ps step and 1000 steps. The comparison uses the initial and final frames. Seeds again start at 42. At 4 runs, the warm timing ranges overlap. Batches of 16 and 64 favor the GPU. These speedups cannot be extrapolated to a complete E03 sweep.
- **Small, independent FFTs.** For individual complex forward transforms at 33, 66, 257, 525, 1025 and 2058 points, the warm medians ranged from 2.84 to 13.65 µs in SciPy and 110.34 to 192.24 µs in CuPy with round-trip transfers. Each size had 10 batches, with 256 transforms per CPU batch and 128 round trips per GPU batch. Prefer the CPU when inputs and outputs both reside on the host. The full solver reuses device data within one thread block, avoiding uploads and downloads for each transform.

Run these benchmarks individually as needed in the source environment described above. Each command prints JavaScript Object Notation (JSON) with raw timings and errors. The `--modes` option uses a synthetic 32-step input and separately measures the FFT, Kerr term and right-hand side. It does not run the sweep example. The standalone FFT benchmark also needs cuFFT from the Toolkit.

Only the standalone FFT comparison below uses CuPy and the toolkit’s cuFFT. Install the `gpu-benchmark` extra for this comparison. The simulator and desktop need only the driver bindings for GPU use.

```powershell
uv sync --locked --inexact --extra gpu --extra gpu-benchmark
$env:PATH = "$env:CUDA_PATH\bin;$env:PATH"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --modes 257
```

## E02

Under **Examples**, choose **E02 Power steps during a sweep**. The original `E02-ramp-v1` uses CPU DOP853. The separate `E02-rk4-v1` runs RK4 on CPU or GPU with h = κΔt/2 = 0.005 (about 1,649.274 ps). Both share the [101-mode device and initial state](../../pycme/herr.py), M = 210, pump-separated FFT and a fixed input of 100 mW. Normalized detuning sweeps from −10 to 35 by T = 240, then holds until 250, with 1,001 frames. The complex Gaussian field has half a photon per mode on average in modes −50 to 50. The schedule and initial noise realization are local choices. See the [case study and waveforms](https://notes.psiqaq.cn/pyCME/guide/en/#E02).

### Historical comparison with center-out noise draws

Seeds 42–73 use draws in the order 0, +1, −1, +2, −2, … . Each trajectory contributes ten consecutive comparisons under the criteria below. Clear drops include unresolved counts. Comparisons from the same trajectory are dependent.

| Solver, 101 modes | Clear drops | Fewer half-height regions | Unresolved | Trajectories with at least one joint event |
|---|---:|---:|---:|---:|
| CPU DOP853 | 121 | 118 | 3 | 32/32 |
| CPU RK4, h = 0.005 | 124 | 123 | 1 | 32/32 |
| GPU RK4, h = 0.005 | 133 | 132 | 1 | 32/32 |

Both RK4 backends ended with one region in every run. **0/32 pairs passed** the full-trajectory relative complex L₂ tolerance of 10⁻⁶. For seed 42, the largest error was 1.701 at sample 948 and the final error was 1.386. Over the first 41 samples the maximum errors against a tighter DOP853 solution at steps 0.01, 0.005 and 0.0025 were 4.901×10⁻⁶, 3.043×10⁻⁷ and 1.895×10⁻⁸, consistent with fourth-order convergence.

At h = 0.00125, keep the initial 101 modes and set the added modes to zero. For 101, 129, 193, 257 and 513 modes on GPU, respectively 32, 31, 0, 0 and 15 trajectories showed at least one drop with fewer regions. The association depends on the operating conditions. A narrow window cannot predict the number or height of steps in a wider one.

### Historical comparison · Speed and step convergence

The timing, step-halving and step-count tables below use ascending order. Compare them separately from the current defaults.

Same hardware and timing boundaries as above, Python 3.12.13, NumPy 2.5.5, SciPy 1.18.1, CuPy 14.3.0 and double precision. With seed 42, a first call and one warm-up preceded three timed calls. Medians cover the interval from prepared input until all complex fields are available on the host, excluding analysis, plotting and disk output. Speedup divides CPU time by GPU time in the same row. Adaptive steps and RK4 steps cost different amounts.

| h or solver | Steps | CPU / s | GPU / s | Speedup | Early field error | Early sideband error | Full GPU vs CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| CPU DOP853 | 10,380 | 4.214 | — | — | 6.03×10⁻¹¹ | 2.26×10⁻⁶ | — |
| 0.01 | 25,000 | 2.867 | 0.982 | 2.92× | 4.90×10⁻⁶ | 2.91×10⁻⁴ | 1.709 |
| 0.005 | 50,000 | 5.737 | 1.920 | 2.99× | 3.04×10⁻⁷ | 1.81×10⁻⁵ | 1.548 |
| 0.0025 | 100,000 | 11.534 | 3.800 | 3.03× | 1.90×10⁻⁸ | 1.13×10⁻⁶ | 1.813 |
| 0.00125 | 200,000 | 23.055 | 7.574 | 3.04× | 1.18×10⁻⁹ | 7.06×10⁻⁸ | 1.681 |
| 0.000625 | 400,000 | 45.973 | 15.072 | 3.05× | 7.39×10⁻¹¹ | 4.39×10⁻⁹ | 1.423 |

Errors are maxima over frames of the relative complex L₂ difference without phase or position alignment. Early errors cover the first 41 frames through T = 10, relative to CPU DOP853 at rtol = 10⁻¹³ and atol = 10⁻¹⁵. The sideband comparison removes the pump from both numerator and denominator. The table lists CPU errors. GPU errors round to the same values. The original DOP853 tolerances are 10⁻⁹ and 10⁻¹⁰. The early full-field order was 4.001–4.010. For weak sidebands, start at h = 0.00125 and check a further halving. Every matched-step CPU–GPU comparison failed the full-trajectory 10⁻⁶ criterion.

### Historical comparison · Power drops and pulse loss

Seeds 42 to 73, four single-threaded CPU workers or one batch of 32 on the GPU. Each trajectory has 11 five-frame windows ending at T = 120, 132, …, 240. Compare adjacent windows only when the range of mean intensity in each is at most 5% of its median. Flag a drop if the next median is at least 10% lower. Then count regions above half maximum on 1,024 angular samples. If the count varies within either window, mark the interval unresolved. Other intervals have quiet endpoints and miss the 10% threshold. The last two columns use readable intervals in each group as denominators.

| Solver | 32 runs / s | Runs per second | Drops | Unresolved drops | Fewer regions in drops | Fewer in other intervals |
|---|---:|---:|---:|---:|---:|---:|
| CPU DOP853 | 35.237 | 0.91 | 128 | 0 | 128/128 | 16/152 |
| CPU RK4 | 47.768 | 0.67 | 130 | 2 | 128/128 | 17/152 |
| GPU RK4 | 2.283 | 14.01 | 129 | 4 | 125/125 | 10/151 |

Batch speedup at matched RK4 settings was 20.92×. All seeds for each method had at least one flagged drop with fewer regions. These intervals share trajectories and are dependent. Final region counts matched for 30/32 CPU–GPU pairs. Full-trajectory agreement passed for 0/32 pairs. Extending the window to 129 modes with zero initial amplitudes in the added modes changed the GPU drop count to 51. These data support a qualitative mechanism. Step height alone cannot determine soliton number or long-term stability.

To compare the size of a step, group the readable drops by the same sweep interval and the net decrease in half-height regions. The values below are median drops in circulating power in watts, with event counts in parentheses. Circulating power equals the cavity energy times the free spectral range (FSR). The through-port signal is a separate observable.

| Method | T = 192–204, one fewer | Two fewer | T = 228–240, one fewer | Two fewer |
|---|---:|---:|---:|---:|
| CPU DOP853 | 10.94 (11) | 27.11 (5) | 18.10 (13) | 37.19 (3) |
| CPU RK4 | 10.74 (12) | 26.45 (9) | 18.11 (8) | 37.21 (5) |
| GPU RK4 | 11.16 (7) | 26.55 (11) | 18.10 (7) | 37.15 (8) |

The same change in count produces different median drops at different detunings. These small groups describe selected intervals. They cannot calibrate a fixed energy per soliton. The benchmark returns these groups as `drop_heights`.

| h | 0.01 | 0.005 | 0.0025 | 0.00125 | 0.000625 |
|---|---:|---:|---:|---:|---:|
| CPU flagged drops | 126 | 130 | 126 | 128 | 140 |
| CPU readable drops with fewer regions | 123 | 128 | 124 | 122 | 137 |
| CPU trajectories showing both, out of 32 | 32 | 32 | 32 | 32 | 32 |
| GPU flagged drops | 134 | 129 | 134 | 113 | 124 |
| GPU readable drops with fewer regions | 131 | 125 | 131 | 109 | 121 |
| GPU trajectories showing both, out of 32 | 32 | 32 | 32 | 31 | 32 |

In these 101-mode RK4 runs, every readable drop coincided with fewer regions. At h = 0.00125 on the GPU, the only drop for seed 65 had an unresolved endpoint where the count varied between 14 and 15. The frequencies do not converge monotonically.

Next fix h = 0.00125 and repeat the full sweep at 101, 129, 193, 257 and 513 modes. Over 32 GPU trajectories, the numbers of flagged intervals were 113, 57, 2, 0 and 18. At 513 modes, 17 of the 18 drops coincided with fewer regions and one count was indeterminate. At 257 modes the conditional fraction is undefined. Throughput cannot establish convergence with mode count. To repeat, vary `--radius` over 50, 64, 96, 128 and 256 with `--steps .00125 --count 32 --once`.

These commands draw the initial field from the center out. Add `--legacy` to select the earlier order. `--once` omits timing repeats. For one seed, `--steps` or `--dop853` also computes a tighter CPU reference. `--compare-cpu` follows the GPU run with CPU RK4. `--count` specifies consecutive seeds, run one at a time. Results include interval readings and three drop thresholds.

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
$py = ".\.venv\Scripts\python.exe"
& $py -m benchmarks.herr_rk4 --dop853
& $py -m benchmarks.herr_rk4 --backend cpu --steps .01 .005 .0025 .00125 .000625
& $py -m benchmarks.herr_rk4 --backend cuda --compare-cpu --steps .01 .005 .0025 .00125 .000625
& $py -m benchmarks.herr_rk4 --dop853 --count 32
& $py -m benchmarks.herr_rk4 --backend cpu --count 32
& $py -m benchmarks.herr_rk4 --backend cuda --count 32 --compare-cpu
& $py -m benchmarks.herr_rk4 --backend cuda --count 32 --radius 64 --once
& $py -m benchmarks.herr_rk4 --backend cpu --count 32 --steps .01 .005 .0025 .00125 .000625 --once
& $py -m benchmarks.herr_rk4 --backend cuda --count 32 --steps .01 .005 .0025 .00125 .000625 --once
```

## Interpreting the results

The earlier preset checks used ascending order. On the same RTX 40 series GPU, CPU and GPU runs used identical inputs and step sizes with double-precision RK4. The two [E01](../../examples/guide/en/chapters/cases/E01.md) presets ran for 400 and 10000 steps, respectively, and each of the six [E05](../../examples/guide/en/chapters/cases/E05.md) presets ran for 24000 steps. The maximum framewise relative L₂ differences of the complex field were 5.81×10⁻¹⁶ and 2.90×10⁻¹², respectively. The first growing mode indices in E01 and the late-time single-peak assessment in E05 agreed. Other preparation protocols need independent checks.

The following sensitivity test used the earlier initial fields. In E03, duplicate inputs for seeds 42, 43 and 44 were placed in reverse order within a batch. All 2403 frames of the three trajectories matched the original ordering element by element. Moving each nonzero real and imaginary component of the initial field to the next floating-point value toward positive infinity gave an initial relative difference of about 1.6×10⁻¹⁶. Between 297.5 and 325 ns, all three trajectories had exhibited differences above 10⁻⁶. At 2 µs, their region counts changed from 1, 3 and 7 to 6, 6 and 5. On the CPU the original inputs gave 5, 5 and 6. This experiment shows that changing the initial state alone can separate the final states. It cannot attribute every CPU–GPU difference to the same cause.

After switching to center-out draws, [repeating this comparison](../../examples/guide/en/chapters/cases/E03-lab.md) again gave elementwise equality on reversal. Moving the initial components by one floating-point spacing gave the first observed relative field differences above 10⁻⁶ at 287.5, 292.5 and 310 ns. The 2 µs counts changed from 6, 4 and 4 to 3, 4 and 3. For seed 43 the final relative field difference reached 1.400 even though both counts were four.

- First verify the actual backend, precision, completion status, step count, output times and initial complex field. After interruption, use only the verified prefix of the trajectory. If memory is tight, reduce the output volume or split the batch. Increasing the step size to avoid a memory limit changes the integration.
- Next check the implementation using seven-mode direct summation, a short reference run and step halving. Long nonlinear evolution can amplify tiny differences. When comparing backends, keep the raw complex-field error without shifting position or adjusting phase. Identical peak counts can coexist with different pulse positions, separations and phases.
- To study occurrence rates, use the same seed set, sweep history, observation window and counting rule. Check the step size, mode window and sample size before interpreting two distributions. A peak count from one seed carries no guarantee across devices. See [peak-region statistics](../../examples/guide/en/chapters/cases/E03.md) and [the operating map](../../examples/guide/en/chapters/cases/E04.md).

If a device is unavailable, a kernel is missing or the algorithm is incompatible, check the conditions above after the failure message. Source users can rerun `cuda-info`. For a portable build, first verify the ZIP and the full extracted directory. To use the CPU, select it explicitly and confirm the backend. The application preserves the integration algorithm and precision when rejecting unsupported inputs.

## One application for four architectures

The 1.1.0 build prepares one small binary kernel per compute capability with [CUDA Toolkit 12.8.1](https://docs.nvidia.com/cuda/archive/12.8.1/cuda-compiler-driver-nvcc/index.html). It loads the exact target for the selected card. All four targets share Python, Qt, the numerical libraries and the driver bindings. The application no longer depends on CuPy. The driver and compiler are separate.

The 1.1.0 ZIP is 102.56 mebibytes (MiB). One MiB is 1,048,576 bytes. The four kernels together account for 0.49 MiB of compressed data and 2.51 MiB after extraction. The 1.0.0 CPU and GPU downloads were 99.2 and 220.5 MiB respectively.

### Checking GPU results

After compiling from source, open PowerShell at the repository root. Choose a new output directory. For an extracted application, follow the [Windows portable check](windows.md#checking-the-application).

```powershell
.\tools\test-gpu.ps1 -FromSource -Device 0 -Output ".\gpu-check"
```

Read `summary.md` and `report.json`. Full linear convolution provides an independent check of the cubic Kerr term. The script compares CPU and GPU fields for 15 mode counts using both `fft` and `fft-split`. It then checks all five stages of the 97-mode sweep, halves the step, extends the window to 129 modes and doubles both the sampling density and the angular resolution in separate trials. Each short hold evolves the same field for 0.5 normalized time units to isolate the effects of step size, mode count and backend.

**Final Windows ZIP.** Both systems ran the [same release file](https://github.com/psiQAQ/pyCME/releases/download/v1.1.0/pyCME-1.1.0-windows-x64.zip) on device 0. Each passed the default CPU test and the GPU checks. The table shows the maximum relative L₂ error in the complex field across five short holds, starting both sides of each comparison from the same field.

| GeForce series | System | Kernel | Sweep time | CPU reference | Half step | 129 modes |
|---|---|---|---:|---:|---:|---:|
| RTX 20 | Windows 10 | `sm_75` | 3.939 s | 4.99e-15 | 1.57e-08 | 1.77e-08 |
| RTX 40 | Windows 11 | `sm_89` | 2.790 s | 4.99e-15 | 1.57e-08 | 1.77e-08 |

Each time covers one default 97-mode GPU sweep on that system. The two systems had different processors and drivers. On both systems the relative L₂ difference between the CPU and GPU fields first exceeded 10⁻⁶ at T = 51.15 and peaked at 1.5971 at T = 90.25. The long trajectory is a sensitivity diagnostic.

**Results from source.** The three GPUs from the RTX 20, 40 and 50 series each passed all 30 window and algorithm checks. Starting from the same field, each card ran the default 97-mode sweep for 95,200 steps with its own kernel. All three runs showed the five stages, including the stable single soliton. All 461,817 saved complex amplitudes (4,761 frames × 97 modes) matched byte for byte across the three GPUs in this experiment. Other inputs, drivers and builds can give different results. The CPU comparison below measures a separate effect.

On the system with the RTX 50 series GPU, all 56 presets finished with finite results on the expected output grids. The GPU ran 55 fixed-step presets. The adaptive `E02-ramp-v1` preset used the CPU by design. These checks covered initial fields, sampling and the backend used. The full field comparison above applies only to the default sweep.

On the RTX 40 series GPU, the driver interface and the previous CuPy implementation used identical kernels and initial fields. All saved complex values matched exactly at 7, 97, 257 and 1281 modes. After one warm-up and five timed runs, the median for the default 95,200-step sweep was 2.675 seconds on both implementations. This comparison covers only the change in host interface.

**Change one condition at a time.** For each of the three GPUs, we selected one frame from each stage of the 1.1.0 source run. Both calculations in each pair started from the same field with a fixed drive for 0.5 normalized time units. The table shows the maximum relative L₂ error in the complex field across the five holds. Each comparison stayed below 10⁻⁶.

| Comparison | Fixed conditions | Maximum relative error |
|---|---|---|
| CPU versus GPU | 97 modes, identical step | 4.99×10⁻¹⁵ |
| Original step versus half step | GPU, 97 modes | 1.57×10⁻⁸ |
| 97 versus 129 modes | GPU, half step, common modes only | 1.77×10⁻⁸ |

### Numerical acceptance and trajectory sensitivity

**Numerical acceptance.** The default sweep must use the same initial field, step count and output grid on both backends. Both must reach all five stages. Each of the three short comparisons from identical fields must stay within 10⁻⁶ relative error. Allow at most 2% change in the breathing period and 1% each in single-soliton peak, full width at half maximum and window-mean cavity energy. Use the CPU as the reference across backends and the original GPU run for each of the four refinements. Denser output must preserve the complex field exactly at common times. Independent operator and short integration checks retain their limits.

**Trajectory sensitivity diagnostic.** Inspect the 4,761 unaligned fields separately. Divide the L₂ norm of each difference by the CPU field norm at the same time. In each of the three CPU–GPU comparisons from source, the first sample above 10⁻⁶ occurred at T = 51.15 and the maximum reached 1.5971 at T = 90.25. Here 10⁻⁶ locates separation. Crossing it has no effect on numerical acceptance. The data must still be complete and finite. Once both runs finish on matching grids with the same initial field, the self-test saves this diagnostic before checking stages and refinements. If either check fails, the summary retains the failure and you can still inspect the separation. Open `trajectory.svg` for the curve and `trajectory.csv` for raw values. The `long_trajectory` entry in `report.json` records the maximum, its time and the first crossing. Passing short and observable checks cannot guarantee long-term frame-by-frame agreement.

In [Section 18.8 of the textbook](../../examples/guide/en/chapters/18.md), select the first crossing or the maximum and jump to the same frame of the evolution plot. The [reproduction script](../../examples/guide/scripts/trajectory.py) and [paired measurements](../../examples/guide/data/reproduction/trajectory-trials.csv) cover CPU restarts, perturbation growth, a fixed pulse translation and capture under step refinement.
