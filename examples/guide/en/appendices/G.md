# Multipulse spectra, translation symmetry and phase

This appendix addresses three questions about reading a spectrum. How can we quantify the difference between two simulations that differ only by an angular displacement? Why does intensity alone lose position information? With access to the complex modal field, how can we distinguish genuine deformation from collective motion?

## G.1 Why does a common translation preserve the equations?

The comoving angle $\theta$ increases along the propagation direction in radians, with period $2\pi$. The amplitude $u_\mu$ belongs to mode $\mu$ in the pump frame. A positive translation takes a peak from $\theta_0$ to $\theta_0+\delta$. Reading the old value at this new point requires subtracting the displacement from the argument.

Use the convention $U(\theta)=\sum_\mu u_\mu e^{i\mu\theta}$. For a displacement $\delta$ in the positive direction, define the operator $R_\delta$ by

$$
(R_\delta U)(\theta)=U(\theta-\delta),\qquad
(R_\delta u)_\mu=e^{-i\mu\delta}u_\mu.
$$

Substitute $\theta-\delta$ into each exponential to obtain $e^{i\mu(\theta-\delta)}=e^{i\mu\theta}e^{-i\mu\delta}$. A positive shift decreases phase for positive indices. The same sign determines which way to rotate a field when aligning two data sets below.

In the cubic sum, every nonzero term satisfies $j-k+l=\mu$. Hence

$$
(e^{-ij\delta}u_j)(e^{-ik\delta}u_k)^*(e^{-il\delta}u_l)
=e^{-i\mu\delta}u_j u_k^* u_l.
$$

The diagonal linear operator also commutes with $R_\delta$. When only mode zero is driven, the pump acquires a factor $e^0=1$. If $u(T)$ is a solution, $R_\delta u(T)$ is therefore a solution at the same parameters. This result holds for a single-pump CME truncated by physical mode index, even with mode-dependent losses and higher-order diagonal dispersion. A second drive on a nonzero mode with fixed phase would generally restrict the allowed translations.

Multiplying every mode by the same $e^{i\chi}$ has a different effect. It rotates all cubic and linear terms together, but with the drive held fixed the pump term on the right-hand side does not rotate. A change of phase reference requires rotating the drive too. When comparing simulations with a common pump reference, we cannot arbitrarily remove a constant phase difference.

For example, if a second drive acts at nonzero mode $m$, preserving its amplitude and phase requires $e^{-im\delta}=1$. Permitted shifts are integer multiples of $2\pi/|m|$. Continuous translation symmetry is then reduced to a discrete one.

Write the right-hand side as $\mathcal R(u)$. If $u_s$ is a stationary nonuniform solution, $\mathcal R(R_\delta u_s)=0$ holds for every $\delta$. Differentiate at zero displacement.

Apply the chain rule. The outer derivative $D\mathcal R(u_s)$ is the Jacobian in real and imaginary modal components. The inner derivative of each component is $\partial_\delta(e^{-i\mu\delta}u_{s,\mu})|_{\delta=0}=-i\mu u_{s,\mu}$. Differentiating zero on the right still gives zero.

$$
D\mathcal R(u_s)\big[-i\mu u_{s,\mu}\big]_{\mu\in\mathcal M}=0 .
$$

Differentiate with respect to the real and imaginary parts because the Kerr term contains complex conjugation. For a uniform CW, the translation direction is the zero vector, so there is no corresponding neutral eigenmode. A collective translation remains a neutral direction for several interacting pulses. Moving one pulse independently usually changes the interactions, so the collective symmetry does not imply $J$ exact zero eigenvalues.

## G.2 Do equal pair distances imply identical pulse arrangements?

Let $J$ identical, in-phase pulses at positions $\theta_j$ share one background. For a single-pulse spectrum $p_\mu$, the unpumped modes of [[eq:sol-structure]] are $u_\mu=p_\mu S_\mu$ with $S_\mu=\sum_{j=1}^J e^{-i\mu\theta_j}$. Each term with $j=k$ contributes 1 to the squared magnitude. Pair the remaining terms $(j,k)$ and $(k,j)$. The two conjugate exponentials sum to twice a cosine.

