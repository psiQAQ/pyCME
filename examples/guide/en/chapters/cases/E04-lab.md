## Test the prediction in pyCME

[Round-trip quantities and power in watts](#ringUnits) · [Peak regions and observation windows](#observations) · [Saving and replaying](#replay)

<!-- open:Why watch mode 13 during preparation? Substitute the parameters -->

Select E04 “Preparation before the jump” and hold at $\Delta=0,\ F^2=6.3$ for 200 ns. First set the spatial and temporal derivatives in the normalized equation to zero. This gives $(1-i\rho)\psi_0=\sqrt{6.3}$. Taking the squared modulus on both sides and solving $\rho(1+\rho^2)=6.3$ yields $\rho\simeq1.66706$. Retain terms linear in the perturbation in the nonlinear term. The eigenvalues of the coupled mirror modes give

$$
\Gamma_\mu=-1+\operatorname{Re}\sqrt{\rho^2-[-2\rho+(D_2/\kappa)\mu^2]^2}
$$

With $D_2/\kappa\simeq0.018493$, modes $\mu=13,14$ have amplitude growth rates of about 0.654 and 0.642, respectively. These are close enough to warrant checking the actual calculation. Near the end of the CPU run with seed 42 there are 13 peaks and the strongest sidebands are ±13. The spacing is 13 × 226 GHz = 2.938 THz, corresponding to $t_r/13\simeq340$ fs. To inspect the conjugate terms in the matrix, open the [sideband gain derivation](#E01).

<!-- close -->

<!-- open:Can the instability of the continuous wave give us an operating map? -->

Start at $\Delta=0$ with very weak perturbations and gradually increase $X$. Write $s=(D_2/\kappa)\mu^2$. Requiring $\Gamma_\mu>0$ in the expression above, rearranging and squaring gives $3\rho^2-4s\rho+s^2+1<0$. An interval of growth exists only for $s>\sqrt3$. Solve for the smaller root at the entrance to the interval and minimize over positive integer mode indices.

$$
\rho_{\mu,\rm on}=\frac{2s-\sqrt{s^2-3}}3,\quad X_{\rm on}=\rho_{\rm on}(1+\rho_{\rm on}^2)
$$

In a 513-mode window, modes ±10 become unstable first, at $\rho_{\rm on}\simeq1.016876$ and $X_{\rm on}\simeq2.068362$. As the drive increases further, the index of the fastest-growing mode also changes. For each point in the table, start with the corresponding continuous wave and a pair of weak sidebands directed along the eigenvector whose eigenvalue has the larger real part. The positive sideband has normalized amplitude 10⁻⁶. The first row of the [mirror-mode matrix](#E01) sets the negative sideband. Sample every 2.5 ns and fit the slope of ln √($|a_\mu|^2$ + |$a_{-\mu}$|²) against κt/2 over the first 25 ns. Use 513 modes and double-precision RK4 with a step of 2.5 ps.

| Δ | X | Perturbed modes | Analytic Γ | Measured CPU slope | Absolute difference × 10⁻¹² |
| --- | --- | --- | --- | --- | --- |
| 0 | 1.96875 | ±10 | −0.01708911 | −0.01708911 | 1.72 |
| 0 | Threshold | ±10 | 0.00000000 | −1.91 × 10⁻¹² | 1.91 |
| 0 | 2.21 | ±11 | 0.04164491 | 0.04164491 | 3.92 |
| 0 | 2.625 | ±11 | 0.13986380 | 0.13986380 | 9.20 |
| 2.5 | 3.16 | ±1 | −0.82561323 | −0.82561323 | 24.87 |

The threshold row uses the unrounded $X_{\rm on}$. The last row has a different detuning from the first four. When $\Delta\ne0$, the uniform solution satisfies $X=\rho[1+(\Delta-\rho)^2]$ and the mismatch term under the square root becomes $\Delta+s-2\rho$. At Δ = 2.5 and X = 3.16, the roots are ρ ≈ 0.84556, 1.31718 and 2.83727. The table uses the smallest root. Set B = Δ + s − 2ρ, ψ₀ = √X/[1+i(Δ−ρ)] and $a_{-\mu}$* / $a_\mu$ = (1 + $\Gamma_{\mu}$ + iB) / (iψ₀²). In each of the five rows the larger eigenvalue is real. For the lowest root at the last point, perturbations in the pump direction and all mirror-sideband directions decay in the linear approximation. Each of the other two roots has at least one growing direction.

Start near the lower branch on the CPU. At 2 µs, the relative complex-field difference from that continuous wave is 1.13 × 10⁻¹³. There are no regions crossing half maximum, and the energy is 8.795 pJ. Now jump to the same target from the prepared state for seed 42, using the same integration settings. At 2 µs there are eight peak regions and 14.093 pJ. This explains why Δ and X alone are insufficient. Linear gain probes the response near a uniform background. The initial state in Fig. 2 already contains a modulation pattern and may reach a different state after the jump. See the eight-peak comparison at the end of this lab.

<!-- close -->

### What stays continuous at the jump?

Let tₛ be the switching time and let R₋ and R₊ be the right-hand sides of the two constant-parameter equations. Integrate across a small interval containing the switch. A finite step has no impulse term, so the integral tends to zero as the interval shrinks.

$$
a(t_s+\epsilon)-a(t_s-\epsilon)=\int_{t_s-\epsilon}^{t_s} R_-\,dt+\int_{t_s}^{t_s+\epsilon}R_+\,dt\to0
$$

Thus each complex amplitude in the final frame of the first stage passes to the next stage. Its derivative can change. Adding new noise, passing photon numbers alone or continuing from the previous target’s final state to the next point would all change the preparation path.

In the E04 interface, $X$ denotes the precisely prescribed drive intensity $F^2$. Solve $F^2=8g_0\kappa_{\rm ex}P/(\kappa^3\hbar\omega_p)$ for power, substituting $\omega_p=\omega_0-\Delta\kappa/2$ and $\omega_0=Q\kappa$. In the following expression, $Q$ is $1.67\times10^6$ and $P$ is in watts. Taking $\Delta=0,\ X=6.3$ gives about 59.984 mW.

$$
\Delta_0=\Delta\kappa/2,\qquad P=\frac{X[1-\Delta/(2Q)]}{105.02887465}\ \mathrm{W}
$$

<!-- lab:operating -->

### Observe the dynamics before and after the jump

1. From “Examples”, open E04 “Operating map and review”. For independent review, leave “Show candidates and paper labels” unchecked before first creating or reopening a batch. Start with the four representative points, retain seed 42, choose “Create and run batch” and enter a directory name that does not yet exist. The four points share the prepared state at 0.2 µs and evolve independently for 1.8 µs. The first point, with no jump, is a reference for uninterrupted evolution.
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

<!-- open:Reveal the paper labels and CPU readings at the four points used to develop the rules -->

| Δ | X | Paper | Local candidate | Peak regions in final window | Relative energy variation |
| --- | --- | --- | --- | --- | --- |
| 0 | 6.3 | SMI | SMI | 13 | 0 |
| 3.9 | 10.5 | UMI | UMI | 1–11 | 0.448 |
| 4.8 | 10.5 | UCS | UCS | 1–3 | 0.186 |
| 4.8 | 6.3 | SCS | SCS | 3 | 2.14 × 10⁻¹⁴ |

The calculation uses seed 42, 513 modes, a 2.5 ps RK4 step and one frame every 2.5 ns. The third point has just one region above half maximum in the last frame, yet the trace oscillates periodically. These four points were used to develop the rules. Use other operating points to test the range of applicability.

<!-- close -->

For independent practice, make a new 2 × 2 CPU scan with seed 43, Δ from 0.6 to 4.4 and X from 4.0 to 9.6. All four points share one new prepared state. Hide suggestions, record your judgments and then reveal the table.

<!-- open:After independent review · Why does the CPU classifier leave a question mark? -->

| Δ, X | Peak regions in final window | Final-frame regions | Energy variation r | Candidate |
| --- | --- | --- | --- | --- |
| 0.6, 4.0 | 11 | 11 | 3.91 × 10⁻¹⁵ | SMI |
| 4.4, 4.0 | 0 | 0 | 0 | CW |
| 0.6, 9.6 | 3–15 | 8 | 0.162 | ? |
| 4.4, 9.6 | 1–3 | 1 | 0.349 | UCS |

This table uses the CPU. Record GPU results separately if you repeat the runs there. Of the four coordinates, one had a different final count on the GPU. In an independent blind review, the program proposed three candidates, giving coverage of 3/4. All three agreed with the human assessments. The fourth point still counts in the denominator. The sample covers only one preparation and has no point judged SCS by the reviewer. Four cases cannot establish overall accuracy.

At the third point the strongest nonzero frequency of the energy trace occupies bin 1, below the rule’s minimum of bin 4. Extending the final window of that same trajectory backward from 350 ns to 700 and 1400 ns keeps the strongest component at bin 1. Its frequency shifts from 2.84 to 1.42 and 0.71 MHz. A frequency that tracks the bin spacing gives weak evidence for a fixed period. At the fourth point, the dominant components over the final 350 and 700 ns are near 122 and 124 MHz. Extending to 1400 ns moves the maximum to bin 1 here too. Including the earlier slow transient changes the interpretation.

Focus on the third point. Compare the baseline, halving the step during the hold alone, halving it throughout, and then widening the window to 769 modes. At 2 µs the counts are 8, 11, 9 and 9, respectively. Only the last configuration suggests UMI. In each of the three consecutive comparisons, the maximum relative complex-field difference on the common modes exceeds 1. Extending the baseline to 3.8 µs still gives 3–17 peak regions in the final window, and the program retains the question mark. These readings are sensitive to numerical settings. Keep the original conditions and the unresolved assessment when reviewing the point.

<!-- close -->

<!-- anchor:gridStudy -->

<!-- open:After review · Locate the transitions in Fig. 2(b) using two GPU grid resolutions -->

### Want to check just four cuts?

Use two small scans in the desktop application. Select CUDA, seed 42 and “Two-dimensional scan”. Use 17 values of X from 0 to 10.5. For the first scan take only 2 values of Δ from 0 to 2.5. For the second take 2 from 3.9 to 4.8. Use two new directories, record your assessments of the left and right columns in each and then show the program’s suggestions. Just 68 coordinates suffice to check the four cuts below. In local desktop runs, all 68 classifications, including undetermined points, agreed point by point with the large grid and supplementary columns. These small scans give no information about the regions between the columns.

The table reconstructs the 68 readings from those two small scans. Each question mark remains at its original coordinate. Read one column from low to high drive. Mark unresolved intervals as you encounter question marks. Then consider whether two nearby, clearly identified classes bracket a transition. Each cell is a pyCME candidate label. We compare with ranges estimated from Fig. 2(b) separately below.

| $X$ | $\Delta=0$ | $\Delta=2.5$ | $\Delta=3.9$ | $\Delta=4.8$ |
|---|---|---|---|---|
| 0 | ? | ? | ? | ? |
| 0.65625 | CW | CW | CW | CW |
| 1.3125 | CW | CW | CW | CW |
| 1.96875 | CW | CW | CW | CW |
| 2.625 | SMI | SCS | CW | CW |
| 3.28125 | SMI | SCS | CW | CW |
| 3.9375 | SMI | SMI | CW | CW |
| 4.59375 | SMI | ? | SCS | CW |
| 5.25 | SMI | ? | SCS | CW |
| 5.90625 | SMI | ? | SCS | SCS |
| 6.5625 | SMI | ? | SCS | SCS |
| 7.21875 | ? | UMI | ? | SCS |
| 7.875 | ? | UMI | UCS | UCS |
| 8.53125 | ? | UMI | UCS | ? |
| 9.1875 | ? | UMI | UMI | UCS |
| 9.84375 | ? | UMI | UMI | UCS |
| 10.5 | ? | UMI | ? | ? |

### Check repeated points on the full grids

For “Two-dimensional scan”, choose CUDA and seed 42. Set Δ from 0 to 6.21 and X from 0 to 10.5. Use 9 points on each axis first, then 17 on each. Each batch begins with a 200 ns preparation at Δ = 0 and X = 6.3, followed by 1.8 µs of evolution after the jump. Use 513 modes, a 1029-point FFT, the pump-separated calculation and double-precision RK4 with a maximum step of 2.5 ps. Every hold takes 720009 steps and outputs 721 frames. The common coordinates lie at rows and columns 1, 3, 5, …, 17 of the fine grid.

We repeated the calculations locally on an RTX 4070 Ti SUPER with CuPy 14.3.0 and the same device kernel. At the 81 repeated points, the energy and peak-region count matched in every frame, and the final complex fields agreed element by element. This check can detect mixing between tasks in a batch. Both grids use the same step and mode window, so the check cannot establish time-step or mode-window convergence.

| Grid and backend | X > 0 | CW | SMI | UMI | UCS | SCS | Undetermined |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 9 × 9 CPU | 72 | 22 | 10 | 11 | 6 | 6 | 17 |
| 9 × 9 GPU | 72 | 22 | 9 | 10 | 8 | 6 | 17 |
| 17 × 17 GPU | 272 | 91 | 30 | 34 | 27 | 23 | 67 |

The denominator for the candidate counts excludes the decay controls at X = 0. The two GPU grids also contain 9 and 17 zero-drive points, respectively. Their energies decay to numerical zero, and all remain undetermined. Only the totals for each class survive for the coarse CPU grid. At least two classifications differ between backends, but the totals cannot identify the coordinates. Refining the grid changes the sampling weights. These proportions cannot be interpreted as probabilities of reaching each state from noise.

Inspect each pair of neighboring coarse-grid points together with the new midpoint between them. Of the 144 horizontal and vertical segments, 73 have at least one question mark. Among the other 71, all three points agree in 50 segments. In the remaining 21, the endpoints differ and the midpoint matches one of them. We found no segment with identical endpoints and a different midpoint, although narrower regions could still be missed.

### Explore the 340 operating points

We recalculated the map below with the same preparation and integration conditions on an RTX 4070 Ti SUPER using CuPy 14.3.0. We retained scalar readings for each point. Among 340 coordinates there are 108 CW, 31 SMI, 42 UMI, 32 UCS, 32 SCS and 95 undetermined, including 20 zero-drive points. The class counts on the 17 × 17 grid and in each of the three supplementary columns match the earlier records. The four earlier cuts retained pointwise candidates, and all 68 match. Earlier pointwise labels for the remaining coordinates are unavailable, so matching counts there cannot establish pointwise agreement.

Select the four exact cuts, check the table above and then return to the full grid. The classifier uses the final-frame shape and the time series over the last 350 ns. The relative peak-to-peak energy variation is the difference between the maximum and minimum energy in that window divided by its mean. Do not interpret this ratio after the energy has underflowed.

<!-- lab:atlas -->

### Compare with the ranges read from the paper

<!-- lab:cuts -->

The fine grid has a spacing of 0.65625 in X. Use the exact cut coordinates in the paper. The Δ = 0 cut comes from the fine grid, and we computed the other three columns separately at 51 new points. Together with the 289 grid points this gives 340 distinct coordinates. Of ten transitions, six have intervals between adjacent, unambiguous points that overlap the range estimated from the figure. Two more overlap only if we span question marks. At Δ = 0 the high-drive end remains undetermined, so we could not read an SMI→UMI transition. At Δ = 4.8 the SCS→UCS transition falls in a lower sampled interval, followed by another undetermined point at X = 8.53125. Retain both discrepancies.

Switch to Δ = 0. The local instability threshold of the continuous wave, X ≈ 2.068, lies within the sampled CW→SMI interval. At Δ = 2.5, a region spanning four question marks cannot locate a sharp boundary. Sample X more densely within the interval, observe for longer, check the step and mode window, and record the new assessments separately.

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

prep = prepare(42)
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

<!-- open:Candidate classification rules v1 and when to leave a point undetermined -->

Use the final 350 ns with at least 100 evenly spaced samples. Let r be the peak-to-peak intracavity energy variation divided by its mean, b the final photon fraction outside the pumped mode, and c the ratio of peak to mean fast-time intensity. Leave the point undetermined if the field vanishes, the observation is too short or the evidence conflicts. These thresholds are exploratory rules used here. All labels are candidates.

- For r < 0.001, b < 10⁻⁸ and c < 1.01 suggest a continuous wave (CW). If the number k of peak regions above half maximum is at least 2 and more than 95% of unpumped photons occupy modes whose indices are integer multiples of k, suggest a stable modulation pattern (SMI). Among the remaining points, a peak and c ≥ 4 suggest stable localized pulses (SCS).
- For r > 0.02 and b > 0.01, subtract the mean of the energy series, apply a Hann window and calculate a one-sided spectrum. The strongest nonzero component must be in bin 4 or higher, with at least two bins above it. Divide the combined power in that bin and its two immediate neighbors by the total non-DC power. A fraction of at least 0.6 with a peak and c ≥ 4 suggests oscillating localized pulses (UCS). A fraction below 0.3 with RMS bandwidth greater than one FSR suggests irregular modulation (UMI).

Low-frequency drift, undersampling and slow transients can complicate the assessment. For a doubtful point, first extend the observation and sample more often. Then refine the step and physical mode window. In manual review, also examine pulse spacings, the background and nearby trajectories.

<!-- close -->

<!-- open:Why does the label change when all eight peaks remain? -->

Use the CPU with seed 42. Choose Δ = 2.5 and X = 3.16 near a boundary in Fig. 2(b). The hold ends at 2 µs. Continue with the same drive for another 1.8 µs. All 721 frames in the extension show eight regions above half maximum. To identify a uniformly spaced pattern, also check whether the complex field coincides with itself after a rotation by one eighth of a turn.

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

prep = prepare(42)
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
