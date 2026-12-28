## Test the prediction in pyCME

[Normalized LLE](#units) · [Full width at half maximum](#observations) · [Scope of the evidence](#evidence)

<!-- open:From angle to normalized pulse width · Substitute the parameters -->

Let $d_2=D_2/\kappa$ and define normalized fast time as $\tau=\theta/\sqrt{d_2}$. For anomalous dispersion, $i d_2\partial_\theta^2\psi$ becomes $i\partial_\tau^2\psi$. At large detuning, neglect the drive, loss and weak background in the core of the localized pulse. After removing a constant phase, the real stationary envelope approximately satisfies $v^{\prime\prime}-\Delta v+v^3=0$.

Try $v=A\operatorname{sech}(b\tau)$. Differentiating twice using $\operatorname{sech}(x)=1/\cosh(x)$ gives $v^{\prime\prime}=b^2v-(2b^2/A^2)v^3$. For the equation to hold at every $\tau$, the linear and cubic coefficients must vanish separately.

$$
(b^2-\Delta)v+(1-2b^2/A^2)v^3=0,\quad b^2=\Delta,\quad A^2=2\Delta
$$

The intensity is $v^2$. At half maximum, $\operatorname{sech}^2(b\tau)=1/2$, or equivalently $\cosh(b\tau)=\sqrt2$. Subtract the left crossing from the right to obtain the full width. Using half of the field amplitude by mistake would replace $\sqrt2$ with 2.

$$
Y_{\rm peak}\simeq2\Delta,\qquad\Delta\tau_{\rm FWHM}\simeq \frac{2\operatorname{arcosh}\sqrt{2}}{\sqrt\Delta}
$$

The figure uses $\Delta/X$ on the horizontal axis. The vertical axes give the width multiplied by $\sqrt X$ and the peak divided by $X$. At $X=\Delta=10$, the approximation predicts 1.763 and 2, respectively. For a direct comparison with the solid numerical curves in the reference figure, we also need the effects of the background, loss and pump.

<!-- close -->

### Check Fig. 2(a) at six separately prepared points

1. Under “Examples → E05”, run the single-pulse preset at X = 10 and Δ = 10. Inspect the mean intensity or circulating power and the corresponding waveform near the end. Verify that the final window contains a single peak throughout, then compare the scaled width and peak reported on the desktop. Moving the slider changes the waveform while the statistics still cover the same final window.
1. Select the corresponding readings in the table below. The scaled width is 1.69296. With $d_2=1$ and FSR = 100 GHz as in this example, the physical width is $1.69296\sqrt{d_2}/(\sqrt X D_1)\simeq0.852$ ps.
1. Return to the menu to select Δ = 8 and 11, then try the three presets at X = 30. Compare the curves at equal Δ/X. Editing the detuning directly in the panel will leave the previously prepared pulse unchanged.

<!-- lab:scaling -->

<!-- open:Pulse preparation and convergence checks -->

Take the smallest positive root of the continuous-wave equation $Y_0[1+(\Delta-Y_0)^2]=X$. The background is $\sqrt X/[1+i(\Delta-Y_0)]$. Add a periodic extension of the analytic pulse centered at $\theta=0$ and initialize the modes with its Fourier coefficients and the background.

$$
\begin{aligned}u_\mu&=\delta_{\mu0}\psi_0+e^{i\phi}\sqrt{\frac{d_2}2}\operatorname{sech}\left(\frac{\pi\mu}{2}\sqrt{\frac{d_2}\Delta}\right)\\ \phi&=\arccos\sqrt{\frac{8\Delta}{\pi^2 X}},\quad 0\le\phi\le\frac{\pi}2\end{aligned}
$$

To obtain the modal coefficients above, expand the periodic extension of $\sqrt{2\Delta}\operatorname{sech}(\theta\sqrt{\Delta/d_2})$ in a Fourier series. Combine the integrals over successive periods into one integral over the real line, use $\int_{-\infty}^{\infty}\operatorname{sech}(x)e^{-ikx}\,\mathrm dx=\pi\operatorname{sech}(\pi k/2)$ and divide by $2\pi$.

The phase approximation balances pulse loss against pump injection. In the core approximation with negligible background, $\int v^2\,\mathrm d\tau\simeq\sqrt X\cos\phi\int v\,\mathrm d\tau$. Substituting $\int v^2\,\mathrm d\tau=4\sqrt{\Delta}$ and $\int v\,\mathrm d\tau=\pi\sqrt2$ gives the expression above. If the square root exceeds 1, no real phase satisfies this approximation. After preparation, integrate the full driven, lossy equation.

Use d₂ = 1, 81 modes and RK4 with normalized step 0.00125. Hold to T = 30 and examine 51 frames from T = 25…30. On a periodic grid of 4096 points, use linear interpolation on both sides of the highest peak without subtracting the background. Require one region above half maximum throughout this window, a relative peak-to-peak energy variation below 10⁻⁵ and peak-to-peak variations in both scaled width and scaled peak no greater than 0.0005. Inspect the final window with the slider. If you see several peaks, breathing or drift, do not interpret the result as a stationary single pulse.

We reran all six presets on an RTX 4070 Ti SUPER with CuPy 14.3.0, taking 24000 steps per preset. Against CPU runs at the same step, the maximum framewise relative L₂ difference in the complex field was 2.90 × 10⁻¹². Both scaled observables agreed to within an absolute difference of 7 × 10⁻¹⁴. This check covers only the specified prepared states.

The largest change was about 0.000102 across four tests that halved the step, widened the window to 113 modes, increased the fast-time grid to 8192 points or extended the hold to T = 45. Doubling the normalized period with d₂ = 0.25 and 161 modes gave a maximum change of about 0.000051. The equivalent physical scales are the same as in E01. Changing the detuning outside the presets does not automatically prepare a new initial pulse.

<!-- close -->

> This example tests the shape of a single pulse that can persist. These points cannot establish the probability of starting from noise or reveal the unstable branches. The original figure includes additional pump levels.

See Coen and Erkintalo, [Optics Letters 38, 1790 (2013)](https://doi.org/10.1364/OL.38.001790), Eqs. (1)–(2) and Fig. 2. The preparation approximation follows the [Supplementary Information of Herr et al.](https://arxiv.org/pdf/1211.0733#page=12).
