# Continuous-wave stability, the parametric oscillation threshold and the Turing bifurcation

This appendix derives [sideband gain](../chapters/14.md) from the finite set of mode equations, then obtains the cubic term for the [Turing bifurcation](../chapters/15.md) when a single mode pair is critical. The first calculation needs the pump and the linear parameters of one sideband pair. The second also requires the feedback of the second spatial harmonic on the fundamental.

## Linearization for an arbitrary mirror pair

Let $\kappa$ be the loaded linewidth of the pumped mode. Define

$$
\ell_\mu=\kappa_\mu/\kappa,\qquad
\delta_\mu=\alpha+2D_{\rm int}(\mu)/\kappa .
$$

Write the normalized complex field as $u_\mu=b\,\delta_{\mu,0}+v_\mu$, with $\delta_{\mu,0}$ the Kronecker delta and $b$ a complex solution of [[eq:sol-cw]]. The first variation of the cubic term is $2|b|^2v_\mu+b^2v_{-\mu}^*$. For a nonzero mode index $m$, write $\ell_\pm=\ell_{\pm m}$, $h_\pm=\delta_{\pm m}-2\rho$ and $\rho=|b|^2$. When both modes of the pair are retained, we have

<!-- eq:sol-general-pair -->
$$
\dot{\boldsymbol v}=
\begin{pmatrix}
-\ell_+-i h_+ & i b^2\\
-i(b^*)^2 & -\ell_-+i h_-
\end{pmatrix}\boldsymbol v,\qquad
\boldsymbol v=(v_m,v_{-m}^*)^{\mathsf T}.
$$

A dot denotes differentiation with respect to $T=\kappa t/2$. This matrix assumes a common Kerr coupling coefficient. Where the modal overlaps cannot be taken as constant, return to the expressions with individual coupling factors in [@cav-chembo2010], Eqs. (32) and (46)–(49). If an artificially asymmetric mode window excludes the mirror mode, the remaining mode loses this first-order gain channel in the truncated equations. That cannot rule out the corresponding instability in the actual cavity.

For mode zero, $\ell_\pm=1$ and $h_\pm=\alpha-2\rho$, but the two vector components are now complex conjugates. Write $v_0=e^{i\arg b}(x+iy)$ to obtain a system for the two real degrees of freedom,

$$
\begin{pmatrix}\dot x\\\dot y\end{pmatrix}=
\begin{pmatrix}-1&\alpha-\rho\\3\rho-\alpha&-1\end{pmatrix}
\begin{pmatrix}x\\y\end{pmatrix}.
$$

The determinant $1+(\alpha-\rho)(\alpha-3\rho)$ equals $dX/d\rho$. When $b=0$, the phase can be chosen arbitrarily, and both real components decay at unit rate.

## Odd-order dispersion and unequal linewidths

The characteristic determinant of [[eq:sol-general-pair]] gives

$$
(\lambda+\ell_++ih_+)(\lambda+\ell_--ih_-)=\rho^2 .
$$

First set $\ell_+=\ell_-=\ell$. With $\bar h=(h_++h_-)/2$ and $h_{\rm o}=(h_+-h_-)/2$, the roots are

$$
\lambda_\pm=-\ell-i h_{\rm o}\pm\sqrt{\rho^2-\bar h^2}.
$$

For a symmetric pair of mode indices, odd-order dispersion enters only the common imaginary part. It changes the drift rate of the modulation phase. This cancellation applies only to the linear growth rate on a uniform background. Phase drifts of several mode pairs need not correspond to a single rigid translation, so odd-order dispersion can still affect nonlinear patterns and soliton motion.

For unequal positive losses on the two sides, substitute $\lambda=i\Omega$ at threshold. Set the imaginary part to zero and then take the real part to obtain

<!-- eq:sol-unequal-loss -->
$$
\begin{aligned}
\Omega&=\frac{\ell_+h_--\ell_-h_+}{\ell_++\ell_-},\\
\rho^2&=\ell_+\ell_-
\left[1+\left(\frac{h_++h_-}{\ell_++\ell_-}\right)^2\right].
\end{aligned}
$$

Temporarily regard $\rho^2$ as an independent coupling strength and hold the two diagonal entries fixed. At zero coupling both roots lie in the left half-plane. The expression above gives the unique crossing value, and at sufficiently large coupling one root has positive real part. For a specified CW solution, replacing the equality on the second line with a greater-than sign therefore gives this pair’s linear growth criterion. During a sweep, $h_\pm$ also depend on $\rho$, so reevaluate the expression at each point.

