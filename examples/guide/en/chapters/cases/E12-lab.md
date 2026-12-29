## Reverse the sign of third-order dispersion

In **Examples → E12**, select positive third-order dispersion and press `F5`. Open the zero and negative cases from the same menu to keep the initial field identical. Hold $\alpha=10$, $X=16.81$ and $b=0.01$ fixed, varying only $r$. If entering the normalized coefficients directly, the third-order field takes $D_3/\kappa=br$, which is 0.000075 for the positive case.

<!-- open:How long does a run take? -->

Local measurements on Windows 11 with an i5-13600KF and RTX 4070 Ti SUPER. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

| Input | Modes | Runs | Backend | First, s | Warm, s |
|---|---:|---:|---|---:|---:|
| Positive TOD | 1025 | 1 | CPU ×1 | 17.40 | 17.45 |
| Positive TOD | 1025 | 1 | CUDA | 22.37 | 22.07 |

<!-- close -->

<!-- lab:radiation -->

1. **Find the weak line.** Go to frame 201, choose **dB · peak** and inspect absolute mode numbers 360–440 on both sides of the pump. Subtract the reading at +1 from that at −405 to get about −77.51 dB. Both readings now use the same reference. The phase threshold hides only weak-line phases. You can still read their intensities or export the current spectrum as CSV to compare linear values.
2. **Check for a local maximum.** Take the strongest line in each interval separately. It must exceed both immediate neighbors and stand at least 3 dB above the median power of the eight lines three to six modes away on either side. In the positive case, mode −405 lies about 24.59 dB above this background. This is the detection rule chosen for the exercise. Report insufficient coverage if any required samples are missing. The test uses modal photon numbers before any display floor.
3. **Track the drift.** Use frames 101 to 201, spanning $10\le T\le20$. Measure the angular velocity from the circular moment, then track the highest point of the fast-time profile on a grid of 8192 samples. The positive case gives 0.027794 and 0.027792 rad per unit $T$, respectively. Check for zero drift in the control and for reversal of both the drift and the spectral peak in the negative case.

| $r$ | Nonzero cold-cavity root | Far peak | $v_\theta$ |
|---:|---:|---:|---:|
| +0.0075 | −400 | −405 | +0.027794 |
| 0 | None | Neither side detected | ≈ 0 |
| −0.0075 | +400 | +405 | −0.027794 |

