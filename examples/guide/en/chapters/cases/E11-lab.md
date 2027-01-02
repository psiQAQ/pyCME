## E11.3 Keep the launch, reference detuning and drive at B, switch only the pump shift and check both neighbours

### A controlled comparison starting from B

**Predict first.** Fix $X=0.32$, $\Delta_c=5.32$ and the complex launch. Change $s$ from −5 to 0. The other lines retain their total mismatch, while pump detuning rises from 0.32 to 5.32. Will the same incident power sustain the pulse? “Shift removed” here compares two runs from the same initial field. There is no switch partway through a run.

<!-- routes:E11.3 -->

1. Select **Examples → E11 → B · Shifted pump** and press `F5`. Check the last frame for one narrow pulse. In **Analysis → Power and efficiency**, read the intracavity share, external efficiency and residual pump transmission.
2. Repeat with **B · Shift removed**. The B series changes only $s$ and keeps the initial complex field fixed. Do the new lines survive? Try −4.9 and −5.1 to examine the local response to a small shift.
3. Run **A · Unshifted** last. The drive, detuning and preparation all change between A and B. Use the control in step 2 to isolate the shift.

<!-- open:How long did the earlier experiments take? -->

These timings came from the earlier batch implementation. The downloadable scripts run one simulation at a time. Compare their CSV files with the tables by matching the preparation and grid first.

Local measurements on Windows 11 with an i5-13600KF and an RTX 40 series GPU. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

| Input | Modes | Runs | Backend | First, s | Warm, s |
|---|---:|---:|---|---:|---:|
| B, teaching | 513 | 1 | CPU ×1 | 2.12 | 2.24 |
| B, teaching | 513 | 1 | CUDA | 2.44 | 2.02 |
| B, refined | 1025 | 1 | CPU ×1 | 12.97 | 12.97 |
| B, refined | 1025 | 1 | CUDA | 17.01 | 16.54 |
| B map, 9×9 | 513 | 81 | CPU ×1 | 173.43 | 173.97 |
| B map, 9×9 | 513 | 81 | CPU ×4 | 51.38 | 48.96 |
| B map, 9×9 | 513 | 81 | CUDA | 7.29 | 6.73 |

CPU ×4 uses four solver processes. The parent analyzes each trajectory in turn. Compare backends within a row group at the same input and batch size. Initial loading times vary across machines.

<!-- close -->

| Point | $X$ | $\Delta_c$ | $s$ | $\Delta_p$ | Intracavity share | External efficiency | Pump transmission |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 2.52 | 2.24 | 0 | 2.24 | 5.66% | 8.25% | 91.75% |
| B | 0.32 | 5.32 | −5 | 0.32 | 28.46% | 80.69% | 19.31% |
| B, shift removed | 0.32 | 5.32 | 0 | 5.32 | ≈0 | ≈0 | ≈100% |
| B, nearby | 0.32 | 5.32 | −4.9 | 0.42 | 28.42% | 79.38% | 20.62% |
| B, nearby | 0.32 | 5.32 | −5.1 | 0.22 | 28.45% | 81.35% | 18.65% |

The table uses final frames from double-precision CPU runs with 513 modes, a 1029-point de-aliased FFT, a separated pump mode and RK4 steps of 0.005 up to $T=60$. Frames are stored every 0.1. A check of B with 769 modes at a common stable step gives about 80.68%, a difference of about 0.005 percentage points. The full-trajectory field discrepancy between 513 modes and the wider window exceeds $10^{-6}$ despite the small change in efficiency.

Read down the table at the fixed B settings. Removing the shift lets the sidebands decay and almost all the incident power emerges at the pump. Restoring $s=-5$ increases the final external efficiency by about 80.69 percentage points. Convert back to watts with the inferred input powers. The new lines at A carry about $9.644\times0.08253\simeq0.796$ mW, those at B about $1.225\times0.8069\simeq0.988$ mW. The two comb powers are comparable while B uses much less input. An efficiency ratio alone would hide that difference.

If the control still reads close to 80%, first check that $\Delta_p$ has reached 5.32 and which launch, A or B, is selected. Lowering $\Delta_c$ to preserve the original $\Delta_p$ would also alter the mismatches of the nonpump lines.

<!-- open:How do we prepare the same launch? -->