**Worked example.** Take $\ell_+=0.5,\ \ell_-=2$ and $h_+=0.8,\ h_-=-0.8$. The critical intensity is $\rho=1$, and the crossing frequency is $\Omega=-0.8$. The geometric mean of the losses is 1, while their arithmetic mean is 1.25. Substituting the arithmetic mean linewidth into the equal-loss formula would misestimate the threshold.

## From the intracavity threshold to device optimization

For constant linewidth and purely second-order dispersion, let $s_m=\alpha+d_2m^2$. Expanding the condition for positive gain in [[eq:sol-gain]] gives

$$
-3\rho^2+4s_m\rho-s_m^2-1>0 .
$$

The left side is a downward-opening parabola. Two distinct positive roots require $s_m>\sqrt3$. For each pair, the intensities at which gain begins and ends are given by $(2s_m\mp\sqrt{s_m^2-3})/3$, respectively. Look for the first zero crossing on a CW branch the system can actually reach. Beyond a single-mode fold, ranking thresholds along the mathematical middle branch will not predict the experimental jump.

Now examine coupling to the device. Keep the intrinsic loss $\kappa_0$, $g_0$ and the pump frequency fixed. Set $K=\kappa_{\rm ex}/\kappa_0>0$. Using the ideal minimum $X=1$ as a lower bound, [[eq:sol-power]] becomes

$$
P_{\rm min}^{\rm ideal}
=\frac{\hbar\omega_p\kappa_0^2}{8g_0}\frac{(1+K)^3}{K}.
$$

The logarithmic derivative of the last factor is $3/(1+K)-1/K$. Its zero at $K=1/2$ minimizes the lower bound. Physically, weak coupling limits the drive entering the cavity, while strong coupling broadens the loaded linewidth. This optimization assumes that the optimum mismatch can be restored for each new $K$. In practice, $d_2$ changes too. Transmission of the pump and extraction of the unpumped comb lines each present separate optimization objectives.

## Pattern amplitude equation near threshold

Restrict attention to uniform linewidth, anomalous second-order dispersion and $0<2-\alpha$, with $\alpha$ fixed. Assume a positive integer $k>0$ satisfies $d_2k^2=2-\alpha$, all other modes decay at $\rho=1$ and the mode window includes at least $\pm2k$. Write the field as $U=b(1+w)$. The quantity $b$ follows the CW branch as the control parameter changes but remains fixed during each steady-state calculation. Use $F=[1+i(\alpha-\rho)]b$ to eliminate the constant terms,

$$
\dot w=-(1+i\alpha)w+i d_2 w_{\theta\theta}
+i\rho(2w+w^*+w^2+2|w|^2+|w|^2w).
$$

Write $w=x+iy$. At the critical point $\rho=1$, the linear matrix for cosine harmonic $n$ and the quadratic and cubic nonlinearities in real space are

$$
\begin{aligned}
q_n&=2-\alpha-d_2n^2,\qquad
L_n=\begin{pmatrix}-1&1-q_n\\1+q_n&-1\end{pmatrix},\\
B(x,y)&=(-2xy,\ 3x^2+y^2)^{\mathsf T},\\
C(x,y)&=(x^2+y^2)(-y,\ x)^{\mathsf T}.
\end{aligned}
$$

Here $q_k=0$, so $L_k$ has the zero-eigenvalue eigenvector $e=(1,1)^{\mathsf T}$ and normalized left eigenvector $p=e/2$. The sine and cosine represent translations of the same pattern. Once we fix the angular origin, only a real amplitude $A$ is needed. Set $\varepsilon=\rho-1=O(A^2)$ and expand

$$
\begin{pmatrix}x\\y\end{pmatrix}
=Ae\cos k\theta+
A^2\left(H_0+H_{2k}\cos 2k\theta\right)+O(A^3).
$$

Why retain both the zero mode and the second harmonic? We have $\cos^2k\theta=(1+\cos2k\theta)/2$ and $B(e)=(-2,4)^{\mathsf T}$. Balancing the second-order terms gives $L_nH_n=(1,-2)^{\mathsf T}$, or

$$
H_n=\frac{1}{q_n^2}
\begin{pmatrix}1-2q_n\\1-q_n\end{pmatrix},
\qquad n=0,2k.
$$

