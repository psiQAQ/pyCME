### Test the prediction in pyCME

[Device parameters and conversions](#ringUnits) · [Counting at half maximum](#observations) · [Seed manifests](#replay)

<!-- open:Drive and initial noise at fixed power in watts · Substitute the parameters -->

Take a half-loss $\ell=0.00161$, a loaded $Q=1.67\times10^6$ and a round-trip time $t_r=1/(226\,\mathrm{GHz})$. The conversion given earlier yields $\kappa=7.2772\times10^8\,\mathrm{s}^{-1}$. Following the paper, keep the incident power at $P=0.18$ W, with $C\simeq105.02887465\,\mathrm W^{-1}$.

$$
\begin{aligned}\Delta_0(t)&=\kappa\Delta(t)/2,\quad |F(t)|^2=\frac{CP}{1-\Delta(t)/(2Q)}\\ \Delta(t)&=12.42\min\left\{1,\max\left[0,\frac{t-1\,\mu\mathrm{s}}{0.3\,\mu\mathrm{s}}\right]\right\}\end{aligned}
$$

At constant incident power in watts, the pump photon energy changes slightly. F² varies from about 18.90520 to 18.90527. The value 18.9 on the plot is rounded.

A level of $-150$ dBm corresponds to a mean power per mode of $10^{-3}\times10^{-15}=10^{-18}$ W. Let $x,y$ be independent standard normal variables. To construct circular complex Gaussian noise, require $\mathbb E|a_\mu|^2=10^{-18}t_r/(\hbar\omega_0)$ and use the fact that $x^2+y^2$ has expectation 2.

$$
a_\mu(0)=\sigma\frac{x+iy}{\sqrt2},\quad \sigma=10^{-9}\sqrt{\frac{t_r}{\hbar\omega_0}}\simeq 5.876\times10^{-6}\sqrt{\mathrm{photon}}
$$

Here σ is the RMS complex amplitude. Each real component has standard deviation $\sigma/\sqrt{2}$. PCG64 draws an independent pair for each mode at $t=0$, starting with the pump and proceeding through 0, +1, −1, +2, −2 up to ±256. The generator, 513-mode window, FFT length of 1029, pump-separated RK4 calculation and 2.5 ps step are choices made for this study. The original paper used the split-step Fourier method and did not supply the same set of initial complex fields.

<!-- close -->

<!-- routes:E03.2 -->

### Two experiments, each changing one input

1. Open “Examples → E03 → Fixed-power sweep · Single trajectory”. Note seed 42 and the final detuning of about 719.24366051 MHz. The detuning stays at zero for 1 µs, ramps linearly for 0.3 µs and is held for 0.7 µs. Counting at 2 µs is a choice made here. The output contains 801 frames at intervals of 2.5 ns. Compare the end of the sweep and the final frame on the same time axis.
1. Keep the initial field and change detuning in both the 1.30 and 2.00 µs rows to 694.921411121 MHz, i.e. $\Delta=12$. Changing only the earlier row would introduce a second ramp. The first ramp also changes speed. This tests Fig. 1(a). Restore the preset and vary just the noise seed at the original endpoint for Fig. 1(b).

<!-- open:CPU reference readings for the first exercise, seed 42 -->

The initial states, time grids and all 401 frames through 1 µs, just before the sweep begins, are identical element by element. Both sweeps take 0.3 µs. When the normalized endpoint changes from 12.42 to 12, the slope of Δ against physical time changes from 41.4 µs⁻¹ to 40 µs⁻¹. This exercise varies both endpoint and sweep rate.

| Final Δ | Sweep stops at 1.30 µs | 1.475 µs | 2.00 µs | Final energy |
| --- | --- | --- | --- | --- |
| 12.42 | 7 regions | 3 | 3 | 10.6892 pJ |
| 12 | 8 regions | 4 | 4 | 13.6819 pJ |

Both CPU trajectories use 800000 steps and lose four regions after the ramp. Increasing reconstruction from 4104 to 16384 and 32768 samples per round trip leaves counts at all five observation times unchanged. Comparing the likelihood of one pulse at different endpoints requires paired trials across initial fields.

<!-- close -->

## E03.3 One trajectory, a distribution and two assignments of the same draws

Start with seeds 42–49. The thousand-run archive below uses a separate GPU experiment with seeds 10000–10999. Its two sampling orders share seed numbers. They cannot be pooled as 2000 independent trials.

<!-- routes:E03.3 -->

1. Download `sweeps.py` here and append `--count 1` to the command. Verify `seed`, `steps` and `K` in the CSV. Use another output directory and omit `--count 1` for eight runs. The script calls the solver once for each initial field.
2. Compare `peaks_1300ns` through `peaks_2000ns` in the CUDA results. Seed 42 changes from 7 to 5 and 47 from 6 to 4 in different intervals. A constant count can still hide a position drift. Count each final outcome once.

### From one count to a probability distribution

<!-- lab:histogram -->

Calibrate the vertical axis of Fig. 1(b) by its 0–400 spacing. The four-peak bar measures about 0.693 of that length, or about 277 after multiplying by 400. The second column gives rounded estimates. The third is the local centre-out result. Use the final column to check the old assignment later.

| Regions | Figure estimate | Centre out | Cumulative difference, centre out minus figure | Old order |
|---|---|---|---|---|
| 0 | 6 | 0 | −6 | 0 |
| 1 | 12 | 10 | −8 | 11 |
| 2 | 38 | 46 | 0 | 34 |
| 3 | 117 | 125 | 8 | 139 |
| 4 | 277 | 230 | −39 | 231 |
| 5 | 312 | 312 | −39 | 300 |
| 6 | 194 | 207 | −26 | 202 |
| 7 | 37 | 63 | 0 | 71 |
| 8 | 7 | 7 | 0 | 12 |

The difference through three peaks is 8. Add the four-peak difference $230-277=-47$ to obtain $8-47=-39$. Both five-peak bins match. Thus two cuts attain the largest cumulative difference, $D=39/1000=0.039$. Taking the largest difference between individual bars gives another statistic.

We count connected regions of the ring strictly above half of the global maximum intensity. The boundary wraps around and we do not subtract the background. Include zero peaks and every observed value above eight. Let n be the number of independent tasks that completed with a measurable count. The cumulative proportion is F(k) = $\sum_{j\le k}$ $n_{j}$/n, and D = max |F(k) − $F_{\rm fig}$(k)|. The application also reports a two-sided 95% exact binomial interval for the single-peak fraction. It quantifies uncertainty from independent repeated sampling alone. Incomplete batches may be subject to selection bias.

The current CUDA runs for 42 and 43 each give five regions. With zero single pulses in two trials the exact 95% binomial interval still spans 0 to 84.2%. Two trials cannot rule out the plot estimate of about 1.2%. Check duration, energy and shape before inferring stability.

### What can the archived 1000 runs establish?

On an RTX 4070 Ti SUPER with CuPy 14.3.0 and the double-precision kernel, seeds 10000–10999 used center-out draws. All 1000 runs completed with 800002 steps and 801 frames each. At 2 µs the most common count was five. A total of 749 runs had four to six peak regions. There were 10 single-region runs (1.0%). The exact 95% binomial interval of 0.481% to 1.831% accounts only for sampling uncertainty under this protocol.

In 227 trajectories the count at the end of the sweep differed from its final value. During the last 350 ns, 71 changed count at least once, including 1 runs with just one region at the end. Recounting the last frames with 16384 or 32768 angular samples, or changing the threshold separately to 45% or 55% of the maximum, left all counts unchanged. A single region at one instant does not establish sustained single-soliton operation.

<!-- lab:frequency -->

### How much does the order of the initial draws matter?

We ran the same seed numbers again in the same environment, assigning the complex draws in ascending mode order. The earlier order gave 733 runs with four to six regions and 11 with one. The largest cumulative difference between draw orders was 0.013. Only 222 of 1000 pairs had the same final count. Each pair shares a seed, but the draws land on different modes.

<!-- lab:pairing -->

**Read rows and columns separately.** The 11 old one-region trials move to 3, 5, 6 and 7 regions with counts 3, 4, 2 and 2. The 10 new one-region outcomes came from 2, 3, 4, 5, 6 and 7 regions with counts 1, 1, 3, 1, 2 and 2. With old counts in rows and new counts in columns the 54 nonzero cells sum to 1000. The diagonal sum is $0+0+3+13+52+103+46+8+0=222$.

Select one peak region. None of the 11 seeds in the old group occurs among the 10 in the new group. With so few single-region outcomes, a lack of overlap does not imply mutual exclusion. The difference in rates (new minus old) was −0.1 percentage points. Resampling 1000 seed pairs with replacement 20000 times gave a 95% percentile interval of −1.0 to 0.8 percentage points. Including zero does not establish equivalence within a tolerance. This interval also excludes discretization and experimental uncertainty. [Appendix H](#H) derives the symmetry of the ideal input distribution and explains its limits.

From the configured CUDA checkout run `python -m examples.guide.data.histograms --paired 2` for `histograms-current.json`. Add `--backend cpu` for the CPU. Select a new filename with `--out` and use `--paired 1000` for all pairs. Each current run takes 800000 whole steps. The archive used two extra steps to hit output times. Compare distributions and unresolved cases. Individual seeds need not recover their historical counts.

<!-- open:Why can the upper limit for 0/2 be as high as 84.2%? -->

If an independent trial has probability p of producing one peak, the probability of observing none in n trials is (1−p)ⁿ. A two-sided 95% exact binomial interval assigns 0.025 to the upper tail, so the upper limit for zero successes solves (1−p)ⁿ = 0.025.

$$
p_{\rm upper}=1-0.025^{1/n}
$$

More generally, the number Y of single-peak outcomes in n independent trials with a common probability follows a binomial distribution. If x successes are observed, the lower limit solves P(Y ≥ x) = 0.025 and the upper limit solves P(Y ≤ x) = 0.025. Set the lower limit to 0 for x = 0 and the upper limit to 1 for x = n. The table above inverts these two tail probabilities to obtain the Clopper–Pearson interval.

<!-- lab:trials -->

This exercise assumes zero successes. If you have already observed a single peak, recalculate the interval with the actual number of successes. Repetition cannot remove bias from different counting definitions or numerical discretization.

<!-- close -->

<!-- open:How precisely can we compare two distributions with 1000 runs each? -->

First agree on the same definition of a peak region, counting time and sampling procedure. Let F denote the population cumulative distribution of counts, and F̂ the empirical cumulative distribution from n independent, identically distributed samples. By the [DKW inequality in Theorem 11 of the Cambridge statistics lecture notes](https://www.statslab.cam.ac.uk/~rn289/Site/__files/stat2013.pdf#page=60), the probability that the maximum error over the whole curve exceeds ε is at most 2 exp(−2nε²).

Split the total risk of 0.05 equally between the two samples. Solving $2\exp(-2n\varepsilon^2)=0.025$ yields $\varepsilon=\sqrt{\ln(80)/(2n)}$. Both curves carry sampling error, while reading the published figure adds an error e. Adding the terms by the triangle inequality gives a conservative interval for the maximum difference between the population distributions.

$$
\begin{aligned}R&=\sqrt{\frac{\ln 80}{2n}}+\sqrt{\frac{\ln 80}{2m}}+e\\ \max(0,D-R)&\le D_{\rm population}\le\min(1,D+R)\end{aligned}
$$

Here n and m are the two sample sizes. Estimates read against the vertical scale for the nine bars from zero to eight peaks sum to 1000. If the error is at most one count per bar and the final bar excludes counts above eight, at most nine observations could be missing from the plot. Take e = 9/1000 conservatively. This bound does not apply if the tail was pooled or a different counting rule was used.

With n = m = 1000, each sample contributes about 0.04681. Adding 0.009 gives R ≈ 0.10262. This conditional 95% interval measures the resolution available from sampling and figure reading. It excludes numerical discretization error. The paper gives no physically motivated tolerance. Choosing a pass criterion after seeing D would bias the assessment.

<!-- close -->

### Diagnosing differences with archived step and window comparisons

**Current whole-step check.** Restore the preset with seed 42 and endpoint 12.42. Halve the step from 2.5 to 1.25 ps and double the output stride from 1000 to 2000 steps. Both runs return 801 frames while the step count grows from 800,000 to 1,600,000. At 2 µs the CPU count changes from three to four and the GPU count from five to four. The finer runs end at 13.820412 and 13.820338 pJ respectively. Matching counts of four do not establish convergence of either trajectory.

The tables below and the interactive position plot preserve earlier controls. The earlier solver shortened steps at nodes or outputs. Current runs use an independent whole-step grid. Use the step and window changes below to compare how differences grow.

The table below uses CPU runs. In each row the initial complex amplitudes are fixed, and counts are taken at 2 µs. Compare the first two result columns, which differ only by a factor of two in step size. Then compare the last two at 1.25 ps, widening the mode window from $\mu=\pm256$ to $\pm384$ with zero initial amplitudes in the added modes. After counting peaks, compare the spacings for the same input. They are excluded from the formal statistics.

| Seed | 513 modes, 2.5 ps | 513 modes, 1.25 ps | 769 modes, 1.25 ps |
| --- | --- | --- | --- |
| 42 | 4 | 5 | 4 |
| 43 | 5 | 6 | 5 |
| 44 | 4 | 3 | 5 |

<!-- lab:positions -->

The display uses seed 42. In the first and third rows of the display above, the strongest pulses have nearly identical full widths at half maximum of about 44.80 fs. The relative difference in intracavity energy is only 1.05 × 10⁻⁹. Switch to adjacent spacings. The shortest gaps are about 655 and 705 fs, respectively. A global translation preserves all gaps and cannot bring the two sets of peaks into coincidence. The rows differ in both step and mode window. They illustrate how equal counts can correspond to different fields.

Restrict the final complex vectors a and b for these rows to the common 513 modes. Direct calculation gives ‖b−a‖₂/‖a‖₂ = 0.9774. Comparing the modal photon numbers |b|² and |a|² still gives a relative difference of 0.8040. A fast-time shift multiplies each mode by a phase factor and cannot explain that spectral difference. We applied no phase or position alignment.

<!-- open:How can I independently recalculate the peak positions from source? -->

Run this example in the project's Python environment. Three complete runs may take several to tens of minutes. Count connected half-height regions and locate the local maxima within them. If the outcomes diverge, retain your versions, initial state and results.

The following final frames use the current step grid. Positions are measured from the start of one turn. The third run keeps 1.25 ps and widens the window from 513 to 769 modes. Four regions become five. Agreement between the two backends in row two still leaves the window check unresolved.

| Modes | Step / ps | Regions | Local maxima / fs |
|---|---:|---:|---|
| 513 | 2.5 | 3 | 1701.02, 2022.80, 2524.99 |
| 513 | 1.25 | 4 | 334.75, 1145.22, 1541.00, 3151.82 |
| 769 | 1.25 | 5 | 38.89, 838.29, 2655.43, 3415.40, 4056.95 |

```python
import numpy as np
from pycme.jaramillo import fixed_power
from pycme.observables import pulse_metrics

for radius, step in [(256, 2.5e-12), (256, 1.25e-12), (384, 1.25e-12)]:
    p = fixed_power(42, radius=radius, step=step).as_path()
    result = p.run()
    assert result.status == "completed", result.message
    pulse = pulse_metrics(p.model, result.amplitudes[-1], 32768)
    y = pulse.intensity
    peaks = (y > y.max()/2) & (y > np.roll(y, 1)) & (y > np.roll(y, -1))
    print(pulse.count, np.round(pulse.time_s[peaks]*1e15, 2))
```

<!-- close -->

<!-- open:Why check the sidebands when the short-time complex fields agree so well? -->

On the CPU, compute the first 2.5 ns for seed 42. Against DOP853, a 2.5 ps step gives a relative difference of about 1.50 × 10⁻⁹ for the full field. Excluding the pump raises it to about 0.411, mostly from high-order modes. Reducing the step to 0.0390625 ps lowers the difference without the pump to about 1.31 × 10⁻⁷. This short-time check establishes neither long-time statistical convergence nor a causal link between the high-order modes and the eventual separation of trajectories.

On the GPU, examine the first 2.5 ns for seeds 20000 to 20063. Reduce the step from 2.5 ps to 1.25 ps. For each subset of modes below, use the norm of the result at the original step in the denominator of the relative difference. The strong pump can obscure changes in weak sidebands in the full-field comparison. The outermost modes are very weak to begin with, and the coarse step suppresses them further. Using their coarse-step norm in the denominator can produce a relative difference above 1.

| GPU mode subset | Median relative difference | Above 10⁻⁶ |
| --- | --- | --- |
| Full field | 1.34 × 10⁻⁹ | 0/64 |
| Pump excluded | 0.337 | 64/64 |
| $12\le|\mu|\le20$ | $2.02\times10^{-11}$ | 0/64 |
| $200\le|\mu|\le256$ | 3.93 | 64/64 |

For seeds 42 and 20000, compare the CPU and GPU at each of those two step sizes. Across all four mode subsets, the largest backend difference is at most 3.47 × 10⁻¹⁵. Now compare the GPU with CPU DOP853 (relative tolerance 10⁻¹³, absolute tolerance 10⁻¹⁸, maximum step 0.25 ps). Six halvings from 2.5 ps reduce the differences with the pump removed from 0.411 and 0.329 to 1.31 × 10⁻⁷ and 1.11 × 10⁻⁷, respectively. The last halving gives observed orders of 4.00 and 4.00. Two backends can agree while sharing the same step-size error.

<!-- close -->

<!-- open:On the same GPU, how does reordering the inputs compare with perturbing the initial field? -->

Keep the protocol above with 513 modes, M = 1029, a step of 2.5 ps and a duration of 2 µs. Use the same RTX 4070 Ti SUPER and double-precision kernel. Put seeds 42, 43 and 44 in one batch, followed by the same three inputs in reverse order and then by three inputs differing only in the initial field. Each trajectory contains 801 frames. The reversed copies match the corresponding original trajectories element by element.

To perturb the initial field, move every nonzero real and imaginary component to the next representable number toward positive infinity. Leave zero components alone. Normalize the difference for each frame by the original GPU complex-field norm, without shifting or adjusting phase. “First” denotes the first time at which the relative difference exceeds 10⁻⁶ when sampled every 2.5 ns. The last two columns give the peak-region counts at 2 µs. “Original” means no additional last-bit change to the initial field.

| Seed | Initial relative difference | First (ns) | Relative difference at 1 µs | Relative difference at 2 µs | CPU original | GPU original → perturbed |
| --- | --- | --- | --- | --- | --- | --- |
| 42 | 1.617 × 10⁻¹⁶ | 287.5 | 0.939 | 1.135 | 4 | 6 → 3 |
| 43 | 1.678 × 10⁻¹⁶ | 292.5 | 0.938 | 1.400 | 5 | 4 → 4 |
| 44 | 1.590 × 10⁻¹⁶ | 310 | 1.022 | 1.357 | 4 | 4 → 3 |

All three pairs exceeded the difference threshold before the sweep began at 1 µs. The final counts differed for two of the three pairs. For seed 43, both final frames contained four regions, yet their relative field difference reached 1.400. A region count retains only one feature of the intensity profile. This test isolates a change to the last bit of the initial input on a single GPU. It does not locate the first rounding difference between CPU and GPU or rule out effects of step size and mode truncation. Use a direct sum and short-time references to check the implementation. Check how the distribution changes with numerical settings before drawing conclusions about capture probabilities.

<!-- open:Repeat the order and initial-field tests on the current step grid -->

Check the GPU environment using `docs/cuda.md` at the source root. Run three seeds in order, in reverse and with a last-bit perturbation. For a shorter check set `seeds = [42]`. Each line gives seed, initial relative error, first crossing in ns, error at 1 µs and the two terminal counts. `None` marks no observed crossing.

Each run below used the current grid. All three reverse-order repeats matched elementwise. A one-spacing perturbation of the initial components led all three trajectories to cross the threshold before the sweep, and all three final counts changed. Compare the script with this table separately from the earlier experiment.

| Seed | Initial relative difference | First crossing / ns | Relative difference at 1 µs | Regions at 2 µs, original → perturbed |
|---|---:|---:|---:|---|
| 42 | 1.617 × 10⁻¹⁶ | 285 | 1.053 | 5 → 4 |
| 43 | 1.678 × 10⁻¹⁶ | 295 | 1.173 | 5 → 3 |
| 44 | 1.590 × 10⁻¹⁶ | 300 | 0.898 | 4 → 5 |

<!-- anchor:controlRuns -->

```python
import numpy as np
from pycme import Project, run_project
from pycme.jaramillo import fixed_power
from pycme.observables import pulse_metrics

seeds = [42, 43, 44]
original = [fixed_power(seed).as_path() for seed in seeds]

def solve(p):
    r = run_project(p, backend="cuda")
    assert r.status == "completed" and r.steps == 800000
    np.testing.assert_array_equal(r.time, p.time_s)
    return r

runs = [solve(p) for p in original]
for p, base in reversed(list(zip(original, runs))):
    np.testing.assert_array_equal(base.amplitudes, solve(p).amplitudes)
    field = p.initial.copy()
    for part in (field.real, field.imag):
        np.nextafter(part, np.inf, out=part, where=part != 0)
    trial = solve(Project(p.model, field, pumps=p.pumps,
                          sample_every=p.sampling.every, **p.solver))
    a, b = base.amplitudes, trial.amplitudes
    error = np.linalg.norm(b-a, axis=1) / np.linalg.norm(a, axis=1)
    above = np.flatnonzero(error > 1e-6)
    first_ns = base.time[above[0]]*1e9 if above.size else None
    peaks = [pulse_metrics(p.model, state[-1]).count for state in (a, b)]
    print(p.perturbation.seed, error[0], first_ns, error[400], peaks)
```

<!-- close -->

<!-- close -->

<!-- open:Why can the distributions of 64 paired CPU runs remain similar when individual results change so much? -->

This earlier CPU control used ascending mode order (PCG64-normal-pairs-v1) and seeds 20000 through 20063. For each seed, run the three configurations in the earlier table once each, calling them A, B and C. Verify that the initial values on all 513 common modes and the 801 output times agree element by element. Then compare counts and complex fields at 2 µs. A and B use a 1029-point FFT, while C uses a 1540-point FFT. From B to C, both mode window and FFT length change. Truncation alone cannot account for the comparison.

| Paired change | Equal counts | Maximum cumulative difference D | Median relative difference, final complex field | Median relative difference, final photon spectrum |
| --- | --- | --- | --- | --- |
| A → B, halve step | 12/64 | 0.09375 | 1.353 | 0.872 |
| B → C, widen window and increase padding | 14/64 | 0.125 | 1.329 | 0.807 |

For example, 15 trajectories in A had at most three peak regions. After halving the step in B, only nine did. Looking at the pairs, 14 moved from ≤3 to >3, while eight moved in the opposite direction. The net cumulative difference was (14 − 8)/64 = 0.09375, the largest over all cutoffs in this comparison. D measures a difference between distributions. It cannot identify which seeds changed count.

Normalize differences in the complex field and modal photon spectrum by the corresponding two-norm of the earlier configuration on the common modes. Apply no alignment. The maximum complex-field difference over the full trajectory exceeded 1 for all 128 pairs, failing the trajectory-level convergence check. This sample cannot demonstrate convergence of the distribution either.

Over the last 350 ns (141 frames), 4, 6 and 10 trajectories in A, B and C changed count, respectively. Continuing the hold from the final fields to 2.2 µs, 1, 1 and 3 counts differed from those at 2 µs. In contrast, at all six times of 1.30, 1.475, 1.65, 1.825, 2.00 and 2.20 µs, the default, 16384-point and 32768-point reconstruction grids gave identical counts for all three configurations. Match the observation times first when repeating this experiment.

<!-- close -->

<!-- open:Run 64 paired comparisons on GPU with the current draw order -->

Use seeds 20000 through 20063 in center-out order. Each seed supplies the same initial field to all three configurations. The earlier CPU study used different fields, so comparing these studies cannot isolate the effect of the backend. A uses 513 modes, M = 1029 and a step of 2.5 ps. B changes only the step to 1.25 ps. C further expands the window to 769 modes with M = 1540. The added modes in C start at zero. Run each set of 64 trajectories as a batch on the same GPU to 2 µs, using the same 801 output times throughout. In the table, D compares final count distributions for consecutive configurations. The first crossing time is the first output time at which the relative complex-field difference on the 513 common modes exceeds 10⁻⁶.

| GPU pair | Equal counts | Cumulative difference D | Median first crossing (ns) | Median relative difference, final complex field |
| --- | --- | --- | --- | --- |
| A → B | 13/64 | 0.046875 | 185.0 | 1.352 |
| B → C | 19/64 | 0.0625 | 212.5 | 1.384 |

All 128 pairs crossed the threshold during the run, including when we considered only unpumped modes. In the last 350 ns, 6, 4 and 5 trajectories changed count in A, B and C, respectively. Extending the hold to 2.2 µs gave 1, 1 and 2 counts different from those at 2 µs, respectively. Refining the angular grid to 16384 and 32768 points at 1.30, 1.475, 1.65, 1.825, 2.00 and 2.20 µs left all counts unchanged. A finer plotting grid cannot correct time-integration error.

None of the three groups had a single peak at 2 µs. For group A, the upper limit of the exact 95% binomial interval for 0/64 is still about 5.60%. This leaves room for an event with probability near 1%. The groups share their initial fields and therefore do not give 192 independent trials. Report the rate in the formal sample above separately, using its own seed range and fixed configuration.

<!-- close -->

> On the GPU, 10 of 1000 trajectories had one peak region at 2 µs. The largest cumulative difference from the paper estimate was D = 0.039. Long-time trajectory checks failed. The distribution is descriptive and does not establish statistical reproduction.
