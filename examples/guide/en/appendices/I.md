# Quick reference for normalization conventions and engineering units

When comparing with a paper, underline four definitions first. Which frequency is subtracted from which to obtain detuning? How much of a freely decaying field remains after one time unit? Does the author give the applied drive amplitude or its squared modulus? What coordinate length corresponds to a round trip? These four questions often save more time than matching Greek letters one at a time.

## Look up a result by experimental question

In the table, $\rho$ is the normalized intensity of the uniform cavity field and $X=|F|^2$. Even at the same $X$ and $\alpha$, the preparation path and time spent at the operating point can change the observation. Choose a formula that answers your question.

| Question | Starting point | Conditions to check |
|---|---|---|
| How many CW branches are there? | [[eq:sol-cw]], solve $X=\rho[1+(\alpha-\rho)^2]$ | Stationary, uniform, single pump. Take nonnegative real roots. |
| Can we observe a bistable region? | [[eq:sol-fold]], two positive folds require $\alpha>\sqrt3$ | The input must also lie between the folds. Test the outer branches for stability against nonzero modes. |
| Which sideband pair grows first? | [[eq:sol-gain]], check $G_\mu>0$ for each integer mode | Symmetric dispersion, equal loss and small signals on a CW background. The condition $\rho>1$ is necessary but insufficient. |
| How much drive does the pulse need? | [[eq:sol-excess]], the pump supplies the extra dissipation | Subtract the steady background balance at the same parameters from the steady total balance, retaining the coherent cross term. |
| Where in detuning might a single pulse exist? | The weak-background fold in [Chapter 17](../chapters/17.md) and the bound $\pi^2X/8$ in [[eq:sol-phase]] | Large detuning, weak background and a narrow pulse. This estimate gives neither a stability boundary nor a capture probability. |
| How do the peak and width change? | The core peak $2\alpha$ in [Chapter 16](../chapters/16.md) and [[eq:sol-width]] | Anomalous second-order dispersion. Measure the full width at half the peak intensity. The full waveform includes a coherent background. |
| What sets the spectral envelope and the modulation of comb lines? | [[eq:sol-coeff]] and [[eq:sol-structure]] | Well-separated localized pulses of nearly identical shape and phase. Mode zero also contains the coherent background. |
| Which peak will breathe? | A pair of eigenvalues in [[eq:sol-local-linear]] crosses the imaginary axis | Near a Hopf bifurcation of a stationary localized solution. Far from the critical point, measure the period directly instead of extrapolating the linear frequency. |
| How much energy reaches the comb lines? | [[eq:sol-conversion]], relative to the external incident photon flux | Specify port, pump filtering and coupling conventions. To obtain power, weight each line by $\hbar\omega$. |

## From instrument readings to equations

This book takes $e^{-i\Phi_\mu}$ for the physical field and $e^{+i\mu\theta}$ for envelope synthesis. In the following table, $\kappa_r$ is the loaded energy decay rate of the pump mode. To convert a value in a multiple of Hz to angular frequency, multiply first by the unit scale and then by $2\pi$.

| Reading | Value in the dimensional equations | Relation to dimensionless variables |
| --- | --- | --- |
| Cold-cavity frequency $\nu_0$, THz | $\omega_0=2\pi\,10^{12}\nu_0$ | Cannot be inferred from dimensionless parameters alone |
| FSR, GHz | $D_1=2\pi\,10^9\,\mathrm{FSR}$ | $T_R=2\pi/D_1$ sets the time associated with an angular displacement |
| Loaded power FWHM $\delta\nu$, MHz | $\kappa_r=2\pi\,10^6\delta\nu$ | $T=\kappa_r t/2$, with $t$ in seconds |
| Intrinsic and external contributions to the pump linewidth, MHz | Multiply each by $2\pi\,10^6$, then sum | $\eta=\kappa_{{\rm ex},0}/\kappa_r$ |
| Red detuning $\nu_0-\nu_p$, MHz | $\Delta_0=2\pi\,10^6(\nu_0-\nu_p)$ | $\alpha=2\Delta_0/\kappa_r$ |
| Modal dispersion $D_2/(2\pi)$, MHz | Multiply the reading by $2\pi\,10^6$ | $d_2=D_2/\kappa_r$ |
| Single-photon frequency shift $g_0/(2\pi)$, Hz per photon | Multiply the reading by $2\pi$ | $u_\mu=\sqrt{2g_0/\kappa_r}\,a_\mu$ |
| Input power $P_{\rm mW}$, mW | $P_{\rm in}=10^{-3}P_{\rm mW}$ in W | $X=8g_0\eta P_{\rm in}/(\kappa_r^2\hbar\omega_p)$ |
| Phase as a fraction $p$ of one turn | $\phi_{\rm rel}=2\pi p$ in rad | $F=\sqrt X\,e^{i\phi_{\rm rel}}$ |