Next collect only third-order terms at the frequency of $\cos k\theta$ and multiply on the left by $p^{\mathsf T}$. The derivative of the linear matrix with respect to $\rho$ acting on $e$ gives $(-1,3)^{\mathsf T}$, with projection 1. The direct cubic term satisfies $p^{\mathsf T}C(e)=0$. For the cross contribution of the quadratic term, $p^{\mathsf T}DB(e)H=2H_x$, and only half the amplitude of $\cos k\theta\cos 2k\theta$ returns to the fundamental. The cubic coefficient is therefore $2H_{0,x}+H_{2k,x}$. Substituting $q_0=2-\alpha$ and $q_{2k}=-3(2-\alpha)$ yields

<!-- eq:sol-turing -->
$$
\dot A=\varepsilon A+
\frac{30\alpha-41}{9(2-\alpha)^2}A^3
+O(A^5,\varepsilon A^3,\varepsilon^2 A).
$$

The magnitude of the coefficient depends on the definition of $A$. Its zero at $41/30$ agrees with [@sol-godey], Figs. 6–7. Restricting the field to the pump and first sideband pair loses $H_{2k,x}$ and can even change the predicted direction of bifurcation. At $\alpha=41/30$, we must go on to fifth order. As $\alpha$ approaches 2, the zero mode also decays slowly, so the second-order correction may cease to be small. If the critical wave number in the continuum is nonintegral, first determine the actual threshold and eigenvector for the discrete modes.

## Test two growing directions with the full CME

Take the upper branch in the [continuous-wave example](../chapters/13.md) and the lower branch in the [normal-dispersion example](../chapters/20.md). At the chosen mode index $m$, both have $h_m=0$. Thus the growing eigenvalue in [[eq:sol-pair]] is $\rho-1$ and the eigenvector satisfies $u_{-m}^*/u_m=\rho/(ib^2)$. This supplies a way to prepare the initial field without random noise.

1. Use [[eq:sol-cw]] to calculate $X$ and the complex number $b$. Set $u_0=b$, $u_m=10^{-6}$ and $u_{-m}=[\rho/(ib^2)]^*10^{-6}$. Set all other modes to zero.
2. To return to physical units, take $\kappa/(2\pi)=200\,{\rm MHz}$, $g_0/(2\pi)=1\,{\rm Hz/photon}$, $\eta=1/2$, $\omega_0/(2\pi)=193.5\,{\rm THz}$ and $D_1/(2\pi)=100\,{\rm GHz}$. Use $\omega_p=\omega_0-\alpha\kappa/2$ and [[eq:sol-power]] to find the input power, and initialize with $a_\mu=\sqrt{\kappa/(2g_0)}\,u_\mu$.
3. Hold drive and detuning fixed and integrate in double precision with DOP853 on the CPU. Choose a relative tolerance of $10^{-11}$ and an absolute tolerance of $10^{-13}$ for modal amplitudes in photon-number normalization. Sample from $T=0$ to 2 at intervals of 0.1 and fit the slope of $\ln\sqrt{|u_m|^2+|u_{-m}|^2}$ versus $T$.

The table compares direct summation in pyCME with a pump-separated, dealiased FFT on a wider window. Both columns report field-amplitude slopes to the same number of decimal places.

| $(\alpha,d_2,\rho,m)$ | Analytic | Direct sum, $-10\le\mu\le10$ | FFT, $-20\le\mu\le20$ |
|---|---|---|---|
| $(2.5,0.1,2.5,5)$ | 1.5 | 1.49999999993 | 1.49999999995 |
| $(4,-0.025,1.2,8)$ | 0.2 | 0.19999999999 | 0.20000000000 |

In the second example the second-order sidebands $\pm16$ appear only in the wider window. The short-time slopes still agree because these modes do not contribute to gain in the first-order linearization. Once the pattern saturates, this table alone cannot rule out feedback from the second harmonic.

## Self-check

1. Set $\ell_+=\ell_-=1$ and $D_{\rm int}(\mu)=D_2\mu^2/2$. Compare the zero-gain curves of [[eq:sol-unequal-loss]] and [[eq:sol-gain]].
2. Take $\alpha=1,\ d_2=1/49$. Find the critical mode and cubic coefficient. At $\rho=1.001$, estimate $A$ on the small-amplitude branch. Then change the dispersion to 0.02 and explain why the same substitution is no longer valid.
3. Retain only $0,\pm k$ and find the new zero of the cubic coefficient. Compare it with $41/30$ and identify the four-wave mixing channel responsible for the difference.

[Check the exercises and discussion questions](#answer-E)
