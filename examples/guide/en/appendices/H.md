# Integration convergence and statistical uncertainty

A shorter step and more trials can both make a curve look smoother. Holding the actual initial field fixed tests convergence of a particular solution or observable under refinement. Holding the preparation, observation and classification protocol fixed tests sampling uncertainty over new initial fields. The two calculations below keep these errors separate.

## H.1 From a single step to global error

Consider $\dot a=sa$. The modal amplitude $a$ starts from a nonzero value. The real part of the constant $s$ gives field gain and its imaginary part gives phase rotation rate, both in inverse time. For step size $h$ put $z=sh$. The classical fourth-order Runge–Kutta step multiplies the field by $R_4(z)=1+z+z^2/2+z^3/6+z^4/24$, while the exact multiplier is $e^z$. Their local difference is $e^z-R_4(z)=z^5/120+O(z^6)$.

Fix the endpoint $t=nh$. The numerical solution divided by the exact solution is $[R_4(z)e^{-z}]^n$. For sufficiently small steps the logarithm is $n[-z^5/120+O(z^6)]$. Since $n=t/h$, the leading global error at fixed duration is $O(h^4)$. The real part of the logarithm controls the amplitude ratio and the imaginary part gives phase error.

$$
r_n=\exp\left[n\left(\ln|R_4(z)|-\operatorname{Re}z\right)\right],
\quad \Delta\phi_n=n\left[\arg R_4(z)-\operatorname{Im} z\right].
$$

