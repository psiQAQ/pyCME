# Computing and replaying simulations on the GPU

[简体中文](../cuda.md) · **English**

When many seeds share the same sequence of integration steps, the solver can advance their fields in parallel. A single long sweep offers less parallelism because each step depends on the preceding one. Measure wall time for the same tasks on both backends and compare single-run latency and batch throughput separately.

## Getting started

For the [Windows portable build](windows.md), extract the `-gpu.zip` archive. On startup, check that **Simulation → Compute backend** shows **GPU · CUDA**. Choose **Examples → Seven-mode check**, then select **Run**. Expect 81 samples. Open **Examples → E03 Multi-seed statistics** and start with the two seeds of the quick lesson. Integration starts only after you choose a new directory and start the batch. You can select a backend separately in the batch window.

The current kernels target NVIDIA device 0 with compute capability 8.9. Earlier measurements used Windows 11 x64, an RTX 4070 Ti SUPER and driver 572.83. Other devices and the minimum driver version remain unverified. The optional package includes CuPy and the device kernels. The host supplies the graphics driver. The test host had the CUDA Toolkit installed. The isolation test removed the Toolkit from the search path. A separate test on a GPU machine without the Toolkit is still needed. The measurements below apply to the stated environment and do not establish distribution readiness of the v0.1.0 candidate.

