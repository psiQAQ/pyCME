### Reverse the sign of third-order dispersion

<!-- routes:E12.1 -->

In **Examples → E12**, select positive third-order dispersion and press `F5`. Open the zero and negative cases from the same menu to keep the initial field identical. Hold $\alpha=10$, $X=16.81$ and $b=0.01$ fixed, varying only $r$. If entering the normalized coefficients directly, the third-order field takes $D_3/\kappa=br$, which is 0.000075 for the positive case.

<!-- open:How long did the earlier experiments take? -->

These timings came from the earlier batch implementation. The downloadable scripts run one simulation at a time. Compare their CSV files with the tables by matching the preparation and grid first.

Local measurements on Windows 11 with an i5-13600KF and an RTX 40 series GPU. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

| Input | Modes | Runs | Backend | First, s | Warm, s |
|---|---:|---:|---|---:|---:|
| Positive TOD | 1025 | 1 | CPU ×1 | 17.40 | 17.45 |
| Positive TOD | 1025 | 1 | CUDA | 22.37 | 22.07 |

<!-- close -->

## E12.2 Measure drift and the distant peak in one window, then compare the detuning scan with theory and the plotted curve

First predict which comb tooth carries the distant peak. The cold-cavity root is −400. Equations (42) and (45) on pp. 033810-5 to 033810-6 of Cherenkov et al. also account for soliton motion, detuning and a weak CW background. Here $\mu_d$ denotes the real part of their complex root and $W_d$ the full width at half maximum of a Lorentzian power peak, both in mode spacings.

$$
\mu_d\simeq-\frac{3}{r}-\frac{2r}{3b}
\left[\alpha-\left(\frac{f}{\alpha}\right)^2\right],
\qquad W_d\simeq\frac{2|r|}{3b}.
$$

For positive third-order dispersion the correction factor is $2r/(3b)=0.5$ and the bracket is $10-0.41^2=9.8319$. This gives $\mu_d\simeq-404.916$ and $W_d\simeq0.5$. The resonator has distinct lines only at integer mode numbers. The nearest is −405. A denser fast-time grid can resolve the pulse better but cannot add a tooth between −405 and −404. At $r=0$ the nonzero root disappears and the formula is inapplicable.

<!-- open:Estimating the resonance shift of a moving pulse from the cold-cavity root -->

Equations (38)–(40) in the paper couple weak radiation on opposite sides of the background. We estimate the dominant resonance directly on the mode axis in the same far-red, weak-background limit. Let $u_{\rm cw}$ be the CW background with $\rho=|u_{\rm cw}|^2$. On the lower branch, when $\alpha\gg1$ and $\rho\ll\alpha$, the background satisfies $f=[1+i(\alpha-\rho)]u_{\rm cw}$, giving $\rho=f^2/[1+(\alpha-\rho)^2]\simeq(f/\alpha)^2$.

Write the radiation perturbation as $w$. In the first-order expansion of $|u_{\rm cw}+w|^2(u_{\rm cw}+w)$ the two terms in $w$ add to $2\rho w$. The term $u_{\rm cw}^2w^*$ couples the opposite side. When one distant line is near resonance and its mirror is far off resonance, neglect feedback from the latter to leading order. A line moving with the pulse carries the phase $e^{-i\mu v_\theta T}$, which contributes $-i\mu v_\theta$ upon differentiation. Moving this term into the denominator of the linear response leaves a mismatch

$$
F(\mu)=\alpha+q_\mu-\mu v_\theta-2\rho.
$$

At $\mu_{d0}=-3/r$ we have $q_{\mu_{d0}}=0$, $-\mu_{d0}v_\theta\simeq\alpha$ and $q'_{\mu_{d0}}=3b/r$. Write $\mu=\mu_{d0}+s$, retain only first order in $s$ and neglect the small velocity term in the slope, where $3b/r$ dominates $v_\theta$. This yields

