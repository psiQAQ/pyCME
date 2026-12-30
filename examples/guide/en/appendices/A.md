# Quantizing an optical cavity and deriving the input–output relations

[Open cavities and input–output theory](../chapters/05.md) introduced a discrete cavity-mode operator, a continuous input field and a field decay coefficient. Starting from the energy of a lossless cavity mode, this appendix derives the oscillator commutation relation, the temporal $\delta$ commutator of the input field and the decay of the cavity field at half the linewidth.

## A.1 Why does one mode have the energy of a harmonic oscillator?

Switch off the pump and close every port. We seek a real coordinate and its conjugate momentum that account for the energy of the entire mode. Position is $\mathbf r$, the volume element is $dV$ and the vacuum permeability is $\mu_0$. The angular frequency $\omega_0$ has units of $\mathrm{rad/s}$. Subscript 0 identifies the resonance being quantized.

Consider a closed, source-free, lossless, nonmagnetic cavity without material dispersion. Take a real permittivity $\varepsilon(\mathbf r)$ and choose a real vector-potential mode $\mathbf f$ satisfying the boundary conditions, normalized as follows.

$$
\begin{aligned}
\nabla\times\nabla\times\mathbf f
&=\mu_0\varepsilon(\mathbf r)\omega_0^2\mathbf f,\\
\nabla\cdot(\varepsilon\mathbf f)&=0,\qquad
\int \varepsilon|\mathbf f|^2\,dV=1 .
\end{aligned}
$$

Set the vector potential to $\mathbf A=q(t)\mathbf f$, with dots denoting derivatives in physical time $t$. The chosen gauge allows zero scalar potential. The electric field is $\mathbf E=-\partial_t\mathbf A=-\dot q\,\mathbf f$ and the magnetic flux density is $\mathbf B=\nabla\times\mathbf A=q\nabla\times\mathbf f$. Apply the identity

$$
\nabla\cdot(\mathbf f\times\nabla\times\mathbf f)
=|\nabla\times\mathbf f|^2
-\mathbf f\cdot(\nabla\times\nabla\times\mathbf f).
$$

Integrate over the cavity. The left side integrates to zero because the tangential electric field vanishes at a perfect conductor, or because fluxes cancel across periodic boundaries. Substituting the eigenvalue equation into the last term gives $\int|\nabla\times\mathbf f|^2dV/\mu_0=\omega_0^2\int\varepsilon|\mathbf f|^2dV=\omega_0^2$. The electric and magnetic energies are therefore $\dot q^2/2$ and $\omega_0^2q^2/2$. Their difference is the Lagrangian $\mathcal L$, giving momentum $p=\partial\mathcal L/\partial\dot q=\dot q$. Their sum gives the energy.

$$
H=\frac12\int\left(\varepsilon|\mathbf E|^2+\frac{|\mathbf B|^2}{\mu_0}\right)dV
=\frac12(p^2+\omega_0^2 q^2),\qquad p=\dot q .
$$

The normalization sets the effective oscillator mass to 1, so $p$ is measured in $\sqrt{\mathrm J}$ and $q$ in $\mathrm s\sqrt{\mathrm J}$. A hat denotes an operator, $[X,Y]=XY-YX$ defines a commutator, a dagger denotes an adjoint, and $\hbar$ is the reduced Planck constant.

Impose $[\hat q,\hat p]=i\hbar$ and construct a dimensionless operator,

$$
\hat c=\sqrt{\frac{\omega_0}{2\hbar}}\hat q+
\frac{i\hat p}{\sqrt{2\hbar\omega_0}},\qquad
[\hat c,\hat c^\dagger]=1,\qquad
\hat H=\hbar\omega_0\left(\hat c^\dagger\hat c+\frac12\right).
$$

To check the last two equalities, set $X=\sqrt{\omega_0/(2\hbar)}\,\hat q$ and $Y=\hat p/\sqrt{2\hbar\omega_0}$. Then $[X,Y]=i/2$. Keep the order of the cross terms when multiplying.

$$
\begin{aligned}
[\hat c,\hat c^\dagger]&=[X+iY,X-iY]=-2i[X,Y]=1,\\
\hat c^\dagger\hat c&=(X-iY)(X+iY)=X^2+Y^2+i[X,Y]\\
&=\frac{\omega_0^2\hat q^2+\hat p^2}{2\hbar\omega_0}-\frac12 .
\end{aligned}
$$

Adjacent number states differ in energy by $\hbar\omega_0$. A unitary transformation of the degenerate sine and cosine standing waves gives forward and backward traveling modes while preserving the normalization and commutation relations. With a unidirectional pump and negligible backscattering, we retain only the pumped direction in what follows. For field quantization and coherent states, see [@cav-walls2008], Chap. 2, pp. 10–12, Eqs. (2.13)–(2.29).

## A.2 Which continua represent the waveguide and intrinsic loss?

Opening the ports lets photons escape into the bus waveguide or transfer energy to unobserved material or radiation modes. Represent each route by an independent family of oscillators. The photon-number decay rate $\kappa_j$ through channel $j$ has units of $\mathrm{s}^{-1}$. An ideal bus and the intrinsic loss bath carry labels $j=\mathrm{ex}$ and $j=0$, respectively. Here 0 labels a channel. Its use on the resonance frequency labels a mode.

In a frame rotating at $\omega_{\rm ref}$, write $\hat d=e^{i\omega_{\rm ref}t}\hat c$ and $\Delta=\omega_0-\omega_{\rm ref}$. The frequency variable for bath channel $j$ is $\Omega$, also measured relative to $\omega_{\rm ref}$. The free fields satisfy