These CPU runs use double-precision RK4 with 1025 modes and a 2058-point de-aliased FFT for the cubic Kerr term. There are 64000 steps of 0.0003125, with output every 0.1. At fixed detuning the [periodic pulse on a lower-branch CW background](#E05) starts at the same position in each run. For the positive case, $v_z\approx0.19653$ falls within the interval $0.1965\pm0.0032$ read from the numerical curve in Fig. 1. We calibrated the axes and read the centre of the red line. The half-width and registration allowance together span about six pixels. This interval describes the precision of reading the graph. The computed velocity is still about 11.18% above the approximation in Eq. (30). The curve and the asymptotic formula give independent comparisons.

The main band includes nonpump lines up to absolute mode number 80. When the strongest line is next to the pump, fit a quadratic to log power using three nonpump lines on each side. Further out, use the peak and its two nearest neighbors. Report no interpolated position when the fit has no resolved interior maximum. In the negative case the strongest nonpump line in the main band is −1, the fitted position is about −1.1255, and the absolute mean mode number of the full spectrum is below $3\times10^{-14}$.

<!-- open:Extend one point to two cuts through Figs. 1 and 3 -->

Hold $\alpha=10$. Use $r=0$ and both signs of $|r|=0.007,0.00725,0.0075,0.00775,0.008$. Restart each run from the same complex field. For nonzero values, follow Fig. 3 and plot the far peak mode number and its displacement from the cold-cavity root separately. Leave gaps for unresolved peaks. Keeping the window fixed prevents the measurement region from moving to follow a particular line.

Next fix $r=0.0075$ and take $\alpha=10,12,14,16,18,20$. Prepare a fresh pulse at each detuning and compare $v_z$ across the series. The two sequences share one point, giving 16 distinct cases. Under **Analysis → Case study**, select the Cherenkov detuning trend in Research mode. Circles show measured values and triangles the analytical approximation. In Python use `pycme.radiation.cherenkov(r, alpha=alpha, step=0.00015625)` for these six projects. Editing detuning in the panel keeps the existing initial field, giving a different preparation protocol.

The sign-reversal experiment retains the step of 0.0003125. At detunings 16, 18 and 20 this step failed the halving check. For all six detunings the step is now 0.00015625. Comparing with 0.000078125 brings the maximum relative field difference below $4.60\times10^{-7}$. At the shared point keep 0.00015625 while widening the window from 1025 to 1281 modes. Compare peak position, relative intensity and velocity separately. A wider mode window retains more physical modes. A finer fast-time grid only refines the readout.

<!-- close -->

**Reading Fig. 1**　Calibrate the lower panel using the ticks from 10 to 20 and the vertical scale. Trace the center of the red curve. A half-stroke of four pixels plus two pixels for registration gives a readout half-width of about $\pm0.0032$. This describes only the graphical resolution.

| $\alpha$ | Approximate $v_z$ | Fig. 1 reading | pyCME ring moment | Peak track | Remote mode |
|---:|---:|---:|---:|---:|---:|
| 10 | 0.17678 | 0.19647 | 0.19653 | 0.19645 | −405 |
| 12 | 0.21213 | 0.22992 | 0.23038 | 0.23050 | −406 |
| 14 | 0.24749 | 0.26577 | 0.26453 | 0.26450 | −407 |
| 16 | 0.28284 | 0.29869 | 0.29890 | 0.29892 | −408 |
| 18 | 0.31820 | 0.33294 | 0.33329 | 0.33323 | −409 |
| 20 | 0.35355 | 0.36666 | 0.36696 | 0.36696 | −410 |

Choose the detuning trend in Analysis → Case study and use the six research points. Both estimators use $10\le T\le20$. The largest gap between the ring moment and the red curve is about 0.00124 at $\alpha=14$. The six readings support the numerical trend and magnitude. The approximation underestimates the speeds, with a narrowing gap as detuning increases. Five decimal places allow comparisons between calculations. The figure has much less precision.

## Find the frame with the highest peak-to-average ratio

Section I.C of the supplement to Herr et al. starts with a prepared single soliton at $\alpha=10$ and slowly increases detuning until the soliton disappears. Figure 4(a) uses the highest peak-to-average ratio in each scan. For a single frame, calculate the ratio over one turn as

$$
R(T)=\frac{\max_\theta |u(\theta,T)|^2}{\sum_\mu|u_\mu(T)|^2}.
$$

The denominator follows from Parseval's identity and includes the pump. A uniform CW has $R=1$. A high ratio helps locate a pulse. Check the waveform and spectrum of the same frame before interpreting it.

In **Examples → E12**, open the Herr scans with weak and strong second-order dispersion. The two operating points are estimates from Fig. 4(a). For this exercise set $X=30$, hold $\alpha=10$ until $T=10$, ramp linearly to $\alpha=45$ over 100 slow-time units, then hold for another 20. Save 1301 frames. Compare the frames with the highest ratios during the ramps. By the final frame the fields have already returned to CW.

| Case | $D_2/\kappa$ | $D_3/\kappa$ | Modes | Step | $T$ at maximum | Ratio | Intensity FWHM at that frame, rad |
|---|---:|---:|---:|---:|---:|---:|---:|
| Weak second order | 0.004 | 0 | 513 | 0.0025 | 86.6 | 261.57 | 0.02001 |
| Strong second order | 0.07 | 0 | 257 | 0.00125 | 87.1 | 70.62 | 0.07681 |
| Positive third order | 0.04 | +0.0024 | 257 | 0.000625 | 48.1 | 58.25 | 0.07760 |

The CPU results use 4096 angular samples per turn to select the frame. The widths come from summing the complex field directly and locating both half-height crossings. The pulse broadens with increasing second-order dispersion, as in Fig. 4(c). The mode counts also differ, so compare each run with a wider window before attributing the full difference to dispersion.

Inspect the positive third-order Herr scan at $T=48.1$. Enter 481 as the frame index in the analysis window, which counts from zero. The strongest nonpump line is at −71, while Fig. 4(b) marks −65. Both peaks lie on the low-frequency side. Their positions differ quantitatively. Switch to the negative case, keeping $b=0.04$ and changing only $D_3/\kappa$ to −0.0024. Reflection symmetry of the initial field and equations predicts a mirrored spectrum with unchanged peak-to-average ratio. This comparison checks signs and mode numbering. Verifying the entire parameter map would require more points.

### Which measurements need a wider spectrum?

In the weak second-order case, choose the CPU and open **Analysis → Case study → Refine preset in a new tab**. The refined project uses 2049 modes and a step of 0.0003125. Its largest peak-to-average ratio is about 277.05 at $T=87.3$, with an intensity FWHM of about 0.01836 rad. The 513-mode calculation above already points to a narrower pulse. A precision measurement of its width needs the mode window as well.

At this step, the maximum relative field discrepancy over the scan is $9.73\times10^{-4}$ between 1281 and 1537 modes, although the two widths near maximum contrast are already close. The discrepancy falls to about $1.29\times10^{-8}$ between 2049 and 2305 modes. Both comparisons use common modes at matched output times and retain phase and position differences.

### On which side of the pulse do the ripples appear?

Fix $D_2/\kappa=0.04$, 385 modes and a step of 0.00015625. At $T=48.1$, $\alpha=23.335$, center the measurement on the brightest sample. Compute $\sigma(I)/I_{\max}$ separately on the arcs 0.30 to 1.20 rad away in either direction. The table uses 4096 samples per round trip. Increasing $\theta$ follows the reconstruction convention $e^{i\mu\theta}$.

| $D_3/\kappa$ | Negative arc | Positive arc |
|---:|---:|---:|
| +0.0024 | 0.000843 | 0.002637 |
| 0 | $1.09\times10^{-7}$ | $1.09\times10^{-7}$ |
| −0.0024 | 0.002637 | 0.000843 |

Reversing the third-order term swaps the side with stronger modulation. At the same detuning the control with zero third-order dispersion has an almost flat background. A satellite pulse can also increase the standard deviation. Check the distant spectral peak and the waveform together.

**Explore further.** Double the ramp duration while keeping the final hold unchanged. In a separate run double only the final hold. Keep output every 0.1. Compare the maximum ratio during the scan, the detuning at that point and pulse survival after the scan. If extending the hold changes earlier readings, first check whether the output grid or integration steps also changed.
