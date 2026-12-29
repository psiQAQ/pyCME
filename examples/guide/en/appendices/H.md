# Integration convergence and statistical uncertainty

## How single-step errors accumulate

For the linear equation $\dot a=sa$, set $z=sh$. The RK4 step factor $R_4(z)$ is the fourth-degree Taylor polynomial of the exponential. The local difference is $e^z-R_4(z)=z^5/120+O(z^6)$. After $n$ steps, the amplitude ratio and phase difference are, respectively,

$$
r_n=\exp\left[n\left(\ln|R_4(z)|-\operatorname{Re}z\right)\right],
\quad \Delta\phi_n=n\left[\arg R_4(z)-\operatorname{Im} z\right].
$$

Compare phases on the continuous branch corresponding to the exact rotation. On the imaginary axis $|R_4(iy)|^2=(1-y^2/2+y^4/24)^2+(y-y^3/6)^2$, so for nonzero $|y|\le\sqrt8$ there is no amplification. Inside this interval there is still extra damping. The [measured damping of high-order modes](#damping) shows how it accumulates.

If an observable satisfies $Q_h=Q+C h^p+o(h^p)$, then $Q_{h/2}-Q\approx (Q_h-Q_{h/2})/(2^p-1)$. Use this together with [[eq:observed-order]]. The estimate is valid only when the leading term actually dominates. A difference between two means based on independent random samples also contains sampling error.

## One success and no successes

For independent, identically distributed Bernoulli trials under a fixed protocol, let $k$ be the number of successes, $n$ the sample size and $1-\gamma$ the two-sided confidence level. Inverting the binomial tail probabilities gives the Clopper–Pearson interval [@lab-cp]

$$
\begin{aligned}
L&=\begin{cases}0,&k=0,\\B^{-1}_{\gamma/2}(k,n-k+1),&k>0,\end{cases}\\
U&=\begin{cases}1,&k=n,\\B^{-1}_{1-\gamma/2}(k+1,n-k),&k<n.\end{cases}
\end{aligned}
$$

Here $B_q^{-1}(a,b)$ denotes the $q$ quantile of a beta distribution. For $k=0$, solving $(1-U)^n=\gamma/2$ gives an upper limit of $1-(\gamma/2)^{1/n}$. With zero successes in two trials, this limit is about 84.2%. Use SciPy as an independent check of the interval for 10/1000.

```python
from scipy.stats import binomtest
print(binomtest(10, 1000).proportion_ci(confidence_level=0.95, method="exact"))
```

The confidence level describes how often the interval construction covers the parameter in repeated use under the same sampling scheme. It does not automatically account for device calibration errors, uncertainty in the noise model or classification bias.

## Paired comparisons and transition matrices

For initial field $i$ define $Z_i=Y_{Bi}-Y_{Ai}$, taking values $-1,0,1$. Let $n_{01}$ be the number of pairs in which A fails and B succeeds. Then

$$
\widehat\Delta=\frac{n_{01}-n_{10}}{n},\quad
\widehat{\mathrm{SE}}=\sqrt{\frac{n_{01}+n_{10}-n\widehat\Delta^2}{n(n-1)}}.
$$

This formula uses the fact that $Z_i^2$ is 1 only for discordant pairs. It requires independence between pairs and $n>1$. The teaching example in Chapter 31 gives $\widehat\Delta=0.10$ and a standard error of about 0.0522. To test whether discordance is equally likely in either direction, condition on the total number of discordant pairs. Under the null hypothesis, the count in one direction follows $\operatorname{Binomial}(n_{01}+n_{10},1/2)$. Omit this conditional test when there are no discordant pairs.

For several possible peak counts, keep the full transition matrix. Identical marginal distributions can still coexist with many off-diagonal entries. Two frequency tables alone cannot recover which transitions occurred for individual seeds across backends.

### Why can reordering draws change a single run?

The [E03 pairing table](#seedPairs) matches runs by seed. Each pair uses **different initial fields**. Suppose the $m$ perturbed modes are independent, with zero-mean circular complex Gaussian amplitudes of common RMS $\sigma$. Collect the $m$ draws in a vector $z$. Let $P$ be the permutation matrix that changes their assignment from ascending mode order to center-out order. The joint density depends only on the sum of squared magnitudes.

$$
p(z)=\frac{1}{(\pi\sigma^2)^m}
\exp\!\left[-\frac{1}{\sigma^2}\sum_{j=1}^{m}|z_j|^2\right],
\qquad p(Pz)=p(z).
$$

Write the fixed integration, hold and counting procedure as a map $G$. Under ideal independent sampling, $Pz$ and $z$ have the same distribution. Hence $G(Pz)$ and $G(z)$ also have the same distribution, even for nonlinear dynamics. For a particular input, the pump and dispersion distinguish the modes, so in general there is no symmetry requiring $G(Pz)=G(z)$. The first statement concerns a population. The second concerns an individual pair.

A finite list of pseudorandom seeds need not reproduce the population frequencies exactly. Keep the two indicators for each seed together when resampling the difference in single-region rates. With unequal noise strengths or correlated modes, first check whether the permutation preserves their joint law. Changing the step, mode window or drive protocol also changes $G$, so this argument cannot guarantee equal statistics in those comparisons.

For a reproducible calculation, subtract within each pair first. Sort the resulting $Z_i$ from smallest to largest. Use PCG64 with seed 20261227 to draw $n$ entries with replacement, average them and repeat 20000 times. Take the 2.5th and 97.5th percentiles of these averages. Sorting the differences makes this finite sample reproducible across storage orders of the same transition table. Sorting columns A and B separately before subtraction would destroy the pairing. For very small samples, or if neither group records the event, the resampled interval can collapse to a point. This cannot establish equivalence.

## Why does an interval retain width when every pair changes the same way?

In [E10](#E10) the specified outcome is confirmation of order eight at the observation endpoint. Unresolved cases count as unconfirmed, and their number is reported separately. Let $D_i$ be the seeded indicator minus the free indicator for that seed pair. Its possible values are $-1,0,1$. With $g,l$ gains and losses the confirmation-rate difference is $(g-l)/n$. Each marginal proportion uses a Wilson interval. The paired bootstrap uses PCG64 seed 42 and 10000 resamples of whole pairs, equivalently drawing counts from three categories each time.

$$
(L^*,Z^*,G^*)\sim{\rm Multinomial}\!\left(n;\frac l n,1-\frac{g+l}n,\frac g n\right).
$$

If all observed differences coincide, resampling repeats a single value. Construct two-sided 97.5% Clopper–Pearson intervals $[L_g,U_g]$ and $[L_l,U_l]$ for the two directions of change. By the union bound their simultaneous coverage is at least 95% without assuming that these two counts are independent. Subtraction gives the conservative interval

$$
[L_g-U_l,\ U_g-L_l].
$$

With 64 gains in 64 pairs the lower endpoint is $2(0.0125)^{1/64}-1\simeq0.8676$. This concerns independent seed draws under the stated noise, threshold and observation time. For seed 42 the free run resolves to a different label when followed longer. Changing the endpoint changes the question.

## Error bands for cumulative distributions

Write the empirical cumulative distribution as $\hat F_n$. For independent, identically distributed observations, the DKW inequality gives [@lab-dkw]

$$
\Pr\left(\sup_x|\hat F_n(x)-F(x)|>\epsilon\right)\le 2e^{-2n\epsilon^2}.
$$

Allocate half of the total failure probability to each of two samples. With $\gamma=0.05$, the error radius for each sample is $\sqrt{\ln(80)/(2n)}$. The triangle inequality lets us add both radii and a justified bound on digitization error to obtain the conservative resolution estimate in the [E03 comparison](#checkCounts). For paired runs on common seeds, each column still has to satisfy the relevant sampling conditions. If the original paper does not specify tail handling, criteria or the sampling distribution, this bound cannot establish equivalence.
