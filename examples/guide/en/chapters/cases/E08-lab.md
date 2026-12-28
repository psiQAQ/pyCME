## Recompute Fig. 2

Fix the radius at 231 µm, FSR at 100 GHz, $\gamma=1$ W⁻¹m⁻¹, pump at 600 mW, cold-cavity detuning at 0.1 rad per trip and power coupling at 0.0122. The authors used a split-step Fourier calculation without thermal effects. A single-bus normalized model with zero internal loss avoids guessing an unspecified pump wavelength. Apply the [preceding conversion](#E07) with $t_R=10$ ps and $\ell=0.0061$ to find

$$
\alpha=\frac{0.1}{\ell}\simeq16.39344,\quad
X=\frac{\gamma L\Theta P_{\rm in}}{\ell^3}\simeq46.80728,\quad
d_2=-\frac{\beta_2 L D_1^2}{2\ell}\simeq\pm0.00939338 .
$$

Use the [complex rectangle projection](#E06) with low and high intensities about 0.17733 and 17.67715. For the bright case use anomalous dispersion −200 ps²/km and a 0.8 ps upper-state rectangle on the lower state. For the dark case use normal dispersion +200 ps²/km and a 4 ps lower-state rectangle on the upper state. Dispersion sign, background and initial width change together. Double-precision RK4 takes 32000 steps of 0.0025 at 257 modes and 64000 steps of 0.00125 at 513 modes. Both save 801 frames. The 257- and 513-mode windows use de-aliased FFT lengths 525 and 1029.

<!-- lab:darkPort -->

1. Open the 257-mode bright and dark presets under “Examples → E08”. Press `F5` for each. Check the tail for breathing and open the reading comparison. Compare bright and dark within **the same row**. Which one leaves less pump power? For relative output photon flux, the left axis shows the total and the right axis the comb without the pump. Choose “Link scales” before comparing heights. Changing η for analysis updates the output readings and preserves the field. The photon flux ratio is dimensionless.
2. Switch to the continuous projection at 513 modes. Check whether the bright pulse survives. Then try the sampled rectangle. Of 1024 equidistant points around the ring, 81 lie strictly inside the bright rectangle and 409 inside the dark one. Only the preparation changes here. The integrator still uses a 1029-point FFT.
3. Change the external coupling fraction to 0.8 in the completed normalized project. The intracavity field stays fixed. External efficiency becomes 0.64 times its previous value while interference changes the residual pump. This reinterprets the output at fixed normalized drive. Modeling a physical change in the coupling gap also requires reconsidering linewidth and input power. Restore the preset before comparing with the paper.

| Calculation | Bright internal | Dark internal | Bright external | Dark external |
|---|---:|---:|---:|---:|
| Paper, Fig. 2 | 69.2% | 51.7% | 2.5% | 48.9% |
| 257 modes, continuous | 69.454% | 51.647% | 2.529% | 50.305% |
| 513 modes, continuous | CW | 51.647% | About 0 | 50.305% |
| 513 modes, sampled | 69.194% | 51.647% | 2.503% | 50.305% |

## Preparing a pulse and sustaining one

Extending the initial 257-mode rectangle to 513 modes by zero padding still led the bright case back to a uniform field. Instead form the pulse in 257 modes first, pad its final field to 513 modes and resume. The pulse persists. A further extension to 1025 modes gives about 2.503% external efficiency. Can the larger window support that branch? Can the specified rectangle reach its basin of attraction? These are separate tests.

For the sampled 513-mode rectangles, halve the step from 0.00125, expand to 1025 modes at that common step, and independently extend the original run to $T=120$. For each percentage sum the absolute changes from these three controls and add the absolute difference from the paper. The bright internal and external totals are about 0.00643 and 0.00332 percentage points. Both are below half the last reported digit, 0.05. The dark totals, about 0.05334 and 1.40498 percentage points, both fail. This check applies to the specified preparation and the displayed precision.

A symmetric split-step Fourier solution of the LLE, sampled at 1024 points with step 0.0003125, gives about 2.503% and 50.305% external efficiency. The dark discrepancy persists across algorithms. The reversal of the efficiency ranking has qualitative support when both pulses exist. The residual pump reads about −0.110 and −3.037 dB. A balanced port is a check on the calculation at steady state. It cannot identify the authors’ discrete initial field.

<!-- open:Retrieve the effective resonance from the complex pump mode -->

Why does equal cold-cavity detuning lead to different pump injection? Power transferred into other teeth acts as an additional loss for the pump. Following Eqs. (2)–(3) and Fig. 2(c,d), define a complex round-trip coefficient $Z$. Use the final complex $u_0$, retaining its phase relative to the drive.

$$
Z=\frac{\ell F}{u_0}=\ell_{\rm eff}+i\delta_{\rm eff},\qquad
R_p=\left|1-\frac{\Theta}{Z}\right|^2,\qquad \Theta=2\ell=0.0122 .
$$

Take the real part and use $\operatorname{Re}(F^*u_0)=I$ at steady state. Define the frequency offset as **laser minus effective resonance** and $B$ as the full power linewidth. The effective quantities describe the pump response of the selected comb state.

$$
\ell_{\rm eff}=\ell\frac{I}{|u_0|^2}=\frac{\ell}{1-C_{\rm in}},\qquad
\Delta\nu_{\rm eff}=-\frac{\delta_{\rm eff}}{2\pi t_R},\qquad
B=\frac{\ell_{\rm eff}}{\pi t_R}.
$$

Vanishing through pump requires $Z=\Theta$. The effective detuning must vanish and the pump must reach effective critical coupling. Without internal loss this second condition requires $C_{\rm in}=1/2$. The fraction alone cannot give the sign of detuning.

| State | Published offset / width | Sampled rectangle, 513 modes | Retrieved $\ell_{\rm eff}$ |
|---|---:|---:|---:|
| Bright | −1800 / 628 MHz | −1812 / 630 MHz | 0.01980 |
| Dark | +204 / 400 MHz | +199 / 402 MHz | 0.01262 |

The dark state is close to the target loss 0.0122 and about half a linewidth from resonance. The bright state lies nearly three linewidths away. This explains the efficiency ranking. To check the linewidth from the GUI, use the internal fraction as a decimal in the expression above. The real part retrieved independently from the complex pump should agree.

<!-- close -->

**Further exploration.** With a fixed device and drive, vary the duty cycle of the initial dark interval. If different stationary widths emerge, compare the mean intracavity intensity, nonpump fraction and external efficiency. Which factor drives the change?