Use the lower CW branch plus a periodic bright pulse as in [E05](#E05). For A use its own drive and detuning. Substituting $X=0.32$ and $\Delta_c=5.32$ directly into the unshifted bright-pulse ansatz for B makes the phase cosine $\sqrt{8\Delta_c/(\pi^2 X)}$ exceed 1. No real phase exists in that approximation, so it cannot supply B’s launch directly.

Use auxiliary intensity $X_{\rm aux}=5.32$ and detuning 5.32 to construct coefficients $v_\mu$. Let $\rho_{\rm L}$ be the smallest positive root of $\rho[1+(5.32-\rho)^2]=X_{\rm aux}$ and set $\varphi=\arccos\sqrt{8\Delta_c/(\pi^2 X_{\rm aux})}$. Centre the pulse at the periodic seam and add the Fourier coefficients of the lower branch and the periodic hyperbolic secant.

$$
v_\mu=\delta_{\mu0}\frac{\sqrt{X_{\rm aux}}}{1+i(5.32-\rho_{\rm L})}
+e^{i\varphi}\sqrt{\frac{b}{2}}\,
\operatorname{sech}\!\left(\frac{\pi|\mu|}{2}\sqrt{\frac{b}{\Delta_c}}\right).
$$

At reference shift $s_{\rm ref}=-5$, the pump equation acquires $-i\,s_{\rm ref}v_0$. A temporary complex drive $F_{\rm aux}=\sqrt{X_{\rm aux}}+i s_{\rm ref}v_0$ cancels this term at the seed. Multiply field and drive together by $e^{-i\arg F_{\rm aux}}$. Intensities are unchanged and the drive points along the positive real axis. Keep the rotated seed

$$
u_\mu(0)=v_\mu\exp\!\left[-i\arg\left(\sqrt{X_{\rm aux}}+i s_{\rm ref}v_0\right)\right],
\qquad s_{\rm ref}=-5.
$$

Substitution gives $\rho_{\rm L}\simeq0.19513$, $v_0\simeq0.11160-0.42050i$ and auxiliary drive angle about −1.2203 rad. Use only its phase. The auxiliary power $|F_{\rm aux}|^2\simeq0.3530$ differs from the actual $X=0.32$. Integrate with the tabulated drive and leave the compensation fixed. Both neighbours and the zero-shift control retain the reference rotation. Recomputing the angle for each $s$ would change the launch. This preparation is a choice for the exercise. Accessing the same basin under continuous pumping in a device is a separate question.

<!-- close -->

### Sweep the shift to test how far the local trend extends

Run the [B shift script](#script-E11-study-shift) and compare −5.1, −5, −4.9 and zero. With `--full` there are 21 points from −5.5 to −4.5 at intervals of 0.05, plus a separate zero-shift control. Check $\Delta_p$ in `delta_p` and compare the `external` efficiencies.

The offline comparison uses the interactive figure in the next section. Start with the B shift sweep. Check −5.1, −5 and −4.9 against the table and then select the zero-shift control. Zero lies outside the plotted range and is shown separately from the curve. Clear the checkbox and try more negative $s$. Among the 22 computed points, 15 single-peak candidates lie on the sampled grid from −5.40 to −4.70. The other 7 reached CW.

At $s=-5.15$ the sweep reaches its highest efficiency among single-peak candidates, about 81.41%. Moving farther to −5.40 lowers it to 77.37%. No appreciable comb remains at −5.50. Here the shift varies. Figure 2(c) in the paper fixes the shift magnitude at 5 and varies drive and detuning. The two maxima answer different questions.

## E11.4 Compare two local efficiency maps, distinguishing round-trip and mean-field models and testing convergence of readings and field histories

### Read the axes before the colours

The [map A script](#script-E11-study-map-a) and [map B script](#script-E11-study-map-b) each use 3 × 3 points. Add `--full` to recompute the 9 × 9 grids discussed below. The horizontal axis $\Delta_c$ spans 0.2 either side of centre in steps of 0.05. The vertical axis $X$ varies by 10% each way in steps of 2.5% of the central value. Map A holds $s=0$ and map B $s=-5$. Every point starts independently from the launch at its group centre. Do not carry one cell’s final state into the next.

<!-- routes:E11.4 -->

Select either local map below. Click a cell or navigate with the arrow keys to read its coordinates, state, peak-to-mean ratio and three power fractions. Shading encodes final external efficiency. Dots mark unsettled cases. Colour saturates at 100%, while the numerical readout retains transients above the input.

<!-- lab:efficiency -->

### Check storage first

Choose $\Delta_c=2.14$, $X=2.331$ on map A. From the lower left, move two cells right and one up. Final external efficiency is about 105.58%, pump transmission about 1.00% and the storage term about −6.58%. Divide each by 100 and substitute into the ideal single-bus balance above.

$$
1-1.0558-0.0100=-0.0658\simeq\frac{2}{X}\frac{dU}{dT}.
$$

The negative derivative means that energy stored earlier in the cavity is feeding the output. The program computes the derivative independently from each complex field and its slow derivative using $dU/dT=2\operatorname{Re}\sum_\mu u_\mu^*du_\mu/dT$. Subtracting the storage term from the input minus output gives the balance residual in the figure.

Pass `pycme.shift.helgason('A', delta=2.14, x=2.331, modes=1025, step=0.00125, finish=120, samples=1201).as_path()` to `Simulation` and request `trajectory`. At $T=120$ the final external efficiency drops to about 99.65% and the state remains unsettled. Three cells on map A exceed 100% at the original endpoint. None qualifies for a ranking of stationary single-soliton efficiencies.

### Check the state and how it was reached

Start with the tail from $T=30$ to 60 at each point. The program first separates cases with a detected persistent period. For the remaining points, a range of total intensity divided by its mean above 0.001, or a final ideal-port imbalance $|1-\eta_{\rm ext}-T_{\rm pump}|$ above $10^{-4}$, marks an unsettled run. Of the points that pass, a comb fraction at most $10^{-8}$ indicates a CW candidate. Otherwise check the peak count. One peak suggests a single pulse, without proving long-term stability.

The earlier 9 × 9 grids yielded 43 and 65 single-pulse candidates on maps A and B. Map A also had 38 unsettled cells, B had 14 CW and two unsettled cells. Rebuild individual points from `inputs` in the CSV and check pulse count, total intensity and peak-to-mean ratio over time. For example, hold $X=0.296$ on map B and move along the horizontal axis from $\Delta_c=5.17$ to 5.22. The first is CW. The next is a single-peak candidate at about 76.06% external efficiency. At 5.37 the efficiency is about 78.57%, yet the state is unsettled. Ranking cells by colour would include cases like this.

Why not overlay these local maps directly on Fig. 2 of the paper? Check three differences against the published [Methods](https://research.chalmers.se/publication/537297/file/537297_Fulltext.pdf#page=11). [@case-helgason2023]

| Comparison | Published Fig. 2 | Local maps |
|---|---|---|
| One round trip | Ikeda map with bus coupling, propagation over the full ring and a pump-only phase | First-order expansion for small changes per trip and continuous slow evolution |
| Finding the single-soliton region | Follow a prepared single soliton by gradually changing detuning and power on a grid spaced by 0.04. Test modulational instability separately from noisy CW | Launch every cell independently from the same group preparation |
| Observation | Evolve up to 80000 trips and record another 10000 to examine mean cavity power and peak count | End at $T=60$, about 19108 trips. Use the tail and selected frame |

Check the last row with $T=\kappa t/2$. After $n$ turns we have $t=nt_R$, hence $T=n\ell$ and $60/0.00314\simeq19108$. This tests whether the high-efficiency mechanism appears in the mean-field approximation. Mean-field results, round-trip results and measurements in coupled rings need not agree point by point.

### Check the observation window

Extend all 40 unsettled points to $T=120$. All 38 points on map A remain unsettled. The two on map B become single-peak candidates. Some map A runs are sensitive to rounding. Average the external efficiency over the last 30 time units at 1025 modes and step 0.00125. Among those 38 points and the center of map A the largest CPU–GPU difference is about 0.000184 percentage points, yet 28 field histories differ by more than $10^{-6}$. This average addresses only a port-power question.

After extension, the stability check spans $T=60$ to 120. Average power uses just $T=90$ to 120. Write this last interval as $[T_1,T_2]$ and use angle brackets for its integral divided by its length. Integrate the balance term by term. The mean of the constant 1 is still 1 and the integral of the derivative depends only on stored energy at the endpoints.

$$
1-\langle\eta_{\rm ext}\rangle-\langle T_{\rm pump}\rangle
=\frac{2[U(T_2)-U(T_1)]}{X(T_2-T_1)}.
$$

Different endpoint energies still require a correction after averaging. Rapid excursions about a mean can cancel in an average of port power readings while the complex field histories remain different.

### Test scalar readings and complex trajectories separately

Let $u_j$ and $u'_j$ be complex mode vectors at the same saved time. Compare the common modes at shared times, using the finer solution as reference. Use CPU as the reference across backends. Apply neither a pulse translation nor a global phase correction.

$$
e_{\max}=\max_j\frac{\|u_j-u'_j\|_2}{\|u'_j\|_2}.
$$

Changing both the window and step from 513 modes at 0.005 to 1025 modes at 0.00125 gives $e_{\max}$ above $10^{-6}$ at all five teaching points. That comparison combines two changes. Isolate B at a common step of 0.0025. Widening from 513 to 769 modes gives $e_{\max}\simeq4.23\times10^{-4}$ while efficiency changes by only about 0.005 percentage points.

Run `python -m pycme example E11-b-v1 b.json --refined` to create a finer B project. Use the other preset IDs and fresh file names for A and the three controls. B gives 80.68046% external efficiency. Its maximum relative field differences are about $5.09\times10^{-9}$ when halving the step at 1025 modes and $1.77\times10^{-8}$ when widening to 1281 modes at step 0.00125.

Here the half-step check goes from 0.00125 to 0.000625. The other four representative points also stay below $10^{-6}$ in both independent refinements. The result supports the refined settings at those five points only. Some extended runs on map A still fail the field-history test, so the centre cannot certify every cell.

**Try next.** Locate neighbouring high-efficiency and continuous-wave points on map B. Keep the launch fixed, refine the shift interval, then double the observation time. How precisely can you locate the boundary? To predict absolute efficiency in a device, how would you include intrinsic loss consistently in the evolution and at the port?

### What the comparison establishes

With the B launch, reference detuning and drive fixed, the comb output is negligible without the shift. At $s=-5$ the final external efficiency is about 80.69% and refines to about 80.68%. The shifted resonance brings the pump near the laser while the other comb lines retain large red detuning. The neighbours and full sweep show that shifting farther eventually loses the bright pulse. This tests persistence for a prepared launch. Access to that state in a device and the effect of extra losses require separate checks.

Continue to Chapter 30. Is a static shift sufficient if the auxiliary ring stores, dissipates or exchanges light? Use the degrees of freedom left out here to identify observations beyond the present equations.
