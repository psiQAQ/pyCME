# The third-order nonlinear Hamiltonian, mode overlap and single-photon frequency shift

Two questions can easily get buried in the coupling constant. Why does a positive Kerr index give a negative sign in the Hamiltonian? Why does the single-photon frequency shift involve an effective volume, while coupling among four different modes requires an overlap integral?

We restrict the derivation to a transparent, nonmagnetic scalar medium with a local and instantaneous response. Over the narrow band of interest, neglect corrections to the mode energy normalization from material dispersion. In a structure with strong dispersion, anisotropy or large longitudinal fields, recalculate the coupling from the appropriate energy density and tensor response. A single scalar effective area may be inadequate.

## B.1 Why is the nonlinear energy negative at fixed displacement?

Fix a point in the medium. The electric field $E$ has units of $\mathrm{V/m}$, and the electric displacement $D$ has units of $\mathrm{C/m^2}$. The vacuum permittivity is $\varepsilon_0$, the linear index is $n$, and the scalar third-order electric susceptibility $\chi^{(3)}$ has units of $\mathrm{m^2/V^2}$. Keep only first order in the small correction $|\varepsilon_0\chi^{(3)}E^2/\varepsilon|\ll1$.

At a point, write the constitutive relation as $D=\varepsilon E+\varepsilon_0\chi^{(3)}E^3$ with $\varepsilon=\varepsilon_0 n^2$. When we express the energy in terms of electric displacement $D$ and magnetic flux density $B$, its electric part satisfies $du_e=E\,dD$. We need the electric field as a function of displacement through third order.

Write $E=aD+bD^3+O(D^5)$. After substitution into the constitutive relation, any term containing $b$ in the cube has degree at least five. Match the linear and cubic coefficients on the two sides.

$$
\begin{aligned}
D&=\varepsilon aD+(\varepsilon b+\varepsilon_0\chi^{(3)}a^3)D^3+O(D^5),\\
a&=1/\varepsilon,\qquad
b=-\varepsilon_0\chi^{(3)}a^3/\varepsilon .
\end{aligned}
$$

If $\chi^{(3)}>0$, a smaller field magnitude produces the same displacement than in the linear medium. Substituting the coefficients gives

$$
E(D)=\frac{D}{\varepsilon}
-\frac{\varepsilon_0\chi^{(3)}}{\varepsilon^4}D^3
+O(D^5).
$$

Substitution into the original constitutive relation makes the two cubic terms cancel exactly. Integration gives

<!-- eq:cav-energy-density -->

$$
u_e(D)=\int_0^D E(D')\,dD'
=\frac{D^2}{2\varepsilon}
-\frac{\varepsilon_0\chi^{(3)}}{4}
\left(\frac{D}{\varepsilon}\right)^4+O(D^6).
$$

Thus the first nonlinear correction is negative. We can also write the same energy as a function of the physical electric field $E$. The integral $\int_0^E E'(dD/dE')dE'$ then gives a positive correction $3\varepsilon_0\chi^{(3)}E^4/4$. The two forms agree provided we also transform the variable in the linear stored energy. Simply treating the full physical field in the second expression as a linear combination of free oscillators misses this step. See [@cav-quesada2017], preprint Eqs. (6d) and (8)–(10).

Check the change of variables in reverse. Substituting $D(E)$ in the first term gives $D^2/(2\varepsilon)=\varepsilon E^2/2+\varepsilon_0\chi^{(3)}E^4+O(E^6)$. The second contributes $-\varepsilon_0\chi^{(3)}E^4/4$, leaving the coefficient $3/4$. The electric energy density $u_e$ has units of $\mathrm{J/m^3}$ throughout.

## B.2 How do mode overlap and multiplicity enter the equation?

