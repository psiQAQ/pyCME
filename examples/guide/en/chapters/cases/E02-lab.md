## E02.3 Synchronise the waveform, spectrum, energy and transmitted power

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

Start with CPU DOP853 and seed 42. Choose a row by its frame number or the slider. The timeline, waveform and spectrum should all move to that frame. Switch to the next preset and compare only frame numbers available in both runs.

<!-- routes:E02.3 -->

<!-- lab:steps -->

### Follow one downward step in slow time

1. Open the DOP853 preset under “Examples → E02”. Check that the new tab uses the CPU. Run with seed 42. Number the sweep samples from j = 1, with $T=(j-1)/4$ and $\zeta_0=-10+45T/240$. Frame 721 corresponds to $T=180,\ \zeta_0=23.75$, or about 59.374 µs.
1. Move the slow-time slider to frames 721, 769 and 817. Select “Examples → Compare readings” at each frame. The first two show six regions above half maximum as the mean intensity rises from 2.613 to 2.795. By frame 817 only five remain and the intensity has dropped to 2.496. Use the fixed dB reference and inspect the modulation of the comb lines.
1. Change only the seed to 43. Run again and switch the table to the new seed. Compare the counts at the same detuning and record which steps persist and which change position. Finally, restore the literature preset.

For frames 865, 913 and 961 the values of $T$ are 216, 228 and 240, while $\zeta_0$ is 30.5, 32.75 and 35. Circulating power is $E/T_R$, so 1 pJ times 35.2 GHz gives 0.0352 W. Frame 913 of DOP853 with seed 42 stores 1132.07863102 pJ, giving 39.849168 W for that one frame. The five-frame median ending there is 39.766153 W, used below for interval comparisons.

| Run | 865, W / regions | 913, W / regions | 961, W / regions | 1001, W / regions |
|---|---|---|---|---|
| CPU DOP853, 42 | 37.858662 / 2 | 39.849168 / 2 | 41.826180 / 2 | 21.542083 / 1 |
| CPU DOP853, 43 | 55.636346 / 3 | 39.849901 / 2 | 41.828352 / 2 | 21.543187 / 1 |
| CPU RK4, 42 | 73.232852 / 4 | 39.814788 / 2 | 21.521556 / 1 | 21.541792 / 1 |
| GPU RK4, 42 | 55.626425 / 3 | 39.852972 / 2 | 41.828352 / 2 | 21.543191 / 1 |

### Do the steps persist when you change solvers at fixed initial field?

Open the RK4 preset under “Examples → E02”. Select the CPU and keep seed 42. Run 50,000 steps to obtain 1,001 frames. If you have the GPU build, change only the backend and repeat. Inspect frames 865, 913 and 961. Play backward from 961 toward 913. Pause near frame 934 and use the arrow keys on the slider to step through the transition. Read the mean circulating power first, then count isolated pulses around the ring in the same frame. These dimensionless mean intensities come from the runs plotted above.

| Solver | Frame 865 | Frame 913 | Frame 961 | Regions above half maximum |
| --- | ---: | ---: | ---: | --- |
| CPU RK4 | 2.136 | 1.161 | 0.628 | 4 → 2 → 1 |
| GPU RK4 | 1.623 | 1.163 | 1.220 | 3 → 2 → 2 |

<!-- lab:stepZoom -->

Between frames 865 and 913 the CPU trajectory loses two regions and the GPU trajectory loses one. Both now have two regions and about 39.8 W of mean circulating power. Move the slider above one frame at a time. At frame 941 the CPU count falls to one. The GPU still has two at frame 961 when the sweep stops. Both end with one at frame 1001. Comparing only the end states would hide this difference. The output interval limits the time resolution of threshold crossings.

A high background can merge regions above half maximum. A tall peak can hide weaker neighbors under the threshold. Check the shape and adjacent frames before interpreting a count. Counts alone cannot establish soliton stability. The question is whether downward steps tend to accompany a loss of localized pulses under similar background and pulse shapes.

### How can through power rise during a downward step?

