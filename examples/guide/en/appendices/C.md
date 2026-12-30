# From the Ikeda map to the mean-field LLE

The [temporal LLE](../chapters/09.md) turns a problem of continuous propagation and discrete reinjection into a differential equation in slow time. Here we separate two approximations. First, estimate the propagation increment from the field at the entrance to a round trip. Then replace the discrete difference by a slow-time derivative. This separation lets us check errors in propagation phase, round-trip loss and time discretization independently.

## C.1 Coupler phase and field normalization

Unwrap the ring into a waveguide of length $L$, with coordinate $z$ increasing from the coupler exit along the propagation direction. The turn index $m$ is an integer. Fast time $\tau_f$ locates a point within the round-trip time $T_R$ in seconds. We want the map that updates the complex field at this location from one passage through the coupler to the next.

At a common reference plane, let $U_m(\tau_f)$ and $V_m(\tau_f)$ denote the fields just after leaving the coupler and just before reentering it on round trip $m$, respectively. Both are measured in $\sqrt{\mathrm W}$. Let $E_{\rm in}$ be the incident field in the bus waveguide and $E_{{\rm out},m}$ the through field after this coupling event. For an ideal coupler with no excess loss, we can choose phases so that

$$
\begin{pmatrix}E_{{\rm out},m}\\ U_{m+1}\end{pmatrix}
=
\begin{pmatrix}
\sqrt{1-\Theta}&-\sqrt{\Theta}\\
\sqrt{\Theta}&\sqrt{1-\Theta}
\end{pmatrix}
\begin{pmatrix}E_{\rm in}\\ e^{-i\delta_0}V_m\end{pmatrix}.
$$

The single-pass cross-coupled power fraction $\Theta$ lies in $[0,1]$. The second row gives the boundary condition in [[eq:cav-ikeda]], $U_{m+1}=B+c_r V_m$. The added field is $B=\sqrt{\Theta}E_{\rm in}$ and the complex return coefficient is $c_r=\sqrt{1-\Theta}\,e^{-i\delta_0}$. The minus sign on the returning field in the first row makes the columns orthogonal.

The two columns are orthogonal and each has unit norm, so the two output powers sum to the two input powers. The phase factor $e^{-i\delta_0}$ represents the residual carrier phase per round trip. Write $\delta_0=2\pi m_0-\varphi(\omega_p)$ and expand near a cold-cavity resonance.

The linear phase per pass is $\varphi(\omega)$. The longitudinal index $m_0$ satisfies $\varphi(\omega_0)=2\pi m_0$. With red detuning defined by $\Delta_0=\omega_0-\omega_p>0$, substitute $\omega_p=\omega_0-\Delta_0$ for the pump angular frequency. First expand $\varphi(\omega_p)=2\pi m_0-\varphi'(\omega_0)\Delta_0+\varphi''(\omega_0)\Delta_0^2/2+\cdots$ and then subtract the entire series.

$$
\delta_0=T_R\Delta_0-\frac12\varphi''(\omega_0)\Delta_0^2+\cdots .
$$

The second-order expansion uses the cold-cavity reference $T_R=\varphi'(\omega_0)=L\beta_1(\omega_0)$, with the last equality for a uniform ring. Expansion of the propagation phase about the pump gives $L\beta_1(\omega_p)=T_R-L\beta_2(\omega_0)\Delta_0+\cdots$. We neglect this group-delay mismatch when aligning fast time. If the accumulated slip is measurable, retain the drift between frames. The equation shows that an angular frequency detuning and a phase detuning per round trip have different dimensions. If a paper uses $\delta_0$ for an angular frequency, check whether the definition includes a factor of the round-trip time.

With the drive off and considering only the return boundary, $\Theta=0$ adds just a phase and $\Theta=1$ transfers all the old field to the bus. The latter limit checks the matrix but falls outside the weak-coupling approximation below.

**The derivative depends on which time is held fixed.** Let $\widetilde A(z,t_{\rm lab})$ be the envelope after carrier removal. Substitution of [[eq:cav-clocks]] gives

<!-- eq:cav-moving -->