| Workload | Backend |
|---|---|
| [Soliton sweep, stability and capture](projects.md#sweep-from-noise-to-soliton-extinction) in the source edition | CPU or GPU. Both default to seed 54. Pair independent trials by initial field and report capture and all five stages separately |
| Seven-mode check, fixed-power sweep, E01, E02 RK4, E03, E04, E05 | CPU or GPU. Use the same initial field, mode window, step size and output times |
| Original E02 reference, direct summation, DOP853, off-center windows | CPU |
| Built-in RK4 presets in E06–E12, source edition | CPU or GPU. The 15 [case studies](dynamics.md) in E09–E12 have independent backend and storage controls |
| Refined Lucas (1537 modes) and Herr (2049 modes) projects | CPU. Keep the original window and step schedule |
| Multiple complete trajectories or tiered archives in the earlier literature batches | CPU batch. Select the storage mode explicitly |
| Reading existing HDF5 files and analyzing observables | A CPU environment suffices |

### Dark pulses in the source edition

[The current source tree](projects.md#read-a-frame-from-a-segmented-project) includes E06, E07 and E08. Earlier portable builds retain their original presets. In E07 the host passes the complex field between segments with prescribed shifts of the same modes. There is no evolution equation for a second mode family. Across the 21 new presets (including five axis checks) the largest framewise relative L² field difference between CPU and RTX 4070 Ti SUPER was below 1.36 × 10⁻¹² without position or phase alignment.

Wall times on an i5-13600KF and RTX 4070 Ti SUPER include all segments and result readback from prepared inputs. They exclude plotting and file I/O. Each run used double-precision RK4 with a separate pump term in the FFT calculation. After the first run and one more warm-up, we recorded the median of three runs with one numerical library thread per CPU process. Speedup divides serial CPU time by GPU time for the same row.

| Source preset | N / M | Steps per trajectory | Trajectories | Serial CPU s | GPU s | Speedup |
|---|---|---:|---:|---:|---:|---:|
| E06-w4drive-v1 | 129 / 264 | 32000 | 1 | 3.441 | 1.437 | 2.39 |
| E07-one-v1 | 129 / 264 | 90000 | 1 | 10.196 | 4.013 | 2.54 |
| E08-dark-v1 | 257 / 525 | 32000 | 1 | 4.363 | 2.707 | 1.61 |
| E07-one-v1, seeds 42–49 | 129 / 264 | 90000 | 8 | 78.454 | 4.229 | 18.55 |

The last row uses the batch API. A reused pool of eight CPU processes took 12.756 s, giving the GPU a 3.02× advantage. Desktop tabs still share a single queue. The [supplementary Fig. S10 experiment](../../examples/guide/en/chapters/cases/E07-lab.md) uses a different resonator. Its long trajectories failed the 10⁻⁶ field check. An initial change of one floating-point interval also grew on a single GPU. Check step size, mode window and physical observables separately from backend agreement.

### Mode windows and algorithms

The GPU uses `complex128`, fixed-step RK4 and either `fft` or `fft-split`, which separates the pumped mode. The pump must be at the center of the mode window. M in the table is the grid length used to de-alias the cubic term. Increasing M leaves the number of retained physical modes unchanged. Use the CPU for windows outside the table.

| N | 7 | 33 | 65 | 81 | 97 | 101 | 129 | 193 | 257 | 321 | 385 | 513 | 769 | 1025 | 1281 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M | 14 | 66 | 132 | 162 | 196 | 210 | 264 | 385 | 525 | 648 | 770 | 1029 | 1540 | 2058 | 2592 |

Rebuild the source kernel for 321, 385 and 1281 modes. Earlier portable builds lack these entries. To repeat the historical measurements below, select the original windows and pass `--steps 8192`. That step is linearly unstable at the edges of the 1281-mode window. The benchmark now defaults to 16384 steps for every window with the same final time and output grid.

From the SI parameters, NumPy constructs a common sequence of step lengths and the pump and detuning at each RK4 stage. Interval endpoints, sweep breakpoints and the remaining fraction of a final step follow the CPU rules. CuPy manages device arrays, the memory pool, streams and synchronization. Precompiled CUDA kernels evaluate mixed-radix FFTs, Kerr terms and RK4 updates on the device, advancing up to 16 steps per launch. The host synchronizes, checks progress and reads new samples at least once every 256 steps. Each trajectory uses one thread block. The standalone FFT benchmark uses cuFFT separately, so its timings cannot substitute for solver timings.

The memory estimate in the window covers computational arrays and output. Python, Qt, the display driver and runtime libraries consume additional memory. On this Windows host, the 1000 research runs in E03 were split into groups. The software estimated about 530 MiB, while the source process including statistical review reached a peak working set of about 979 MiB. Allow extra memory for the runtime and check available device memory.

## Choosing a mode count

Open **Help → GPU mode counts and FFT**. The [interactive table](https://psiqaq.github.io/pyCME/guide/en/#gpuWindows) shows padding, factorization and batch timings for each window. For a new device, first check convergence under window enlargement. Keep the initial complex field on common modes and set new modes to zero. Use a step stable for all windows. Compare spectral wings, pulse widths and changes in the pulse count. For capture during a sweep, compare statistics over the same set of seeds. Use the CPU if you need an exact N outside the GPU list.

### Physical modes and zero padding

N = 2K + 1 retains modes −K through K. The Kerr index i − j + k ranges from −3K to 3K. Its distance from any retained index is at most 4K. Since FFT indices wrap modulo M, choosing M ≥ 4K + 1 = 2N − 1 prevents out-of-band products from aliasing into the window. Increasing M alone changes the numerical grid and rounding. Increasing N also changes the mixing channels and the largest linear dispersion and can require a smaller time step.

The [CUDA kernel](../../native/cme.cu) fixes N, M, the FFT radices and thread count at compile time. Each block holds the symmetric mode pairs of one trajectory. Before launch, the [host plan](../../pycme/cuda_plan.py) checks the compiled length against the CPU default `next_fast_len(2*N-1)`. Transforms use shared memory with a block barrier at each stage. The radices affect arithmetic and register use. Each RK4 step takes four forward/inverse pairs. A single trajectory occupies one block. Batches can run more blocks concurrently.

### All 15 windows in the source build

[Chapter 18](../../examples/guide/en/chapters/18.md) uses [these measurements](../../examples/guide/data/windows.json) for GPU batches of 1, 8, 32 and 64 alongside one CPU trajectory. Relative to the historical experiment below, noise draws start at the center and the step is 1/32768. Medians use three to seven timed calls after warm-up. At 1025 modes one CPU trajectory took 4.63 s, one GPU trajectory took 5.63 s, and a whole batch of 32 GPU trajectories took 5.90 s. The GPU can have higher throughput even when a single trajectory takes longer.

Real workloads depend on step counts, frame transfers and host analysis. See the [study workflow and numerical limits](dynamics.md). Host estimates include concurrent trajectories and the shared step schedule. The VRAM estimate covers buffers and excludes the driver context. Independent points can run together. Each continuation path waits for its preceding point. No automatic switch to the CPU takes place.

### End-to-end timing at equal step counts

These timings used ascending μ order for the initial perturbation (`PCG64-normal-pairs-v1`). Source benchmarks now draw from the pump outward (`PCG64-center-out-v2`). Append `--legacy` to a window, batch or sweep command to recover the earlier inputs. The distributions agree, but a particular seed generally gives different initial fields.

Windows 11, one thread on an i5-13600KF, RTX 4070 Ti SUPER. Medians of three timed runs after warm-up. With X = 3 and D₂/κ = 0.12, α swept from −2 to 3.1 by T = 0.375 and held until 0.5. Pump-separated FFT and double-precision RK4 with h = 1/16384 gave 8,192 steps and returned 33 frames. Seeds started at 42, with RMS 10⁻⁶ noise on modes −3 to 3. All times are in ms. The last column is total time for 32 trajectories. Single-trajectory speedup is CPU time divided by GPU time.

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

If 65, 81 and wider windows all agree on your target, try 81 first. The factorization 162 = 2 × 3⁴ uses small radices, while 132 = 2² × 3 × 11 includes a costlier radix-11 stage. The CPU was faster for one trajectory at 769 and 1025 modes. Stable step sizes and output density also affect the total time of a physical run. After the source setup below and the thread settings in [E02](#e02), run `python -m benchmarks.mode_cost --batches 1 8 32 64` for all current windows. To reproduce this historical table, append `--legacy --steps 8192 --modes 65 81 97 101 129 257 513 769 1025`.

### What would general odd windows cost?

One option is to share a legal M and supply N at runtime. In this isolated prototype N = 101 stayed fixed while M and its factorization changed. The device ran the same input and step count as above with 64 threads and 16 steps per launch. CUDA events measured 512 launches on resident arrays. Medians of ten measurements after warm-up exclude transfers and periodic host reads. Do not divide these times by numbers in the previous table.

| M | 210 | 216 | 224 | 225 | 256 |
|---|---:|---:|---:|---:|---:|
| One trajectory / ms | 298.12 | 307.01 | 259.60 | 318.40 | 278.43 |
| 32 trajectories / ms | 298.60 | 307.68 | 260.65 | 319.15 | 279.11 |

With M = 210 and N = 99, 101, 103 or 105, passing N at runtime took 0.22% to 0.45% longer in the sample medians than specialized builds. Variation within some groups exceeded that difference, so these data do not resolve a consistent penalty. Choosing the transform length had a larger effect here, with 224 points taking about 13% less device time than 210. Both observations apply to this prototype. E02 ships with M = 210 on both backends. The GPU build does not offer 99, 103 or 105 modes.

A general implementation needs to select padding and thread layouts, then check mode indexing, direct sums, stability, batch isolation and replay records. Extra padding adds work. The FFT array and pump alone consume 16(M + 1) bytes of shared memory per block. Very large windows would need more than one block or a general batched FFT path with additional memory traffic, scheduling and plan costs to measure. The small-window overhead above cannot predict the cost for arbitrary odd counts.

## Running from source

On Windows x64, open a Visual Studio x64 Developer PowerShell and go to the repository root. The tested build environment used CUDA Toolkit 12.3, MSVC 14.39 and Python 3.12. The following commands install the GPU and desktop dependencies in the project environment. Only source users need this step. The first command leaves existing optional groups installed.

```powershell
uv sync --locked --inexact --python 3.12 --extra gui --extra gpu
if ($env:CUDA_PATH_V12_3) { $env:CUDA_PATH = $env:CUDA_PATH_V12_3 }
Get-Command cl.exe
& "$env:CUDA_PATH\bin\nvcc.exe" --version
```

If `CUDA_PATH_V12_3` is absent, set `CUDA_PATH` in this terminal to your local 12.3 installation directory. Confirm that both tools above are available. Compile into a directory that does not yet exist. If the path is taken, use a new name on both of the first two lines below.

```powershell
.\.venv\Scripts\python.exe -I -B tools\build_cuda.py .venv\cme-device
$env:PYCME_CUDA_IMAGE = (Resolve-Path .venv\cme-device\pycme_sm89.cubin).Path
.\.venv\Scripts\python.exe -m pycme cuda-info
```

The device name, `sm_89`, CuPy version and kernel identifier indicate that the device has loaded the image. Set `PYCME_CUDA_IMAGE` again in each new terminal. Use only device code you compiled or verified. Run a small case first, then start the GUI if needed.

```powershell
.\.venv\Scripts\python.exe -m pycme run examples/seven_modes.json --backend cuda --output seven-gpu.h5
.\.venv\Scripts\python.exe -m pycme gui
```

In Python, `project.run()` uses the CPU. The command-line `run` action also selects the CPU when `--backend` is omitted. The following code compares the same seven-mode input on both backends by taking the L₂ norm over modes at each output time.

```python
import numpy as np
from pycme import Project, run_project

p = Project.load("examples/seven_modes.json")
cpu = p.run()
gpu = run_project(p, backend="cuda")
assert cpu.status == gpu.status == "completed"
np.testing.assert_array_equal(cpu.time, gpu.time)
delta = np.linalg.norm(gpu.amplitudes - cpu.amplitudes, axis=1)
print(gpu.runtime["device"], gpu.runtime["backend"], delta.max())
```

### Keeping only seeds and the environment

E03 and E04 GPU batches run up to 64 trajectories at a time in one host process. The 1000 research runs take 16 groups, with 40 runs in the last group. E04 uses the same complex field from one preparation as the starting state for every branch. In the configured GPU environment, run this Python code from the repository root to create a teaching manifest. Choose a new directory.

```python
from pycme.cuda_replay import CudaBatch
from pycme.study import Study

CudaBatch.create("two-gpu", Study(seed=42, count=2))
```

First check that `backend` is `cuda` and `differences` is empty before deciding whether to replay. The second command integrates both trajectories and may take several minutes. To compute only the second trajectory, substitute `--task 2` for `--all`.

```powershell
.\.venv\Scripts\python.exe -m pycme replay two-gpu
.\.venv\Scripts\python.exe -m pycme replay two-gpu --all
```

The manifest stores the protocol, seeds or target coordinates and the runtime environment. Reopening restores neither finished statistics nor checkpoints. Before closing, [export statistics or save your review](projects.md#replaying-e03-and-e04-from-a-seed-manifest) as needed. Different builds, devices, driver interfaces or kernel identifiers can affect replay eligibility. Create separate batches for source and portable builds.

In the tested environment above, the second command returned 2 for `completed`, an empty `failed` list and `peak_counts` equal to `[0, 1, 0, 1, 0, 0, 0, 0, 0]`. The two trajectories had 1 and 3 half-height regions, respectively. Open the [offline guide](../../examples/guide/README.md) and paste the array into the E03 frequency exercise (`#checkCounts`). See the [project guide](projects.md#replaying-e03-and-e04-from-a-seed-manifest) for CPU results on the same inputs.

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

Run these benchmarks individually as needed in the source environment described above. Each command prints JSON with raw timings and errors. The `--modes` option uses a synthetic 32-step input and separately measures the FFT, Kerr term and right-hand side. It does not run the sweep example. The standalone FFT benchmark also needs cuFFT from the Toolkit.

```powershell
$env:PATH = "$env:CUDA_PATH\bin;$env:PATH"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --modes 257
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --batch 64 --legacy
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --scan 32 --legacy
```

## E02

Under **Examples**, choose **E02 Power steps during a sweep**. The original `E02-ramp-v1` uses CPU DOP853. The separate `E02-rk4-v1` runs RK4 on CPU or GPU with h = κΔt/2 = 0.005 (about 1,649.274 ps). Both share the [101-mode device and initial state](../../pycme/herr.py), M = 210, pump-separated FFT and a fixed input of 100 mW. Normalized detuning sweeps from −10 to 35 by T = 240, then holds until 250, with 1,001 frames. The complex Gaussian field has half a photon per mode on average in modes −50 to 50. The schedule and initial noise realization are local choices. See the [case study and waveforms](https://psiqaq.github.io/pyCME/guide/en/#E02).

### Replaying the current presets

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

To compare the size of a step, group the readable drops by the same sweep interval and the net decrease in half-height regions. The values below are median drops in circulating power in watts, with event counts in parentheses. Circulating power equals the cavity energy times the FSR. The through-port signal is a separate observable.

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

These commands use center-out draws by default. Append `--legacy` to each `benchmarks.herr_rk4` command to reproduce the earlier input protocol. Read `options.algorithm` in the result to check the order. Use the source setup above and run the commands in order. `--once` runs without repetitions. With one seed, `--steps` or `--dop853` also runs a tighter CPU reference. With `--compare-cpu`, the GPU benchmark repeats each input on CPU RK4 and reports per-seed field errors. `--workers` sets the number of CPU workers. Reference and paired runs are outside the timer. JSON output includes raw times, per-seed intervals and comparisons at drop thresholds of 5%, 10% and 15%.

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = "1"
$py = ".\.venv\Scripts\python.exe"
& $py -m benchmarks.herr_rk4 --dop853
& $py -m benchmarks.herr_rk4 --backend cpu --steps .01 .005 .0025 .00125 .000625
& $py -m benchmarks.herr_rk4 --backend cuda --compare-cpu --steps .01 .005 .0025 .00125 .000625
& $py -m benchmarks.herr_rk4 --dop853 --count 32 --workers 4
& $py -m benchmarks.herr_rk4 --backend cpu --count 32 --workers 4
& $py -m benchmarks.herr_rk4 --backend cuda --count 32 --compare-cpu --workers 4
& $py -m benchmarks.herr_rk4 --backend cuda --count 32 --radius 64 --once
& $py -m benchmarks.herr_rk4 --backend cpu --workers 4 --count 32 --steps .01 .005 .0025 .00125 .000625 --once
& $py -m benchmarks.herr_rk4 --backend cuda --count 32 --steps .01 .005 .0025 .00125 .000625 --once
```

## Interpreting the results

The earlier preset checks used ascending order. On the RTX 4070 Ti SUPER above, CPU and GPU runs used identical inputs and step sizes with double-precision RK4. The two [E01](../../examples/guide/en/chapters/cases/E01.md) presets ran for 400 and 10000 steps, respectively, and each of the six [E05](../../examples/guide/en/chapters/cases/E05.md) presets ran for 24000 steps. The maximum framewise relative L₂ differences of the complex field were 5.81×10⁻¹⁶ and 2.90×10⁻¹², respectively. The first growing mode indices in E01 and the late-time single-peak assessment in E05 agreed. Other preparation protocols need independent checks.

The following sensitivity test used the earlier initial fields. In E03, duplicate inputs for seeds 42, 43 and 44 were placed in reverse order within a batch. All 2403 frames of the three trajectories matched the original ordering element by element. Moving each nonzero real and imaginary component of the initial field to the next floating-point value toward positive infinity gave an initial relative difference of about 1.6×10⁻¹⁶. Between 297.5 and 325 ns, all three trajectories had exhibited differences above 10⁻⁶. At 2 µs, their region counts changed from 1, 3 and 7 to 6, 6 and 5. On the CPU the original inputs gave 5, 5 and 6. This experiment shows that changing the initial state alone can separate the final states. It cannot attribute every CPU–GPU difference to the same cause.

After switching to center-out draws, [repeating this comparison](../../examples/guide/en/chapters/cases/E03-lab.md) again gave elementwise equality on reversal. Moving the initial components by one floating-point spacing gave the first observed relative field differences above 10⁻⁶ at 287.5, 292.5 and 310 ns. The 2 µs counts changed from 6, 4 and 4 to 3, 4 and 3. For seed 43 the final relative field difference reached 1.400 even though both counts were four.

- First verify the actual backend, precision, completion status, step count, output times and initial complex field. After interruption, use only the verified prefix of the trajectory. If memory is tight, reduce the output volume or split the batch. Increasing the step size to avoid a memory limit changes the integration.
- Next check the implementation using seven-mode direct summation, a short reference run and step halving. Long nonlinear evolution can amplify tiny differences. When comparing backends, keep the raw complex-field error without shifting position or adjusting phase. Identical peak counts can coexist with different pulse positions, separations and phases.
- To study occurrence rates, use the same seed set, sweep history, observation window and counting rule. Check the step size, mode window and sample size before interpreting two distributions. A peak count from one seed carries no guarantee across devices. See [peak-region statistics](../../examples/guide/en/chapters/cases/E03.md) and [the operating map](../../examples/guide/en/chapters/cases/E04.md).

If a device is unavailable, a kernel is missing or the algorithm is incompatible, check the conditions above after the failure message. Source users can rerun `cuda-info`. For a portable build, first verify the ZIP and the full extracted directory. To use the CPU, select it explicitly and confirm the backend. The application preserves the integration algorithm and precision when rejecting unsupported inputs.