In engineering units, keep a fast-time waveform and select instantaneous power. Set the other two panels to “Cavity power” and “Through power”, both with “Total and comb”. The readings below use double-precision RK4 on an RTX 4070 Ti SUPER with CuPy 14.3.0, 101 modes, seed 42, h = 0.005 and 1024 samples per round trip. Frames start at 1. The first four power columns come from slow-time traces. The peak comes from the fast-time waveform at that frame.

| Frame | Cavity total / W | Cavity comb / W | Through total / mW | Through comb / mW | Peak / W | Regions |
|---:|---:|---:|---:|---:|---:|---:|
| 865 | 55.626 | 52.826 | 95.201 | 4.550 | 1689.0 | 3 |
| 913 | 39.853 | 38.054 | 96.554 | 3.277 | 1791.0 | 2 |
| 961 | 41.828 | 39.745 | 96.384 | 3.423 | 1894.4 | 2 |
| 1001 | 21.543 | 20.399 | 98.136 | 1.757 | 1893.4 | 1 |

From frame 865 to 913 the mean circulating power falls while the surviving pulses reach a higher peak. Through-port comb power falls by about 1.27 mW. Subtract the comb power from the total output. The residual pump increases from 90.65 to 93.28 mW, more than compensating for that loss. Total output depends on the coherent sum of the incident pump and the leaking cavity field. The through-port readings use the [reference-frequency approximation](../17.md).

From frame 913 to 961, both regions persist on the GPU, circulating power recovers and total transmission falls slightly. On CPU RK4 the count falls from two to one and total transmission rises from 96.396 to 98.165 mW. With the CPU as reference and no phase or position alignment, the framewise relative field L₂ difference reaches 1.70 at frame 948, above 10⁻⁶. Interpret the output together with detuning, pulse state and interference.

<!-- open:Convert normalized intensity to watts -->

The reference round-trip time is $T_R=2\pi/D_1$. The equivalent mean circulating power is $E/T_R$, where $E=\sum_\mu\hbar\omega_\mu|a_\mu|^2$ weights each mode by its cold-cavity photon energy. If we approximate all photon energies by $\hbar\omega_0$, multiply the normalized mean intensity by $\hbar\omega_0\kappa/(2g_0T_R)\simeq34.28$ W. The through-port amplitude is $s_\mu=\delta_{\mu0}s_{\rm in}-\sqrt{\kappa_{\rm ex}}\,a_\mu$. At the pump, first subtract the fields coherently. The squared modulus gives the photon flux, which we multiply by the corresponding photon energy to obtain power. The subscript $\mu$ is the mode index.

<!-- close -->

## E02.4 Change the solver, step and physical window independently

### How can we check the association between steps and pulse loss?

Consider 32 sweeps with seeds 42 through 73. Before counting peaks, take five frames ending at each of T = 120, 132, …, 240. Compare two adjacent windows only if the range of mean intensity in each is at most 5% of its median. Flag a drop when the second median is at least 10% lower. Then count connected regions above half the highest intensity around the ring using 1,024 angular samples. A count is readable only when constant over all five frames within each window. The ten intervals of one trajectory are correlated.

| Solver | Drops | Of these, count unresolved | Fewer regions / readable drops | Fewer regions / other readable intervals |
| --- | ---: | ---: | ---: | ---: |
| CPU DOP853 | 121 | 3 | 118/118 | 13/142 |
| CPU RK4 | 124 | 1 | 123/123 | 18/155 |
| GPU RK4 | 133 | 1 | 132/132 | 17/148 |

The flatness test excluded 54, 40 and 38 intervals on CPU DOP853, CPU RK4 and GPU RK4 respectively. A further 3, 1 and 1 counts were unresolved among smaller changes. For each solver all 32 trajectories showed at least one flagged drop with fewer regions. Smaller changes can also accompany pulse loss. The intervals are dependent. These fractions cannot estimate an experimental capture probability.

**How many watts correspond to one fewer region?** Group the resolved GPU RK4 drops by time and number of regions lost. Between T = 228 and 240 the 11 drops that lost one region had a median circulating power decrease of 18.1 W. Three that lost two had a median of 37.2 W. Between T = 192 and 204 the median for 12 single-region losses was only 12.0 W. Here circulating power is stored energy times FSR. The incident 100 mW and the through-port readings describe different quantities. Pulse energy and background vary with detuning, so check the waveform and horizontal axis as well.