$$
\begin{aligned}
E_m(z,\tau_f)&=\widetilde A(z,mT_R+\beta_1z+\tau_f),\\
\left.\partial_zE_m\right|_{m,\tau_f}
&=\left.\partial_z\widetilde A\right|_{t_{\rm lab}}
+\beta_1\left.\partial_{t_{\rm lab}}\widetilde A\right|_z .
\end{aligned}
$$

This chain rule absorbs the first-order group delay in laboratory coordinates into the propagation derivative. Dispersion remains because group delay depends on frequency. At $z=L$ the time argument is $(m+1)T_R+\tau_f$, precisely the time at the next entrance. Reinjection therefore uses the same $\tau_f$ without another shift of the waveform. Continuous-wave driving contributes the same $B$ on each visit. For a time-dependent drive use its value at the instant of arrival.

## C.2 Expanding propagation over one round trip

Let $\beta(\omega)$ be the propagation constant, with derivatives $\beta_k=d^k\beta/d\omega^k$ near the pump in $\mathrm{s^k/m}$. The moving coordinate already absorbs the first derivative, which gives group delay per length. The power attenuation coefficient $\alpha_i$ has units $\mathrm{m^{-1}}$. The field equation uses half this value because power is proportional to squared field magnitude. The nonlinear phase coefficient $\gamma$ has units $\mathrm{W^{-1}m^{-1}}$.

In a fast-time coordinate moving with the group velocity, write the propagation operator as

<!-- eq:C-3 -->

$$
\mathcal N[E]=-\frac{\alpha_i}{2}E
+i\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k E
+i\gamma |E|^2E .
$$

Insert $E=e^{-i\Omega\tau_f}$. Each application of $i\partial_{\tau_f}$ contributes $\Omega$, so each dispersion coefficient times its derivative has units of inverse length. The output of $\mathcal N$ is a field increment per metre. This single-harmonic check also reveals sign errors in odd orders.

Retain only the dispersion orders that the physics requires and whose coefficients you can determine. The initial field for propagation is $E_m(0,\tau_f)=U_m(\tau_f)$. Integrating $\partial_z E_m=\mathcal N[E_m]$ from $0$ to $L$ gives the exact identity

<!-- eq:C-4 -->

$$
V_m=U_m+\int_0^L\mathcal N[E_m(z)]\,dz .
$$

For coefficients that are constant along the ring, the derivative with respect to $z$ at the entrance is $\mathcal N[U_m]$, and the second derivative is $\mathcal N'[U_m]\mathcal N[U_m]$. Differentiate with respect to the real and imaginary components together. For example, the first-order change in $|U|^2U$ under a perturbation $v$ is $2|U|^2v+U^2v^*$.

For real $h$ approaching zero, expand $(U+hv)^2(U^*+hv^*)=|U|^2U+h(2|U|^2v+U^2v^*)+O(h^2)$. Choosing $v=\partial_zE_m|_{z=0}$ gives the second spatial derivative at the entrance. Evaluate the spatial Taylor series at $z=L$.

<!-- eq:C-5 -->

$$
V_m=U_m+L\mathcal N[U_m]
+\frac{L^2}{2}\mathcal N'[U_m]\mathcal N[U_m]+\cdots .
$$

Let $E_*$ denote a typical field scale of interest and $\mathcal B$ the band containing appreciable field components. A convenient sufficient condition is that all the following quantities scale with a small parameter $\epsilon$.

<!-- eq:C-6 -->

$$
\alpha_iL,\quad\Theta,\quad|\delta_0|,\quad
|\gamma|L\max|E|^2,\quad
\max_{\Omega\in\mathcal B}\left|L\sum_{k\ge2}\frac{\beta_k\Omega^k}{k!}\right|,\quad
\frac{\sqrt{\Theta}|E_{\rm in}|}{E_*}.
$$

We assume a smooth field within the band of interest and include significant frequencies generated by the nonlinearity in the band under examination. Measure the drive relative to the intracavity field scale. For an initially empty cavity, dividing by its zero initial amplitude is meaningless. Use the expected scale of the field as it builds up. In a segmented ring with strong local dispersion but little net change, inspect the full propagation map before applying a local expansion derived for a uniform ring.

