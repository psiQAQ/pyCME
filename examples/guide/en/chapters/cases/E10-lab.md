## Two preparations at each operating point

Open the four presets in Examples → E10 and press `F5` for each. Double-precision RK4 saves one frame per unit of slow time, giving 161 frames at low detuning and 81 at high detuning. The eight-pulse preset uses 385 modes, a 770-point dealiased FFT and a step of 0.0025. The other three use 257 modes, 525 points and a step of 0.005. Pause on the first frame to check the preparations, then compare the final frames.

<!-- open:How long does a run take? -->

Local measurements on Windows 11 with an i5-13600KF and RTX 4070 Ti SUPER. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

| Input | Modes | Runs | Backend | First, s | Warm, s |
|---|---:|---:|---|---:|---:|
| Seed ±8 | 257 | 1 | CPU ×1 | 4.08 | 4.12 |
| Seed ±8 | 257 | 1 | CUDA | 3.15 | 2.75 |
| 64 seed pairs | 257 | 128 | CPU ×1 | 528.41 | 983.90 |
| 64 seed pairs | 257 | 128 | CPU ×4 | 140.33 | 139.22 |
| 64 seed pairs | 257 | 128 | CUDA | 9.47 | 7.01 |

CPU ×4 uses four solver processes. The parent analyzes each trajectory in turn. Compare backends within a row group at the same input and batch size. Initial loading times vary across machines.

For the 64 pairs, the seven single-process CPU runs ranged from 525 to 1432 seconds. On the same inputs, the four-process CPU runs took 138.43–140.67 seconds and the CUDA runs took 6.95–7.03 seconds. The ratio of the latter two medians gives a 19.87× speedup for the batch. Each step of one trajectory needs the previous step. The 128 independent trajectories can advance together, so choose a backend for the workload you intend to run.

<!-- close -->

| Preset | $\alpha$ | $F$ | Field added to CW and noise | Final peaks | Strongest pair | Resolved spacing |
|---|---:|---:|---|---:|---|---|
| Turing rolls · seed ±8 | 1 | 1.15 | Real amplitude 0.01 on each of ±8 | 8 | ±8 | 8 FSR |
| Free selection · noise only | 1 | 1.15 | None | 10 | ±10 | Undetermined |
| High detuning · eight pulses | 4.4 | 2.3 | Equally spaced pulses | 8 | ±8 | 8 FSR |
| High detuning · CW | 4.4 | 2.3 | None | 0 | Unresolved | Unresolved |

The table gives CPU results for seed 42. Each run starts from the lowest-intensity CW root with a single complex Gaussian perturbation. PCG64 draws modes in the order $0,+1,-1,\ldots,+64,-64$ with RMS normalized field amplitude $10^{-6}$ per mode. All other modes receive zero noise. Both low-detuning runs use the same draws. Only the extra real amplitude on ±8 differs. The preparations, noise and observation times are choices for this exercise.

<!-- lab:selection -->

1. Compare the final frames of the two eight-peak runs. The peak spacing stays at one eighth of a turn as $H_8$ increases from about 0.05158 to 0.32401 and the intracavity fraction outside the pump rises from 14.31% to 71.11%. Inspect the background between peaks and line 16 against Figs. 5(e,f) and 5(a,b) of [@case-qi2019], respectively.
2. Inspect the spectrum near ±10 in the final frame of the free run. There are ten peaks, but weaker lines also occur away from multiples of ten. Compare the high-detuning CW, where almost no power remains outside the pump. Different effects prevent a clear spacing assignment in these two cases.
3. Pair the free and ±8-seeded runs by random seed. Start with 42 through 44, then compare 42 through 105. The first three pairs are included in the 64. Extend those three to $T=320$ and record any changes in peak count, strongest pair and spacing. Longer observations of the same trajectories do not add independent samples.

<!-- open:Prepare eight pulses and determine their spacing -->

