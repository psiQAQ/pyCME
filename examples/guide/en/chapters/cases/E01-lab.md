## Test the prediction in pyCME

[α, β and F²](#units) · [Pump and weak sidebands](#numerics) · [Scope of the quantitative conclusions](#evidence)

<!-- open:From the continuous wave to a 2 × 2 matrix · Substitute the parameters -->

The continuous wave $\psi_0$ satisfies $0=-[1+i(\alpha-\rho)]\psi_0+F$, where $\rho=|\psi_0|^2$. Taking the squared modulus gives $F^2=\rho[1+(\rho-\alpha)^2]$. Substituting $\alpha=1,\rho=1.2$ yields $F^2=1.248$. Here $\rho$ denotes the intracavity continuous-wave intensity.

Write $\psi=\psi_0+v$ and retain the first-order terms $2\rho v+\psi_0^2v^*$. The resulting two-component system for $(v_\mu,v_{-\mu}^*)$ has a matrix with first row $-1-iB,\ i\psi_0^2$ and second row $-i(\psi_0^*)^2,\ -1+iB$. Its characteristic equation is $(\lambda+1)^2=\rho^2-B^2$.

$$
B=\alpha-2\rho-\beta\mu^2/2,\qquad\Gamma_\mu=-1+\operatorname{Re}\sqrt{\rho^2-B^2}
$$

<!-- open:Why solve for both sidebands together? How do we prepare the growing mode? -->

Write $v=\sum_\mu v_\mu e^{i\mu\theta}$. The coefficient of the conjugate field $v^*$ at $\mu$ is exactly $v_{-\mu}^*$. For a perturbation of a mirror-symmetric mode pair varying as $e^{\lambda T}$, the characteristic determinant is $(\lambda+1+iB)(\lambda+1-iB)-|\psi_0|^4$. Set it to zero and choose the branch with the larger growth rate.

$$
\begin{aligned}v_{-\mu}^*&=\frac{\lambda+1+iB}{i\psi_0^2}v_\mu\\ g_{\rm meas}&=\operatorname{slope}_T\left(\ln\sqrt{|u_{+\mu}|^2+|u_{-\mu}|^2}\right)\end{aligned}
$$

The preset takes the complex conjugate of the mirror component given above and assigns it to the negative mode. This reduces the influence of the decaying eigenmode on the early-time fit. Take the natural logarithm of the combined field amplitude and fit a straight line against T. Taking the logarithm of the two lines’ total photon number would double the slope.

<!-- close -->

$\Gamma$ is the logarithmic slope of the field amplitude per unit $T$. The logarithmic slope of the power is $2\Gamma$. With $\beta=-0.04$, the continuous maximum lies at $\sqrt{70}\simeq8.37$. Compare neighboring integer modes. For $\mu=8$ we have $B=-0.12$ and $\Gamma\simeq0.193985$. At $\rho=1$ the continuous critical index is $\sqrt{50}$. The discrete mode $\mu=7$ crosses zero gain only at $\rho\simeq1.0002084$.

<!-- close -->

<!-- lab:gain -->

### Repeat the calculation

1. Open “Examples → E01 → Small-signal gain”. The preset uses the corresponding continuous wave and growing eigenvector. The normalized positive-sideband amplitude is $10^{-6}$, equivalent to $0.01\,\sqrt{\text{photons}}$. Run the calculation and compare Γ with the logarithmic slope of the combined amplitude of modes ±8 over T = 0…4.
1. Select “E01 Growth from weak noise” and run to T = 100. Keep the fixed dB reference and drag the slow-time slider to track modes ±8 and their harmonics. The Kerr calculation separates the pumped mode to reduce roundoff in weak sidebands in the presence of a strong background.
1. In the weak-noise preset, select “Polynomial” and change D₂/2π from 4 to 8 MHz. First set β to −0.08 in the plot above and predict maximum gain at ±6. Click “Run” and inspect the final state. A normalized RMS amplitude of 10⁻⁶ per mode in this preset corresponds to $0.01\,\sqrt{\text{photons}}$ in the panel.
1. Choose “Save project as” for the input JSON. Under “File → Export”, choose “Result HDF5” for the complex field from the last run and “Current spectrum CSV” for the selected frame. Open the JSON, check E01-noise-v1 and the edited fields, then choose “Examples → Restore literature preset”. The exported results remain intact.

| Check | Reference | Local CPU calculation |
| --- | --- | --- |
| Linear gain | Eq. (32), 0.193984924528 | 0.193984924524 |
| First sample with $|u|\ge0.001$ | Local diagnostic, sampling interval 0.5 | $T=49,\ \mu=\pm8$ |
| Primary comb spacing | Fig. 8(d), 8 FSRs | Three strongest lines on either side at 8, 16 and 24 |

Figure 8 does not specify every noise sample. Here PCG64 with seed 42 generates circular complex Gaussian noise over $\mu=-32,\ldots,32$, with an RMS complex amplitude of 10⁻⁶ per mode. Draws go to modes 0, +1, −1, +2, −2 and so on. The run uses 97 modes, $M=196$ and RK4 with $\Delta T=0.01$. Halving the step gives a maximum relative complex-field difference of 5.39 × 10⁻¹⁰ over the trajectory. Expanding to 193 modes and halving the step gives a maximum relative difference of 7.11 × 10⁻⁷ on the common modes. The primary comb spacing remains 8 FSRs throughout these tests.

On an RTX 4070 Ti SUPER with CuPy 14.3.0, the prepared pair gave a growth rate within 4.4 × 10⁻¹² of theory and a maximum framewise relative field L₂ difference of 1.71 × 10⁻¹⁶ from the CPU at the same step. Of 32 GPU noise runs with seeds 42–73, 30 detected ±8 first, one detected ±9 first, and one detected both in the same frame. All crossed the threshold. Only 13 ended with 8, 16 and 24 as their strongest three pairs. Another 18 ended with 8, 16 and 7, and one with 8, 7 and 9. Older projects assigned draws from negative to positive mode indices. Open the old project to recover the seed 42 crossing at T = 51.

> These tests verify the linear gain and the primary spacing for this sample. The eight periods of a Turing roll pattern do not establish the presence of eight solitons. Changing the noise realization may change which mode grows first and which primary comb survives.

<!-- open:Check the effect of changing dispersion -->

Hold $\rho=1.2$ fixed and take $\beta\simeq-0.08$. Setting $B=0$ moves the continuous optimum from $\sqrt{70}$ to $\sqrt{35}\simeq5.92$. Substitution into the integer-mode formula gives, at $\mu=6$, $B\simeq0.04,\ \Gamma\simeq0.19933$.

For the D₂ in step 3, retaining seed 42 and the original time grid, the first sample above threshold in the local run is at $T=54.5,\ \mu=\pm6$. By T = 100 the three strongest lines on each side lie at $|\mu|=6,12,18$. The 6 FSR spacing belongs to the modified input. Use the original preset for comparison with Fig. 8(d).

<!-- close -->

<!-- open:Equivalent physical scales and sources -->

The conversion uses $\kappa/2\pi=200$ MHz, $g_0/2\pi=1$ Hz, $\kappa_{\rm ex}/\kappa=0.5$, an FSR of 100 GHz and $\omega_0/2\pi=193.5$ THz, with $D_2=-\beta\kappa/2$. These equivalent scales give the watts and seconds displayed in the panel. The comparison with the paper uses normalized quantities only. Separating the pump in the calculation retains feedback into the central mode.

Godey et al., [Phys. Rev. A 89, 063814 (2014)](https://doi.org/10.1103/PhysRevA.89.063814), Eqs. (11), (27), (30)–(34), Figs. 8 and 10. Compare the [three-mode derivation by Herr et al.](https://arxiv.org/pdf/1111.3071#page=11) and Sec. 3.3.1 of Zhengyu Wang’s dissertation on thermal effects and frequency stabilization in microresonator frequency combs.

<!-- close -->