<!-- eq:sol-distances -->
$$
|S_\mu|^2
=\sum_{j,k}e^{-i\mu(\theta_j-\theta_k)}
=J+2\sum_{j<k}\cos\!\left[\mu(\theta_j-\theta_k)\right].
$$

This is a Fourier coefficient of the distribution of all directed position differences on the circle. A common shift preserves every difference. Reflection reverses their signs but leaves each cosine unchanged. An even stronger ambiguity remains when we disregard both absolute position and orientation.

### Example　Two arrangements of four pulses with identical spectra

Divide the circle into 12 equal intervals, each subtending $\pi/6$. Consider two sets of occupied positions,

$$
A=\{0,1,4,6\},\qquad B=\{0,1,3,7\}.
$$

In A, consecutive circular gaps are $1,3,2,6$. In B, they are $1,2,4,5$. Even the sets of gaps differ, so no translation or reflection maps one arrangement onto the other. For each set of four positions, list all 16 ordered differences and sort them modulo 12.

For A the six positive differences from unordered pairs are $1,4,6,3,5,2$. Each difference $d$ has reverse $12-d$. The positive differences for B are $1,3,7,2,6,4$. The 7 and its reverse 5 contribute the same pair as before. Add the four zeros from self-pairs to obtain the table.

| Difference | 0 | 1 to 5 | 6 | 7 to 11 |
|---|---|---|---|---|
| Occurrences in A | 4 | 1 each | 2 | 1 each |
| Occurrences in B | 4 | 1 each | 2 | 1 each |