$$
F(\mu)\simeq 2(\alpha-\rho)+\frac{3b}{r}s,\qquad
F=0\ \Longrightarrow\ s\simeq-\frac{2r}{3b}(\alpha-\rho).
$$

The normalized field loss is 1, so local power is proportional to $|1+iF|^{-2}=1/(1+F^2)$. The two half-height points have mismatches $-1,+1$, separated by $2/|3b/r|$ modes. Equation (44) requires $r^2\alpha/b\ll1$, here 0.05625. If both sides approach resonance or the cubic term is no longer perturbative, return to the full equations.

<!-- close -->

Start at the top of the figure with the full spectrum, then the magnified groups of 21 lines on each side. The strongest nonpump line defines 0 dB and the display floor is −120 dB. Below, the solid curve follows the circular moment and the dashed curve the sampled peak. Each shows displacement from its own position at $T=10$. Predict which side will brighten before reversing the cubic term.

<!-- lab:radiation -->

Record the time window and reconstruction grid used for the graph. The offline trace on 4096 angular samples gives a peak speed of about 0.027783 in the positive case. Step 3 below increases the grid to 8192 points. The last digits will change. The circular moment comes directly from the same modal field and does not depend on the reconstruction grid.

1. **Find the weak line.** Go to frame 201, choose **dB · peak** and inspect absolute mode numbers 360–440 on both sides of the pump. Subtract the reading at +1 from that at −405 to get about −77.51 dB. Both readings now use the same reference. The phase threshold hides only weak-line phases. You can still read their intensities or export the current spectrum as CSV to compare linear values.
2. **Check for a local maximum.** Take the strongest line in each interval separately. It must exceed both immediate neighbors and stand at least 3 dB above the median power of the eight lines 3 to 6 modes away on either side. In the positive case, mode −405 lies about 24.59 dB above this background. This is the detection rule chosen for the exercise. Report insufficient coverage if any required samples are missing. The test uses modal photon numbers before any display floor.
3. **Track the drift.** Use frames 101 to 201, spanning $10\le T\le20$. Measure the angular velocity from the circular moment, then track the highest point of the fast-time profile on a grid of 8192 samples. The positive case gives 0.027794 and 0.027792 rad per unit $T$, respectively. Check for zero drift in the control and for reversal of both the drift and the spectral peak in the negative case.

| $r$ | Nonzero cold-cavity root | Far peak | $v_\theta$ |
|---:|---:|---:|---:|
| +0.0075 | −400 | −405 | +0.027794 |
| 0 | None | Neither side detected | ≈ 0 |
| −0.0075 | +400 | +405 | −0.027794 |

