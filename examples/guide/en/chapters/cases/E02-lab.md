## Test the prediction in pyCME

> E02 has two 101-mode presets. The original adaptive DOP853 run uses the CPU. Fixed-step RK4 runs on CPU or GPU with h = 0.005. Both use the same device, initialization, sweep and output times. Keep the [101-mode window](#gpuWindows) when comparing solvers.

[Integrated dispersion and sweeps](#model) · [ζ₀ and slow time](#units) · [Intracavity power and the through port](#observations)

<!-- open:From mode index to mean intensity · Substitute the parameters -->

Select the 101 modes $\mu=-50,\ldots,50$ and use $D_1/2\pi=35.2$ GHz, $D_2/2\pi=10$ kHz and $D_3/2\pi=-130$ Hz. Expand each cold-cavity frequency, then subtract $\omega_0+\mu D_1$. The program uses a table of integrated dispersion, counting the second-order term only once.

$$
\begin{aligned}D_{\rm int}&=\frac{D_2\mu^2}{2}+\frac{D_3\mu^3}{6}\\ \zeta_0&=2\Delta_0/\kappa,\qquad\langle|\psi|^2\rangle=\frac{2g_0}{\kappa}\sum_\mu |a_\mu|^2\end{aligned}
$$

Expanding $|\psi|^2$ gives $\sum_{j,k}u_j u_k^* e^{i(j-k)\theta}$. Integration over a round trip leaves only terms with $j=k$, each contributing $|u_j|^2$ to the average. If the localized pulses are sufficiently far apart and have similar shapes, we can approximate the mean intensity by adding the excess area of each pulse to the background, with the appropriate angular normalization.

$$
\langle|\psi|^2\rangle\simeq I_{\rm bg}+\frac{K}{2\pi}\int_{\text{one pulse}}(|\psi|^2-I_{\rm bg})\,d\theta
$$

In this approximation, losing a pulse usually removes one such contribution. The background, width and peak intensity also vary with detuning, so the steps have a slope. Return to the fast-time waveform to count the pulses.

The program weights each modal photon count by $\hbar\omega_\mu$, sums the energies and multiplies by the FSR to display mean circulating power in watts. When comparing with the paper, distinguish intracavity energy, normalized mean intensity and through-port power. Take a 100 mW pump at 193 THz, critical coupling and $Q=2\times10^8$. Then $\kappa/2\pi=965$ kHz. With $n_0=1.37$, $n_2=0.9\times10^{-20}$ m²/W and an effective mode volume of 5.6 × 10⁻¹³ m³, the expression $\hbar\omega_0^2cn_2/(n_0^2 V)$ gives $g_0\simeq3.981\times10^{-4}$ rad/s per photon.

<!-- close -->

<!-- lab:steps -->

### Follow one downward step in slow time

1. Select CPU and choose the E02 DOP853 preset under Examples. Run with seed 42. Number the sweep samples from j = 1, with $T=(j-1)/4$ and $\zeta_0=-10+45T/240$. Frame 721 corresponds to $T=180,\ \zeta_0=23.75$, or about 59.374 µs.
1. Drag the slow-time slider to frames 721, 769 and 817. Select “Compare readings” at each frame. The first two show five regions above half maximum as the mean intensity rises from 2.203 to 2.340. By frame 817 only four remain, and the intensity has dropped to 2.026. Switch the spectrum to dB and inspect how the modulation of the comb lines changes.
1. Change only the seed to 43. Run again and switch the table to the new seed. Compare the counts at the same detuning and record which steps persist and which change position. Finally, restore the literature preset.

### Do the steps persist when you change solvers at fixed initial field?

Select E02 RK4 and keep seed 42. Run 50,000 steps to obtain 1,001 frames. If you have the GPU build, change only the backend and repeat. Inspect frames 865, 913 and 961. Read the mean circulating power first, then count isolated pulses around the ring in the same frame. These dimensionless mean intensities come from the runs plotted above.

| Solver | Frame 865 | Frame 913 | Frame 961 | Regions above half maximum |
| --- | ---: | ---: | ---: | --- |
| CPU RK4 | 2.143 | 1.716 | 0.628 | 4 → 3 → 1 |
| GPU RK4 | 1.635 | 1.716 | 0.629 | 3 → 3 → 1 |

<!-- lab:stepZoom -->

In the first interval the CPU trajectory loses a peak. The GPU trajectory keeps three peaks as the combined contribution of background and pulses grows. In the second interval both lose two peaks and the mean circulating power falls from about 58.8 W to 21.5 W. The endpoints are 12 slow-time units apart. They cannot tell us whether two pulses disappeared simultaneously. Inspect frames 933 and 934. Both runs go from three regions to two. At frame 938 both still have two. The first frame showing one region is 942 on the CPU and 944 on the GPU. These are sample indices at a threshold crossing, with finite time resolution.

A high background can merge regions above half maximum. A tall peak can hide weaker neighbors under the threshold. Check the shape and adjacent frames before interpreting a count. Counts alone cannot establish soliton stability. The question is whether downward steps tend to accompany a loss of localized pulses under similar background and pulse shapes.

### How can through power rise during a downward step?

In engineering units, keep a fast-time waveform and select instantaneous power. Set the other two panels to “Cavity power” and “Through power”, both with “Total and comb”. The readings below use double-precision RK4 on an RTX 4070 Ti SUPER with CuPy 14.3.0, 101 modes, seed 42, h = 0.005 and 1024 samples per round trip. Frames start at 1. The first four power columns come from slow-time traces. The peak comes from the fast-time waveform at that frame.

| Frame | Cavity total / W | Cavity comb / W | Through total / mW | Through comb / mW | Peak / W | Regions |
|---:|---:|---:|---:|---:|---:|---:|
| 913 | 58.834 | 55.633 | 94.911 | 4.791 | 1794.7 | 3 |
| 934 | 47.251 | 45.001 | 95.375 | 3.876 | 1813.6 | 2 |
| 961 | 21.555 | 20.382 | 98.127 | 1.755 | 1882.6 | 1 |

From frame 913 to 961 mean circulating power falls while the remaining pulse grows slightly taller. Through-port comb power also falls. Subtracting it from the through total shows that the residual pump grows from 90.12 mW to 96.37 mW, more than offsetting the comb loss. Interference between the transmitted pump and the leaking cavity field matters for the total. The through-port readings use the [reference frequency approximation](../04.md).

CPU RK4 on the same machine gave the same region counts at these three frames. Through totals were 94.916, 94.827 and 98.117 mW, with a dip at the middle frame. Relative to the CPU, the framewise relative L₂ difference of the complex fields peaked at 1.55 at frame 791 without phase or position alignment, exceeding 10⁻⁶. This power breakdown describes a single run. It cannot establish a universal direction for steps in transmission.

### How can we check the association between steps and pulse loss?

Consider 32 sweeps with seeds 42 through 73. Before counting peaks, take five frames ending at each of T = 120, 132, …, 240. Compare two adjacent windows only if the range of mean intensity in each is at most 5% of its median. Flag a drop when the second median is at least 10% lower. Then count connected regions above half the highest intensity around the ring using 1,024 angular samples. A count is readable only when constant over all five frames within each window. The ten intervals of one trajectory are correlated.

| Solver | Drops | Of these, count unresolved | Fewer regions / readable drops | Fewer regions / other readable intervals |
| --- | ---: | ---: | ---: | ---: |
| CPU DOP853 | 128 | 0 | 128/128 | 16/152 |
| CPU RK4 | 130 | 2 | 128/128 | 17/152 |
| GPU RK4 | 129 | 4 | 125/125 | 10/151 |

For each solver, 32/32 trajectories had at least one flagged drop with fewer regions. A pulse can also disappear with a smaller change in mean intensity. The intervals are dependent and these fractions cannot estimate an experimental soliton capture probability. At the same step size, extending the window to 129 modes with the same initial field on common modes gave 51 flagged drops on GPU RK4, far fewer than at 101 modes. The numbers of steps and individual pulses remain unsuitable for quantitative prediction.

**How many watts does one region contribute?** Group the readable drops in the GPU RK4 runs by sweep interval and change in count. From T = 228 to 240, the median drop in circulating power was 18.1 W for one fewer region (7 events) and 37.2 W for two fewer regions (8 events). From T = 192 to 204, one fewer region corresponded to a median of only 11.2 W (7 events). Circulating power is the intracavity energy times the FSR. Distinguish it from the 100 mW incident power and the through-port reading. The pulse energy and continuous background both change with detuning. Read each step alongside the waveform and the sweep coordinate.

<!-- open:Does the result persist for smaller steps or more physical modes? -->

On the GPU at 101 modes, halve h from 0.01 to 0.000625. Of 32 trajectories per step, 32, 32, 32, 31 and 32 respectively showed at least one flagged drop with fewer regions. At h = 0.00125, the sole flagged drop for seed 65 was between T = 156 and 168. The count in the first window varied between 14 and 15, leaving the interval unresolved.

Next fix h at 0.00125 and repeat the entire sweep. Preserve each seed's field on the common modes and initialize added modes at zero. Each group contains 32 GPU trajectories with 1,024 angular samples per round trip for counting.

| Modes | 101 | 129 | 193 | 257 | 513 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flagged intervals | 113 | 57 | 2 | 0 | 18 |
| Unresolved counts within these drops | 4 | 0 | 0 | 0 | 1 |
| Trajectories with a drop and fewer regions | 31 | 27 | 2 | 0 | 12 |

At 257 modes no drop met the criteria, so the conditional fraction cannot be estimated. The 513-mode window includes distant modes where the extrapolated quadratic and cubic terms in the preset's integrated dispersion cancel again near positive mode 231. This extrapolation needs independent device data. The comparison alone cannot isolate a single cause.

A **restart experiment** helps separate capture history from later dynamics. Take the three-peak field at frame 913 for seed 42 from CPU RK4 at 101 modes and h = 0.005. Pad that field with zeros to each window and continue the same ramp and hold until T = 250. Both CPU DOP853 and GPU RK4 (h = 0.000625) gave 1, 2, 0, 0 and 0 final regions respectively. Suddenly allowing new modes to evolve changes the preparation history compared with a wider window from the outset. Both controls limit the qualitative association to the stated model and measurement protocol. The occurrence of individual steps has yet to converge with mode count.

<!-- close -->

<!-- open:Choosing a step size and backend -->

Keep the initial field, output times and 101-mode window fixed. Time from prepared input to retrieval of all complex fields, excluding plotting and file output. On one i5-13600KF thread and an RTX 4070 Ti SUPER, warm medians for seed 42 were 4.21, 5.74 and 1.92 seconds for CPU DOP853, CPU RK4 and GPU RK4. For 32 seeds in the source benchmark, four CPU workers or one GPU batch took 35.24, 47.77 and 2.28 seconds respectively.

For the first 41 frames (T ≤ 10), the reference was CPU DOP853 with relative tolerance 10⁻¹³ and absolute tolerance 10⁻¹⁵. Halving the normalized step from 0.01 down to 0.000625 reduced the early maximum relative field error by about a factor of 16 each time. At h = 0.005, the error was 3.04×10⁻⁷ for the whole field and 1.81×10⁻⁵ for the sidebands alone. For weak early sidebands, try h = 0.00125 and refine again. The sideband error there was 7.06×10⁻⁸.

Over the full nonlinear sweep the maximum relative CPU–GPU field difference exceeded 10⁻⁶ at all five step sizes. At the default step 30/32 final counts agreed, yet every full-field comparison failed. The qualitative conclusion concerns the association between observables. See [numerical sensitivity](#sensitivity).

<!-- close -->

<!-- open:Convert normalized intensity to watts -->

The reference round-trip time is $T_R=2\pi/D_1$. The equivalent mean circulating power is $E/T_R$, where $E=\sum_\mu\hbar\omega_\mu|a_\mu|^2$ weights each mode by its cold-cavity photon energy. If we approximate all photon energies by $\hbar\omega_0$, multiply the normalized mean intensity by $\hbar\omega_0\kappa/(2g_0T_R)\simeq34.28$ W. The through-port amplitude is $s_\mu=\delta_{\mu0}s_{\rm in}-\sqrt{\kappa_{\rm ex}}\,a_\mu$. At the pump, first subtract the fields coherently. The squared modulus gives the photon flux, which we multiply by the corresponding photon energy to obtain power. The subscript $\mu$ is the mode index.

<!-- close -->

<!-- open:Which conditions were supplied for this calculation? -->

Sweep linearly from $\zeta_0=-10$ to 35, stop at $T=240$ and hold until 250. Draw initial amplitudes from a circular complex Gaussian distribution with a mean of half a photon per mode. Approximate the cold-cavity center by the nominal pump frequency. Keep the input power in watts fixed and use the instantaneous pump frequency to convert it to photon flux. DOP853 uses a relative tolerance of 10⁻⁹ and an absolute tolerance of 10⁻¹⁰. The paper did not specify the complete schedule or the array of random initial fields.

Tightening only the relative tolerance to 10⁻¹⁰ changes the count in frame 721 from five to six. Expanding only the mode window to 151 modes and setting the added modes to zero initially changes the final count from one to five. The relationship between steps and pulse loss is a qualitative comparison here. The count at each frame has not converged. The five pulse positions from the separate 501-mode calculation do not serve as targets for this experiment.

<!-- close -->

Source material comes from Herr et al., [Nature Photonics 8, 145 (2014)](https://doi.org/10.1038/nphoton.2013.343), Methods and the blue trace in Fig. 3. The orange reverse sweep and thermal drift lie outside the scope of this experiment.