Decompose the counts into one occurrence of every slot, three extra zeros and one extra six. The first group contributes $\sum_{d=0}^{11} e^{-2\pi i\mu d/12}$. By [discrete orthogonality](#D), it is 12 only for indices divisible by 12 and zero otherwise. The two remaining contributions are $3$ and $e^{-i\mu\pi}=(-1)^\mu$.

The two rows coincide. Thus for every integer $\mu$ we have $|S_\mu^A|^2=|S_\mu^B|^2$. Both squared moduli equal $3+(-1)^\mu+12\,\mathbf 1_{12\mid\mu}$. The result is 16 when 12 divides $\mu$, 4 for the other even modes and 2 for odd modes. Both arrangements have $S_0=4$, so adding the same uniform background even gives identical intensities in mode zero.

This counterexample constructs two fields explicitly. It does not require both to be stable in the same microresonator. It shows that reconstructing an arbitrary multipulse arrangement from spectral intensity is not a unique inverse problem. In [@sol-cole], Fig. 4, cross-correlation measurements with a known reference pulse and a spectral model test particular crystal structures. The reference pulse has finite width, and the measured quantity is a correlation function. Interpreting the details requires the instrument response too.

## G.3 Which spectral phases determine a pulse position?

Suppose a single pulse centered at the reference origin has flat spectral phase $\phi$. After translation the phases of the unpumped modes are $\varphi_\mu=\phi-\mu\theta_0$. Adjacent nonzero teeth therefore have phase difference $-\theta_0$, corresponding to a temporal displacement $\theta_0/D_1$ along the angular coordinate. If we see one line every $J$ modes, we can measure only $-J\theta_0$ modulo $2\pi$. The position is ambiguous up to multiples of $2\pi/J$.

For example, take $D_1/(2\pi)=100\,\mathrm{GHz}$. If adjacent bright lines differ in phase by $-\pi/2$, the flat-phase assumption gives a forward shift of $\pi/2$ or $2.5\,\mathrm{ps}$ along the angular coordinate. At a fixed output port, fast time follows arrival order and $\theta=-D_1\tau_f$. The arrival shift is then $-2.5\,\mathrm{ps}$. Both readings are defined up to whole round trips.

A useful local observable is the second phase difference across three adjacent bright teeth,

$$
\Delta^2\varphi_\mu
=\arg\!\left[u_{\mu+1}u_{\mu-1}(u_\mu^*)^2\right] .
$$

Write each $u_j$ as $|u_j|e^{i\varphi_j}$. The phase of the product is $\varphi_{\mu+1}+\varphi_{\mu-1}-2\varphi_\mu$. For a phase law $\chi-j\delta$ the constant coefficients sum to $1+1-2=0$ and the linear coefficients to $(\mu+1)+(\mu-1)-2\mu=0$. The second difference tests phase curvature and removes the position information itself.

This removes constant and linear phase terms and gives the curvature of the spectral phase modulo $2\pi$. In a multipulse train the structure factor itself also changes the phase. Near mode zero, coherent addition of the common background and the pulse can produce a phase offset. If any one of the three lines is near the noise floor, the phase of this product is unreliable. Mask weak spectral lines before analysis and avoid unwrapping phase blindly across zeros.

## G.4 Raw differences, aligned differences and drift velocity

Given complex fields $u,v$ on the same mode window and in the same pump reference frame, first report the raw difference $\|u-v\|_2$. If the physical question permits comparison of shapes up to translation, examine how the error varies with displacement.

Keep $u$ fixed and shift $v$. Expand each term using $|x-y|^2=|x|^2+|y|^2-2\operatorname{Re}(x^*y)$. The translation factor has unit magnitude.

<!-- eq:sol-align -->
$$
\begin{aligned}
E^2(\delta)
&=\sum_\mu|u_\mu-e^{-i\mu\delta}v_\mu|^2\\
&=\|u\|_2^2+\|v\|_2^2
-2\operatorname{Re}\sum_\mu u_\mu^* v_\mu e^{-i\mu\delta}.
\end{aligned}
$$

We must therefore maximize the real part of the cross-correlation. Maximizing its modulus would also optimize over a constant phase. First evaluate discrete displacements over a round trip by Fourier transform, then refine near candidate peaks. Several equivalent positions in a multipeaked field give equally high extrema. Report the corresponding period. When giving a relative error, state the denominator and switch to absolute error if the reference field approaches zero.

For a hand check, take two modes $\mu=0,1$ with $u=(1,1)$ and $v=(1,-i)$. The raw difference is $\sqrt2$. To move the second field onto the first solve $e^{-i\delta}(-i)=1$, giving $\delta=-\pi/2$ and zero minimum error. Exchanging the two fields reverses the displacement sign.

To follow a trajectory, compare each frame with a fixed reference. Suppose the fit gives $U(T,\theta)=V(\theta-cT)$. Then $u_\mu(T)=v_\mu e^{-i\mu cT}$.

Use each frame as the fixed $u$ and the reference as the movable $v$. If each step advances less than half the equivalent period, unwrap using the nearest branch and fit $\delta(T)=\delta_0+cT$. Larger possible advances make speed ambiguous unless the output interval is reduced. Here $c$ is normalized drift speed, $T=\kappa t/2$ and $\kappa$ is the loaded energy decay rate.

$$
\partial_T U=-c\,\partial_\theta U,\qquad
\mathcal R(V)+c\,\partial_\theta V=0 .
$$

This yields a residual you can check for a stationary state in the moving frame. A normalized angular velocity $c$ corresponds to the physical angular velocity $c\kappa/2$. With the negative-exponential convention used here for positive frequencies, the instantaneous frequency correction of a nonzero mode relative to its reference is $-\partial_t\arg a_\mu=\mu c\kappa/2$. An intensity spectrum alone misses this information. A large raw difference and a small difference after translation suggest that position accounts for most of the discrepancy. That discrepancy remains real when studying timing, repetition rate or frame-by-frame replay.

In the [drift experiment](#E12), report the raw complex-field difference, best displacement and aligned difference, then use the fitted speed in the comoving residual. At $c=0$ it must reduce to the ordinary steady-state equation. A nearly linear displacement with a large residual still calls for checks of deformation or breathing.

<!-- anchor:practice-G -->

### Self-check

1. Calculate the two complex structure factors in the example by hand at $\mu=1$. Show that their magnitudes agree while their phases differ. Repeat the comparison at $\mu=2$.
2. Take $v_\mu=e^{-i\mu\pi/3}u_\mu$. Use [[eq:sol-align]] to establish the sign of the displacement that gives zero error. Is the solution unique if $u$ contains only even modes?
3. Give each pulse a distinct complex weight $c_j$. Write the weighted version of [[eq:sol-distances]]. Why does the reappearance of a dark mode fail to establish a vacancy uniquely?

[Check this exercise](#answer-G)