These CPU runs use double-precision RK4 with 1025 modes and a 2058-point de-aliased FFT for the cubic Kerr term. There are 64000 steps of 0.0003125, with output every 0.1. At fixed detuning the [periodic pulse on a lower-branch CW background](#E05) starts at the same position in each run. For the positive case, $v_z\approx0.19653$ falls within the interval $0.1965\pm0.0032$ read from the numerical curve in Fig. 1. We calibrated the axes and read the centre of the red line. The half-width and registration allowance together span about six pixels. This interval describes the precision of reading the graph. The computed velocity is still about 11.18% above the approximation in Eq. (30). The curve and the asymptotic formula give independent comparisons.

The main band includes nonpump lines up to absolute mode number 80. When the strongest line is next to the pump, fit a quadratic to log power using three nonpump lines on each side. Further out, use the peak and its two nearest neighbors. Report no interpolated position when the fit has no resolved interior maximum. In the negative case the strongest nonpump line in the main band is −1, the fitted position is about −1.1255, and the absolute mean mode number of the full spectrum is below $3\times10^{-14}$.

<!-- routes:E12.2 -->

<!-- open:Extend one point to two cuts through Figs. 1 and 3 -->

The [third-order sign test](#script-E12-study-radiation) uses three points or eleven with `--full`. Hold $\alpha=10$. Use $r=0$ and both signs of $|r|=0.007,0.00725,0.0075,0.00775,0.008$. Restart each point from the same complex field. For nonzero values plot the distant peak index and its offset from the cold-cavity root separately as in Fig. 3. Leave a gap wherever no peak is resolved. Keep the search window fixed to avoid moving it to follow a line.

Next run the [detuning script](#script-E12-study-detuning) with $r=0.0075$ and $\alpha=10,14,18$. Add `--full` for $\alpha=10,12,14,16,18,20$. Prepare a fresh pulse at each detuning and compare $v_z$ across the series. The two full sequences share one point, giving 16 distinct cases. The figure compares `simulated` values with the analytical approximation `Eq. (30)`. In Python use `pycme.radiation.cherenkov(r, alpha=alpha, step=0.00015625)` for these six projects. Editing detuning in the panel keeps the existing initial field, giving a different preparation protocol.

The sign-reversal experiment retains the step of 0.0003125. At detunings 16, 18 and 20 this step failed the halving check. For all six detunings the step is now 0.00015625. Comparing with 0.000078125 brings the maximum relative field difference below $4.60\times10^{-7}$. At the shared point keep 0.00015625 while widening the window from 1025 to 1281 modes. Compare peak position, relative intensity and velocity separately. A wider mode window retains more physical modes. A finer fast-time grid only refines the readout.

<!-- close -->

**Reading Fig. 1**　Calibrate the lower panel of Fig. 1 using the ticks from 10 to 20 and the vertical scale. Trace the center of the red curve. A half-stroke of 4 pixels plus 2 pixels for registration gives a readout half-width of about $\pm0.0032$. This describes only the graphical resolution.

| $\alpha$ | Approximate $v_z$ | Fig. 1 reading | pyCME ring moment | Peak track | Remote mode |
|---:|---:|---:|---:|---:|---:|
| 10 | 0.17678 | 0.19647 | 0.19653 | 0.19645 | −405 |
| 12 | 0.21213 | 0.22992 | 0.23038 | 0.23050 | −406 |
| 14 | 0.24749 | 0.26577 | 0.26453 | 0.26450 | −407 |
| 16 | 0.28284 | 0.29869 | 0.29890 | 0.29892 | −408 |
| 18 | 0.31820 | 0.33294 | 0.33329 | 0.33323 | −409 |
| 20 | 0.35355 | 0.36666 | 0.36696 | 0.36696 | −410 |

Compare `v_z` and `predicted_v_z` for all six points. Both estimators use $10\le T\le20$. The largest gap between the ring moment and the red curve is about 0.00124 at $\alpha=14$. The six readings support the numerical trend and magnitude. The approximation underestimates the speeds, with a narrowing gap as detuning increases. Five decimal places allow comparisons between calculations. The figure has much less precision.

## E12.3 Select a frame by the peak-to-average ratio in the Herr scans and check dispersion and mode windows

Herr et al. [@sol-herr-mode] asked which arrangements of cavity resonances can support short pulses. They used frequency-comb-assisted laser spectroscopy on magnesium fluoride resonators and simulated specified mode frequencies with coupled-mode equations. Our reference is the numerical study in Fig. 4(a–c) on p. 123901-4. Each point in (a) summarizes a scan. Panels (b) and (c) show spectra and waveforms for selected operating points. They belong to a different protocol from the fixed-detuning runs.

Section I.C, Eq. (2) on pp. 1–2 of the supplement starts with a single hyperbolic secant pulse on a CW background at $\alpha=10$, then slowly increases detuning until the soliton decays. Seeding avoids the variable pulse count of noise-driven starts. To select a frame, calculate the maximum and the mean intensity around one turn in each frame and take their ratio.

$$
R(T)=\frac{\max_\theta |u(\theta,T)|^2}{\sum_\mu|u_\mu(T)|^2}.
$$

The denominator follows from Parseval's identity and includes the pump. A uniform CW has $R=1$. A high ratio helps locate a pulse. Check the waveform and spectrum of the same frame before interpreting it.

There are two maximizations. The first runs over angle to obtain the numerator in each frame. The second finds the maximum of $R(T)$ over the saved frames in the chosen interval. Since the mean can change as the peak grows, selecting the highest peak alone would change the criterion.

<!-- routes:E12.3 -->

In **Examples → E12**, open the Herr scans with weak and strong second-order dispersion. The two operating points are estimates from Fig. 4(a). For this exercise set $X=30$, hold $\alpha=10$ until $T=10$, ramp linearly to $\alpha=45$ over 100 slow-time units, then hold for another 20. Save 1301 frames. Compare the frames with the highest ratios during the ramps. By the final frame the fields have already returned to CW.

The ramp covers $10\le T\le110$ with slope $(45-10)/100=0.35$. Starting at index 0 with output every 0.1, index $j$ corresponds to $T_j=0.1j$. For the ramp alone take indices 100 through 1100 inclusive, as in the table below. The [Herr scan script](#script-E12-study-herr) searches the entire trajectory for four dispersion cases. Add `--full` for a further zero-third-order control. For each of the three tabulated runs, both intervals select the same time. Compare them again after changing the scan, especially if the default view covers only the final hold.

| Case | $D_2/\kappa$ | $D_3/\kappa$ | Modes | Step | $T$ at maximum | Ratio | Intensity FWHM at that frame, rad |
|---|---:|---:|---:|---:|---:|---:|---:|
| Weak second order | 0.004 | 0 | 513 | 0.0025 | 86.6 | 261.57 | 0.02001 |
| Strong second order | 0.07 | 0 | 257 | 0.00125 | 87.1 | 70.62 | 0.07681 |
| Positive third order | 0.04 | +0.0024 | 257 | 0.000625 | 48.1 | 58.25 | 0.07760 |

The CPU results use 4096 angular samples per turn to select the frame. The widths come from summing the complex field directly and locating both half-height crossings. The pulse broadens with increasing second-order dispersion, as in Fig. 4(c). The mode counts also differ, so compare each run with a wider window before attributing the full difference to dispersion.

For positive third-order dispersion, index 481 means frame 482 when counting from 1. Substitute the time in the ramp equation to check the normalized detuning.

$$
T_{481}=0.1(481)=48.1,\qquad
\alpha(T_{481})=10+0.35(48.1-10)=23.335.
$$

Inspect the positive third-order Herr scan at $T=48.1$. Enter 481 as the frame index in the analysis window, which counts from 0. The strongest nonpump line is at −71, while Fig. 4(b) marks −65. Both peaks lie on the low-frequency side. Their positions differ quantitatively. Switch to the negative case, keeping $b=0.04$ and changing only $D_3/\kappa$ to −0.0024. Reflection symmetry of the initial field and equations predicts a mirrored spectrum with unchanged peak-to-average ratio. This comparison checks signs and mode numbering. Verifying the entire parameter map would require more points.

For the check use a main-band radius of 30 and a far window $55\le|\mu|\le80$, then check the largest nonpump line over the full spectrum as well. The earlier range 360–440 lies outside the mode window here. For this positive case $r=0.0024/0.04=0.06$, so the nonzero cold-cavity root is $-3/0.06=-50$. Keep the cold crossing, the published peak and the local peak separate. The operating points were estimated from the axes. The paper does not specify the power and timing used in this exercise. The available evidence cannot assign the 6-mode difference to one parameter.

### Which measurements need a wider spectrum?

Create a refined weak second-order project with `python -m pycme example E12-weak-v1 weak.json --refined` and use the CPU. The refined project uses 2049 modes and a step of 0.0003125. Its largest peak-to-average ratio is about 277.05 at $T=87.3$, with an intensity FWHM of about 0.01836 rad. The 513-mode calculation above already points to a narrower pulse. A precision measurement of its width needs the mode window as well.

At this step, the maximum relative field discrepancy over the scan is $9.73\times10^{-4}$ between 1281 and 1537 modes, although the two widths near maximum contrast are already close. The discrepancy falls to about $1.29\times10^{-8}$ between 2049 and 2305 modes. Both comparisons use common modes at matched output times and retain phase and position differences.

## E12.4 Link distant lines to temporal ripples and separate a display floor from a truncated mode window

### On which side of the pulse do ripples appear?

The main soliton band and distant radiation add coherently. Write $u_s$ for the complex field from the main band. Approximate the weak radiation by one distant line $a_d e^{i\mu_d\theta}$, using the selected integer mode number for $\mu_d$ here. Add the fields before squaring.

$$
|u_s+a_d e^{i\mu_d\theta}|^2
=|u_s|^2+|a_d|^2+2\operatorname{Re}(u_s^*a_d e^{i\mu_d\theta}).
$$

The last term is first order in the weak field and can produce ripples on the background. For a slowly varying background, $|\mu_d|=71$ suggests an angular spacing of about $2\pi/71=0.0885$ rad. One index cannot determine which side has stronger ripples. That depends on relative phases across the spectrum and background. Use the full complex field for the measurement.

<!-- routes:E12.4 -->

Fix $D_2/\kappa=0.04$, 385 modes and a step of 0.00015625. At $T=48.1$, $\alpha=23.335$, center the measurement on the brightest sample. Compute $\sigma(I)/I_{\max}$ separately on the arcs 0.30 to 1.20 rad away in either direction. The table uses 4096 samples per round trip. Increasing $\theta$ follows the reconstruction convention $e^{i\mu\theta}$.

Here $\sigma(I)$ is the root-mean-square deviation from each arc’s own mean intensity and $I_{\max}$ is the maximum over the full ring in the same frame. Use equal arc lengths and wrap across the boundary. Use the positive and negative preset IDs with `--refined` to create both projects. For the zero row set the cubic term to zero on the same Herr schedule. The fixed-detuning “No third-order dispersion” preset uses a different schedule.

| $D_3/\kappa$ | Negative arc | Positive arc |
|---:|---:|---:|
| +0.0024 | 0.000843 | 0.002637 |
| 0 | $9.4622\times10^{-6}$ | $9.4622\times10^{-6}$ |
| −0.0024 | 0.002637 | 0.000843 |

Reversing the third-order term swaps the side with stronger modulation. At the same detuning the control with zero third-order dispersion has an almost flat background. A satellite pulse can also increase the standard deviation. Check the distant spectral peak and the waveform together.

**What if the line disappears?** Return to the positive fixed-detuning run. Relative to the strongest nonpump line, −77.51 dB gives a photon number ratio of $10^{-77.51/10}\simeq1.77\times10^{-8}$. A plot ending at −70 dB hides this line, but the raw array remains available. With 513 modes the interval is only $-256\ldots256$ and mode −405 never enters the calculation. Lowering a threshold or adding angular samples cannot restore it. Report detection only when the window covers the target and its neighbours and the contrast test passes.

**Explore further.** Double the ramp duration while keeping the final hold unchanged. In a separate run double only the final hold. Keep output every 0.1. Compare the maximum ratio during the scan, the detuning at that point and pulse survival after the scan. If extending the hold changes earlier readings, first check whether the output grid or integration steps also changed.

**Back to the opening question.** The circular moment tracks pulse position. The first spectral moment weighs the photon population by signed mode index. With uniform loss, one pump and a symmetric seed, the first can rotate steadily while the second stays zero. Reversing third-order dispersion supports the directions of drift and radiation. The Herr peak still differs by 6 modes. Both protocols began with a soliton already in the cavity. Chapter 23 asks how to reach a persistent soliton from a weak field.