$$
[\hat b_j(\Omega),\hat b_k^\dagger(\Omega')]=
\delta_{jk}\delta(\Omega-\Omega') .
$$

The operator $\hat b_j(\Omega)$ annihilates a frequency component in the channel. The factor $\delta_{jk}$ selects equal channels, and the Dirac distribution $\delta(\Omega-\Omega')$ samples a frequency integral. In a discretization with bin width $\Delta\Omega$, the oscillator for one bin has operator $\hat b_{j,n}\simeq\sqrt{\Delta\Omega}\,\hat b_j(\Omega_n)$. The continuum relation then reduces to $[\hat b_{j,n},\hat b^\dagger_{k,m}]=\delta_{jk}\delta_{nm}$. The frequency-normalized operator thus has units of $\sqrt{\mathrm s}$.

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

## A.3 Eliminating the bath to find damping and the output field

Set $v_j=\sqrt{\kappa_j/(2\pi)}$. Write the Heisenberg equation as $\dot X=[X,\hat H]/(i\hbar)$. Apply $[X,YZ]=[X,Y]Z+Y[X,Z]$ to [[eq:cav-bath]]. For example, $[\hat d,\hat d^\dagger\hat b_j]=\hat b_j$ and $[\hat b_j(\Omega),\hat b_k^\dagger(\Omega')\hat d]=\delta_{jk}\delta(\Omega-\Omega')\hat d$. The second product carries a minus sign in the Hamiltonian, giving

$$
\dot{\hat d}=-i\Delta\hat d+\sum_j v_j\int\hat b_j(\Omega,t)\,d\Omega,\qquad
\dot{\hat b}_j=-i\Omega\hat b_j-v_j\hat d .
$$

Multiply the second equation by $e^{i\Omega t}$ and move the free rotation to the left to form $\partial_t(e^{i\Omega t}\hat b_j)$. Integrate from an earlier time $t_0$ and divide by the same exponential.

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

Here $\hat s_{j,\rm in}$ has units of $\mathrm s^{-1/2}$, and $\langle\hat s^\dagger_{j,\rm in}\hat s_{j,\rm in}\rangle$ gives photons per second. In the commutator with the adjoint field, a Dirac distribution sets the two frequencies equal, so the initial-time phases cancel.

$$
\begin{aligned}
[\hat s_{j,\rm in}(t),\hat s^\dagger_{k,\rm in}(t')]
&=\frac{\delta_{jk}}{2\pi}\int e^{-i\Omega(t-t')}\,d\Omega\\
&=\delta_{jk}\delta(t-t').
\end{aligned}
$$

Substitution of the second term of the bath solution gives a memory integral. Restrict the band first to $[-W,W]$. The kernel is $\int_{-W}^{W}e^{-i\Omega u}d\Omega=2\sin(Wu)/u$ with $u=t-s$. This kernel is even and tends in distribution to $2\pi\delta(u)$ as the bandwidth increases. The integral includes one side of its center, giving endpoint weight $1/2$.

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

For $t_0<t<t_1$, define the output by freely propagating the later bath field backwards. Substitute the bath solution from $t_0$ to $t_1$ and then integrate over frequency.

$$
\begin{aligned}
\hat s_{j,\rm out}(t)
&=\frac{1}{\sqrt{2\pi}}\int e^{-i\Omega(t-t_1)}\hat b_j(\Omega,t_1)\,d\Omega\\
&=\hat s_{j,\rm in}(t)-\sqrt{2\pi}\,v_j
\int_{t_0}^{t_1}\delta(t-s)\hat d(s)\,ds .
\end{aligned}
$$

Now $s=t$ is inside the interval, giving unit weight. Using $\sqrt{2\pi}\,v_j=\sqrt{\kappa_j}$ yields

$$
\hat s_{j,\rm out}(t)=\hat s_{j,\rm in}(t)-\sqrt{\kappa_j}\hat d(t).
$$

Compare [@cav-gardiner1985], Sec. II, Eqs. (2.1)–(2.22). The original boundary condition has a positive sign for the cavity term. A constant phase change of the cavity operator accounts for the difference. Choosing $j=\mathrm{ex},0$ recovers the waveguide and intrinsic-loss channels of the main text.

## A.4 Vacuum averages and the commutator

### Example　Can we drop the vacuum input because its mean vanishes?

In this example $q$ denotes a complex decay rate in $\mathrm{s}^{-1}$. The oscillator coordinate has already been absorbed into the annihilation operator.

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

Return to [the cavity and its ports](#ports). Let $a=\langle\hat d\rangle$ for a linear cavity driven through a single bus with constant coherent amplitude $s_{\rm in}$. At steady state in the pump frame the time derivative vanishes. Eliminate the intracavity amplitude to predict the through field.

$$
a=\frac{\sqrt{\kappa_{\rm ex}}\,s_{\rm in}}{\kappa/2+i\Delta},
\qquad
\frac{s_{\rm out}}{s_{\rm in}}=1-\frac{\kappa_{\rm ex}}{\kappa/2+i\Delta}.
$$

On resonance with $\kappa_0=\kappa_{\rm ex}>0$, equal and opposite amplitudes cancel at the through port. If $\kappa_0=0$ and the bus remains coupled, the field ratio is $-1$ and all the power returns to the bus. These checks expose both a missing factor of two and an incorrect output sign.

<!-- anchor:practice-A -->

### Exercises

1. At critical coupling, retain the bus input operator but omit the input of the intrinsic-loss channel. Find the long-time commutator of the cavity operators.
2. For two independent waveguides and one intrinsic-loss channel, write the output relation for each waveguide. Drive only the first. What fraction of the input photon flux reaches the second waveguide on resonance?

[Check this exercise](#answer-A)
