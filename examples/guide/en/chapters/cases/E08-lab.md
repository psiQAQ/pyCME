### Use the effective resonance to assess pump injection

In Fig. 2(c,d) on p. 3, frequency relative to the laser runs horizontally in GHz and normalized power transmission vertically. The dashed line marks the pump. A minimum to the right means the laser lies below the effective resonance. The separation for the bright case in Fig. 2(c) is about 1.8 GHz. In Fig. 2(d) the dark-state minimum is just to the left, only 204 MHz away. Why do identical cold detunings give this difference?

<!-- open:Retrieve the effective resonance from the complex pump mode -->

Count power transferred to the other lines as additional loss for the pump mode. Equations (2)–(3) on p. 2 express its complex transmission through an effective field loss per trip $\ell_{\rm eff}$ and phase detuning $\delta_{\rm eff}$. Combine them in $Z$. Since $\eta_{\rm ex}=\Theta/(2\ell)$, the through-pump amplitude above is $b_0=1-\Theta u_0/(\ell F)$. Compare with the paper’s $1-\Theta/Z$ to retrieve the response from the nonzero complex pump amplitude in the last frame.

$$
Z=\frac{\ell F}{u_0}=\ell_{\rm eff}+i\delta_{\rm eff},\qquad
R_p=\left|1-\frac{\Theta}{Z}\right|^2,\qquad \Theta=2\ell=0.0122 .
$$

Multiply numerator and denominator by $u_0^*$. The real part is $\ell\operatorname{Re}(F^*u_0)/|u_0|^2$. In steady state $\operatorname{Re}(F^*u_0)=I$ and $|u_0|^2/I=1-C_{\rm in}$. The imaginary part is phase per turn for effective resonance minus laser. Our frequency offset is **laser minus effective resonance**, hence the minus sign in converting to Hz.

For the effective linewidth, take the full width at half depth of the power transmission dip. Express $R_p$ as a real ratio to find

$$
1-R_p=\frac{\Theta(2\ell_{\rm eff}-\Theta)}
{\ell_{\rm eff}^2+\delta_{\rm eff}^2}.
$$

At the effective loss of the chosen comb state, doubling the on-resonance denominator halves the depth, so $|\delta_{\rm eff}|=\ell_{\rm eff}$. The two points are $2\ell_{\rm eff}$ radians apart. Divide by $2\pi t_R$ for the power linewidth $B$. Thus

$$
\ell_{\rm eff}=\ell\frac{I}{|u_0|^2}=\frac{\ell}{1-C_{\rm in}},\qquad
\Delta\nu_{\rm eff}=-\frac{\delta_{\rm eff}}{2\pi t_R},\qquad
B=\frac{\ell_{\rm eff}}{\pi t_R}.
$$

Vanishing through pump requires $Z=\Theta$. The effective detuning must vanish and the pump must reach effective critical coupling. Without internal loss this second condition requires $C_{\rm in}=1/2$. The fraction alone cannot give the sign of detuning.

<!-- close -->

Compare the readings on p. 4 with the final frame of the sampled 513-mode preparation in the next section. Both frequency offset and linewidth are in MHz. Use the stated sign convention and the full width. [@sol-xue-efficiency]

| State | Published offset / width | Sampled rectangle, 513 modes | Retrieved $\ell_{\rm eff}$ |
|---|---:|---:|---:|
| Bright | −1800 / 628 MHz | −1812 / 630 MHz | 0.01980 |
| Dark | +204 / 400 MHz | +199 / 402 MHz | 0.01262 |

The dark state is close to the target loss 0.0122 and about half a linewidth from resonance. The bright state lies nearly three linewidths away. This explains the efficiency ranking. To check the linewidth from the GUI, use the internal fraction as a decimal in the expression above. The real part retrieved independently from the complex pump should agree.

### Read the through-port waveform