Integrate the energy density over volume, then identify the coefficient of each group of modes in the fourth power of the field. Indices $j,k,l,m$ run over retained modes. The positive cold-cavity angular frequency is $\omega_j$ and $\hat c_j$ annihilates a quantum of the [mode oscillator](#A). The normalization here uses relative permittivity, so $f_j$ has units of $\mathrm{m^{-3/2}}$.

Denote the unperturbed linear field by $\hat E_{\rm lin}=\hat D/\varepsilon$. Choose mode functions $f_j(\mathbf r)$ satisfying $\int n^2 f_j^*f_k\,dV=\delta_{jk}$. Absorbing a constant phase into each operator, we use the following convention in this section.

$$
\hat E_{\rm lin}^{(+)}
=\sum_j\sqrt{\frac{\hbar\omega_j}{2\varepsilon_0}}\,f_j\hat c_j,
\qquad
\hat E_{\rm lin}=\hat E_{\rm lin}^{(+)}+\hat E_{\rm lin}^{(-)},\qquad
\hat E_{\rm lin}^{(-)}=(\hat E_{\rm lin}^{(+)})^\dagger .
$$

The positive-frequency component here differs by a factor of two from the peak complex amplitude used in [cubing the real field](../chapters/07.md). For the linear field, multiply the positive- and negative-frequency components and integrate over space. Together the electric and magnetic energies of the free field give $\hbar\omega_j$ per photon.

Insert this expansion into the quartic term of [[eq:cav-energy-density]]. If all retained modes occupy the same optical band, terms with three creation operators and one annihilation operator, for example, oscillate rapidly in the interaction picture. The rotating-wave approximation retains only combinations with two creation and two annihilation operators. There are $\binom42=6$ ways to choose two of the four positions. In normal ordering, absorb lower-order corrections into the resonance frequencies and the energy zero. The quartic term becomes

$$
\hat H_K=-\frac{6\varepsilon_0}{4}\int\chi^{(3)}(\mathbf r)
\left(\hat E_{\rm lin}^{(-)}\right)^2
\left(\hat E_{\rm lin}^{(+)}\right)^2dV .
$$

The two negative-frequency factors supply $f_j^*f_k^*$ and two creation operators. The positive-frequency factors supply $f_l f_m$ and two annihilation operators. Multiplying the four square roots by the original coefficient gives

$$
-\frac{6\varepsilon_0}{4}
\frac{\hbar^2\sqrt{\omega_j\omega_k\omega_l\omega_m}}{4\varepsilon_0^2}
=-\frac{\hbar}{2}
\frac{3\hbar\sqrt{\omega_j\omega_k\omega_l\omega_m}}{4\varepsilon_0}.
$$

Factor out $-\hbar/2$. The remaining coefficient times the spatial integral defines $g_{jklm}$, with units of angular frequency.

<!-- eq:cav-overlap -->

$$
\begin{aligned}
\hat H_K&=-\frac{\hbar}{2}\sum_{j,k,l,m}
g_{jklm}\,\hat c_j^\dagger\hat c_k^\dagger\hat c_l\hat c_m,\\
g_{jklm}&=\frac{3\hbar\sqrt{\omega_j\omega_k\omega_l\omega_m}}{4\varepsilon_0}
\int \chi^{(3)}(\mathbf r) f_j^* f_k^* f_l f_m\,dV .
\end{aligned}
$$

For real $\chi^{(3)}$, interchanging the two pairs of mode indices gives $g_{jklm}=g_{lmjk}^*$, a direct check of Hermiticity. If the nonlinearity and transverse cross section are uniform around the ring, the integral already imposes $j+k=l+m$. When $g_{jklm}$ contains the full angular integral, count that angular overlap only once.

Why retain a factor of one half in the Hamiltonian? In the equation of motion for mode $r$, the commutator can act on either creation operator. Interchanging $j,k$ leaves the integral unchanged, so the two contributions agree.

$$
\begin{aligned}
[\hat c_r,\hat c_j^\dagger\hat c_k^\dagger]
&=\delta_{rj}\hat c_k^\dagger+\delta_{rk}\hat c_j^\dagger,\\
\left.\dot{\hat c}_r\right|_K
&=\frac{[\hat c_r,\hat H_K]}{i\hbar}
=i\sum_{k,l,m}g_{rklm}\hat c_k^\dagger\hat c_l\hat c_m .
\end{aligned}
$$

In the coherent-field approximation, factor the three-operator mean into the product of three mean amplitudes. Integrating $e^{i(l+m-r-k)\theta}$ over the ring leaves only $l-k+m=r$. When $l\ne m$, interchanging the incident modes produces two terms in the ordered sum. For $l=m$ there is one term. This gives cross-phase modulation between distinct modes twice the weight for equal overlaps.

## B.3 When can one replace the overlaps with a constant g₀?

Suppose that $n_0$ and $\chi^{(3)}$ are nearly uniform throughout the region occupied by the field, that the four frequencies lie near $\omega_0$ and that a common unnormalized field $u$ describes their transverse profiles. Restrict attention to combinations satisfying angular phase matching.

Normalization gives $f_0=u/(n_0\sqrt{\int|u|^2dV})$. Raise the magnitude to the fourth power and integrate. Any nonzero scale factor multiplying the field cancels.

$$
\int |f_0|^4dV
=\frac{\int |u|^4dV}{n_0^4\left(\int|u|^2dV\right)^2}
=\frac{1}{n_0^4 V_{\rm eff}}.
$$

Define $n_2$ by the index shift $\Delta n=n_2 I$, where $I$ is cycle-averaged intensity in $\mathrm{W/m^2}$. Substitute $\chi^{(3)}=4\varepsilon_0 c n_0^2 n_2/3$ from [[eq:cav-kerr-index]], with $c$ the vacuum speed of light. This gives

<!-- eq:cav-single-photon -->

$$
g_0=\frac{3\hbar\omega_0^2\chi^{(3)}}{4\varepsilon_0 n_0^4 V_{\rm eff}}
=\frac{\hbar\omega_0^2 c n_2}{n_0^2 V_{\rm eff}},\qquad
V_{\rm eff}=\frac{\left(\int|u|^2dV\right)^2}{\int|u|^4dV}.
$$

For a uniform traveling-wave ring, $V_{\rm eff}\simeq L A_{\rm eff}$. This effective volume defined by a fourth-order overlap generally differs from a cavity mode volume defined using peak intensity. If only the core is nonlinear, the energy normalization in the numerator must still include the field in the cladding, while the nonlinear integral is weighted by $\chi^{(3)}(\mathbf r)$. As the frequency span increases, both the frequency factor and the transverse overlap in [[eq:cav-overlap]] can change. For the constant-coupling approximation, compare [@cav-brasch2016], pp. 31–32, Eqs. (2.27)–(2.32), and [@cav-chembo2010], Eqs. (25)–(32).

Check the sign against the [mode equations](#cme). For one resonant mode without drive or loss, $\dot a=ig_0|a|^2 a$ conserves photon number $N=|a|^2$, so $a(t)=a(0)e^{ig_0Nt}$. Restoring $e^{-i\omega_0t}$ shows that positive $g_0$ lowers the optical angular frequency by $g_0N$ in the classical mean-field model.

## B.4 Checking units and values with the propagation phase

### Example　Cross-check with the propagation coefficient

Take $\nu_0=193\,\mathrm{THz}$, $L=1.499\,\mathrm{mm}$, $A_{\rm eff}=1.00\,\mu\mathrm m^2$, $n_0=n_g=2.00$ and $n_2=2.4\times10^{-19}\,\mathrm{m}^2/\mathrm W$. Then $V_{\rm eff}=1.499\times10^{-15}\,\mathrm m^3$, and [[eq:cav-single-photon]] gives $g_0/(2\pi)\simeq0.296\,\mathrm{Hz}$ per photon.

An independent calculation starts with propagation phase. The group index $n_g$ sets the round-trip time $T_R=n_gL/c$. The propagation nonlinearity $\gamma=n_2\omega_0/(cA_{\rm eff})$ has units of $\mathrm{W^{-1}m^{-1}}$. One photon has energy $\hbar\omega_0$, corresponding to circulating power $P_1=\hbar\omega_0/T_R$ in a uniform traveling-wave ring. Divide its phase shift per pass $\gamma L P_1$ by the round-trip time to find the phase rate.

$$
\frac{\gamma L\hbar\omega_0}{T_R^2}
=\frac{\hbar\omega_0^2 c n_2}{n_g^2 L A_{\rm eff}} .
$$

The stated data give $T_R\simeq10.00\,\mathrm{ps}$, $\gamma\simeq0.971\,\mathrm{W^{-1}m^{-1}}$ and $P_1\simeq12.79\,\mathrm{nW}$. The phase shift per pass is about $1.861\times10^{-11}\,\mathrm{rad}$. Dividing by $T_R$ yields $1.861\,\mathrm{rad/s}$. Divide once more by $2\pi$ for comparison with the value in hertz per photon.

The two estimates coincide when $n_g=n_0$ and both calculations use the same volume convention. If they differ substantially, check the stored energy in the dispersive medium, the power normalization and the definition of effective area. Simply replacing $n_0$ with $n_g$ cannot resolve inconsistent field normalizations.

<!-- anchor:practice-B -->

### Exercises

1. Double the ring circumference while keeping the transverse mode profile and material fixed. Predict the changes in $g_0$, $\gamma$, $T_R$ and the round-trip phase shift produced by one photon.
2. For two modes with no spatial overlap, examine [[eq:cav-overlap]] for $g_{1122}$ and $g_{1212}$. Even with angular phase matching, what else is necessary for appreciable coupling?

[Check this exercise](#answer-B)
