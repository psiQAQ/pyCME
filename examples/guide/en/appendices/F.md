# Soliton asymptotics, pump phase, existence range and scaling

[Dissipative Kerr soliton formation](../chapters/16.md) used a conservative equation to solve for the pulse core. Here we retain the background and drive to show how the phase needed to offset losses, the normalization of the spectrum, the estimated existence range and the conversion efficiency all arise from the same description. We assume $F=\sqrt X>0$, $d_2>0$ and $\alpha>0$, with equal total linewidths and coupling fractions across modes.

## Identifying the small parameter

Introduce $\xi=(\theta-\theta_0)\sqrt{\alpha/d_2}$ and $U=\sqrt{2\alpha}\,V$. Divide the steady-state form of [[eq:sol-lle]] by $i\alpha\sqrt{2\alpha}$ to obtain

$$
V_{\xi\xi}-V+2|V|^2V+\frac{i}{\alpha}V
-\frac{iF}{\sqrt{2}\,\alpha^{3/2}}=0 .
$$

When $\alpha\gg1$ and $X/\alpha$ is of order unity, the normalized loss and drive are both $O(\alpha^{-1})$. The leading-order solution $V=e^{i\phi}\operatorname{sech}\xi$ admits an arbitrary constant phase. The drive constrains this phase. We also need $2\pi\sqrt{\alpha/d_2}\gg1$ so that the central pulse overlaps only weakly with its neighboring periodic copies. Large detuning alone will not justify replacing the ring by an infinite interval if the pulse remains broad in angle.

## Determine the phase from global balance

Let $b$ be the exact low-intensity CW solution and define $p=U-b$ and $p_0=\langle p\rangle$. Subtracting $|b|^2=F\operatorname{Re}b$ from the steady-state balance for the total field gives the exact relation

<!-- eq:sol-excess -->
$$
\langle|p|^2\rangle+2\operatorname{Re}(b^*p_0)
=F\operatorname{Re}p_0 .
$$

For an isolated pulse $p\simeq e^{i\phi}\sqrt{2\alpha}\operatorname{sech}\xi$, use $\int_{-\infty}^{\infty}\operatorname{sech}\xi\,d\xi=\pi$ and $\int_{-\infty}^{\infty}\operatorname{sech}^2\xi\,d\xi=2$ to find

$$
p_0\simeq e^{i\phi}\sqrt{d_2/2},\qquad
\langle|p|^2\rangle\simeq\frac{2}{\pi}\sqrt{d_2\alpha}.
$$

Under the large-detuning scaling above, $b=O(\alpha^{-1/2})$, so the cross term relative to the pulse energy is $O(\alpha^{-1})$. Neglecting it at leading order gives the phase relation and upper-bound estimate in [@cav-herr2014], Supplementary Information, Eqs. (11)–(12) and (17),

<!-- eq:sol-phase -->
$$
\cos\phi\simeq \frac{\sqrt{8\alpha}}{\pi F},
\qquad
\alpha_{\max}\simeq\frac{\pi^2 X}{8}.
$$

This derivation uses global balance. It determines only the cosine and cannot establish the stability of either phase branch. Using the positive $\arccos$ branch to construct an initial field is a choice of preparation. Near the upper bound the phase approaches zero, where even a small higher-order correction can appreciably change the angle recovered from the inverse cosine.

**Assess the approximation.** Take $\alpha=X=10,\ d_2=0.02$. The lower CW root $\rho_b\simeq0.10102$ gives $b\simeq0.03195-0.31623i$. The leading-order phase is $\phi\simeq0.45030$ and $p_0\simeq0.09003+0.04352i$. Substituting the background and pulse into [[eq:sol-excess]] gives about 0.26293 on the left and 0.28471 on the right. The relative discrepancy of about 7.6% arises from treating an approximate pulse as an exact steady state. Refining the grid indefinitely would not remove it. Let the initial field evolve and then examine the residual of the full equation to distinguish approximation error from discretization error.

## Background fold and existence interval

At fixed $X$, as $\alpha$ increases, the fold where the low background and middle branch meet satisfies

$$
X=\rho_-(\alpha)\left[1+(\alpha-\rho_-(\alpha))^2\right],
\quad
\rho_-(\alpha)=\frac{2\alpha-\sqrt{\alpha^2-3}}3 .
$$