Figure 2(e,f) plots output power against fast time. The bright panel spans only −1 to 1 ps, the dark panel −5 to 5 ps. Both flat backgrounds lie near 0.6 W. For the dark state, the cavity field with its dip interferes with the directly transmitted laser and produces pronounced oscillations at the through port. Distinguish that output waveform from intracavity intensity.

At steady state with no internal loss the pedestal approximately preserves the input pump power and frequency. On p. 5 the authors use the fraction of time occupied by a localized structure to estimate conversion. The dashed boundaries mark **reference widths inferred from efficiency**. With a 10 ps round trip, 2.5% corresponds to 0.25 ps and 48.9% to 4.89 ps. These differ from the initial rectangle widths and cannot serve as independent measurements of full width at half maximum. The two near-pump lines in Fig. 2(b) are particularly strong. High total efficiency need not mean equally useful power in every tooth.

### Start with the two 257-mode calculations

The replay shows **intracavity** intensity at $T=80$. The horizontal axis covers one turn and the vertical axis shows normalized intensity. Start with continuous projection at 257 modes. Compare the internal fraction, external efficiency and residual pump in that order. Only the last two rows share the incident pump as their denominator. Bright and dark in the panel titles describe the preparations. Read the curves to identify the final states.

<!-- lab:darkPort -->

1. Open the 257-mode bright and dark presets under “Examples → E08”. Press `F5` for each. Check the tail for breathing and open the reading comparison. Compare bright and dark within **the same row**. Which one leaves less pump power? In “Normalized output power” read the total on the left and the comb without the pump on the right. Select “Link scales” before comparing heights. For one active pump divide `X_out` by X for the photon flux ratio to the input. Changing η for analysis updates the output readings and preserves the field.
2. Change the external coupling fraction to 0.8 in the completed normalized project. The intracavity field stays fixed. External efficiency becomes 0.64 times its previous value while interference changes the residual pump. This reinterprets the output at fixed normalized drive. Modeling a physical change in the coupling gap also requires reconsidering linewidth and input power. Restore the preset before comparing with the paper.

Check this analysis setting by hand. Take 50.305% for the dark 257-mode case and hold $F$ and $u_\mu$ fixed. Changing $\eta_{\rm ex}=1$ to 0.8 should give about $0.8^2\times50.305\%\simeq32.195\%$. If the sum no longer appears to be 1, check the implied internal loss in the balance equation. Keep the residual and comb power calculations independent.

## E08.3 Vary the mode window and the initial projection in separate experiments

<!-- routes:E08.3 -->

### Widen the mode window first

All presets use double-precision RK4. The 257-mode case takes 32000 steps of 0.0025. The 513-mode case takes 64000 steps of 0.00125. Both save 801 frames, with de-aliased FFT lengths of 525 and 1029 respectively. Comparing the two defaults also changes the time step. To isolate the window, first halve the 257-mode step to 0.00125, then compare with the continuous 513-mode projection at that same step.

**Observe.** In the replay, switch from 257 to 513 modes with continuous projection. The bright peak disappears, mean normalized intensity returns to the low branch at 0.17733, and both the internal comb fraction and the external efficiency approach zero. Halving only the 257-mode step still gave about 2.529% external efficiency for the bright case. The dark case retained about 50.305% under all these settings.

### Keep the window fixed and change only the preparation

On the desktop open both 513-mode continuous controls and both sampled 513-mode rectangles. Continuous projection integrates the ideal rectangle before retaining selected modes. The sampled preparation first takes 1024 uniform points over a turn. Write $x_n=n/1024$ for a point’s location around the ring, with $n=-512,\ldots,511$. Use the interior field only for $|x_n|<f/2$.

For the bright rectangle, $|n|<40.96$ leaves 81 points from −40 to 40. The dark rectangle has $|n|<204.8$, leaving 409 points from −204 to 204. With sampled complex values $U(x_n)$, the solver now receives coefficients

$$
u_\mu(0)=\frac{1}{1024}\sum_{n=-512}^{511}U(x_n)e^{-2\pi i\mu x_n}.
$$

