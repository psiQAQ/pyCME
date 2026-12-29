## Measure one cycle

Under “Examples → E09”, open “Yu · Published normalized inputs” and press `F5`. Pause the replay after $T=20$. Over several rises and falls in peak intensity, does the ring always have just one region above half maximum? Read the slow-time interval between two adjacent maxima, then average the intervals over the second half of the run.

<!-- open:How long does a run take? -->

Local measurements on Windows 11 with an i5-13600KF and RTX 4070 Ti SUPER. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

| Input | Modes | Runs | Backend | First, s | Warm, s |
|---|---:|---:|---|---:|---:|
| Yu, printed inputs | 257 | 1 | CPU ×1 | 3.13 | 3.12 |
| Yu, printed inputs | 257 | 1 | CUDA | 3.03 | 2.60 |

<!-- close -->

<!-- lab:breathing -->

Hold $X=8.7$ and $\Delta=4.5$ fixed. Run double-precision RK4 with 257 modes and a step of 0.00125 to $T=40$, saving a frame every 0.01. The independent CPU check below uses a parabola through each slow-time maximum and its two neighbours over $20\le T\le40$. Each of the first two rows gives 15 peaks, hence 14 complete intervals.

| Preparation and calculation | Peak intensity period | Nonpump intensity period | Nonpump range divided by mean |
|---|---:|---:|---:|
| Published normalized inputs, 257 modes | 1.338615 | 1.338616 | 0.518 |
| 321 modes, half the step | 1.338615 | 1.338616 | 0.518 |
| Converted device parameters, 257 modes | 1.332990 | 1.333008 | 0.423 |
| Steady control, Δ = 8 | Grid artefact | Undetected | About 10⁻⁹ |

The first two periods round to 1.34 at the precision of the paper. How well do the complex amplitudes agree? In a separate window check at a common step of 0.00125, subtract the fields at each sampling time and divide the norm of the difference on the shared modes by the norm of the entire wider field. The maximum relative difference from 193 to 257 modes was $5.41\times10^{-5}$, above $10^{-6}$. From 257 to 321 modes it fell to $7.32\times10^{-8}$.

1. Open “Yu · Converted device parameters”. The Methods give a round-trip time of 5 ps, field loss of 0.0018, power coupling coefficient of 0.0005, length of 0.63 mm, nonlinear coefficient of 0.9 W⁻¹m⁻¹ and incident power of 170 mW. The propagation dispersion coefficients of orders two through four are −202 ps²/km, 0.034 ps³/km and 0.00077 ps⁴/km. Substitution into $X=\gamma L\Theta P_{\rm in}/\ell^3$ and the dispersion expression above gives $X\simeq8.26389$ and $c_3\simeq0.0002984$, differing from the reported 8.7 and 0.003. Compare the third row with the first. The amplitude changes more visibly than the period. The available figures do not identify the authors’ unrounded inputs.
2. Open “Yu · Steady control at Δ = 8”. Reconstruct the same field with 4096, 8192 and 16384 points per round trip. The apparent periods of the largest grid sample are about 0.2545, 0.1272 and 0.0636. With the finest grid, three-point interpolation around the spatial peak reduces the relative range of its height from $5.90\times10^{-6}$ to $1.13\times10^{-9}$. This control starts from an independently prepared pulse. Figure 4 of the paper used a detuning ramp to prepare the field.

## Does breathing speed up with detuning?

Lucas et al. [@case-lucas2017] measured a section with an almost linear positive slope in a magnesium fluoride resonator in Fig. 4(a). Their simulations in Fig. 6 also show a possible reversal in a narrow interval at low drive and small detuning. The horizontal scale in the experiment of Yu et al., Fig. 5, came from a relative photocurrent calibration. To compare trends, hold the drive fixed and use neighbouring points on a single curve.

Open the two Lucas presets. Here $f$ is the drive amplitude and $X=f^2$. Use $\kappa/(2\pi)=250$ kHz and $D_2/(2\pi)=1.96$ kHz with the approximate single soliton and CW background of Eq. (3). Evolve 1025 modes in steps of $\pi/3200$ to $T=15\pi$ and measure the period over the final two thirds. A period $P_T$ gives a frequency $f_b=\kappa/(2P_T)$ with $\kappa$ in inverse seconds. The two nonpump intensity periods are about 1.23753 and 0.51219. Both drive and detuning changed, so the two readings cannot give the slope with detuning.

| Drive amplitude | Detuning range | Spacing | Purpose |
|---|---|---:|---|
| 4.4 | 5.2–9.6 | 0.2 | Lower drive |
| 4.4 | 5.6–6.6 | 0.05 | Check a local turning point |
| 9 | 12.8–16.8 | 0.25 | Higher drive |