This is the lower intracavity fold intensity, corresponding to the higher input fold at fixed detuning. For $\alpha\gg1$, we have $\rho_-\simeq\alpha/3$, so $X\simeq4\alpha^3/27$, which gives $\alpha_{\uparrow}\simeq3(X/4)^{1/3}$. In the large-detuning approximation for an isolated bright pulse on a low background away from its center, a common starting interval for a search is

$$
3(X/4)^{1/3}\ \lesssim\ \alpha\ \lesssim\ \pi^2X/8
$$

See [@sol-coen], Fig. 1 and pp. 1790–1791. The lower endpoint comes from the background fold and the upper endpoint from the net energy injected into the pulse. Neither tests the linear stability of the localized solution. At weaker drive, solve for the CW folds exactly, first checking whether they exist at all. Higher-order dispersion, finite circumference and pulse interactions can all shift the actual boundaries away from this interval.

## Pulse spectrum and three distinct phases

To avoid truncating the pulse at the seam of the ring, take the infinite-line expression for $p$ and sum copies separated by $2\pi$. In the Fourier coefficient of order $\mu$ of this periodic sum, the integrals over individual periods combine into one integral over the real line. Use the identity

$$
\int_{-\infty}^{\infty}\operatorname{sech}\xi\,e^{-ik\xi}d\xi
=\pi\operatorname{sech}\left(\frac{\pi k}{2}\right)
$$

to obtain

<!-- eq:sol-coeff -->
$$
u_\mu\simeq b\,\delta_{\mu,0}+
e^{i\phi-i\mu\theta_0}\sqrt{\frac{d_2}{2}}\,
\operatorname{sech}\!\left(\frac{\pi\mu}{2}\sqrt{\frac{d_2}{\alpha}}\right).
$$

When we use this expression to prepare the initial field, truncating the spectrum projects the periodic sum onto the retained modes. When we interpret it as a physical solution, we also incur error by neglecting pulse deformation. Compare [@cav-herr2014], Supplementary Information, Eqs. (20)–(22), and [@sol-lucas], Eqs. (2)–(3).

The expansion distinguishes three phases.

1. $\phi$ is the phase of the pulse component relative to the **incident drive**. If the drive phase changes from zero to $\chi$, multiply the entire steady state by $e^{i\chi}$.
2. The **intracavity pump line** has amplitude $u_0=b+p_0$. Its phase offset from the linear phase extrapolated from the other comb lines is $\arg(b+p_0)-\phi$, generally different from either $\arg b$ or $\phi$. The example above gives about $-1.60\,{\rm rad}$ for this particular approximate initial field.
3. The **through-port pump field** is the coherent sum of the incident and leaking cavity fields, so we must also apply the port transformation. Wang and colleagues varied the pump-line phase and measured the autocorrelation in a device with a drop port. In [@sol-wang], Figs. 5–6, they inferred an intracavity pump-line phase offset of about $+0.42\,{\rm rad}$ relative to the comb spectrum for their device and phase convention. Before comparing experiments, check the sign of the positive-frequency exponential, the reference port and how the global and linear spectral phases were removed.

## Full width at half maximum and spectral sampling

Start with the pulse contribution in [[eq:sol-coeff]] and set $c=\operatorname{arcosh}\sqrt2$. The intensity full width at half maximum of the continuous envelope is

$$
\Delta\mu_{\rm FWHM}\simeq\frac{4c}{\pi}\sqrt{\frac{\alpha}{d_2}},
\qquad
\Delta f_{\rm FWHM}=\frac{D_1}{2\pi}\Delta\mu_{\rm FWHM}.
$$

Multiplying by [[eq:sol-width]] gives $\Delta f_{\rm FWHM}\Delta\tau_{\rm FWHM}\simeq4c^2/\pi^2\simeq0.31483$. This expression uses ordinary frequency and full intensity widths. For angular frequency, multiply the product by $2\pi$. When the width spans only a few mode intervals, specify whether you fitted a continuous envelope, interpolated between neighboring samples or used a particular comb line as a reference. Section IV of [@sol-gartner] defines a discrete width at half the power in the first unpumped mode, providing a useful comparison with the continuous envelope.

## Conversion efficiency from photon flux in unpumped modes

