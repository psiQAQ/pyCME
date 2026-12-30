### Test the prediction in pyCME

[Normalized LLE](#units) · [Full width at half maximum](#observations) · [Scope of the evidence](#evidence)

Selecting an ID in the program prepares a fresh initial field. For a reading exercise, use the selector above the graph. The table highlights the chosen point. The six rows are independent.

<!-- routes:E05.3 -->

### Check Fig. 2(a) at six separately prepared points

1. Under “Examples → E05”, run the single-pulse preset at X = 10 and Δ = 10. Inspect the mean intensity or circulating power and the corresponding waveform near the end. Verify that the final window contains a single peak throughout, then compare the scaled width and peak reported on the desktop. Moving the slider changes the waveform while the statistics still cover the same final window.
1. Select the corresponding readings in the table below. The scaled width is 1.69296. With $d_2=1$ and FSR = 100 GHz as in this example, the physical width is $1.69296\sqrt{d_2}/(\sqrt X D_1)\simeq0.852$ ps.
1. Return to the menu to select Δ = 8 and 11, then try the three presets at X = 30. Compare the curves at equal Δ/X. Editing the detuning directly in the panel will leave the previously prepared pulse unchanged.

Dots show the half-height crossings from the 4096-point reconstruction around the full ring. A separate direct sum of the 81 final complex coefficients gives the 401 intensity samples within 1 rad of the centre. The dashed curve contains only the approximate core. Compare the peaks and then the tails. The background remains in the solid curve.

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

<!-- open:Calculate width and peak in Python from the same example ID -->

The `example` function takes the complete preset ID from the list above. Run the following Python code from the repository root in a configured pyCME checkout. It prepares the pulse, solves the equations and checks the final time window in memory.

~~~python
from pycme import example
from pycme.scaling import stationary_shape

project = example("E05-x10d10-v1")
result = project.run()
if result.status != "completed":
    raise RuntimeError(result.message)
shape, scaled = stationary_shape(project, result)
print(shape.count, scaled[0], scaled[1])
~~~

Expect one half-maximum region, $W\simeq1.69296189$ and $P_{\rm s}\simeq2.10903529$, in that order. If `stationary_shape` raises an error, check the single-peak, energy and shape conditions in the final window above. When switching to `E05-x30d30-v1`, start again at the `example` line to keep the trajectory and parameters together.

<!-- close -->

> This example tests the shape of a single pulse that can persist. These points cannot establish the probability of starting from noise or reveal the unstable branches. The original figure includes additional pump levels.

See Coen and Erkintalo, [Optics Letters 38, 1790 (2013)](https://doi.org/10.1364/OL.38.001790), Eqs. (1)–(2) and Fig. 2. The preparation approximation follows the [Supplementary Information of Herr et al.](https://arxiv.org/pdf/1211.0733#page=12).