The actual fractions entering the pump coefficient become $81/1024$ or $409/1024$, and the other modes also change. The integration FFT stays at 1029 points. Select the sampled rectangle in the replay. The bright peak returns. Read across each row below for a matched comparison. The paper specifies the widths and plateau fields without enough grid or edge information to fix every discrete coefficient.

| Calculation | Bright internal | Dark internal | Bright external | Dark external |
|---|---:|---:|---:|---:|
| Paper, Fig. 2 | 69.2% | 51.7% | 2.5% | 48.9% |
| 257 modes, continuous | 69.454% | 51.647% | 2.529% | 50.305% |
| 513 modes, continuous | CW | 51.647% | About 0 | 50.305% |
| 513 modes, sampled | 69.194% | 51.647% | 2.503% | 50.305% |

### Preparing a pulse and sustaining one

The two continuous projections agree on the common modes, but the wider window also retains more high frequencies from the edges. To isolate the effect of allowing additional modes to evolve, pad the same coefficients with zeros.

Extending the initial 257-mode rectangle to 513 modes by zero padding still led the bright case back to a uniform field. Instead form the pulse in 257 modes first, pad its final field to 513 modes and resume. The pulse persists. A further extension to 1025 modes gives about 2.503% external efficiency. Can the larger window support that branch? Can the specified rectangle reach its basin of attraction? These are separate tests.

### Check the reported precision

For the sampled 513-mode baseline, first check that the pulse persists in the tail and that ideal steady-state balance satisfies $|R_p+\eta_{\rm comb}-1|\le10^{-4}$. Express each reading in percent. Write $y_{\rm paper}$ for the published number and $y_0$ for the baseline. Halve the step from 0.00125 to 0.000625 for $y_h$, then extend to 1025 modes at this common step for $y_N$. Separately extend the baseline from $T=80$ to $T=120$ for $y_t$. Keep the same 1024 preparation samples in the larger window. Split the single discrete Nyquist coefficient equally between the two endpoint modes to avoid counting it twice.

Add the absolute changes from these three controls to the absolute difference from the publication, all in percentage points.

$$
S=|y_0-y_{\rm paper}|+|y_h-y_0|+|y_N-y_h|+|y_t-y_0| .
$$

The percentages below retain eight decimal places, enough to recover the five-place sums. Equal entries can still differ beyond this precision. Take differences along each row and return to the baseline column for the final term.

| Group and reading, % | $y_{\rm paper}$ | $y_0$ | $y_h$ | $y_N$ | $y_t$ |
|---|---:|---:|---:|---:|---:|
| Bright, internal | 69.2 | 69.19382265 | 69.19382265 | 69.19356760 | 69.19382265 |
| Bright, external | 2.5 | 2.50329854 | 2.50329854 | 2.50327398 | 2.50329854 |
| Dark, internal | 51.7 | 51.64666107 | 51.64666107 | 51.64666107 | 51.64666107 |
| Dark, external | 48.9 | 50.30498110 | 50.30498110 | 50.30498110 | 50.30498110 |

For example, the bright intracavity fraction is 69.19382% against 69.2% in the paper, a difference of about 0.00618 percentage points. Expanding the window at fixed step changes the result by about 0.000255 percentage points. The other two changes are negligible at this display precision. Summing the unrounded data gives

| Sampled preparation | $S$ for internal fraction, percentage points | $S$ for external efficiency, percentage points | Both below 0.05 percentage points? |
|---|---:|---:|---|
| Bright | 0.00643 | 0.00332 | Both pass |
| Dark | 0.05334 | 1.40498 | Both fail |

The published percentages have one decimal place. Use half the last digit, 0.05 percentage points, for this comparison only. It estimates neither experimental uncertainty nor an acceptable complex-field error. In the dark case 51.64666% looks close to 51.7%, but the difference alone exceeds the threshold.