## C.3 Substitution at the boundary and the slow-time difference quotient

Substitute the expansion of $V_m$ into the second row of the coupler. Expand $\sqrt{1-\Theta}=1-\Theta/2-\Theta^2/8+\cdots$ and $e^{-i\delta_0}=1-i\delta_0-\delta_0^2/2+\cdots$ separately. Multiplying the first-order terms contributes the positive imaginary cross term $i\Theta\delta_0/2$.

To see what is discarded, expand the complex reinjection coefficient through second order,

<!-- eq:C-7 -->

$$
\begin{aligned}
\sqrt{1-\Theta}\,e^{-i\delta_0}
={}&1-\Theta/2-i\delta_0\\
&-\Theta^2/8-\delta_0^2/2+i\Theta\delta_0/2
+O(\epsilon^3).
\end{aligned}
$$

Collect the first-order terms into $c_1=-\Theta/2-i\delta_0$ and the second-order terms into $c_2$. Multiply $c_r=1+c_1+c_2+\cdots$ by the propagation series and subtract the old field. With $U=U_m$ for this trip we find

<!-- eq:cav-cross-terms -->

$$
\begin{aligned}
U_{m+1}-U_m
={}&B+c_1U+L\mathcal N[U]+R_2+O(\epsilon^3 E_*),\\
R_2={}&c_2U+c_1 L\mathcal N[U]
+\frac{L^2}{2}\mathcal N'[U]\mathcal N[U].
\end{aligned}
$$

The three second-order contributions come from the coupler, the product of coupling and propagation, and evolution within the trip. Injection takes place after propagation, so this update contains no $c_1 B$. Add $c_1U$ to the propagation loss $-\alpha_iLU/2$. To first order this gives

<!-- eq:cav-map-increment -->

$$
\begin{aligned}
U_{m+1}-U_m
={}&\sqrt{\Theta}E_{\rm in}-(\ell+i\delta_0)U_m\\
&+iL\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k U_m
+i\gamma L|U_m|^2U_m+O(\epsilon^2 E_*),\\
\ell={}&\frac{\alpha_iL+\Theta}{2}.
\end{aligned}
$$

The exact logarithmic decrement of the field amplitude per round trip after switch-off is $[\alpha_iL-\ln(1-\Theta)]/2$. Its difference from $\ell$ starts at $\Theta^2/4$. Replacing $\ell$ alone with its exact value still leaves other second-order terms in propagation and reinjection unaccounted for. This replacement does not automatically raise the overall order of accuracy.

### When can the round-trip index serve as time?

Label each entrance field by time, $\mathcal U(mT_R,\tau_f)=U_m(\tau_f)$. Many curves pass through discrete samples. Smooth interpolation alone does not determine a differential equation. Assume the field evolves over about $1/\epsilon$ trips to accumulate a change of order $E_*$, with no rapidly alternating component. Introduce dimensionless slow time $s=\epsilon t/T_R$ and write $\mathcal U=E_*F(s,\tau_f)$. One trip advances this coordinate by just $\epsilon$. At fixed fast time, suppose the first few derivatives of $F$ with respect to $s$ are bounded. Then

<!-- eq:cav-two-times -->

$$
\begin{aligned}
\frac{U_{m+1}-U_m}{E_*}
&=F(s+\epsilon,\tau_f)-F(s,\tau_f)\\
&=\epsilon\partial_s F+\frac{\epsilon^2}{2}\partial_s^2 F+O(\epsilon^3),\\
T_R\partial_t\mathcal U&=\epsilon E_*\partial_s F .
\end{aligned}
$$

Thus $T_R\partial_t\mathcal U=O(\epsilon E_*)$ and $T_R^2\partial_t^2\mathcal U=O(\epsilon^2 E_*)$. In dimensional slow time, the first two orders give

<!-- eq:C-9 -->