<!-- open:Does the result persist for smaller steps or more physical modes? -->

The five-step comparison below used the older PCG64 samples assigned in increasing mode order. On the GPU at 101 modes, halve h from 0.01 to 0.000625. Of 32 trajectories per step, 32, 32, 32, 31 and 32 respectively showed at least one flagged drop with fewer regions. At h = 0.00125, the sole flagged drop for seed 65 was between T = 156 and 168. The count in the first window varied between 14 and 15, leaving the interval unresolved.

Now use the current center-out PCG64 assignment. At fixed h = 0.00125, restart each sweep from the beginning. Keep each seed’s common modes identical and initialize the added modes to zero. Each group again has 32 GPU trajectories with 1,024 angular points per round trip for counting. The case tab fixes the window at 101 modes. The wider runs use a separate script.

| Modes | 101 | 129 | 193 | 257 | 513 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Total flagged intervals | 130 | 65 | 0 | 0 | 21 |
| Readable with fewer regions | 127 | 64 | 0 | 0 | 19 |
| Unresolved counts within these drops | 3 | 1 | 0 | 0 | 2 |
| Trajectories with a drop and fewer regions | 32 | 31 | 0 | 0 | 15 |

Each mode window starts with $32\times10=320$ candidate intervals. Of the 130 flagged drops at 101 modes, 127 have readable counts with fewer regions and three have unresolved counts. The final row returns to 32 trajectories. Ten intervals on one path are not ten independent starts.

At 193 and 257 modes no drop met the criteria, so the conditional fraction cannot be estimated. The 513-mode window includes distant modes where the extrapolated quadratic and cubic terms in the preset's integrated dispersion cancel again near positive mode 231. This extrapolation needs independent device data. The comparison alone cannot isolate a single cause.

The following test used the older sampling order. A **restart experiment** helps separate capture history from later dynamics. Take the three-peak field at frame 913 for seed 42 from CPU RK4 at 101 modes and h = 0.005. Pad that field with zeros to each window and continue the same ramp and hold until T = 250. Both CPU DOP853 and GPU RK4 (h = 0.000625) gave 1, 2, 0, 0 and 0 final regions respectively. Suddenly allowing new modes to evolve changes the preparation history compared with a wider window from the outset. Both controls limit the qualitative association to the stated model and measurement protocol. The occurrence of individual steps has yet to converge with mode count.

<!-- close -->

<!-- open:Choosing a step size and backend -->

The following timings used the older sampling order. Keep the initial field, output times and 101-mode window fixed. Time from prepared input to retrieval of all complex fields, excluding plotting and file output. On one i5-13600KF thread and an RTX 4070 Ti SUPER, warm medians for seed 42 were 4.21, 5.74 and 1.92 seconds for CPU DOP853, CPU RK4 and GPU RK4. For 32 seeds in the source benchmark, four CPU workers or one GPU batch took 35.24, 47.77 and 2.28 seconds respectively.

For seed 42 with the current center-out assignment, compare the first 41 frames (T ≤ 10) with CPU DOP853 at relative tolerance 10⁻¹³ and absolute tolerance 10⁻¹⁵. At h = 0.01, 0.005 and 0.0025, the maximum relative field errors for RK4 on both CPU and GPU are 4.90 × 10⁻⁶, 3.04 × 10⁻⁷ and 1.90 × 10⁻⁸ respectively. Each halving reduces the error by about a factor of 16. To study weak sidebands, also check them separately with the pump excluded.

Over the full sweep at h = 0.005, all 32 CPU/GPU pairs from seeds 42–73 have matching final region counts. None passes the 10⁻⁶ maximum relative field test. For the older initial fields, 30/32 counts matched and all field comparisons also failed. The qualitative conclusion concerns only the measured association. See [numerical sensitivity](#sensitivity).

<!-- close -->

Source material comes from Herr et al., [Nature Photonics 8, 145 (2014)](https://doi.org/10.1038/nphoton.2013.343), Methods and the blue trace in Fig. 3. The orange reverse sweep and thermal drift lie outside the scope of this experiment.
