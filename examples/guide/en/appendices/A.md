# Quantizing an optical cavity and deriving the input–output relations

[Open cavities and input–output theory](../chapters/06.md) introduced a discrete cavity-mode operator, a continuous input field and a field decay coefficient. Starting from the energy of a lossless cavity mode, this appendix derives the oscillator commutation relation, the temporal $\delta$ commutator of the input field and the decay of the cavity field at half the linewidth.

## A Maxwell mode as a harmonic oscillator

Consider a closed, source-free, lossless, nonmagnetic cavity without material dispersion. Take a real permittivity $\varepsilon(\mathbf r)$ and choose a real vector-potential mode $\mathbf f$ satisfying the boundary conditions, normalized as follows.

$$
\begin{aligned}
\nabla\times\nabla\times\mathbf f
&=\mu_0\varepsilon(\mathbf r)\omega_0^2\mathbf f,\\
\nabla\cdot(\varepsilon\mathbf f)&=0,\qquad
\int \varepsilon|\mathbf f|^2\,dV=1 .
\end{aligned}
$$

Take the vector potential $\mathbf A=q(t)\mathbf f$. In the absence of free charge we can choose a vanishing scalar potential, giving $\mathbf E=-\dot q\,\mathbf f$ and $\mathbf B=q\nabla\times\mathbf f$. Multiply the eigenvalue equation by $\mathbf f$ and integrate. Perfectly conducting or periodic boundaries eliminate the surface term, so $\int|\nabla\times\mathbf f|^2dV/\mu_0=\omega_0^2$. Substituting into the electromagnetic energy gives

$$
H=\frac12\int\left(\varepsilon|\mathbf E|^2+\frac{|\mathbf B|^2}{\mu_0}\right)dV
=\frac12(p^2+\omega_0^2 q^2),\qquad p=\dot q .
$$

Impose $[\hat q,\hat p]=i\hbar$ and construct a dimensionless operator,

$$
\hat c=\sqrt{\frac{\omega_0}{2\hbar}}\hat q+
\frac{i\hat p}{\sqrt{2\hbar\omega_0}},\qquad
[\hat c,\hat c^\dagger]=1,\qquad
\hat H=\hbar\omega_0\left(\hat c^\dagger\hat c+\frac12\right).
$$

Adjacent number states differ in energy by $\hbar\omega_0$. A unitary transformation of the degenerate sine and cosine standing waves gives forward and backward traveling modes while preserving the normalization and commutation relations. With a unidirectional pump and negligible backscattering, we retain only the pumped direction in what follows. For field quantization and coherent states, see [@cav-walls2008], Chap. 2, Eqs. (2.13)–(2.29).

## Continua for the waveguide and intrinsic loss

In a frame rotating at $\omega_{\rm ref}$, write $\hat d=e^{i\omega_{\rm ref}t}\hat c$ and $\Delta=\omega_0-\omega_{\rm ref}$. The frequency variable for bath channel $j$ is $\Omega$, also measured relative to $\omega_{\rm ref}$. The free fields satisfy

