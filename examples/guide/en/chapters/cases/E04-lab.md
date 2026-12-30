## E04.2 Read four final fields and the last 350 ns with suggestions hidden

Separate observation from interpretation. Each quartet of panels is drawn from one trajectory. Read final regions, background and line spacing before the 350 ns histories of energy and count. Does a constant count imply steady energy? Does a similar energy range imply equally regular oscillations?

| Paper label | Physical picture | Common pitfall |
|---|---|---|
| CW | Continuous wave, nearly flat in fast time, dominated by the pump mode | Assuming any constant energy trace implies a continuous wave |
| SMI | Stable periodic pattern formed through modulational instability | Equally spaced peaks can also be narrow, so width alone does not distinguish them |
| UMI | Unstable modulation pattern with irregular changes in energy and waveform | Transients and undersampling can also look irregular |
| UCS | Unstable cavity solitons, possibly with localized pulses that breathe | A single frame at an extremum of a breathing cycle can look stationary |
| SCS | Stable cavity solitons, with localized pulses persisting on a background | A weakly unstable state may change very little over a short observation interval |

These observations guide interpretation. The program proposes candidates using a finite sample. The last frame cannot establish stability rigorously. Distinguish the count from the state. Even a single region above half maximum may be breathing.

**Readouts.** As in [Section 26.2](#step-26-2), $E$ is final energy, $K$ the half-height region count, $r$ the relative energy range and $R_3$ the fractional power in the strongest non-DC bin and its neighbours. $C$ is peak to mean ratio, $B_{\rm rms}$ the photon-weighted RMS bandwidth, $\eta_s$ the non-pump photon fraction and $H$ the fraction of sideband photons at multiples of the count. The last applies for at least two regions.

The following four points were recomputed for this edition with seed 42 assigned centre out, 513 modes and double-precision GPU RK4 with pump splitting at a maximum step of 2.5 ps. Copy the same complex field after 80,000 preparation steps, then advance each target by 720,009 steps. Fast time is in turns. The default view shows 129 central lines. Select 65 or all 513 without changing full-spectrum measurements.

<!-- lab:blind -->

### Test the prediction in pyCME

[Round-trip quantities and power in watts](#ringUnits) · [Peak regions and observation windows](#observations) · [Saving and replaying](#replay)

<!-- routes:E04.2 -->

### Observe the dynamics before and after the jump

1. Open “Examples → E04 → Operating map and review”. For independent review, leave “Show candidates and paper labels” unchecked before first creating or reopening a batch. Start with the four representative points, retain seed 42, choose “Create and run batch” and enter a directory name that does not yet exist. The four points share the prepared state at 0.2 µs and evolve independently for 1.8 µs. The first point, with no jump, is a reference for uninterrupted evolution.
1. When the run ends, switch layers and select a colored cell or table row. If a reopened manifest lacks the trajectory, choose “Replay selected”. Inspect energy, waveform and spectrum in the right pane. The bandwidth is the standard deviation of mode frequencies weighted by intracavity photon numbers, including the pump. The width of the strongest peak at half maximum uses interpolation at both crossings. A × marks a missing value. Failed points remain empty.
1. Under “Independent assessment”, select your judgment or a question mark if the evidence is insufficient. Choose “Save review” to append a record without modifying the trajectory. Only after reviewing all the intended points, enable “Show candidates and paper labels”. Compare the original label, software candidate and latest human assessment side by side.
1. Try “Two-dimensional scan” next. Hide suggestions, set Δ from 3.9 to 4.8 and X from 6.3 to 10.5, with 2 points on each axis. Run in a new directory and assess the points as above. Each axis is evenly spaced and includes its endpoints. X increases row by row, with Δ increasing across each row. Three corners coincide with the representative points. Compare readings at identical coordinates before refining the grid. At points without paper labels, compare the program and human assessments only.

<!-- open:How does the full trajectory become a point on the operating map? -->

Let $n_\mu$ be the final-frame photon number in each mode and $w_\mu=n_\mu/\sum_\nu n_\nu$ its normalized weight. To compute the RMS bandwidth on the pump-referenced comb grid, first find the weighted center $\bar\mu=\sum_\mu\mu w_\mu$. Multiply the standard deviation of mode index by the FSR.

$$
\begin{aligned}B_{\rm rms}&=\frac{D_1}{2\pi}\sqrt{\sum_\mu w_\mu(\mu-\bar\mu)^2}\\ r&=\frac{\max E(t)-\min E(t)}{\operatorname{mean}E(t)}\end{aligned}
$$

Calculate r from the last 350 ns, comprising 141 frames spaced by 2.5 ns. Uniform sampling gives a Nyquist frequency of 200 MHz and a frequency-bin spacing of about 1/(141 × 2.5 ns) ≈ 2.84 MHz. Rapid oscillations may alias, and a slow drift may span less than one cycle. Near transitions, check both finer sampling and a longer observation time.

<!-- close -->

In a CUDA-enabled source checkout, `python -m examples.guide.data.points` from the repository root recomputes these four points and replaces `examples/guide/data/points.json`. All readings needed here are embedded.

## E04.3 Compare your evidence with the paper and both numerical backends

[Return to the four points](#fig-blind) to record your observations first. Keep numerical suggestions, personal readings and the published record separate. A question mark is valid.

<!-- blind:Reveal the four comparisons and review disagreements -->

### My observations

<!-- review -->

### From the published panels to these four trajectories

Read [journal Fig. 2(c–f), page 9622](https://engineering.purdue.edu/~fsoptics/articles/Deterministic_single_soliton-Jaramillo.pdf#page=5) top to bottom as A–D. Read one turn on the left, the spectrum in the middle and energy versus time on the right. Per-target fields and the full classification algorithm are unavailable. The following windows and thresholds belong to this book.

| Point | Published evidence | GPU reading here | Interpretation |
|---|---|---|---|
| [A](#obs-card-0) | Periodic spacing, sparse strong lines and steady energy | 13 regions, $H\simeq1$, 14.720931 pJ | SMI, check period against line spacing |
| [B](#obs-card-1) | Irregular waveform and spectrum, noisy energy | Final 3, late 1–12, 33.317356 pJ, $R_3=0.174301$ | UMI candidate. The other backend is unresolved |
| [C](#obs-card-2) | Unequal local peaks and oscillating energy | 3 throughout 141 frames, 9.538736 pJ, $R_3=0.981955$ | UCS candidate, constant count with oscillating energy |
| [D](#obs-card-3) | Three peaks near −0.7, +1.0 and +2.0 ps and steady energy | 1 region, 4.889416 pJ, $C\simeq23.99$ | Same SCS class, different count |

B and C have relative ranges 0.465043 and 0.440729. A direct discrete Fourier sum gives strongest non-DC bins 65 and 43. C is concentrated near $43/(141\times2.5\,\mathrm{ns})$, about 122 MHz. B has broad fluctuations. Its strongest bin alone does not establish breathing.

| Δ | X | Paper | CPU candidate | CPU regions in final window | CPU energy span r | GPU candidate | GPU regions in final frame |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 6.3 | SMI | SMI | 13 | 0 | SMI | 13 |
| 3.9 | 10.5 | UMI | ? | 2–13 | 0.437 | UMI | 3 |
| 4.8 | 10.5 | UCS | UCS | 3 | 0.441 | UCS | 3 |
| 4.8 | 6.3 | SCS | SCS | 1 | 0 | SCS | 1 |

Seed 42, center-out draws, 513 modes, a 2.5 ps RK4 step and one sample per 2.5 ns. At the second point the CPU energy trace fluctuates strongly, but the dominant band contains a fraction of 0.325. This falls between the UMI cutoff of 0.3 and the UCS cutoff of 0.6, so the candidate stays unresolved. At the third point all 141 samples have three half-height regions, yet the energy oscillates and the dominant band contains a fraction of 0.982. A constant count does not prove stability.

With seed 43 on GPU, all four candidate labels persist, but the final counts are 13, 9, 4 and 1. Labels alone would hide changes in shape. These four points helped develop the rules and cannot establish independent accuracy.

<!-- open:Candidate classification rules v1 and when to leave a point undetermined -->

Use the final 350 ns with at least 100 evenly spaced samples. Let r be the peak-to-peak intracavity energy variation divided by its mean, b the final photon fraction outside the pumped mode, and c the ratio of peak to mean fast-time intensity. Leave the point undetermined if the field vanishes, the observation is too short or the evidence conflicts. These thresholds are exploratory rules used here. All labels are candidates.

- For r < 0.001, b < 10⁻⁸ and c < 1.01 suggest a continuous wave (CW). If the number k of peak regions above half maximum is at least 2 and more than 95% of unpumped photons occupy modes whose indices are integer multiples of k, suggest a stable modulation pattern (SMI). Among the remaining points, a peak and c ≥ 4 suggest stable localized pulses (SCS).
- For r > 0.02 and b > 0.01, subtract the mean of the energy series, apply a Hann window and calculate a one-sided spectrum. The strongest nonzero component must be in bin 4 or higher, with at least two bins above it. Divide the combined power in that bin and its two immediate neighbors by the total non-DC power. A fraction of at least 0.6 with a peak and c ≥ 4 suggests oscillating localized pulses (UCS). A fraction below 0.3 with RMS bandwidth greater than one FSR suggests irregular modulation (UMI).

Low-frequency drift, undersampling and slow transients can complicate the assessment. For a doubtful point, first extend the observation and sample more often. Then refine the step and physical mode window. In manual review, also examine pulse spacings, the background and nearby trajectories.

<!-- close -->

### Which disagreements merit further investigation?

Return to Fig. 2(c–f). The prepared pattern and stable localized pulses can both produce nearly flat energy traces. Look for differences in translational symmetry within one round trip and in the distribution of spectral lines. For the two time-dependent waveforms, determine whether the changes recur over several cycles. Alternating peak heights during breathing can carry a weak peak across the global half-maximum threshold. Jumps in the count do not necessarily mean that pulses repeatedly appear and disappear.

Bao and colleagues separated the spectrum of a physical microresonator into bands and measured the center and wings separately. They found that the powers in the two regions could vary almost in antiphase. Energy moves between bands, partially canceling the variations in the total power. To investigate suspected breathing, select two frames half an oscillation period apart. Do lines near the center dim as the wings brighten? The experiment also addressed asymmetry due to Raman scattering, which is absent from the instantaneous Kerr equation used here. See [@case-bao2016], pp. 3–4, Figs. 2–4.

Figures 2–3 select 1553–1569 nm for the centre and reject the strong pump. Figure 4 is a simulation including Raman response. Centre versus wings in antiphase does not imply opposite wings in antiphase. Compare [E09](#E09).

<!-- close -->

For independent practice, make a new 2 × 2 CPU scan with seed 43, Δ from 0.6 to 4.4 and X from 4.0 to 9.6. All four points share one new prepared state. Hide suggestions, record your judgments and then reveal the table.

<!-- open:After independent review · Why does the CPU classifier leave a question mark? -->

| Δ, X | Peak regions in final window | Final-frame regions | Energy variation r | Candidate |
| --- | --- | --- | --- | --- |
| 0.6, 4.0 | 11 | 11 | 7.84 × 10⁻¹⁴ | SMI |
| 4.4, 4.0 | 0 | 0 | 0 | CW |
| 0.6, 9.6 | 3–14 | 8 | 0.135 | ? |
| 4.4, 9.6 | 1–3 | 1 | 0.186 | UCS |

The table uses center-out draws on the CPU. All four points share a preparation, so they cannot count as four independent preparations for estimating accuracy. An earlier blind review used a different preparation with ascending mode order. The human labels were SMI, CW, UMI and UCS. The software suggested SMI, CW, ? and UCS, covering 3/4. The unresolved point stays in the denominator. Those judgments apply only to the earlier fields. Review the current trajectories separately.

Extend the final energy window backward from 350 ns to 700 and 1400 ns. At the third point, the strongest nonzero bins are 1, 2 and 1, corresponding to 2.84, 2.85 and 0.71 MHz. None reaches bin 4, the minimum for this rule. At the fourth point the strongest bins are 45, 90 and 181, or 127.7, 128.1 and 129.1 MHz. The frequency stays close while the bin index changes. Check frequency resolution before interpreting a feature as a persistent oscillation.

**What changes on the GPU with the same initial noise?** Keep seed 43 and the time grid fixed. Prepare the field independently on each device before branching to the four points. In table order, the GPU has 11, 0, 9 and 1 regions at the last frame, with candidates SMI, CW, ? and ?. This comparison includes the preparation stage.

Both devices give a single region at the fourth point. The strongest three-bin band accounts for 0.94977 on the CPU and 0.59926 on the GPU as a fraction of the energy signal's spectral power after removing DC. The GPU value falls just below the UCS threshold of 0.60. Rounding to two decimal places before classification would change the decision. Keep the unrounded value and the unresolved label. Examine the observation window, the waveform and nearby parameters before interpreting the difference physically.

### Which changes affect the reading at the unresolved point?

Take the third point for the current seed 43 (Δ = 0.6, X = 9.6). Each CPU run includes 200 ns of preparation followed by a jump and a hold until 2 µs. The baseline uses 513 modes and a 2.5 ps step throughout. Added modes start at zero. The final window spans 350 ns and r is the energy range divided by its mean in that window.

| Numerical settings | Final regions | Range in final window | r | Candidate |
| --- | --- | --- | --- | --- |
| Baseline | 8 | 3–14 | 0.135 | ? |
| 1.25 ps during the hold only | 8 | 3–14 | 0.151 | UMI |
| 1.25 ps throughout | 8 | 3–16 | 0.162 | ? |
| 1.25 ps and 769 modes throughout | 7 | 3–18 | 0.137 | ? |
| 1.25 ps throughout, expand to 769 modes at the jump | 12 | 4–14 | 0.176 | ? |

The first three rows agree in final count but the candidate changes. Comparing adjacent rows in that group, the maximum relative complex-field differences on the common modes are 1.285 and 1.234. Extending the baseline to 3.8 µs still gives 2 to 16 regions in the last 350 ns. The candidate remains unresolved. These fluctuations alone do not establish chaos.

<!-- anchor:sampleSchedule -->

### What changes when we request more outputs instead of reading fewer frames?

The default hold returns 721 frames at 2.5 ns intervals. Run again with the same field at the jump and the same nominal step, requesting 2881 frames at 0.625 ns intervals. Every fourth time on the dense grid agrees exactly with the original time array. The relative complex-field difference at 202.5 ns is only 1.16 × 10⁻¹⁵. The maximum later reaches 1.241. The two final counts are eight and five.

This fixed-step RK4 implementation lands on every requested time by using the remaining interval for the last step. Floating-point time differences need not be exact multiples of the step. On this machine the two output grids schedule 720009 and 720018 steps during the hold, including some very short final steps. Both runs take 8000 steps over the first 20 ns, but the last step in each output interval already differs. Equal totals do not imply identical operations.

Now read every first, second or fourth frame from the same 2881-frame result. Each sequence retains the identical final frame, with five regions. The minimum counts in the final window are three, three and four. The sparsest sequence missed a brief change. To study observation times or detector bandwidth, first postprocess a common trajectory. To test the dependence of integration on output times, run the solver again.

To repeat the test with the [sampling code](#compareSampling), use `prep = prepare(43)` and set the coordinates in both calls to `jump` to `0.6, 9.6`. The arrays in `a` and `f` come from separate integrations. Take slices of `f` with different strides to subsample a single run.

An earlier CPU control used ascending mode order at the third point. Compare the baseline, halving the step during the hold alone, halving it throughout, and then widening the window to 769 modes. At 2 µs the counts are 8, 11, 9 and 9, respectively. Only the last configuration suggests UMI. In each of the three consecutive comparisons, the maximum relative complex-field difference on the common modes exceeds 1. Extending the baseline to 3.8 µs still gives 3–17 peak regions in the final window, and the program retains the question mark. These readings are sensitive to numerical settings. Keep the original conditions and the unresolved assessment when reviewing the point.

<!-- close -->

## E04.4 From four cuts to a map, with gaps and unresolved transitions

Two coordinate sets matter. The representative points include exact $X=6.3$, absent from the grid spaced by $0.65625$. Do not substitute 6.5625. In [revised Fig. 2](https://arxiv.org/pdf/1501.03244v2#page=5), (a) gives counts and (b) classes. In [v1 Fig. 2(b)](https://arxiv.org/pdf/1501.03244v1#page=3) the panel reports counts after high-power preparation.

The 17 × 17 grid gains three exact detuning cuts with 17 points each, giving $289+51=340$. Retain all 20 zero-drive controls before counting powered points. Find an interval bracketing a transition in each cut below and count the intervening question marks.

<!-- anchor:gridStudy -->

<!-- blind:After review · Locate the transitions in Fig. 2(b) using two GPU grid resolutions -->

### Want to check just four cuts?

Under **Examples → E04 → Operating map and review**, choose the E04 two-dimensional scan, CUDA and seed 42. Take 17 X values from 0 to 10.5. Use two Δ values from 0 to 2.5 for the first batch and two from 3.9 to 4.8 for the second. Use separate new folders. Record both columns in each batch before revealing the suggestions. These 68 points sample four cuts and leave the regions between them open.

The table uses 68 GPU targets specified directly under those conditions with center-out draws for preparation. Read each column in order of increasing drive. Mark the unresolved intervals before looking for two resolved states that bracket a transition. The reading ranges from Fig. 2(b) appear separately below.

| $X$ | $\Delta=0$ | $\Delta=2.5$ | $\Delta=3.9$ | $\Delta=4.8$ |
|---|---|---|---|---|
| 0 | ? | ? | ? | ? |
| 0.65625 | CW | CW | CW | CW |
| 1.3125 | CW | CW | CW | CW |
| 1.96875 | CW | CW | CW | CW |
| 2.625 | SMI | SCS | CW | CW |
| 3.28125 | SMI | SMI | CW | CW |
| 3.9375 | SMI | SMI | CW | CW |
| 4.59375 | SMI | ? | SCS | CW |
| 5.25 | SMI | ? | SCS | CW |
| 5.90625 | SMI | ? | ? | SCS |
| 6.5625 | SMI | UMI | ? | SCS |
| 7.21875 | UCS | ? | ? | SCS |
| 7.875 | ? | ? | ? | ? |
| 8.53125 | ? | UMI | UCS | UCS |
| 9.1875 | ? | UMI | ? | UCS |
| 9.84375 | ? | UMI | ? | UCS |
| 10.5 | ? | UMI | UMI | UCS |

### Compare two grid resolutions

Stay in the E04 study and select its two-dimensional scan. Use 17 points per axis, with Δ from 0 to 6.21 and X from 0 to 10.5. Prepare at Δ = 0 and X = 6.3 for 200 ns, jump, then hold for 1.8 µs. Use 513 modes, a 1029-point pump-separated FFT and double-precision RK4 with a maximum step of 2.5 ps. Each hold takes 720009 steps and outputs 721 samples. Rows and columns 1, 3, 5, …, 17 of the fine grid give the 9 × 9 subset. A separate run at these 81 points can check batch consistency.

The calculation used an RTX 4070 Ti SUPER and CuPy 14.3.0. A separate batch repeated six cut coordinates in reverse order. Their recorded scalars and labels matched exactly. The coarse counts below come from the fine grid and do not constitute an independent repeat. Grid spacing controls parameter sampling. It cannot establish convergence in time step or mode count.

| Grid and backend | X > 0 | CW | SMI | UMI | UCS | SCS | Undetermined |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 9 × 9 GPU | 72 | 22 | 10 | 7 | 8 | 7 | 18 |
| 17 × 17 GPU | 272 | 90 | 30 | 29 | 28 | 26 | 69 |

The table excludes the X = 0 decay controls. The two grids also have 9 and 17 such controls, respectively, all unresolved with energy decayed to numerical zero. The previous ascending-order run left 67 nonzero-drive points unresolved on the 17 × 17 grid, compared with 69 here. Comparing coordinates reveals 44 different labels among the 289 points. Similar totals can hide local changes. Grid density affects the sampling weights, so these fractions cannot estimate capture probabilities from noise.

Inspect each pair of neighboring coarse points and its new midpoint. Of the 144 horizontal and vertical segments, 73 contain at least one unresolved point. In the other 71, all three labels agree in 49 segments. In 22 the endpoints differ and the midpoint matches one of them. No resolved segment has matching endpoints and a different midpoint. Narrower regions may still go undetected.

### Explore the 340 operating points

The fine grid and the three additional cuts contain 340 distinct points. The candidates are CW 107, SMI 32, UMI 35, UCS 33, SCS 32 and 101 unresolved, including 20 zero-drive controls. Refining only the final fast-time reconstruction from 4104 to 16384 samples left the half-height counts unchanged at all 340 points. This checks the readout grid while retaining the same 513 modes during integration.

Select the four exact cuts, check the table above and then return to the full grid. The classifier uses the final-frame shape and the time series over the last 350 ns. The relative peak-to-peak energy variation is the difference between the maximum and minimum energy in that window divided by its mean. Do not interpret this ratio after the energy has underflowed.

<!-- lab:atlas -->

### Compare with the ranges read from the paper

<!-- lab:cuts -->

The fine grid has a spacing of 0.65625 in X. The Δ = 0 cut belongs to the fine grid. Another 51 points supply three more cuts at the exact detunings in the figure. For five of the ten transitions, adjacent resolved samples bracket an interval overlapping the figure reading. Four more overlap only across unresolved points. At Δ = 0 the high-drive end contains a UCS candidate and unresolved points, with no observed SMI→UMI pair. A gap between labels can hide more than one transition.

Switch to Δ = 0. The local instability threshold of the continuous wave, X ≈ 2.068, lies within the sampled CW→SMI interval. At Δ = 2.5, a region spanning three question marks cannot locate a sharp boundary. Sample X more densely within the interval, observe for longer, check the step and mode window, and record the new assessments separately.

### Bracket each transition

Among 340 points the counts for CW, SMI, UMI, UCS, SCS and unresolved are 107, 32, 35, 33, 32 and 101. Of the unresolved points, 81 have positive drive. Compare consecutive resolved points within each cut. In this independent reading the brackets enclose local $X$, followed by unresolved counts.

| $\Delta$ | Candidates after jumps in order of increasing $X$ |
|---|---|
| 0 | CW → SMI [1.96875, 2.625] 0 |
| 2.5 | CW → SCS [1.96875, 2.625] 0 · SCS → SMI [2.625, 3.28125] 0 · SMI → UMI [3.9375, 6.5625] 3 |
| 3.9 | CW → SCS [3.9375, 4.59375] 0 · SCS → UCS [5.25, 8.53125] 4 · UCS → UMI [8.53125, 10.5] 2 |
| 4.8 | CW → SCS [5.25, 5.90625] 0 · SCS → UCS [7.21875, 8.53125] 1 |

Only brackets comparable to published transitions are listed. Calibrate Fig. 2(b) with ticks 0–6 horizontally and 0–10 vertically. The axes extend to 6.21 and 10.5. The axis obscures colour near zero detuning and the legend is not a transition. Reading ranges describe graphical resolution.

Why can transitions be hard to locate? At $\Delta=4.8$, the present calculation gives SCS at $X=7.21875$, an unresolved point at $X=7.875$ and UCS at $X=8.53125$. The reading range of about 8.02 to 8.40 in Fig. 2(b) lies inside that broad bracket. The earlier ascending-order run already gave UCS at the middle point and placed the transition lower. Keep both observations. To narrow the bracket, sample around the unresolved point and vary preparation, observation duration and discretization separately.

<!-- open:How do I recalculate the three supplementary columns from source? -->

Set up the GPU environment in the repository root and run the following Python code. The directory `cuts-gpu` must be new. All three columns share one preparation, with Δ varying fastest, followed by X. Read out the candidates for each column when the calculation ends. Only the manifest persists, so after closing the session you will need to recalculate.

```python
import numpy as np
from pycme.cuda_replay import CudaBatch
from pycme.study import Study

targets = tuple((d, float(x)) for x in np.linspace(0, 10.5, 17)
                for d in (2.5, 3.9, 4.8))
batch = CudaBatch.create("cuts-gpu", Study(seed=42, targets=targets))
batch.run()
rows = batch.report().rows
assert len(rows) == 51 and all(r.status == "completed" for r in rows)
for i in range(3):
    print(rows[i].delta, [r.diagnosis.candidate for r in rows[i::3]])
```

<!-- close -->

<!-- close -->

<!-- anchor:sampling -->

### Why can changing the output interval alone change the final state?

**Replaying the historical controls.** From here through the eight-peak exercise, the seed 42 CPU controls use ascending μ order, `PCG64-normal-pairs-v1`. Specify that algorithm explicitly to reproduce the tables. New projects use center-out draws.

The CPU comparisons below start from the same prepared state at 0.2 µs for seed 42. At each operating point, hold the drive until 2 µs using 513 modes, a maximum step of 2.5 ps and double precision. A outputs every 2.5 ns. F outputs every 0.625 ns, and we take every fourth frame. Both integrations hit the same 721 observation times but actually take 720009 and 720018 steps, respectively.

Make a further control G restricted to this constant-drive interval. Use an integer step counter and exactly 720000 equal steps, reading out every 1000 steps in one run and every 250 in another. At common samples the complex fields agree element by element. Finally keep G’s sequence of steps but move each nonzero real part of the initial complex field to the next larger representable floating-point value. Call this H. The relative difference in initial fields is 1.05 × 10⁻¹⁶.

$$
\varepsilon(t)=\frac{\|a(t)-b(t)\|_2}{\|a(t)\|_2}
$$

| Δ, X | Maximum ε, A vs. F | Final ε, A vs. F | Final ε, G vs. H | Final counts A / F / G / H |
| --- | --- | --- | --- | --- |
| 0, 6.3 | 2.34 × 10⁻¹⁴ | 1.47 × 10⁻¹⁴ | 3.69 × 10⁻¹⁵ | 13 / 13 / 13 / 13 |
| 3.9, 10.5 | 1.396 | 1.088 | 1.073 | 5 / 2 / 6 / 8 |

Use the first member of each pair for the denominator. Apply no phase or position alignment. In the second row, A and F differ by just 2.85 × 10⁻¹⁵ after the first common output interval. The first measured ε > 10⁻⁶ occurs at 0.3175 µs. By 0.370 µs it exceeds 1. Extra substeps shorter than half a nominal step appear only after 1.9125 µs. Earlier differences can arise from rounding in the final step of each output interval.

Separate two questions here. Fixing the step sequence eliminates the difference caused by varying the readout interval in this experiment. The same algorithm can still amplify a last-bit change in the initial field. G also has truncation error, and none of the four results alone establishes the true final state. This experiment did not measure a Lyapunov exponent and cannot establish chaos.

<!-- open:Short-time order of accuracy and Python code to repeat A and F -->

Cross-check the first 2.5 ns of the second row using DOP853 with the same right-hand side. Use relative tolerances of 10⁻¹⁰ and 10⁻¹², each with an absolute tolerance one hundredth as large. The relative complex-field difference between the two is 2.26 × 10⁻¹⁵. Normalizing by the finer reference, successive halvings of the RK4 step starting from 2.5 ps give errors of 7.63 × 10⁻¹¹, 4.77 × 10⁻¹², 2.97 × 10⁻¹³ and 2.22 × 10⁻¹⁴. Each of the first two halvings reduces the error by about a factor of 16, consistent with fourth order. This test covers only the first output interval.

In the source root, run the code below with a Python environment in which pyCME is available. The two holds may take several minutes. The program compares fields in memory and prints both step counts, the maximum difference and the final difference, in order. To repeat the first row, set the target coordinates of both jumps to 0 and 6.3. G and H are additional diagnostics. The desktop preset uses A.

<!-- anchor:compareSampling -->

```python
import numpy as np
from pycme.jaramillo import prepare, jump

prep = prepare(42, algorithm="PCG64-normal-pairs-v1")
start = prep.run()
times = np.linspace(start.time[-1], 2e-6, 2881)
a = jump(prep, start, 3.9, 10.5).run()
f = jump(prep, start, 3.9, 10.5, times=times[1:]).run()
assert a.status == f.status == "completed"
np.testing.assert_array_equal(a.time, f.time[::4])

def norm(field):
    return np.linalg.norm(field, axis=1)

error = norm(a.amplitudes - f.amplitudes[::4]) / norm(a.amplitudes)
print(a.steps, f.steps, error.max(), error[-1])
```

<!-- close -->

<!-- open:Apply the same numerical checks to the four points used to develop the rules · CPU -->

Each cell gives the number of regions above half maximum in the final frame. Baseline A uses the original preset. “Hold” reduces the step to 1.25 ps only after the jump. “Entire run” halves the preparation step too. “Wider window” retains 1.25 ps throughout and expands the mode window from 513 to 769 modes, with zero initial amplitudes in the outer modes. F changes only the output interval in A. The last column continues from the final state of A to 3.8 µs. All other columns count at 2 µs.

| Δ, X | Baseline A | Hold | Entire run | Wider window | F | Extended A |
| --- | --- | --- | --- | --- | --- | --- |
| 0, 6.3 | 13 | 13 | 13 | 13 | 13 | 13 |
| 3.9, 10.5 | 5 | 4 | 6 | 8 | 2 | 5 |
| 4.8, 10.5 | 1 | 3 | 2 | 3 | 3 | 2 |
| 4.8, 6.3 | 3 | 3 | 3 | 3 | 3 | 3 |

Now inspect the maximum relative complex-field differences at the 721 common observation times during the CPU hold. The first three columns compare consecutive configurations in the table above. The fourth compares F against A. Each calculation uses the 513 common modes and the field norm before the change in the denominator.

| Δ, X | Step during hold | Preparation step | Wider window throughout | Denser output |
| --- | --- | --- | --- | --- |
| 0, 6.3 | 8.72 × 10⁻¹³ | 2.25 × 10⁻¹³ | 7.33 × 10⁻¹⁴ | 2.34 × 10⁻¹⁴ |
| 3.9, 10.5 | 1.45 | 1.52 | 1.45 | 1.4 |
| 4.8, 10.5 | 1.24 | 0.96 | 1.35 | 1.28 |
| 4.8, 6.3 | 1.73 × 10⁻⁷ | 1.15 × 10⁻⁸ | 1.48 × 10⁻⁵ | 3.50 × 10⁻⁸ |

The count in the fourth row remains three, yet the field difference exceeds 10⁻⁶ when the window expands. In the second and third rows, changing only the step during the hold already changes the final count. Reconstructing the same final frames in the angular domain with 16384 and 32768 points leaves every count unchanged. The differences already exist in the evolved fields.

Inspect F in the third row. Using all samples of that same dense trajectory, every second sample or every fourth sample gives three final peak regions in each case. The relative energy variation over the final window changes from 0.451 to 0.449 and 0.444. In A it is only 0.186. Distinguish rerunning the integration from subsampling a stored trajectory to explain the very different sizes of these changes.

<!-- close -->

<!-- anchor:paddingStudy -->

<!-- open:At the three-peak point, does the window discrepancy come from the mode count or the FFT length? -->

Use the CPU at Δ = 4.8 and X = 6.3, again preparing the state with seed 42. Keep the initial field on μ = −256…256 fixed and initialize only the extra outer modes to zero. Fix all slow-time output times and reconstruct every final waveform on 32768 points. Compare the complex fields on common modes across 801 samples starting at preparation. The left-hand configuration in each row supplies the denominator. Calculate the field differences directly from modal amplitudes without angular reconstruction.

First reduce the step from 1.25 ps to 0.625 ps. For 513, 769 and 1025 modes the maximum relative differences over the entire trajectory are 2.11 × 10⁻⁹, 2.34 × 10⁻⁸ and 3.89 × 10⁻⁸, respectively. At 0.625 ps, successively increasing the window from 513 to 769, 1025 and 1281 modes gives differences of 1.49 × 10⁻⁵, 1.10 × 10⁻⁵ and 7.89 × 10⁻⁶ between consecutive windows. For the final pair, the difference in the last frame alone is 7.50 × 10⁻⁷. That reading would miss the larger discrepancies earlier.

Separate the causes. The default padded length M varies with N. In the additional numerical controls below, fix the step at 1.25 ps and change only one quantity at a time. The table gives the maximum relative complex-field difference over the entire trajectory. Every maximum occurs during the transient at 0.425 µs.

| Quantity varied | Held fixed | Range | Maximum relative difference |
| --- | --- | --- | --- |
| N | M = 2058 | 513 → 769 | 9.82 × 10⁻⁶ |
| N | M = 2058 | 769 → 1025 | 1.83 × 10⁻⁸ |
| N | M = 2304 | 769 → 1025 | 1.46 × 10⁻⁸ |
| M | N = 769 | 1540 → 2058 | 1.10 × 10⁻⁵ |
| M | N = 769 | 2058 → 2304 | 3.00 × 10⁻⁶ |

Even at fixed M, the transients for 513 and 769 modes differ measurably. Once the window reaches 769 modes, comparing it with 1025 modes at the default settings also changes M from 1540 to 2058 and gives a difference of about 1.10 × 10⁻⁵. Holding M at 2058 reduces the difference for that same window change to about 1.83 × 10⁻⁸. The first value cannot be attributed solely to modal truncation.

Next isolate the difference between M = 1540 and 2058 at N = 769. Use the first 181 samples spanning 0.45 µs. On the same complex field, calculate the cubic term with two ordinary linear convolutions, retaining the central 769 terms of the result. Compare both FFT calculations against this reference, once for the full vector and once with the pump excluded. For both FFT lengths, the maximum relative difference from the convolution reference is below 5.35 × 10⁻¹⁶ in each comparison.

Restart both methods every 2.5 ns from the same M = 1540 state. Across the 180 interval endpoints, the maximum difference is 2.30 × 10⁻¹⁵. If the second method instead keeps evolving from its own previous result, differences accumulate. Changing M only during preparation gives a maximum field difference of 3.44 × 10⁻⁸. Changing it only after the jump gives 1.10 × 10⁻⁵. At this point, most of the discrepancy develops after the jump. See [local and accumulated differences](#propagation).

In all seven step and window tests above, the final state has three peak regions, energy near 8.5111 pJ and a main-peak full width at half maximum of 68.413 fs. This one point supports those final readings. It provides no guarantee of 10⁻⁶ agreement in the complex field over the entire trajectory or at other operating points. We fixed M manually for a separate numerical experiment. The desktop preset still chooses a valid length automatically.

<!-- close -->

<!-- open:Why does the label change when all eight peaks remain? -->

Use seed 42 and ascending-order draws on the CPU. Choose Δ = 2.5 and X = 3.16 near a boundary in Fig. 2(b). The hold ends at 2 µs. Continue with the same drive for another 1.8 µs. All 721 frames in the extension show eight regions above half maximum. To identify a uniformly spaced pattern, also check whether the complex field coincides with itself after a rotation by one eighth of a turn.

Average A(θ) over eight equally spaced angles. For a single mode $e^{i\mu\theta}$, the phase factors induced by the shifts form a geometric progression. The eight factors average to one only when μ is a multiple of eight. For every other mode they average to zero.

$$
\begin{aligned}P_8A(\theta)&=\frac18\sum_{j=0}^{7}A(\theta+2\pi j/8)\\ C_8&=\frac{\sum_{\mu\ne0,\,8\mid\mu}|a_\mu|^2}{\sum_{\mu\ne0}|a_\mu|^2}\end{aligned}
$$

By Fourier orthogonality, the squared norm of the difference between the original and averaged fields divided by the squared norm of the original field with the pump excluded is exactly 1 − C₈. Excluding the pump prevents a strong background from obscuring sideband differences. C₈ measures eightfold symmetry of the complex field, which can change without changing the peak-region count.

| End time (µs) | Peak regions | Final-window r | Peak-to-mean ratio | C₈ | Candidate |
| --- | --- | --- | --- | --- | --- |
| 2.000 | 8 | 0.0004000 | 4.659 | 81.47% | SCS |
| 2.675 | 8 | 0.0001350 | 4.660 | 93.15% | SCS |
| 2.900 | 8 | 0.0000936 | 4.660 | 95.18% | SMI |
| 3.800 | 8 | 0.0000214 | 4.659 | 98.87% | SMI |

Each row uses the last 350 ns up to the indicated time. All values of r are below 0.001, and the peak-to-mean ratios exceed 4. By 2.900 µs, C₈ has crossed the local threshold of 95%, giving SMI priority in the classifier. The spectrum becomes more regular gradually. Crossing a classification threshold need not indicate an abrupt physical change. Nor have we independently established eight stable solitons at 2 µs.

Run the following Python example in the source environment. It uses a 2.5 ps step, 513 modes and a sampling interval of 2.5 ns. The code divides the calculation at the original 2 µs endpoint to preserve the same step sequence. It runs in memory and prints time, peak-region count, relative energy variation in the final window, peak-to-mean ratio, C₈ and the candidate, in that order.

<!-- anchor:eightFold -->

```python
import numpy as np
from pycme import Project
from pycme.jaramillo import prepare, jump
from pycme.observables import cavity_energy
from pycme.research import diagnose

prep = prepare(42, algorithm="PCG64-normal-pairs-v1")
hold = jump(prep, prep.run(), 2.5, 3.16)
a = hold.run()
assert a.status == "completed"
m = hold.model
b = Project(m, a.amplitudes[-1],
            np.linspace(2e-6, 3.8e-6, 721), **hold.solver).run()
assert b.status == "completed"
times = np.r_[a.time, b.time[1:]]
field = np.concatenate((a.amplitudes, b.amplitudes[1:]))
energy = cavity_energy(m, field)
side = m.mu != 0
multiples = side & (m.mu % 8 == 0)
for i in (720, 990, 1080, 1440):
    q = diagnose(m, times[:i+1], energy[:i+1], field[i])
    photons = abs(field[i])**2
    c8 = photons[multiples].sum() / photons[side].sum()
    print(times[i]*1e6, q.peaks, q.span, q.contrast, c8, q.candidate)
```

<!-- close -->

To inspect the same trajectory again after reopening, follow [seeds, environments and replay](#replay). The review record is stored separately. With the default manifest you must recalculate the waveforms.