Compare phases on the continuous branch corresponding to the exact rotation. On the imaginary axis $|R_4(iy)|^2=(1-y^2/2+y^4/24)^2+(y-y^3/6)^2$, so for nonzero $|y|\le\sqrt8$ there is no amplification. Inside this interval there is still extra damping. The [measured damping of high-order modes](#damping) shows how it accumulates.

Combining the squared terms gives $|R_4(iy)|^2=1+y^6(y^2-8)/576$. For example, at $y=1$ the power multiplier per step is $569/576$. After 100 steps the remaining amplitude fraction is $(569/576)^{50}\simeq0.543$ even though the exact amplitude is constant. A stable step can still introduce visible numerical loss.

The exact value is usually unknown. Fix the endpoint and initial field and denote one scalar observable by $Q_h$. Halve the step. If the leading bias is $C h^p$, the coarse minus fine difference is approximately $C(h/2)^p(2^p-1)$. Here $p$ is the convergence order and $C$ is independent of the step.

If an observable satisfies $Q_h=Q+C h^p+o(h^p)$, then $Q_{h/2}-Q\approx (Q_h-Q_{h/2})/(2^p-1)$. Use this together with [[eq:observed-order]]. The estimate is valid only when the leading term actually dominates. A difference between two means based on independent random samples also contains sampling error.

## H.2 Confidence intervals for rare events and zero counts

For independent, identically distributed Bernoulli trials under a fixed protocol, let $k$ be the number of successes, $n$ the sample size and $1-\gamma$ the two-sided confidence level. Inverting the binomial tail probabilities gives the Clopper–Pearson interval [@lab-cp].

Define success first, for example exactly one detected peak at a specified time. Let the success probability be $p$ and the random count be $K$. The binomial mass is $\Pr_p(K=j)=\binom njp^j(1-p)^{n-j}$. After observing $k$ successes, choose lower limit $L$ by $\Pr_L(K\ge k)=\gamma/2$ and upper limit $U$ by $\Pr_U(K\le k)=\gamma/2$. Use the parameter boundary if the corresponding tail equation has no solution.

Write $I_p(a,b)$ for the beta cumulative probability at $p$. Use the binomial tail identities $\Pr_p(K\ge k)=I_p(k,n-k+1)$ and $\Pr_p(K\le k)=1-I_p(k+1,n-k)$ and invert each in $p$.

$$
\begin{aligned}
L&=\begin{cases}0,&k=0,\\B^{-1}_{\gamma/2}(k,n-k+1),&k>0,\end{cases}\\
U&=\begin{cases}1,&k=n,\\B^{-1}_{1-\gamma/2}(k+1,n-k),&k<n.\end{cases}
\end{aligned}
$$

Here $B_q^{-1}(a,b)$ denotes the $q$ quantile of a beta distribution. Take $\gamma=0.05$. If $k=0$, solving $(1-U)^n=\gamma/2$ gives upper limit $1-(\gamma/2)^{1/n}$. Zero successes in two trials give about 84.2% as the upper limit. For $n=1000$, zero successes give an upper limit of about 0.368% and one success gives an interval of about 0.00253%–0.556%. A SciPy check of 10/1000 in [E03](#E03) should give about 0.481%–1.831%.

```python
from scipy.stats import binomtest
print(binomtest(10, 1000).proportion_ci(confidence_level=0.95, method="exact"))
```

The confidence level describes how often the interval construction covers the parameter in repeated use under the same sampling scheme. It does not automatically account for device calibration errors, uncertainty in the noise model or classification bias.

## H.3 Paired transitions and intervals for differences

Choose the pairing key first. For pair $i$ let $Y_{Ai},Y_{Bi}$ be the two indicators, 1 for success and 0 otherwise. The difference $Z_i=Y_{Bi}-Y_{Ai}$ takes values $-1,0,1$. Count pairs that change from a failure in A to a success in B as $n_{01}$ and reverse changes as $n_{10}$.

Thus $\sum_i Z_i=n_{01}-n_{10}$ and $\sum_i Z_i^2=n_{01}+n_{10}$. The sample variance is $s_Z^2=(\sum_i Z_i^2-n\bar Z^2)/(n-1)$. Use $s_Z/\sqrt n$ for the standard error of the mean to obtain

$$
\widehat\Delta=\frac{n_{01}-n_{10}}{n},\quad
\widehat{\mathrm{SE}}=\sqrt{\frac{n_{01}+n_{10}-n\widehat\Delta^2}{n(n-1)}}.
$$

Different pairs must be independent and $n>1$. In the [worked pairing example](#step-25-4), 19 of 100 pairs improve and 9 worsen. Substitution gives $\widehat\Delta=(19-9)/100=0.10$ with standard error $\sqrt{(28-100\times0.10^2)/(100\times99)}\simeq0.0522$. To test whether changes are equally likely in each direction, condition on the discordant total. Under the null with identically distributed independent pairs, the count in one direction follows $\operatorname{Binomial}(n_{01}+n_{10},1/2)$. Omit the conditional test if no pairs disagree.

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

### Why does an interval retain width when every pair changes the same way?

In [E10](#E10) the specified outcome is confirmation of order eight at the observation endpoint. Unresolved cases count as unconfirmed, and their number is reported separately. Let $D_i$ be the seeded indicator minus the free indicator for that seed pair. Its possible values are $-1,0,1$. With $g,l$ gains and losses the confirmation-rate difference is $(g-l)/n$. Each marginal proportion uses a Wilson interval. The paired bootstrap uses PCG64 seed 42 and 10000 resamples of whole pairs, equivalently drawing counts from three categories each time.

For a single rate $\hat p=k/n$ the Wilson interval solves $n(\hat p-p)^2\le z^2p(1-p)$, where $z\simeq1.960$ is the 97.5th standard normal percentile. Collecting terms in $p$ gives $(n+z^2)p^2-(2k+z^2)p+k^2/n\le0$. Take the interval between the two roots. When every trial succeeds the lower bound is $n/(n+z^2)$, or about 43.9% for 3/3. For a paired difference, retain the direction of each change and resample the counts as

$$
(L^*,Z^*,G^*)\sim{\rm Multinomial}\!\left(n;\frac l n,1-\frac{g+l}n,\frac g n\right).
$$

If all observed differences coincide, resampling repeats a single value. Construct two-sided 97.5% Clopper–Pearson intervals $[L_g,U_g]$ and $[L_l,U_l]$ for the two directions of change. By the union bound their simultaneous coverage is at least 95% without assuming that these two counts are independent. Subtraction gives the conservative interval

$$
[L_g-U_l,\ U_g-L_l].
$$

If every pair gains confirmation, $g=n$ and $l=0$. The probability in each tail for each direction is $(1-0.975)/2=0.0125$. Then $L_g=(0.0125)^{1/n}$ and $U_l=1-(0.0125)^{1/n}$. Subtract to obtain the lower limit.

With 64 gains in 64 pairs the lower endpoint is $2(0.0125)^{1/64}-1\simeq0.8676$. This concerns independent seed draws under the stated noise, threshold and observation time. For seed 42 the free run resolves to a different label when followed longer. Changing the endpoint changes the question.

## H.4 A cumulative-distribution band for every cut point

When peak count $K_i$ is of interest, reducing each result to a single-peak indicator discards other categories. At each cut point $x$ define $F(x)=\Pr(K_i\le x)$ and $\hat F_n(x)=n^{-1}\sum_i\mathbf 1_{\{K_i\le x\}}$. The supremum takes the largest absolute discrepancy over all cut points. It allows the largest discrepancy to be located after inspecting the data.

Write the empirical cumulative distribution as $\hat F_n$. For independent, identically distributed observations, the DKW inequality gives [@lab-dkw]

$$
\Pr\left(\sup_x|\hat F_n(x)-F(x)|>\epsilon\right)\le 2e^{-2n\epsilon^2}.
$$

Set the right side equal to the single-sample failure probability $\gamma_s$. Taking logarithms gives $\epsilon=\sqrt{\ln(2/\gamma_s)/(2n)}$. For two samples choose $\gamma_s=\gamma/2$ for each. With coverage at least $1-\gamma$ the following holds simultaneously at all cut points.

$$
\left|(\hat F_A-\hat F_B)(x)-(F_A-F_B)(x)\right|
\le |\hat F_A(x)-F_A(x)|+|\hat F_B(x)-F_B(x)|
\le \epsilon_A+\epsilon_B .
$$

At 5% total failure probability with 1000 trials in each group, the radius is about 0.0468 per group and about 0.0936 combined. Use each group's own sample size when they differ. Account separately for error from reading a plot.

Allocate half of the total failure probability to each of two samples. With $\gamma=0.05$, the error radius for each sample is $\sqrt{\ln(80)/(2n)}$. The triangle inequality lets us add both radii and a justified bound on digitization error to obtain the conservative resolution estimate in the [E03 comparison](#checkCounts). For paired runs on common seeds, each column still has to satisfy the relevant sampling conditions. If the original paper does not specify tail handling, criteria or the sampling distribution, this bound cannot establish equivalence.