$$
[\hat b_j(\Omega),\hat b_k^\dagger(\Omega')]=
\delta_{jk}\delta(\Omega-\Omega') .
$$

In the rotating-wave approximation, retain the photon-exchange terms and choose the coupling phase to give a positive input drive. Absorb the bath density of states near the cavity line into the coupling constant. In the broadband approximation the Hamiltonian takes the form

<!-- eq:cav-bath -->

$$
\begin{aligned}
\frac{\hat H}{\hbar}={}&\Delta\hat d^\dagger\hat d+
\sum_j\int \Omega\hat b_j^\dagger(\Omega)\hat b_j(\Omega)\,d\Omega\\
&+i\sum_j\sqrt{\frac{\kappa_j}{2\pi}}\int
\left[\hat d^\dagger\hat b_j(\Omega)-\hat b_j^\dagger(\Omega)\hat d\right]d\Omega.
\end{aligned}
$$

Physical optical frequencies are positive. To extend the integral over frequency offsets to the entire real axis, we require a bandwidth of interest much smaller than the carrier frequency and an approximately flat channel response over that bandwidth. These conditions are crucial for an equation local in time. For appreciable delayed feedback or narrow external resonances, one generally needs to retain the frequency dependence of the bath or add dynamical variables.

## Damping from eliminating the bath

Let $v_j=\sqrt{\kappa_j/(2\pi)}$. Computing commutators with the Hamiltonian in [[eq:cav-bath]] gives

$$
\dot{\hat d}=-i\Delta\hat d+\sum_j v_j\int\hat b_j(\Omega,t)\,d\Omega,\qquad
\dot{\hat b}_j=-i\Omega\hat b_j-v_j\hat d .
$$

Integrate the second equation from a time $t_0$ before the observation to obtain

$$
\hat b_j(\Omega,t)=
e^{-i\Omega(t-t_0)}\hat b_j(\Omega,t_0)
-v_j\int_{t_0}^te^{-i\Omega(t-s)}\hat d(s)\,ds .
$$

The integral of the first term defines the input field,

$$
\hat s_{j,\rm in}(t)=\frac{1}{\sqrt{2\pi}}\int
e^{-i\Omega(t-t_0)}\hat b_j(\Omega,t_0)\,d\Omega .
$$

The bath commutators immediately give $[\hat s_{j,\rm in}(t),\hat s^\dagger_{k,\rm in}(t')]=\delta_{jk}\delta(t-t')$. Substitution of the second term into the cavity equation produces a memory integral. In the broadband limit, $\int e^{-i\Omega(t-s)}d\Omega=2\pi\delta(t-s)$. The endpoint of the integral lies at the center of the kernel. Taking a symmetric bandwidth limit gives that endpoint weight $1/2$. Thus

$$
-v_j^2\int_{t_0}^t ds\int d\Omega\,e^{-i\Omega(t-s)}\hat d(s)
=-\frac{\kappa_j}{2}\hat d(t).
$$

This term accounts for amplitude damping. Summing the channels and writing $\kappa=\sum_j\kappa_j$ gives

<!-- eq:cav-langevin -->

$$
\dot{\hat d}=-\left(i\Delta+\frac{\kappa}{2}\right)\hat d
+\sum_j\sqrt{\kappa_j}\,\hat s_{j,\rm in}(t).
$$

Now choose a reference time $t_1$ later than the observation. Define the output field by propagating $\hat b_j(\Omega,t_1)$ freely backward to $t$. Insert the solution for the bath between $t_0$ and $t_1$. The kernel $\delta(t-s)$ now lies inside the integration interval and carries full weight, giving

$$
\hat s_{j,\rm out}(t)=\hat s_{j,\rm in}(t)-\sqrt{\kappa_j}\hat d(t).
$$

Compare [@cav-gardiner1985], Sec. II, Eqs. (2.1)–(2.22). The original boundary condition has a positive sign for the cavity term. A constant phase change of the cavity operator accounts for the difference. Choosing $j=\mathrm{ex},0$ recovers the waveguide and intrinsic-loss channels of the main text.

## Example　Can we drop the vacuum input because its mean vanishes?

Set $t_0=0$ and $q=\kappa/2+i\Delta$. Direct integration of [[eq:cav-langevin]] gives

$$
\hat d(t)=e^{-qt}\hat d(0)
+\sum_j\sqrt{\kappa_j}\int_0^t e^{-q(t-s)}\hat s_{j,\rm in}(s)\,ds.
$$

The initial cavity and the input channels are independent degrees of freedom. Using their commutation relations eliminates the cross terms and leaves

$$
[\hat d(t),\hat d^\dagger(t)]
=e^{-\kappa t}+\sum_j\kappa_j\int_0^t e^{-\kappa(t-s)}ds
=e^{-\kappa t}+1-e^{-\kappa t}=1 .
$$

If we removed all input operators, the commutator would decay to zero. Zero mean input photon flux in vacuum is consistent with a nonzero input-field commutator. We may drop zero-mean fluctuations when taking the mean of the linearly driven field under coherent excitation. We must retain them in quantum correlation functions.

## Exercises

1. At critical coupling, retain the bus input operator but omit the input of the intrinsic-loss channel. Find the long-time commutator of the cavity operators.
2. For two independent waveguides and one intrinsic-loss channel, write the output relation for each waveguide. Drive only the first. What fraction of the input photon flux reaches the second waveguide on resonance?

[Check the exercises and discussion questions](#answer-A)