$$
U_{m+1}-U_m=T_R\partial_t\mathcal U+\frac{T_R^2}{2}\partial_t^2\mathcal U+\cdots .
$$

When we solve for $T_R\partial_t\mathcal U$ by comparison with [[eq:cav-cross-terms]], the second-order correction contains $R_2-T_R^2\partial_t^2\mathcal U/2$. It depends on evolution both within a trip and between trips. Approximate the interpolant by a periodic snapshot $E$ with slow evolution frozen over the trip. Using this approximation to $\mathcal U$, retaining first order on both sides and substituting into [[eq:cav-map-increment]] gives the generalized temporal mean-field equation

<!-- eq:cav-general-lle -->

$$
\begin{aligned}
T_R\partial_t E
={}&-(\ell+i\delta_0)E+\sqrt{\Theta}E_{\rm in}\\
&+iL\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k E+i\gamma L|E|^2E,\\
E(t,\tau_f+T_R)&=E(t,\tau_f).
\end{aligned}
$$

Divide by $T_R$. To first order, $\ell/T_R\simeq(\kappa_0+\kappa_{\rm ex})/2$ and $\delta_0/T_R\simeq\Delta_0$. To compare with the [photon-normalized mode equations](#cme), use $a=E\sqrt{T_R/(\hbar\omega_p)}$ and $s_{\rm in}=E_{\rm in}/\sqrt{\hbar\omega_p}$ for a single frequency. The injected term becomes $\sqrt{\Theta/T_R}\,s_{\rm in}\simeq\sqrt{\kappa_{\rm ex}}s_{\rm in}$. This step uses $\Theta\simeq\kappa_{\rm ex}T_R$. Converting the coupled power fraction to a rate requires the round-trip time.

For another derivation from a discrete boundary condition to continuous slow time, see [@cav-hansson2016], pp. 232–234, Eqs. (1)–(6). Retaining $k=2$ gives $i(i\partial_{\tau_f})^2=-i\partial_{\tau_f}^2$, which recovers [[eq:cav-power-lle]]. Periodic boundary conditions in fast time admit angular frequency offsets $2\pi\mu/T_R$. If you inadvertently choose a two-round-trip window and still interpret consecutive frequency bins as one FSR apart, you introduce artificial modes at half-FSR offsets.

**Two ways to join the ends.** In a smooth, continuous trace at one port, the end of row $m$ runs into the beginning of row $m+1$. The mean-field representation treats a trip as a snapshot of the ring at one slow time. With slow evolution frozen, the fast coordinate returns to the same point after one turn, giving a periodic boundary at fixed $t$. The discrepancy between the two joins at the cut is the change between consecutive rows.

<!-- eq:cav-seam -->

$$
\begin{aligned}
U_m(T_R^-)&=U_{m+1}(0),\\
E(t,T_R)&=E(t,0),\\
E(t+T_R,0)-E(t,0)&=O(\epsilon E_*).
\end{aligned}
$$

The first line describes a continuous signal cut according to the laboratory clock. The second line imposes no condition that $E(t+T_R,\tau_f)=E(t,\tau_f)$. When reconstructing one row at the coupler exit in order of arrival, advance slow time along with each sample. The slow variation assumption lets us estimate the discrepancy introduced by freezing it.

<!-- eq:cav-freeze -->

$$
\begin{aligned}
U_m(\tau_f)&\simeq E(mT_R+\tau_f,\tau_f),\\
E(mT_R+\tau_f,\tau_f)-E(mT_R,\tau_f)
&=\int_0^{\tau_f}\partial_t E(mT_R+v,\tau_f)\,dv\\
&=O(\epsilon E_*).
\end{aligned}
$$

By the end of the row slow time has reached the next row. Freezing slow time gives a periodic snapshot. This is why identifying the interpolant $\mathcal U$ exactly with the mean field $E$ on both sides of the cut would be inconsistent. A round-trip calculation that starts with a periodic Fourier window has already chosen a periodic representation within a trip. It must still update the waveform on each trip. Halving a slow-time integration step can reduce integration error without recovering the fast changes discarded here.

## C.4 Using a linear cavity to test the error order

### Example　Check the error order without solving a differential equation

Use a monochromatic continuous drive with $\gamma=0$ and a field independent of $\tau_f$. Propagation retains only loss, so $V_m=e^{-\alpha_i L/2}U_m$. Set $U_{m+1}=U_m=U_{\rm map}$ in the map and move the return term to the left. Set $\partial_t E=0$ in the mean-field equation, keeping loss, detuning and injection. Solving the two linear equations gives

<!-- anchor:eq-C-11 -->

<!-- eq:cav-linear-steady -->

$$
\frac{U_{\rm map}}{E_{\rm in}}
=\frac{\sqrt{\Theta}}{1-\sqrt{1-\Theta}\,e^{-\alpha_iL/2-i\delta_0}},
\qquad
\frac{U_{\rm mf}}{E_{\rm in}}
=\frac{\sqrt{\Theta}}{\ell+i\delta_0}.
$$

In the table, loss, coupling and phase detuning decrease together. Take $E_{\rm in}$ real and compare the complex fields themselves, since comparing power alone can miss phase errors.

| $\Theta=\alpha_iL$ | $\delta_0$ | $U_{\rm map}/E_{\rm in}$ | $U_{\rm mf}/E_{\rm in}$ | Relative complex-field error |
| --- | --- | --- | --- | --- |
| 0.0100 | 0.020 | $2.05310-3.99581i$ | $2-4i$ | 1.186% |
| 0.0050 | 0.010 | $2.86594-5.65396i$ | $2.82843-5.65685i$ | 0.594% |
| 0.0025 | 0.005 | $4.02651-7.99798i$ | $4-8i$ | 0.297% |

For the first row, $\ell=0.0100$ and the mean-field ratio is $0.1/(0.01+0.02i)=2-4i$. For the exact map, evaluate $\sqrt{0.99}\exp(-0.005-0.020i)$ and subtract that value from 1 to obtain the denominator. Subtract the complex results before taking the magnitude.

Define the error as $|U_{\rm mf}-U_{\rm map}|/|U_{\rm map}|$. Each halving of the small parameter roughly halves the relative steady-state error. The terms neglected per round trip are second order, but solving for the fixed point involves division by a first-order small quantity. The two orders are therefore consistent. This linear example gives no bound on long-time trajectory error near a nonlinear bifurcation.

The diagnostic in [[fig:meanField]] estimates the drive from bus power $P_{\rm in}$ and intracavity peak power $P_{\rm peak}$. Let $f_b$ be the largest absolute frequency offset from the pump with appreciable power. With second-order dispersion alone, these quantities can be checked directly using engineering units.

<!-- eq:cav-estimates -->

$$
\begin{aligned}
T_R&=1/\mathrm{FSR},\quad
\delta_0\simeq 2\pi\,[\Delta_0/(2\pi)]\,T_R,\\
a&=\kappa_0T_R,\quad
\Theta=1-e^{-\kappa_{\rm ex}T_R},\quad a=\alpha_iL,\\
\Phi_D&=\tfrac12|\beta_2|L(2\pi f_b)^2,\quad
\Phi_K=|\gamma|LP_{\rm peak},\\
\epsilon_{\rm inj}&=\sqrt{\Theta P_{\rm in}/P_{\rm peak}} .
\end{aligned}
$$

Linewidths and detuning are entered in ordinary frequency units. Multiply by $2\pi$ once to obtain angular rates. In $\Phi_D$, with $\beta_2$ in $\mathrm{ps}^2/\mathrm{km}$ and offset in $\mathrm{THz}=\mathrm{ps}^{-1}$, express length in kilometres. For $\Phi_K$ use metres when the nonlinear coefficient is per metre. When changing FSR or circumference, also check that their product matches the device group velocity.

For a hypothetical weak continuous-wave probe, the diagnostic also compares the two linear transfer functions at the same loss, coupling and phase detuning. Set $r=\sqrt{1-\Theta}\,e^{-a/2}$ and cancel the drive in [[eq:cav-linear-steady]]. The relative complex-field error is

<!-- eq:cav-linear-error -->

$$
\left|\frac{1-r e^{-i\delta_0}}{\ell+i\delta_0}-1\right|.
$$

In the [shifted pump-mode experiment](#E11), choose the sign of the change in angular frequency using the detuning convention here, then multiply by $T_R$ for phase per pass. This checks the size of the phase shift. If the auxiliary cavity has independent dynamics, a static frequency shift also needs a separate test against its response.

Changing the bandwidth or peak power therefore leaves this single-frequency error unchanged. It tests only feedback and the linear steady state. With zero external coupling the probe cannot enter the ring, so the relative error of the two transfer functions is undefined. The table specifies the phase detuning directly. The diagnostic estimates it from frequency detuning close to resonance.

<!-- open:From round-trip interference fringes to CW bistability -->

Retain Kerr nonlinearity and look for a continuous-wave fixed point $U$. Let $P=|U|^2$ denote the intracavity power just after coupling. Multiply the propagation equation by the conjugate field and add its conjugate to obtain the power law. The imaginary part of the logarithmic derivative gives the phase law.

<!-- eq:cav-effective -->

$$
\begin{aligned}
\frac{d|E|^2}{dz}&=-\alpha_i|E|^2,\qquad
\frac{d\arg E}{dz}=\gamma P e^{-\alpha_i z},\\
L_{\rm eff}&=\int_0^L e^{-\alpha_i z}\,dz
=\frac{1-e^{-\alpha_i L}}{\alpha_i},\\
V&=U\exp(-\alpha_iL/2+i\gamma L_{\rm eff}P).
\end{aligned}
$$

In the zero intrinsic loss limit $L_{\rm eff}=L$. Substitute the returning field into [[eq:cav-ikeda]], collect the two terms proportional to $U$ and take the squared modulus. Using $|1-r e^{-ix}|^2=(1-r)^2+4r\sin^2(x/2)$ yields

<!-- eq:cav-cw-fringe -->

$$
\Theta P_{\rm in}
=P\left[(1-r)^2+
4r\sin^2\left(\frac{\delta_0-\gamma L_{\rm eff}P}{2}\right)\right].
$$

At low loss $1-r\simeq\ell$. Near one selected resonance with both small detuning and small nonlinear phase, $L_{\rm eff}\simeq L$ and the sine can be replaced by its argument. With $g=\gamma L$ we obtain the familiar cubic and the condition for its turning points.

Differentiate $P[\ell^2+(\delta_0-gP)^2]$ with respect to power to obtain $\ell^2+(\delta_0-gP)^2-2gP(\delta_0-gP)$. Expand, set the derivative to zero, and solve the quadratic in $gP$.

<!-- eq:cav-cw-folds -->

$$
\begin{aligned}
\Theta P_{\rm in}&\simeq P[\ell^2+(\delta_0-gP)^2],\\
0&=\ell^2+\delta_0^2-4\delta_0gP+3g^2P^2,\\
gP_\pm&=\frac{2\delta_0\pm\sqrt{\delta_0^2-3\ell^2}}{3}.
\end{aligned}
$$

For $g>0$, two distinct positive turning points require $\delta_0>\sqrt3\,\ell$. Three positive roots also require the input to lie between the turning-point powers. Stability requires checks of uniform perturbations and sideband gain. When the phase accumulated in one pass spans several resonances, the periodic response can yield branches absent from a single cubic. Hansson and Wabnitz ([@cav-hansson2015], Figs. 6–8) investigated multistability and high-power localized pulses called super cavity solitons in the round-trip model. The CW fixed points supply candidate backgrounds only. Establishing a localized pulse requires a further calculation.

<!-- close -->

<!-- anchor:practice-C -->

### Exercises

1. Set $\delta_0=0$ and expand the ratio of the two steady-state solutions to first order. For $\Theta=\alpha_iL$, which solution gives the larger cavity field?
2. Construct a sequence of complex amplitudes multiplied by $-1$ on every round trip. The intensity is the same every time. Why is a first-order difference approximation based on a slowly varying curve still invalid?

[Check this exercise](#answer-C)