A symmetric split-step Fourier solution of the LLE, sampled at 1024 points with step 0.0003125, gives about 2.503% and 50.305% external efficiency. The dark discrepancy persists across algorithms. The reversal of the efficiency ranking has qualitative support when both pulses exist. The residual pump reads about −0.110 and −3.037 dB. A balanced port is a check on the calculation at steady state. It cannot identify the authors’ discrete initial field.

**Can frequency weighting explain the dark discrepancy?** Assume pump frequencies of 193.5 THz and 210 THz in separate checks. Hold the normalized field fixed, with 0.600 W incident in each case. The output grid weights above give about 0.015020 W and 0.301830 W of through comb in the sampled 513-mode bright and dark cases. Positive and negative corrections nearly cancel and cannot explain the dark difference of about 1.405 percentage points. Both carrier frequencies are assumptions in this check.

## E08.4 Follow the measured power flow in Fig. 3(b) and identify the losses omitted in the ideal calculation

### Put the reference planes on chip

The experiment in Fig. 3 on p. 4 and the text on pp. 5–6 use a physical silicon nitride microring. Ring 1 has radius 100 µm, free spectral range about 231 GHz and loaded quality factor $7.7\times10^5$. The cold ring is overcoupled, with about 4.7 dB extinction. The authors measured the waveguide output in Fig. 3(a) with 10 GHz spectral resolution, plotting on-chip power against wavelength. The time-domain inset uses self-referenced cross-correlation. The incident pump is 656 mW here, distinct from the 600 mW in Fig. 2. [@sol-xue-efficiency]

The percentages in Fig. 3(b) fall into two groups. The 64.3% pump and 35.6% comb inside the circle use the cavity total and add to about 100% after rounding. Follow the arrows from input to output for a different 100% reference, the incident pump on chip. Check this second group term by term.

| Destination on chip | Fraction of input | Equivalent at 656 mW |
|---|---:|---:|
| Through-port residual pump | 35.5% | about 233 mW |
| New lines at the through port | 31.8% | about 209 mW |
| Loss labelled as absorbed | 32.7% | about 215 mW |

Cross-check the figures independently. The reported pump reduction of 4.5 dB gives $R_p=10^{-4.5/10}\simeq0.355$. Removing the pump gives $209/656\simeq0.319$. Conversely, 31.8% of the input yields 208.608 mW, which rounds to 209 mW. The individually rounded milliwatts add up to 1 mW too much. Sum the plotted fractions for the balance instead.

$$
0.355+0.318+0.327=1.
$$

Counting all the pump reduction as new lines would assign $1-0.355=0.645$ to conversion and include the losses. The ideal ring omits intrinsic channels such as material absorption and scattering. Figure 3(b) groups the loss under absorption and cannot separate those mechanisms. Fibre-to-chip and downstream losses lie outside these reference planes. Figure 4 on p. 5 uses another ring with a drop port. Its power belongs to a different experiment from ring 1.

Read the cold and effective resonances in Fig. 3(c) separately. The authors explain that the through port alone cannot reveal the intracavity pump field directly. They use modelling and retrieval to obtain an effective frequency offset of 119 MHz and width of 336 MHz. These are inferred values, while Fig. 2(d) uses a known simulated field.

**Further exploration.** With a fixed device and drive, vary the duty cycle of the initial dark interval. If different stationary widths emerge, compare the mean intracavity intensity, nonpump fraction and external efficiency. Which factor drives the change?

### What the comparison establishes

Answer three questions in sequence. How much power circulates? What fraction is in the new lines? How much reaches the chosen port? The bright state here has a larger internal fraction. The dark state delivers more because its mean intracavity intensity is higher and the pump is closer to effective resonance. Our runs support that ordering when both pulses form. Only the sampled bright case meets the paper’s precision for both quantities. The dark case misses both. Intrinsic loss also matters in Fig. 3(b). The comparison does not impose a universal efficiency ordering on bright and dark pulses.

Continue to E11. Keep the bright-pulse family, shift the pump resonance selectively and test whether pump injection and comb output can improve together.