Enter numerical values in the units specified in the first column. For an angular frequency, do not multiply by $2\pi$ again. For a vacuum wavelength, first use $\nu=c/\lambda$. A red shift increases the pump wavelength and decreases its frequency, so $\Delta_0$ increases in our convention. For a power reading in dBm, use $P_{\rm in}[\mathrm W]=10^{(P_{\rm dBm}-30)/10}$. In particular, $0\,\mathrm{dBm}=1\,\mathrm{mW}$, whereas zero power has no finite value in dBm.

Two other loss measures are easily confused. For a waveguide power attenuation $a_{\rm dB}$ in $\mathrm{dB/cm}$, the attenuation coefficient is $\alpha_i=100(\ln10/10)a_{\rm dB}$ in $\mathrm m^{-1}$. The intrinsic loss rate of a uniform ring is then $\kappa_0=\alpha_i L/T_R$. Given the single-pass power cross-coupling ratio $\Theta$ of a coupler, the exact external ring-down rate is $\kappa_{\rm ex}=-\ln(1-\Theta)/T_R$. In general $\Theta$ differs numerically from the external fraction $\eta$ of the total loss.

## Reading time, detuning and dispersion conventions in the literature

| Source | Where to look | First conversion to this book’s notation |
| --- | --- | --- |
| Zhengyu Wang [@cav-wang2023] | pp. 47–50, Eqs. (3.8)–(3.13), (3.25)–(3.27) | Dimensional $\tilde a_\mu$ corresponds to $a_\mu$, dimensionless $a_\mu$ to $u_\mu$, and $\alpha_\mu$ to $\zeta_\mu$. Equation (3.26) has $\beta_2=d_2$, whereas $\beta_2$ in Eq. (3.27) is propagation dispersion. |
| Shuai Wan [@cav-wan2020] | pp. 17–21, Eqs. (2.18)–(2.39) | $\Omega_\mu$ is normalized modal detuning and $\tau$ is slow time. Use the negative-exponential carrier and positive-exponential angular synthesis in Eqs. (2.19) and (2.25), then test the second-order term in Eq. (2.31) on one mode. |
| Herr et al. [@cav-herr2012] | Supplementary Information, Eqs. (1)–(6) | $\zeta_\mu=\alpha+d_2\mu^2$ assumes only second-order dispersion. Use $\tau=T$. Match the photon energy conventions before comparing $f^2$ with $X$. |
| Herr [@cav-herr2013] | PhD thesis, p. 64, Eqs. (2.2)–(2.3) | The continuous estimate $\sqrt{\kappa/D_2}$ for minimum primary sideband spacing corresponds to $1/\sqrt{d_2}$, valid at ideal threshold with dominant anomalous second-order dispersion. |
| Herr et al. [@cav-herr2014] | Supplementary Information, pp. 1–2, Eqs. (1)–(3) | Each $A_\mu$ evolves relative to its own cold-cavity reference. Normalized $a_\mu$ corresponds to $u_\mu$. The sum uses half the index pairs with permutation weights. |
| Chembo and Menyuk [@cav-chembo2013] | Eqs. (4)–(9) | The transformation from the dimensional field to $\psi$ includes complex conjugation. The normalized second-order term is $-i(\beta/2)\partial_\theta^2$, giving $\beta=-2d_2$. |
| Brasch [@cav-brasch2016] | p. 35, Eqs. (2.40)–(2.42) | The second-order term is $-i\beta\partial_\theta^2$, giving $\beta=-d_2$. |
| Cole [@cav-cole2018] | pp. 19–20, Eqs. (2.12)–(2.16) | $\Delta\omega$ is the full linewidth, $\beta_2=-2d_2$, and the second derivative of the propagation constant is written separately as $k''$. |
| Yang [@cav-yang2019] | pp. 17–19, Eqs. (2.27)–(2.41) | The squared field magnitude initially represents energy. Divide by the photon energy for photon number. The angular coordinate is also rescaled. |
| Coen et al. [@cav-coen2013] | pp. 37–38, Eqs. (1)–(3) | $|E|^2$ is power, $\tau$ is fast time, $\delta_0$ is the phase detuning per round trip and $\alpha$ is the field loss per round trip. |

