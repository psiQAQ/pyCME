## E09.2 Check the period with a steady control, finer grids, peak height, nonpump power and the slow-time spectrum

### Measure one cycle

Under “Examples → E09”, open “Yu · Published normalized inputs” and press `F5`. Pause the replay after $T=20$. Over several rises and falls in peak intensity, does the ring always have just one region above half maximum? Read the slow-time interval between two adjacent maxima, then average the intervals over the second half of the run.

<!-- routes:E09.2 -->

<!-- open:How long did the earlier experiments take? -->

These timings came from the earlier batch implementation. The downloadable scripts run one simulation at a time. Compare their CSV files with the tables by matching the preparation and grid first.

Local measurements on Windows 11 with an i5-13600KF and an RTX 40 series GPU. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

| Input | Modes | Runs | Backend | First, s | Warm, s |
|---|---:|---:|---|---:|---:|
| Yu, printed inputs | 257 | 1 | CPU ×1 | 3.13 | 3.12 |
| Yu, printed inputs | 257 | 1 | CUDA | 3.03 | 2.60 |

<!-- close -->

Offline, select Yu in the figure. Choose the peak, then the nonpump intensity, and compare the separation of successive maxima in units of $T$ in the lower plot. Move the cursor to match the waveform and comb spectrum at one instant. For playback the waveform displays only 256 angular samples. The peak readout uses the full grid, so the highest plotted point can differ slightly.

<!-- lab:breathing -->

The replay covers $37\le T\le40$. The peak trace has maxima near 38.30 and 39.64, the nonpump trace near 38.34 and 39.68. Subtraction gives 1.34 for both pairs. The maxima occur at different times. Equal periods allow a phase lag. A longer record is needed to test whether the oscillation persists.

Applying the three-point interpolation below to this short replay with spacing 0.02 gives about 38.29814 and 39.63664, separated by about 1.33851. The table uses a longer window with spacing 0.01 and averages several periods. Both support 1.34. The replay alone cannot reproduce every decimal in the table.

Hold $X=8.7$ and $\Delta=4.5$ fixed. Run double-precision RK4 with 257 modes and a step of 0.00125 to $T=40$, saving a frame every 0.01. The independent CPU check below uses a parabola through each slow-time maximum and its two neighbours over $20\le T\le40$. Each of the first two rows gives 15 peaks, hence 14 complete intervals.

