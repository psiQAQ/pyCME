# A fixed-power sweep and a localized pulse after the sweep

[简体中文](../fixed-power.md) · **English**

The [project file](../../examples/fixed_power.json) defines a synthetic case you can replay. Its single-pump Kerr coupled-mode equations (CME) include second-order dispersion and loss. The input power stays constant throughout the sweep. The model starts without an imposed pulse and includes no continuous noise injection or thermal feedback. The aim is to follow one trajectory from a specified initial field.

## Run the sweep and inspect the output

Open the desktop application in the [project environment](../../README.md) and choose **Examples → Fixed-power sweep**. Alternatively, run the following commands from the repository root to open the case or save the full trajectory, respectively. Choose new output paths because pyCME protects existing files.

```powershell
uv run --no-sync python -m pycme gui examples/fixed_power.json
uv run --no-sync python -m pycme run examples/fixed_power.json --output scan.h5 --csv last.csv
```

1. Check that the seed is 42 and select **Run**. The completed run should contain 641 samples and 32000 RK4 steps.
2. Click **First frame**, play and pause, or drag the slider. Use **Every frame** to see all saved samples. The sweep stops at sample 241, about 95.49 ns into the run. Keep moving forward to see how much the mean circulating power still changes during the hold. Samples 577 through 641 cover the final interval of about 25.46 ns used here.
3. Inspect the spectrum, power plateau, main peak and width in fast time. In **File → Export**, choose **Current spectrum CSV** for the selected frame or **Result HDF5** for the entire computed field history.
4. Edit times and detunings in the pump table. In this example row two stops the sweep and the last row sets its duration. In Integration and sampling, check the step and output counts. One sample is taken every 50 steps. Moving the last node changes the number of frames while the interval stays fixed. Reopen the example to restore the inputs.

The statistics below the plots include every stored sample from the instant the sweep stops. The peak-to-peak range is the maximum minus the minimum over that interval. Here, the 401 samples in the hold have between 1 and 5 connected regions above half maximum. All 234 consecutive samples from sample 408 (about 161.94 ns) onward have a single region. The energy and pulse shape continue to evolve, so we also measure fluctuations over the final 65 samples. pyCME reports the region count without automatically labeling the regions as solitons.

Use physical units and the time axis. Set the left and right axes of the first power plot to **Cavity · total** and **Cavity · unpumped**. Use **Port · total** and **Port · unpumped** on the second. The following CPU readings exclude the pumped mode in the comb columns.

| Sample | Cavity total / W | Cavity comb / W | Through total / mW | Through comb / mW |
|---:|---:|---:|---:|---:|
| 241 | 2.92206 | 0.55107 | 4.88753 | 3.46246 |
| 641 | 0.87505 | 0.48777 | 18.66975 | 3.06473 |

From the end of the sweep to the last sample, mean circulating power falls sharply while comb power also falls slightly. The pump mode accounts for most of the change. At the through port, the incident and leaking fields interfere and the total output rises. Divide the final 0.87505 W by 100 GHz to recover about 8.7505 pJ. Switching the fast-time waveform to instantaneous power gives a peak of about 8.8323 W on the default 1024-point grid. The calculation below uses a finer grid for the peak and half-maximum width.

## Inputs for reproducing the run

| Quantity | Value |
|---|---|
| Retained modes | μ from −48 to 48, a total of 97 modes |
| Cold-cavity center frequency, reference spacing and second-order dispersion, each divided by 2π | 193.5 THz, 100 GHz, 24 MHz |
| κ₀/(2π), κₑₓ/(2π), g₀/(2π) | Each loss rate is 100 MHz. The single-photon frequency shift is 1 Hz |
| Continuous-wave power and additional phase | 24.16785585 mW, 0 rad |
| Detuning Δ₀/(2π) | A linear ramp from −200 MHz to +310 MHz, then a hold until 254.648 ns |
| Timing | T = κt/2. Sweep from 0 to 60 and hold from 60 to 160. Output spacing ΔT = 0.25. Step size ΔT = 0.005, about 7.958 ps |
| Initial perturbation | Only μ = −32…32, PCG64, seed 42. Starting at 0 and continuing with +1, −1, +2, −2 and so on, draw two independent standard normal variates x and y per mode. Set the field to 0.01(x + iy)/√2 in units of √photon. All other modes start at zero |

The [generation script](../../examples/fixed_power.py) sets the power so that the squared magnitude of the normalized drive is 3 at zero detuning. The calculation uses the actual pump photon energy during the sweep, as described in the [physical definitions](theory.md). Both the project and the results store the initial complex field. The perturbation amplitude is a root-mean-square value. Changing it at fixed seed simply rescales the perturbation. Changing the seed gives a different trajectory.

## Interpreting the result

Compare the energy, spectrum and evolution of the pulse together, as in [the sweep study by Herr et al., Fig. 3](https://arxiv.org/pdf/1211.0733#page=9). We chose the device and timing independently of the device and figures in that paper. An energy step or a single peak alone cannot establish the presence of a soliton.

On a Windows CPU with Python 3.12.13, NumPy 2.5.5 and SciPy 1.18.1, the 97-mode baseline showed one half-height region in each of the final 65 samples. With 8192 fast-time points, the final main peak had a full width at half maximum of about 517.17 fs, an equivalent circulating peak power of about 8.8324 W and an intracavity energy of about 8.7505 pJ. The peak-to-peak energy range was about 2.95×10⁻²³ J over that interval. Direct summation at the final state gave a field-derivative norm of about 1.36×10⁻¹⁴ after division by (κ/2)‖a‖₂. Together these observations support a nearly stationary single pulse in the discrete model over the observation window. How stability varies with the seed remains open.

Run the following commands to repeat the time-step and mode-window comparisons and to measure CPU cost separately.

```powershell
uv run --no-sync python -m benchmarks.scan
uv run --no-sync python -m benchmarks.cpu
```

| Difference between runs | Maximum relative L2 over the trajectory | Final relative L2 |
|---|---:|---:|
| 97 modes, halving the step from ΔT = 0.005 | 1.37×10⁻⁵ | 1.65×10⁻⁶ |
| 65 and 129 modes, ΔT = 0.0025 | 1.54×10⁻² | 4.73×10⁻⁴ |
| 97 and 129 modes, ΔT = 0.0025 | 2.03×10⁻³ | 1.62×10⁻⁴ |

The comparison retains complex phase and uses the L2 norm of the finer solution on the common modes as the denominator. The pulse positions are left unaligned. All six runs start with the same nonzero coefficients. Wider windows add zeros at both ends. The final states agree more closely than the trajectories during formation, so small differences during formation need separate evaluation. These values apply only to this choice of parameters, algorithms and initial state.

With identical inputs, 97 modes and a step of 0.005, RK4 on an RTX 4070 Ti SUPER differed from the CPU by a maximum relative field norm of 0.001994 and by 0.00001873 at the last frame. Both runs have five regions at the sweep stop and one at the end. The field difference still exceeds 10⁻⁶. Compare the actual initial fields. A seed alone does not specify them.

Converting to normalized inputs evaluates X at the laser frequency of each explicit power node. There is only one here. Detuning goes from −2 to 3.1. In the device run, P stays fixed and X rises by about 2.636 ppm. The normalized run holds X fixed. On the GPU the maximum relative field difference reached 0.000684. Both had one region at the last frame. This comparison alone cannot establish equivalent capture distributions.