For $d_2>0$, change our angular coordinate to $x=\theta/\sqrt{2d_2}$. Then $d_2\partial_\theta^2=\partial_x^2/2$, but the length of one round trip also changes to $2\pi/\sqrt{2d_2}$. At the same physical mode count the fundamental wave number in $x$ is therefore $\sqrt{2d_2}$. Changing the coefficient while retaining a period of $2\pi$ would give the wrong spectral spacing.

## Four checks you can do by hand

**Check phase and magnitude separately.** Denote the cavity field in Wang’s Eqs. (2.2) and (2.6) on p. 23 by $a'$. The transformation $a=-i a'$ converts the $+i$ drive and $+i$ leakage terms to our convention. The drive then also agrees with Eq. (3.8) on p. 47. Equation (3.17) on p. 49 uses a Hamiltonian drive convention. For a drive of the form $-i\sqrt{2\kappa_{\rm ex}P_{\rm in}/(\hbar\omega_p)}$, using the same energy linewidth and incident power as for a real drive still leaves a factor of $\sqrt2$ in amplitude. A phase rotation cannot remove this factor. Check the port definitions against [[eq:cav-flux-balance]], then compare with the drive definition following Eq. (1) in Sec. I.A of the preprint supplement to [@cav-guidry2022].

**One pure mode fixes the dispersion sign.** Acting on $e^{i\mu\theta}$ with $\partial_\theta^2$ gives a factor of $-\mu^2$. If the modal equation contains $-iD_2\mu^2/\kappa_r$, the coefficient in the angular domain must be $+iD_2/\kappa_r$. If a minus sign appears, check for a redefined dispersion parameter or conjugation of the whole field. Replacing $\theta$ by $-\theta$ alone cannot change the sign of a second derivative.

**One unit of normalized intensity corresponds to half a linewidth.** From $|u|^2=2g_0|a|^2/\kappa_r$, setting $|u|^2=1$ gives $g_0|a|^2=\kappa_r/2$. A weak copolarized sideband experiences an additional factor of two in its XPM shift. This is distinct from the pump’s own SPM shift.

**Fixed pump power need not imply fixed normalized drive.** Hold $g_0$, the loaded linewidth and the external coupling constant. Suppose $f^2$ uses the cold-cavity photon energy and $X$ uses the actual pump photon energy. At the same incident power, $f^2/X=\omega_p/\omega_0$. For example, with red detuning, $f^2$ is slightly smaller. If a published sweep uses the former approximation, check which quantity was fixed in the simulation and which photon energy was used to convert back to watts.

## Example　Check the dispersion coefficient with one harmonic

A data set gives a full linewidth of $200\,\mathrm{MHz}$, a pump $300\,\mathrm{MHz}$ below the cold-cavity resonance and a second-order term $-i(\beta/2)\partial_\theta^2$ with $\beta=-0.02$. Then $\alpha=3$, $d_2=0.01$ and $D_2/(2\pi)=2\,\mathrm{MHz}$. For $\mu=10$ the normalized detuning is $3+0.01\times100=4$. Repeat in physical units. The integrated dispersion is $100\,\mathrm{MHz}$ multiplied by $2\pi$. Add the angular pump detuning and divide by the angular half-linewidth to obtain 4 again.

Now replace the second-order term of the source by $-i\beta\partial_\theta^2$, leaving $\beta=-0.02$ and all other readings unchanged. Recalculate the detuning at $\mu=10$ to see where a missing factor of $1/2$ shows up.

[Check the exercises and discussion questions](#answer-E)