The sampling points are choices for this exercise. First prepare each point independently. Then pass the final field of each point to its neighbour. Extend the run to $T=30\pi$ and check the signs of the local slopes again. Leave gaps where the pulse disappears, the oscillations decay or the fundamental remains unresolved. The CPU comparison with the paper's 1024 modes uses indices −512 through 511. At the fixed point $f=4.4$, $\Delta=6.4$, the nonpump intensity period is again about 1.23753. Agreement at this point leaves the rest of the branch to be checked.

**How can you identify a turn?** Choose the fine Lucas scan in Analysis → Case study and select research mode. The table shows three of the 21 detunings. It uses the spacing of maxima in nonpump power to estimate the frequency.

| $\Delta$ | Fresh, $15\pi$ | Continued, $15\pi$ | Fresh, $30\pi$ | Continued, $30\pi$ |
|---:|---:|---:|---:|---:|
| 5.60 | 631.79 | 631.79 | 631.80 | 631.80 |
| 6.10 | 620.41 | 620.45 | 620.40 | 620.39 |
| 6.60 | 658.61 | 658.63 | 658.65 | 658.67 |

Frequencies are in kHz. Extra digits let you compare runs. The Fourier bins of the two observation windows are about 25 and 12.5 kHz apart, so following only the largest bin can miss the shallow dip. All four curves decrease and then rise. The lowest sampled value occurs at 6.10. The continuous minimum remains uncertain. This gives qualitative support for the local slope reversal in Fig. 6.

With $f=9$ and independent long runs, the frequency rises from about 1277 to 1868 kHz as $\Delta$ increases from 13.30 to 16.80. Cycle lengths at 12.80 and 13.05 are irregular. If CPU and GPU each continue from 12.80, later runs can end at different stages of a breathing cycle even when their frequencies agree. Restart both from the same saved field to isolate the discrepancy inherited from the preceding point.

<!-- open:Trace a long-run discrepancy to the first segment -->

In the $f=9$ research scan, first allow the two backends to inherit their own endpoints. Then restart each subsequent point on both backends from a common CPU parent field. This isolates the backend for one segment. At the first independent point, $\Delta=12.8$, the maximum relative field difference over $15\pi$ is about $3.07\times10^{-5}$. Extending the simulation to $30\pi$ increases this value to 1.023. With shared parent fields, all 32 subsequent segments across the two durations stay below $4.05\times10^{-12}$.

On the same CPU, change only how the pump mode is separated. Around $T=41.09$ the resulting difference first exceeds $10^{-6}$. This demonstrates sensitivity and does not establish chaos. Ask three separate questions. Is a frequency resolved? Is the observed trend reproducible? Are the oscillations in phase?

<!-- close -->

## Why can the two wings oscillate in phase while energy moves between bands?

Open “Bao · Spectral slices without Raman”. In Fig. 4(d) of Bao et al. [@case-bao2016], switching off stimulated Raman scattering restores mirror symmetry about the pump. The field loss per round trip in Eq. (1) is $\ell=(0.0024+0.0004)/2=0.0014$. The radius is 100 µm, round-trip time 4.5 ps, second-order propagation dispersion −81 ps²/km and nonlinear coefficient 0.9 W⁻¹m⁻¹. Keep only quadratic dispersion and the instantaneous Kerr response.

1. Compare the readings across the switch. Start a bright pulse on the lower CW branch at 220 mW and 0.022 rad per round trip. At $T=30$, step to 360 mW and 0.014 rad per round trip together. Continue to $T=60$. Both hold times are choices for this exercise. With 385 modes and a step of 0.00125, the nonpump intensity period is about 0.72542 over the interval 45–60. The powers from the paper set the drive. Project readings are normalized.
2. Select modes −5…−1 for A and 1…5 for B. Compare the phases of the two intensity traces at a common breathing frequency. Repeat for mirror bands with absolute indices 6…15, 16…32 and 33…50. The phase differences are close to zero in all four pairs. The symmetric initial field, pumping of mode zero and even dispersion all preserve symmetry under reflection of the mode index.
3. Keep A and change B to −15…−6. The two groups now sample different distances from the pump on the same side. Fitting a constant, sine and cosine at the fundamental gives about 3.04 rad for B minus A in the independent check, close to opposite phase. Mirror bands can rise together while inner and outer bands alternate. The mode groups are choices for this exercise. Figure 4(b) used wavelength bands in a simulation including Raman scattering, so a line-by-line comparison would be misleading.

In **Analysis → Case study**, select Bao and choose Research. Use one CPU worker. Circles compare mirror bands and triangles give outer minus inner on the same side. Compare the periods and both phase differences at 385 and 513 modes. For the field test, refine the original Bao preset in a new tab. At 513 modes with $h=0.000625$, step halving gives a maximum relative difference of about $8.15\times10^{-8}$. Widening to 769 modes at a common $h=0.0003125$ and 3001 frames gives about $3.25\times10^{-8}$.

**Further exploration.** Add the two band intensities and inspect their sum. Which fluctuations cancel? How might the choice of bands affect detection of weak breathing?
