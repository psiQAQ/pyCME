## Test the prediction in pyCME

> Select CPU as the computational backend before running this preset. E02 uses 101 modes and adaptive DOP853. Check the power steps independently if you change the integration method or mode window.

[Integrated dispersion and sweeps](#model) · [ζ₀ and slow time](#units) · [Intracavity power and the through port](#observations)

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

The intracavity energy plot weights the photon count of each mode by $\hbar\omega_\mu$ and displays the energy in pJ. When comparing with the paper, distinguish intracavity energy, normalized mean intensity and through-port power. Take a 100 mW pump at 193 THz, critical coupling and $Q=2\times10^8$. Then $\kappa/2\pi=965$ kHz. With $n_0=1.37$, $n_2=0.9\times10^{-20}$ m²/W and an effective mode volume of 5.6 × 10⁻¹³ m³, the expression $\hbar\omega_0^2cn_2/(n_0^2 V)$ gives $g_0\simeq3.981\times10^{-4}$ rad/s per photon.

<!-- close -->

<!-- lab:steps -->

### Follow one downward step in slow time

1. Choose “Examples → E02 Power steps during a sweep” and run with seed 42. Number the sweep samples from j = 1, with $T=(j-1)/4$ and $\zeta_0=-10+45T/240$. Frame 721 corresponds to $T=180,\ \zeta_0=23.75$, or about 59.374 µs.
1. Drag the slow-time slider to frames 721, 769 and 817. Select “Compare readings” at each frame. The first two show five regions above half maximum as the mean intensity rises from 2.203 to 2.340. By frame 817 only four remain, and the intensity has dropped to 2.026. Switch the spectrum to dB and inspect how the modulation of the comb lines changes.
1. Change only the seed to 43. Run again and switch the table to the new seed. Compare the counts at the same detuning and record which steps persist and which change position. Finally, restore the literature preset.

<!-- open:Convert normalized intensity to watts -->

The reference round-trip time is $T_R=2\pi/D_1$. The equivalent mean circulating power is $E/T_R$, where $E=\sum_\mu\hbar\omega_\mu|a_\mu|^2$ weights each mode by its cold-cavity photon energy. If we approximate all photon energies by $\hbar\omega_0$, multiply the normalized mean intensity by $\hbar\omega_0\kappa/(2g_0T_R)\simeq34.28$ W. The through-port amplitude is $s_\mu=\delta_{\mu0}s_{\rm in}-\sqrt{\kappa_{\rm ex}}\,a_\mu$. At the pump, first subtract the fields coherently. The squared modulus gives the photon flux, which we multiply by the corresponding photon energy to obtain power. The subscript $\mu$ is the mode index.

<!-- close -->

<!-- open:Which conditions were supplied for this calculation? -->

Sweep linearly from $\zeta_0=-10$ to 35, stop at $T=240$ and hold until 250. Draw initial amplitudes from a circular complex Gaussian distribution with a mean of half a photon per mode. Approximate the cold-cavity center by the nominal pump frequency. Keep the input power in watts fixed and use the instantaneous pump frequency to convert it to photon flux. DOP853 uses a relative tolerance of 10⁻⁹ and an absolute tolerance of 10⁻¹⁰. The paper did not specify the complete schedule or the array of random initial fields.

Tightening only the relative tolerance to 10⁻¹⁰ changes the count in frame 721 from five to six. Expanding only the mode window to 151 modes and setting the added modes to zero initially changes the final count from one to five. The relationship between steps and pulse loss is a qualitative comparison here. The count at each frame has not converged. The five pulse positions from the separate 501-mode calculation do not serve as targets for this experiment.

<!-- close -->

Source material comes from Herr et al., [Nature Photonics 8, 145 (2014)](https://doi.org/10.1038/nphoton.2013.343), Methods and the blue trace in Fig. 3. The orange reverse sweep and thermal drift lie outside the scope of this experiment.