Read the nonpump power in row one. Add `--full` to the [Yu script](#script-E09-study-yu) to check row two with 321 modes (`yufine`). The default includes `yu`, `yusi` and `yustable` for rows one, three and four, each with 257 modes.

| Preparation and calculation | Peak intensity period | Nonpump intensity period | Nonpump range divided by mean |
|---|---:|---:|---:|
| Published normalized inputs, 257 modes | 1.338615 | 1.338616 | 0.518 |
| 321 modes, half the step | 1.338615 | 1.338616 | 0.518 |
| Converted device parameters, 257 modes | 1.332990 | 1.333008 | 0.423 |
| Steady control, Δ = 8 | Grid artefact | Undetected | About 10⁻⁹ |

The first two periods round to 1.34 at the precision of the paper. How well do the complex amplitudes agree? In a separate window check at a common step of 0.00125, subtract the fields at each sampling time and divide the norm of the difference on the shared modes by the norm of the entire wider field. The maximum relative difference from 193 to 257 modes was $5.41\times10^{-5}$, above $10^{-6}$. From 257 to 321 modes it fell to $7.32\times10^{-8}$.

1. Compare “Yu · Converted device parameters” with the printed values. The peak period changes from 1.338615 to 1.332990. At the paper’s precision this is 1.33, outside the interval $[1.335,1.345)$ that rounds to 1.34. The relative nonpump variation falls from 0.518 to 0.423. Both drive and dispersion changed. The difference cannot be assigned to one coefficient, and the unrounded inputs used by the authors remain unknown.
2. Open “Yu · Steady control at Δ = 8”. Reconstruct the same field with 4096, 8192 and 16384 points per round trip. The apparent periods of the largest grid sample are about 0.2545, 0.1272 and 0.0636. With the finest grid, three-point interpolation around the spatial peak reduces the relative range of its height from $5.90\times10^{-6}$ to $1.13\times10^{-9}$. This control starts from an independently prepared pulse. Figure 4 of the paper used a detuning ramp to prepare the field.

Why can translation mimic breathing? At nearly constant angular speed $v=d\theta/dT$ on a ring of $M$ equally spaced samples, the alignment of the peak with the nearest sample repeats every $2\pi/M$ in angle. The apparent period should be $2\pi/(M|v|)$. Doubling $M$ indeed halves the period in the control. The computed complex field is unchanged.

<!-- open:From three samples around a peak to a period and a spectral check -->

Write $h_s$ for the slow-time sampling interval. Near $T_i$ approximate either intensity trace by $y(x)=a x^2+b_1x+c$ with $x=T-T_i$. Denote the values at $-h_s,0,h_s$ by $y_-,y_0,y_+$. Add and subtract the equations to eliminate the constant, then set the derivative to zero.

$$
\begin{aligned}
2a h_s^2 &=y_-+y_+-2y_0,\qquad 2b_1 h_s=y_+-y_-,\\
T_i^*&=T_i-\frac{b_1}{2a}
=T_i+\frac{h_s}{2}\frac{y_--y_+}{y_-+y_+-2y_0},\\
P_T&=\frac{1}{K-1}\sum_{i=1}^{K-1}(T^*_{i+1}-T^*_i)
=\frac{T^*_K-T^*_1}{K-1}.
\end{aligned}
$$

Use only well-defined local maxima with $a<0$. Here $K$ counts the selected peaks and $P_T$ is the normalized period. Equal neighbouring heights give zero correction. Subtract the mean power, apply a Hann window and take a discrete Fourier transform in cycles per unit of $T$. With $2001$ samples and $h_s=0.01$, the bin spacing is $1/(2001h_s)\simeq0.04998$. The expected fundamental $1/1.338616\simeq0.74704$ is near the 15th positive bin. If the tallest line is near twice or three times this frequency, check for alternating maxima.

Within a completed constant-drive segment, the program requires at least 3 complete cycles and at least 8 sampling intervals per cycle. It also checks signal strength, decay and irregularity. The two accepted periods must have a larger-to-smaller ratio within 5% of 1, 2 or 3 for a common period to be reported. A weak signal leaves a gap. Counting even grid jitter as a cycle would defeat the purpose of the steady control.

<!-- close -->

**Change the detector.** For the simulations in Fig. 4, three fields reached during a sweep are held separately before analysing the RF spectrum of output power. Find the discrete peaks away from zero in the middle trace marked 3. Compare the other two states for broadband variation or a resolved period. Read the blue cavity line on the right axis. It is not a further power spectrum on the left. The preparation includes noise and a sweep. The fixed-input calculation above tested one period. [@sol-yu]

<!-- paper:yu-2017-fig4 -->

## E09.3 Measure the slope at fixed drive in the Lucas scans and check the turn under continuation

Does breathing speed up with detuning? In Fig. 4(a) on p. 6, Lucas et al. [@case-lucas2017] prepared solitons in a magnesium fluoride resonator, tuned backwards and measured effective detuning and breathing frequency through the modulation response. At fixed pump power they saw a nearly linear increase in frequency with detuning. The simulations in Fig. 6 on p. 8 allow a reversal in a narrow interval at low drive and small detuning. The relative photocurrent calibration used by Yu et al. in Fig. 5 does not provide the same absolute detuning scale.

In the upper part of Fig. 4(a), choose one power and follow markers of a single colour to read the slope. Check the power labels again before reading the simulations below. Panels (b,c) use silicon nitride. A finite difference must stay within a single device.

<!-- paper:lucas-2017-fig4 -->

<!-- routes:E09.3 -->

Open both Lucas presets and check $(f,\Delta)=(4.4,6.4)$ and $(9,14.8)$. The drive amplitude is $f$, with $X=f^2$, and $\Delta$ corresponds to $\zeta_0$ in the paper. Use $\kappa/(2\pi)=250$ kHz and $D_2/(2\pi)=1.96$ kHz. The approximate seed of Eq. (3) on p. 10 multiplies the soliton term by $e^{i\phi_0}$, where $\cos\phi_0=2\sqrt{2\Delta}/(\pi f)$, and adds the approximate CW background $-if/\Delta$ to the pump mode. This changes the preparation from the one used for Yu.

Evolve 1025 modes with step $\pi/3200$ to $T=15\pi$. Over the last two thirds the two nonpump intensity periods are about 1.23753 and 0.51219. From $T=\kappa t/2$, one physical cycle spans $2P_T/\kappa$. Its reciprocal gives the frequency in Hz. Remember the factor $2\pi$ when converting the linewidth to angular frequency.

$$
f_b=\frac{\kappa}{2P_T}
=\frac{\pi(250\ \mathrm{kHz})}{P_T},
\qquad f_b(4.4,6.4)\simeq634.65\ \mathrm{kHz}.
$$

Both presets change drive and detuning together. To measure a detuning slope at fixed drive, run the [4.4 cut](#script-E09-study-lucas44) and the [9.0 cut](#script-E09-study-lucas90). These use six and three points respectively, comparing a fresh start with continuation. Add `--full` for the full range.

| Drive amplitude | Detuning range | Spacing | Purpose |
|---|---|---:|---|
| 4.4 | 5.2–9.6 | 0.2 | Lower drive |
| 4.4 | 5.6–6.6 | 0.05 | Check a local turning point |
| 9 | 12.8–16.8 | 0.25 | Higher drive |

The sampling points are choices for this exercise. First prepare each point independently. Then pass the final field of each point to its neighbour. Extend the run to $T=30\pi$ and check the signs of the local slopes again. Leave gaps where the pulse disappears, the oscillations decay or the fundamental remains unresolved. The CPU comparison with the paper's 1024 modes uses indices −512 through 511. At the fixed point $f=4.4$, $\Delta=6.4$, the nonpump intensity period is again about 1.23753. Agreement at this point leaves the rest of the branch to be checked.

Compare Fig. 6 of Lucas et al. Follow the $f=4.4$ cut from left to right in the upper left inset. Predict a possible change of slope before differencing the three readings below. Keep the measured markers in Fig. 4 separate from the simulated curves in Fig. 6.

<!-- paper:lucas-2017-fig6 -->

**How can you identify a turn?** The [fine Lucas cut](#script-E09-study-lucas-fine) uses 6.05, 6.10 and 6.15. Add `--full` for all 21 points. The table shows three of the 21 detunings. It uses the spacing of maxima in nonpump power to estimate the frequency.

| $\Delta$ | Fresh, $15\pi$ | Continued, $15\pi$ | Fresh, $30\pi$ | Continued, $30\pi$ |
|---:|---:|---:|---:|---:|
| 5.60 | 631.79 | 631.79 | 631.80 | 631.80 |
| 6.10 | 620.41 | 620.45 | 620.40 | 620.39 |
| 6.60 | 658.61 | 658.63 | 658.65 | 658.67 |

In the independent $15\pi$ scan, take the bottom of the dip and its two nearest neighbours at $\Delta=6.05,6.10,6.15$. Before rounding to the table precision the frequencies are about 620.8464, 620.4088 and 620.5341 kHz. Divide each frequency difference by the detuning increment to obtain kHz per unit of normalized detuning.

$$
\frac{620.4088-620.8464}{0.05}\simeq-8.75,\qquad
\frac{620.5341-620.4088}{0.05}\simeq+2.51.
$$

Frequencies are in kHz. Extra digits let you compare runs. The Fourier bins of the two observation windows are about 25 and 12.5 kHz apart, so following only the largest bin can miss the shallow dip. All four curves decrease and then rise. The lowest sampled value occurs at 6.10. The continuous minimum remains uncertain. This gives qualitative support for the local slope reversal in Fig. 6.

With $f=9$ and independent long runs, the frequency rises from about 1277 to 1868 kHz as $\Delta$ increases from 13.30 to 16.80. Cycle lengths at 12.80 and 13.05 are irregular. If CPU and GPU each continue from 12.80, later runs can end at different stages of a breathing cycle even when their frequencies agree. Restart both from the same saved field to isolate the discrepancy inherited from the preceding point.

<!-- open:Trace a long-run discrepancy to the first segment -->

In the $f=9$ research scan, first allow the two backends to inherit their own endpoints. Then restart each subsequent point on both backends from a common CPU parent field. This isolates the backend for one segment. At the first independent point, $\Delta=12.8$, the maximum relative field difference over $15\pi$ is about $3.07\times10^{-5}$. Extending the simulation to $30\pi$ increases this value to 1.023. There are 16 subsequent points per duration. With shared parent fields, all 32 subsequent segments across the two durations stay below $4.05\times10^{-12}$.

On the same CPU, change only how the pump mode is separated. Around $T=41.09$ the resulting difference first exceeds $10^{-6}$. This demonstrates sensitivity and does not establish chaos. Ask three separate questions. Is a frequency resolved? Is the observed trend reproducible? Are the oscillations in phase?

<!-- close -->

**A different detuning scale.** In the silicon device of Yu et al., photocurrent from three-photon absorption tracks detuning indirectly. Figure 5 uses a relative horizontal scale. A downward trend on that scale cannot be read as a calibrated frequency axis from Lucas et al. or identified with the three computed points above. [@sol-yu]

<!-- paper:yu-2017-fig5 -->

## E09.4 Compare mirror and near–far spectral slices with Bao’s bands and identify what the Raman-off control tests

How can the two wings rise together while power moves between bands? Bao et al. [@case-bao2016] asked whether energy spreads from the central teeth into both wings during breathing and then returns. They selected wavelengths with a pulse shaper and recorded the power traces with a common trigger. First check which teeth contribute to each trace.

- Figure 2(a) on p. 163901-3 is a measurement. Within the shaper passband the 9 lines near 1560 nm and the remaining 31 nonpump lines in the wings are nearly out of phase. The spectral centre is displaced from the pump at 1551 nm.
- Figure 4(b) on p. 163901-4 is a simulation with stimulated Raman scattering. It uses 1552–1567 nm for the centre and 1521–1550 nm plus 1567–1592 nm for the wings, excluding the pump. Figure 4(c) instead compares measured powers below 1530 nm and above 1600 nm. The two wings oscillate in phase.
- Figure 4(d) switches off the Raman response in simulation. The phase pattern of the power oscillations regains mirror symmetry about the pump. We test this symmetry and the relative phase between bands.

<!-- routes:E09.4 -->

Open “Bao · Spectral slices without Raman”. In Eq. (1) on p. 163901-2, add the internal and coupling power loss fractions per round trip and halve the sum. The small-loss field coefficient is $\ell=(0.0024+0.0004)/2=0.0014$. The radius is 100 µm, round-trip time 4.5 ps, second-order propagation dispersion −81 ps²/km and nonlinear coefficient 0.9 W⁻¹m⁻¹. Keep only quadratic dispersion and the instantaneous Kerr response.

1. Compare the readings across the switch. Start a bright pulse on the lower CW branch at 220 mW and 0.022 rad per round trip. At $T=30$, step to 360 mW and 0.014 rad per round trip together. Continue to $T=60$. Both hold times are choices for this exercise. With 385 modes and a step of 0.00125, the nonpump intensity period is about 0.72542 over the interval 45–60. The powers from the paper set the drive. Project readings are normalized.
2. Select modes −5…−1 for A and 1…5 for B. Compare the phases of the two intensity traces at a common breathing frequency. Repeat for mirror bands with absolute indices 6…15, 16…32 and 33…50. The phase differences are close to zero in all four pairs. The symmetric initial field, pumping of mode zero and even dispersion all preserve symmetry under reflection of the mode index.
3. Keep A and change B to −15…−6. The two groups now sample different distances from the pump on the same side. Fitting a constant, sine and cosine at the fundamental gives about 3.04 rad for B minus A in the independent check, close to opposite phase. Mirror bands can rise together while inner and outer bands alternate. The mode groups are choices for this exercise. Figure 4(b) used wavelength bands in a simulation including Raman scattering, so a line-by-line comparison would be misleading.

Offline, return to [[fig:breathing]], select Bao and switch between mirror bands and bands on the same side. A is solid and B is dashed. Read the phase difference below the traces. If their shapes differ, the separation of their tallest points need not give the fundamental phase difference.

The phase difference of about 3.04448 rad refers to $45\le T\le60$. The animation covers only $58.4\le T\le60$. Keeping the long-window period 0.72542415 and fitting the 81 displayed frames gives about 3.02866 rad. Both support near-antiphase variation of near and far bands on the same side. The short clip does not contain every long-window sample.

<!-- open:Why subtract the phase of A from that of B? -->

Within the same constant-drive window, for each group $G$ sum the intensities $I_G(T)=\sum_{\mu\in G}|u_\mu(T)|^2$. With common period $P_T$ and start time $T_a$, set $s=2\pi(T-T_a)/P_T$ and fit a constant, a cosine and a sine together. Here $m_G$ is the offset and $a_G,b_G$ multiply the two quadratures.

$$
\begin{aligned}
I_G&\simeq m_G+a_G\cos s+b_G\sin s
=m_G+\operatorname{Re}(C_Ge^{is}),\\
C_G&=a_G-ib_G,\qquad
\phi_{B-A}=\arg(C_B C_A^*).
\end{aligned}
$$

The product of $-i b_G$ and $i\sin s$ gives positive $b_G\sin s$, which fixes the minus sign in the complex coefficient. Conjugation reverses the phase of A, so the shared time origin cancels. If $C_B=C_A$, the phase difference is zero. If $C_B=-C_A$, the equal, opposite fundamentals cancel exactly in the intensity sum. When either fundamental is too weak the angle cannot be read reliably.

<!-- close -->

The [Bao script](#script-E09-study-bao) uses 513 modes and adds 769 with `--full`. Read `mirror_rad` for mirror bands and `wing_rad` for the outer band relative to the inner band on the same side. Create a finer project with `python -m pycme example E09-bao-v1 bao.json --refined`. The following errors come from framewise field comparisons. The CSV retains metrics only. At 513 modes with $h=0.000625$, step halving gives a maximum relative difference of about $8.15\times10^{-8}$. Widening to 769 modes at a common $h=0.0003125$ and 3001 frames gives about $3.25\times10^{-8}$.

**Further exploration.** Add the two band intensities and inspect their sum. Which fluctuations cancel? How might the choice of bands affect detection of weak breathing?

**Back to the opening question.** A single peak describes the number of bright regions around the ring. Both observables in the Yu run repeat on the same slow-time scale, and the translation control separates that motion from grid artefacts. The Lucas scans show why drive and detuning matter. The Bao bands show how summing intensities can conceal nearly opposite oscillations. With Raman absent here, the calculation cannot uniquely attribute experimental asymmetry to Raman scattering. Chapter 21 puts two peaks on the ring and asks how their separation appears in the comb spectrum.