Superpose eight copies of the [periodic pulse from E05](#E05), separated by one eighth of a turn. The phase factors sum to eight at multiples of eight and to zero elsewhere. Add the following normalized modal amplitudes to the background.

$$
\delta u_\mu=8\sqrt{d_2/2}\,e^{i\phi}
\operatorname{sech}\!\left(\frac{\pi\mu}{2}\sqrt{\frac{d_2}{\alpha}}\right),
\quad \mu\in8\mathbb Z,\qquad
\cos\phi=\frac{\sqrt{8\alpha}}{\pi F}.
$$

Keep non-pump lines at or above −30 dB relative to the strongest non-pump line. Both signs of the smallest absolute index must be present and every retained index must be a multiple of it. Treat a non-pump fraction at or below $10^{-8}$ as unresolved. Leave the harmonic ratio blank if its denominator lies below the threshold or the second harmonic falls outside the window.

Find circular local maxima on $M=4096$ fast-time samples and keep peaks above the midpoint between minimum and maximum intensity. Include the gap from the last peak across the seam to the first. Direct summation at 8192 and 16384 points preserves the counts in the table. Assign order $k$ only when spacing, peak count and strongest pair agree and every gap differs from $1/k$ of a turn by at most $\max(2/M,0.05/k)$ turns.

<!-- close -->

## Read the paired outcomes

Across the 64 free runs, ±10 is strongest in 46 and ±9 in 18. The spectrum alone gives 10 FSR in six runs, 9 FSR in 13 and 1 FSR in 13, with 32 spacings unresolved. The 1 FSR runs have nine or ten peaks around the ring, ruling out a single peak. The combined criteria therefore leave 45 orders undetermined. With ±8 added to the same noise realizations, all 64 runs meet the eight-period criteria.

| Seeds and duration | Undetermined → 8 | 9 → 8 | 10 → 8 | Free runs at 8 | Seeded runs at 8 |
|---|---:|---:|---:|---:|---:|
| 42–44, $T=160$ | 1 | 2 | 0 | 0/3 | 3/3 |
| 42–105, $T=160$ | 45 | 13 | 6 | 0/64 | 64/64 |
| 42–44, $T=320$ | 0 | 2 | 1 | 0/3 | 3/3 |

At $T=320$ the free run for seed 42 qualifies as order ten. Raising the spectral cutoff to −20 dB gives 10 FSR already at $T=160$. This changes which weak lines count while the physical trajectory stays the same. Keep the cutoff fixed when comparing runs.

Report undetermined and failed outcomes separately and retain both in the planned denominator. No runs in the table failed. Use two-sided 95% Wilson intervals for individual rates. Three hits out of three give a lower bound of only 43.9%. With 64 pairs, the intervals are approximately 0–5.66% for free selection and 94.34%–100% for the seeded runs.

For each seed subtract the free-run hit indicator from the seeded one. Resample whole pairs 10000 times and take the 2.5th and 97.5th percentiles of the mean difference. If the limits coincide, compute a 97.5% Clopper–Pearson interval for each direction of discordance. Subtract opposite lower and upper limits to form a conservative 95% interval for the difference. Here every paired difference is one. The conservative intervals are about −53.58 to 100 percentage points for three pairs and 86.76 to 100 for 64. They describe sampling uncertainty for this initial-state distribution. Capture in a device also depends on noise sources, scan history and thermal response.

## Do eight persistent peaks prove stability?

First follow a path between the two points in Fig. 5 with 257 modes and a step of 0.005. Seed ±8 at low detuning and hold for 80 units of slow time. Vary $\alpha$ and $F$ from 1 and 1.15 to 4.4 and 2.3 in 17 equal increments. Hold each intermediate point for 8 and the last for 60. Carry the entire complex field between steps without adding noise. All 18 endpoints have eight peaks and a dominant ±8 pair. At the final point $H_8$ is about 0.32401, close to the independently prepared train. The paper discusses continuous changes. This test uses discrete holds.

Now consider path B in Fig. 6(d,e) of [@case-qi2019]. Prepare a fresh 257-mode train and hold for 80. Move to $(\alpha,F)=(4,2.3)$ and hold for 30. Keep detuning fixed and step the drive from 2.370 to 2.400 in increments of 0.005, holding each point for 40. Eight peaks remain at the end. Extend the final hold to 800 and the range of mean intracavity intensity over the last 200 is below $10^{-13}$. These two observations can miss an instability.

<!-- open:Test a growing perturbation separately -->

The paper reports a Hopf bifurcation along path B. To check the local oscillatory instability, solve for a stationary eight-period state using ordinary, noncircular convolution. Write the field as the steady profile $\psi_s$ plus a small perturbation $v$. Retaining first-order Kerr terms gives

$$
\partial_T v=-(1+i\alpha)v+i\partial_x^2v
+i\left(2|\psi_s|^2v+\psi_s^2v^*\right).
$$

Solve for the perturbation and its conjugate together. Translation symmetry gives a zero eigenvalue. A separate pair crosses the imaginary axis near $F\simeq2.38278$ in this local calculation. The 385- and 513-mode crossing estimates differ by less than $10^{-9}$. The perturbation occupies modes $\mu=8j+4$ and changes sign after one eighth of a turn. Its spectrum has no overlap with the steady profile, so the first-order change in mean intensity vanishes.

Add a real amplitude of $10^{-6}$ to mode +4 of the 385-mode stationary state and track the projection onto the corresponding left eigenvector. After 24 units of slow time the amplitude relative to its initial value is about 0.954 at $F=2.380$ and 1.322 at $F=2.400$. The rates are about −0.00195 and +0.01163. At the latter linear rate, a factor of ten thousand would take about 792 units. A smaller inherited perturbation may still be hard to see after 800. This verifies local growth. The continuation run has yet to show the breather reported in the paper.

<!-- close -->

**Check the window.** The first eight-pulse calculation used 257 modes and a step of 0.005. Halving the step gave a maximum relative field error of $1.36\times10^{-6}$ across 81 frames. Widening to 385 modes at a fixed step of 0.0025 gave $3.46\times10^{-6}$. Both exceeded $10^{-6}$, with maxima at slow times one and two respectively. Even if all newly added modes start at zero, the error still exceeds the limit at slow time two.

Only the eight-pulse preset now uses 385 modes and a step of 0.0025. Halving that step and widening to 513 modes at a fixed step of 0.0025 give errors of $1.02\times10^{-7}$ and $5.55\times10^{-9}$ respectively. Each frame uses the relative Euclidean norm of the complex field on common modes without shifts or phase alignment. Agreement of the final period alone does not check the entire trajectory.


## Do adjacent pulses brighten in turn?

Figure 7(a) offers another way to start. **Launch from an unstable stationary state.** To probe the loss of stability near path B of Fig. 6, fix $\alpha=4$ and the indicated drive. Solve the steady equations on the $\mu=8j$ harmonics using full, non-circular convolution. Choose the reflection-symmetric state centered at $\theta=0$. Then release all 385 modes. At $T=0$ only, increase the real part of mode $\mu=+4$ by $10^{-6}$. We chose the kick, its phase and the observation time for this experiment.

At the eight fixed sites $\theta_j=j\pi/4$, the perturbation alternates in sign. Write $A$ for the unperturbed field there and $a$ for the perturbation. Then

$$
e^{4 i\theta_j}=(-1)^j,\qquad
|A+(-1)^ja|^2=|A|^2+|a|^2+2(-1)^j\operatorname{Re}(A^*a).
$$

Each site can change at first order while the first-order terms cancel in a neighboring pair. The mean over the full ring follows from Parseval's identity. It generally differs from the average of eight point samples.

<!-- lab:alternate -->

Start at $T=1000$, then move to 1600. The solid line averages the four even sites, the dashed line the four odd sites. Each plotted trace shows deviations from its own mean over the last 10 time units. The readings use the last 100 units, with spans divided by the corresponding mean. Magnify the ring average and count the crests over the same interval.

1. From any E10 tab, open **Analysis → Case study** and choose **Qi · Alternating pulse intensities**. Quick lesson runs six consecutive segments at $F=2.40$, each 200 units long. The sample spacing is 0.05 and the step is 0.0025. Only the first segment receives a kick.
2. Double-click the row ending at $T=1200$. After replay, choose **Analyze selection**. Inspect the fixed-angle curves over the last 10 time units. Each segment starts its local clock at zero. A moving pulse may leave a fixed probe.
3. Research runs four arms over 50 segments. Compare the same kick at $F=2.38$ and 2.40, then remove it at 2.40. Finally, see why the 2.39 arm extends to $T=4000$.

**Qualitative reproduction.** With the kick at $F=2.40$, the even sites span about 37.38% of their mean over $T=1900$ to 2000. The two groups are nearly $\pi$ apart. The ring average spans just 0.63%. The local period is about 1.537. As the strongest pulse switches groups, peak and comb power can yield a half-period near 0.768. Neither the kicked 2.38 control nor the unperturbed 2.40 control passes the local oscillation threshold over the same duration. These tests connect growth to the observable. They cannot establish stability of the unperturbed branch or predict laboratory onset times.


At $F=2.39$, the final window gives a span of about 24.10% at the even sites but only 0.266% for the ring average. The local period is about 1.533. Both groups can oscillate appreciably while the mean barely changes. Counting eight peaks in a snapshot cannot tell you whether their heights vary with time.

### Does the last frame tell the whole story?

Take the $F=2.40$ run in which the real part of mode $\mu=+4$ was initially increased by $10^{-6}$. Compare the common modes of two CPU runs, dividing by the norm of the finer solution on those modes. Solve for the stationary state separately in each window. Use all 40,001 frames without shifting the pulses or rotating the complex field.

| Change | Held fixed | Largest relative difference | Last frame |
|---|---|---:|---:|
| 385 → 513 modes | $h=0.0025$ | $1.13\times10^{-6}$ | $6.15\times10^{-7}$ |
| Halve $h$ to 0.00125 | 513 modes | $1.30\times10^{-7}$ | $7.05\times10^{-8}$ |
| 513 → 641 modes | $h=0.00125$ | $3.20\times10^{-9}$ | $2.86\times10^{-9}$ |

At $T=1999.5$ the first comparison exceeds $10^{-6}$. Checking only $T=2000$ would miss this excursion. Both finer comparisons meet that tolerance and give a local period near 1.53688 in the last segment. The teaching run shows the alternating motion clearly. Use a wider window for field comparisons.

<!-- open:Measure the final local period with 513 modes in Python -->

The code uses 513 modes. Set `modes` to 641 on the CPU for the wider window in the last row. Each segment covers 200 slow-time units. Apply the kick once and carry the complete final field into each subsequent segment. Analyze only $1900\le T\le2000$, corresponding to zero-based indices 2000 to 4000 of segment ten.

```python
from pycme import analyze, run_project
from pycme.patterns import qi
from pycme.case_study import angular_readings

initial = None
for segment in range(10):
    p = qi("alternating", alpha=4., f=2.40, modes=513, step=0.00125,
           end=200., sample=0.05, initial=initial,
           kick=1e-6 if segment == 0 else 0.)
    result = run_project(p, backend="cpu")
    if result.status != "completed":
        raise RuntimeError(result.message)
    initial = result.amplitudes[-1].copy()
analysis = analyze(p, result, order=8, first=2000, last=4000)
print(angular_readings(analysis.traces))
```

`period` gives the period at the even sites. `phase_rad` compares the two probe groups. Near antiphase its sign can change as it wraps between $\pi$ and $-\pi$.

<!-- close -->

### Where does disagreement enter without an explicit kick?

A stationary pattern containing only $\mu=8j$ has a useful symmetry. Mixing any three of these modes gives $8(j_1+j_2-j_3)$. Exact arithmetic keeps the $\mu=8j+4$ sector empty. In finite precision, Fourier operations can leak tiny amplitudes into this unstable sector. Linearize the field and its complex conjugate around the stationary pattern and project onto the growing mode. Its amplitude at slow time $T$ approximately obeys

$$
\frac{|a(T+\Delta T)|}{|a(T)|}\simeq\exp\!\left(\operatorname{Re}\lambda\,\Delta T\right).
$$

At $F=2.40$ with 385 modes, linearization gives $\operatorname{Re}\lambda\simeq0.011634$, a gain of about 10.24 in amplitude every 200 slow-time units. This estimate holds close to the stationary solution. It does not predict the span after nonlinear saturation.

Integrate from the same initial state on the CPU and GPU. Save the two fields at $T=1800$ and repeat the final 200 units with the field and the backend varied separately. The table gives the maximum relative complex-field $L^2$ discrepancy over the sampled times without phase or position alignment.

| Starting field | Backend in this segment | Local field discrepancy |
|---|---|---:|
| Same CPU field | CPU vs GPU | $4.60\times10^{-13}$ |
| Same GPU field | CPU vs GPU | $4.73\times10^{-13}$ |
| Two inherited fields | CPU for both | $2.03\times10^{-6}$ |
| Two inherited fields | GPU for both | $2.03\times10^{-6}$ |

With each solver inheriting its own field, the full run exceeded $10^{-6}$. The crossed runs show that earlier differences suffice to explain this failure. They locate neither the first rounding difference nor a chaotic regime. A linearly unstable stationary solution can amplify certain perturbations on its own.