For a single bus waveguide, the squared modulus of the incident amplitude $s_{\rm in}$ is a photon flux. Under the coupling phase convention of this book, $s_{{\rm out},\mu}=s_{\rm in}\delta_{\mu,0}-\sqrt{\kappa_{\rm ex}}a_\mu$. Write $\eta=\kappa_{\rm ex}/\kappa$. Then

<!-- eq:sol-conversion -->
$$
\begin{aligned}
\frac{s_{{\rm out},0}}{s_{\rm in}}&=1-\frac{2\eta u_0}{F},\\
\eta_{\rm comb}^{(N)}
&=\frac{\sum_{\mu\ne0}|s_{{\rm out},\mu}|^2}{|s_{\rm in}|^2}
=\frac{4\eta^2}{X}\left(\langle|U|^2\rangle-|u_0|^2\right).
\end{aligned}
$$

The superscript $N$ denotes a photon-flux ratio. For the exact optical power ratio, weight the numerator mode by mode by $\hbar\omega_{{\rm out},\mu}$ and multiply the denominator by $\hbar\omega_p$. In the narrowband approximation the photon-flux ratio estimates the power ratio. A physical argument is needed for the actual output frequencies. In particular, do not substitute cold-cavity eigenfrequencies automatically. For mode-dependent external coupling, retain $\kappa_{{\rm ex},\mu}$ inside the sum. Equation (1) of [@sol-xue-efficiency] defines conversion efficiency using the bus output power with the residual pump removed. Equations (8) and (11) of [@sol-gartner] distinguish intracavity and external definitions.

**How can η change after a run?** In an uncalibrated model with uniform linewidth and external coupling across modes, retain the complex drive $F=\sqrt X\,e^{i\phi}$. Substitute the same normalized field, $0<\eta\le 1$ and $X>0$ into [[eq:sol-conversion]]. Parseval's identity gives two relative output traces.

$$
R_{\rm comb}=\frac{4\eta^2}{X}\sum_{\mu\ne0}|u_\mu|^2,\qquad
R_{\rm total}=R_{\rm comb}+\left|1-\frac{2\eta u_0}{F}\right|^2.
$$

At fixed complex drive, increasing η from 0.25 to 0.5 quadruples the comb contribution. The coherent pump term prevents the same simple scaling of the total. These relations also hold during a transient. In a physical device, a change of coupling can change the linewidth, drive and field.

Now choose the pump phase as the reference so that $F>0$. At steady state, use [[eq:sol-balance]] and complete the square,

$$
\langle|U|^2\rangle-|u_0|^2
=F\operatorname{Re}u_0-|u_0|^2
=\frac{X}{4}-|u_0-F/2|^2 .
$$

Under the assumptions of this section, $\eta_{\rm comb}^{(N)}\le\eta^2$. Equality requires $u_0=F/2$, which may be unattainable in a physical system. At critical coupling $\eta=1/2$ the bound is 25%. Complete suppression of the through-port pump alone does not demonstrate conversion. A single-mode CW field at critical coupling and effective resonance has $u_0=F$. The transmitted pump and all unpumped modes vanish. The input compensates only for intrinsic loss.

Finally, insert [[eq:sol-coeff]] for an isolated pulse. Unpumped modes contain no uniform background, so their total normalized photon number is approximately $2\sqrt{d_2\alpha}/\pi-d_2/2$. For $\alpha=X=10,\ d_2=0.02,\ \eta=1/2$ the photon-flux conversion efficiency is about 2.75%. As the pulse narrows, a high peak need not imply a high average extracted power. Dark-pulse combs with a larger duty cycle offer a different tradeoff. See [normal dispersion and dark pulses](../chapters/20.md).

## Self-check

1. From the approximate complex field at $\alpha=X=10$, calculate the phase of the intracavity pump line and that of the through-port pump at critical coupling. Are they interchangeable?
2. At fixed $X$, compare the pulse widths and envelope bandwidths at $\alpha$ and $4\alpha$. First check that both satisfy [[eq:sol-phase]].
3. For a trajectory in a periodic breathing state, integrate [[eq:sol-balance]] over one complete breathing period. Why do we need the average of $|u_0|^2$ in the conversion efficiency? Why can’t we use the squared modulus of the average complex field?

[Check the exercises and discussion questions](#answer-E)
