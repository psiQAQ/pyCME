# Computing and replaying simulations on the GPU

[简体中文](../cuda.md) · **English**

When many seeds share the same sequence of integration steps, the solver can advance their fields in parallel. A single long sweep offers less parallelism because each step depends on the preceding one. Measure wall time for the same tasks on both backends and compare single-run latency and batch throughput separately.

## Getting started

For the [Windows portable build](windows.md), extract the `-gpu.zip` archive. On startup, check that **Simulation → Compute backend** shows **GPU · CUDA**. Choose **Examples → Seven-mode check**, then select **Run**. Expect 81 samples. Open **Examples → E03 Multi-seed statistics** and start with the two seeds of the quick lesson. Integration starts only after you choose a new directory and start the batch. You can select a backend separately in the batch window.

The current kernels target NVIDIA device 0 with compute capability 8.9. Earlier measurements used Windows 11 x64, an RTX 4070 Ti SUPER and driver 572.83. Other devices and the minimum driver version remain unverified. The optional package includes CuPy and the device kernels. The host supplies the graphics driver. The test host had the CUDA Toolkit installed. The isolation test removed the Toolkit from the search path. A separate test on a GPU machine without the Toolkit is still needed. The measurements below apply to the stated environment and do not establish distribution readiness of the v0.1.0 candidate.

| Workload | Backend |
|---|---|
| Seven-mode check, fixed-power sweep, E01, E03, E04, E05 | CPU or GPU. Use the same initial field, mode window, step size and output times |
| E02, direct summation, DOP853, off-center windows | CPU |
| Saving multiple complete trajectories or a tiered archive | CPU batch. Select the storage mode explicitly |
| Reading existing HDF5 files and analyzing observables | A CPU environment suffices |

### Mode windows and algorithms

The GPU uses `complex128`, fixed-step RK4 and either `fft` or `fft-split`, which separates the pumped mode. The pump must be at the center of the mode window. M in the table is the grid length used to de-alias the cubic term. Increasing M leaves the number of retained physical modes unchanged. Use the CPU for windows outside the table.

| N | 7 | 33 | 65 | 81 | 97 | 129 | 193 | 257 | 513 | 769 | 1025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M | 14 | 66 | 132 | 162 | 196 | 264 | 385 | 525 | 1029 | 1540 | 2058 |

From the SI parameters, NumPy constructs a common sequence of step lengths and the pump and detuning at each RK4 stage. Interval endpoints, sweep breakpoints and the remaining fraction of a final step follow the CPU rules. CuPy manages device arrays, the memory pool, streams and synchronization. Precompiled CUDA kernels evaluate mixed-radix FFTs, Kerr terms and RK4 updates on the device, advancing up to 16 steps per launch. The host synchronizes, checks progress and reads new samples at least once every 256 steps. Each trajectory uses one thread block. The standalone FFT benchmark uses cuFFT separately, so its timings cannot substitute for solver timings.

The memory estimate in the window covers computational arrays and output. Python, Qt, the display driver and runtime libraries consume additional memory. On this Windows host, the 1000 research runs in E03 were split into groups. The software estimated about 530 MiB, while the source process including statistical review reached a peak working set of about 979 MiB. Allow extra memory for the runtime and check available device memory.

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

The table reports measurements on one Windows 11 x64 host with an i5-13600KF, the GPU and driver above, Python 3.12.13, NumPy 2.5.5, SciPy 1.18.1 and CuPy 14.3.0. Each CPU process used 1 thread per numerical library. Each group ran in a fresh interpreter, CPU first and GPU second. After the first timing, each backend had one additional warm-up run. There were 3 warm timings, extended to at most 7 when the coefficient of variation exceeded 5%. Times are seconds of wall time for the entire batch, including the solve, return of outputs to the host and synchronization. GUI and file writes are excluded. The first timing includes initial pool dispatch or device initialization. Speedup divides the unrounded warm CPU median by the warm GPU median.

|Workload|CPU processes|CPU first / warm median (s)|GPU first / warm median (s)|Speedup (×)|Maximum full-field relative L₂ difference|
|---|---:|---:|---:|---:|---:|
|97 modes, 1 complete sweep|1|2.658 / 2.682|1.445 / 1.009|2.66|1.640×10⁻³|
|97 modes, 32 complete sweeps|4|24.306 / 23.088|1.693 / 1.270|18.18|9.776×10⁻³|
|513 modes, 1 short run|1|0.186 / 0.188|0.586 / 0.181|1.04|2.006×10⁻¹⁶|
|513 modes, 4 short runs|4|0.899 / 0.186|0.624 / 0.191|0.97|2.006×10⁻¹⁶|
|513 modes, 16 short runs|4|1.430 / 0.735|0.676 / 0.235|3.12|8.269×10⁻¹⁶|
|513 modes, 64 short runs|4|3.773 / 3.047|0.852 / 0.422|7.22|8.269×10⁻¹⁶|

- **Single and multi-seed sweeps.** The [fixed-power example](fixed-power.md) uses 97 modes, M=196, the standard FFT, a normalized step of 0.005, 32000 steps and 641 frames. Both backends used identical inputs with consecutive seeds starting at 42. Every output time contributed to the complex-field error, with the L₂ norm of the CPU field at that time as the denominator. All 32 trajectories agreed in final region count, yet all failed the 10⁻⁶ check over the full trajectory. Speedup alone cannot establish interchangeability.
- **Short batches.** The 513-mode test covers only the first 2.5 ns of the zero-detuning preparation in E03, with 180 mW, M=1029, a separate pump mode, a 2.5 ps step and 1000 steps. The comparison uses the initial and final frames. Seeds again start at 42. At 4 runs, the warm timing ranges overlap. Batches of 16 and 64 favor the GPU. These speedups cannot be extrapolated to a complete E03 sweep.
- **Small, independent FFTs.** For individual complex forward transforms at 33, 66, 257, 525, 1025 and 2058 points, the warm medians ranged from 2.84 to 13.65 µs in SciPy and 110.34 to 192.24 µs in CuPy with round-trip transfers. Each size had 10 batches, with 256 transforms per CPU batch and 128 round trips per GPU batch. Prefer the CPU when inputs and outputs both reside on the host. The full solver reuses device data within one thread block, avoiding uploads and downloads for each transform.

Run these benchmarks individually as needed in the source environment described above. Each command prints JSON with raw timings and errors. The `--modes` option uses a synthetic 32-step input and separately measures the FFT, Kerr term and right-hand side. It does not run the sweep example. The standalone FFT benchmark also needs cuFFT from the Toolkit.

```powershell
$env:PATH = "$env:CUDA_PATH\bin;$env:PATH"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --modes 257
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --batch 64
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --scan 32
```

## Interpreting the results

On the RTX 4070 Ti SUPER above, CPU and GPU runs used identical inputs and step sizes with double-precision RK4. The two [E01](../../examples/guide/en/chapters/cases/E01.md) presets ran for 400 and 10000 steps, respectively, and each of the six [E05](../../examples/guide/en/chapters/cases/E05.md) presets ran for 24000 steps. The maximum framewise relative L₂ differences of the complex field were 5.81×10⁻¹⁶ and 2.90×10⁻¹², respectively. The first growing mode indices in E01 and the late-time single-peak assessment in E05 agreed. Other preparation protocols need independent checks.

In E03, duplicate inputs for seeds 42, 43 and 44 were placed in reverse order within a batch. All 2403 frames of the three trajectories matched the original ordering element by element. Moving each nonzero real and imaginary component of the initial field to the next floating-point value toward positive infinity gave an initial relative difference of about 1.6×10⁻¹⁶. Between 297.5 and 325 ns, all three trajectories had exhibited differences above 10⁻⁶. At 2 µs, their region counts changed from 1, 3 and 7 to 6, 6 and 5. On the CPU the original inputs gave 5, 5 and 6. This experiment shows that changing the initial state alone can separate the final states. It cannot attribute every CPU–GPU difference to the same cause.

- First verify the actual backend, precision, completion status, step count, output times and initial complex field. After interruption, use only the verified prefix of the trajectory. If memory is tight, reduce the output volume or split the batch. Increasing the step size to avoid a memory limit changes the integration.
- Next check the implementation using seven-mode direct summation, a short reference run and step halving. Long nonlinear evolution can amplify tiny differences. When comparing backends, keep the raw complex-field error without shifting position or adjusting phase. Identical peak counts can coexist with different pulse positions, separations and phases.
- To study occurrence rates, use the same seed set, sweep history, observation window and counting rule. Check the step size, mode window and sample size before interpreting two distributions. A peak count from one seed carries no guarantee across devices. See [peak-region statistics](../../examples/guide/en/chapters/cases/E03.md) and [the operating map](../../examples/guide/en/chapters/cases/E04.md).

If a device is unavailable, a kernel is missing or the algorithm is incompatible, check the conditions above after the failure message. Source users can rerun `cuda-info`. For a portable build, first verify the ZIP and the full extracted directory. To use the CPU, select it explicitly and confirm the backend. The application preserves the integration algorithm and precision when rejecting unsupported inputs.
