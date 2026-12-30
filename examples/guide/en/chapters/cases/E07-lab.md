## E07.3 Compare onset, principal spacing and final dip count, then remove the shifts

### Check onset, then periodicity around the ring

**Predict first.** For comparable weak perturbations, which path should show sidebands first? This ordering alone cannot predict the dip count. Growth of the first pair alters the pump, and the other lines it generates evolve over two or three intervals.

<!-- routes:E07.3 -->

Add one random perturbation to the complex CW solution. Interpret approximately 1 pW per mode as a mean circulating modal power at a reference photon energy, giving complex RMS amplitude $\sqrt{10^{-12}t_R/(\hbar\omega_{\rm ref})}$. Draw PCG64 noise from the center outward on modes −64 to 64 including zero. No noise is injected during propagation. This replay uses selected frames from seed 42, 129 modes, a 264-point de-aliased FFT, double-precision RK4 with 2 ps steps and outputs every 0.2 ns.

The 1 pW choice specifies how we interpret the paper’s noise estimate. Circulating power times $t_R$ gives modal energy. Divide by the reference photon energy for the mean photon number and take its square root for the RMS complex amplitude added to $a_\mu$. Each path uses its own first-segment CW solution. At each switch the next segment inherits the full complex field.

Hold slow time fixed in the replay. Read the active row of the schedule, then match the lines indexed from the pump to the full-turn waveform at that instant. Advance the frame to progress in slow time. Compare the original, delayed and unshifted-from-start runs in the replay. The precise threshold times below use the complete saved series.

<!-- lab:darkShift -->

1. Under “Examples → E07”, open the 2 FSR preset with an unshifted pump and press `F5`. Inspect 170, 190, 200 and 280 ns. In this preset, 200 ns is frame 1001. Zoom into the spectrum around the pump, then check for two dips half a round trip apart. Combining both tests helps when weak lines are hard to resolve.
2. Open the 1 FSR bare-pump preset. Inspect 35, 45, 75, 105 and 160 ns. In the original preset, frames 226 and 526 correspond to 45 and 105 ns. Pause at frame 526 and check the slow time of 0.105 µs and detuning of about 601.57 MHz. Switch the fast-time axis to ps. Half a turn spans 2.16 ps. Duplicate the tab and change 0.105 µs to 0.120 µs in the last row. This marks the copy as an exploration. Run again and compare frames 60 ns after each switch, at 165 and 180 ns. The field is continuous at a switch. Frequency readouts use the new row. Restoring the preset affects only the current tab.
3. Open the 1 FSR shifted-pump preset separately. Check for an initial effective detuning of 442.10 MHz and a final value near 681.57 MHz. If the first value is 312.10 MHz, check the reference. Compare the final frame with the bare-pump case. Can the same principal spacing accompany different dip widths?
4. Return to the interactive 1 FSR bare-pump case. Select both controls without shifts from the start. First preserve the laser trajectory, then the effective detuning. Both controls keep the actual initial field, which may no longer be stationary under the new settings. Early transients alone cannot establish sustained excitation.

The plot in this chapter sets the strongest line in each frame to 0 dB and clips the display at −140 dB. Choose “dB · peak” on the desktop to match the reference. The −140 dB floor is a display limit only. The **φ** threshold controls phase markers only. The current spectrum CSV retains the raw phase in radians for every mode.

### Record three distinct observations

**Onset.** Find the first saved frame in which any nonpump mode satisfies $|u_\mu|\ge0.001$ and record every index meeting the threshold in that frame. The test uses individual **field amplitudes**. It need not wait for both partners. For seed 42 the crossings happened in pairs on all three paths. For the bare-pump path, sampling every 0.2 ns gave 9.4 ns. A previous run with outputs every 0.1 ns already detected the crossing at 9.3 ns. Output cadence limits timing precision.

**Principal spectral spacing.** Use the **strongest nonpump line** as 0 dB and repeat at −25, −30 and −35 dB. Leave the spacing undecided if the nonpump power fraction is at most $10^{-8}$. Try 1 FSR if any principal line has odd index, otherwise 2 FSR. Require at least three consecutive mirror pairs at the proposed spacing. A lone pair far from the pump is insufficient.

**Dips over one turn.** As in [E06](#E06), use the mean of the 2% and 98% intensity quantiles as the mid-level. Measure from a falling crossing to the next rising one on the periodic grid with linear interpolation. Divide the width by one turn for the fraction in the table. With only even modes, every Fourier factor acquires $e^{i\mu\pi}=1$ over half a turn. This motivates measuring odd-mode power as well. Two dips alone cannot establish half-turn repetition.

| Seed 42 | First time and indices at amplitude 0.001 | Mean width per dip, fraction of one turn in the final tail | Odd fraction of final comb power |
|---|---|---:|---:|
| 2 FSR | 45.4 ns, ±2 | 16.64% (two dips) | Below 0.001% |
| 1 FSR, bare pump | 9.4 ns, ±1 | 17.81% | 69.77% |
| 1 FSR, shifted pump | 6.2 ns, ±1 | 29.34% | 78.43% |

**Level of evidence.** Initial gain is a quantitative check. Final spacing and dip count in Fig. 5 are reproduced qualitatively. Each of the three paths yielded its expected spacing in 8/8 trials for seeds 42–49. None of the matched no-shift controls crossed the onset threshold. Halving the step or expanding to 257 modes at fixed noise bandwidth preserved the spacing. All 8 delayed runs retained 1 FSR. These paired checks assess robustness. They do not estimate experimental success probabilities. Check persistence separately near 75 ns. A snapshot cannot establish reproduction of the reported breathing state.

Multiply the single-dip fraction by $t_R$. At 2 FSR the width is about $0.1664\times4.32=0.719$ ps with centres separated by 2.16 ps. The two 1 FSR paths have one dip each, about 0.769 and 1.268 ps wide. Final spacing alone cannot identify the detuning reference. If both 1 FSR results look identical, display a full turn on each horizontal axis and verify the effective detunings.

### Test onset and persistence separately

**When does growth become visible?** For seeds 42–49 the 1 FSR path referenced to the bare pump crossed the threshold at 8.6–10.4 ns. Referencing the shifted pump moved the crossing to 5.6–6.8 ns. The 2 FSR sidebands crossed at 37.2–46.2 ns. The order agrees with the gains. The initial projection onto the growing eigenmode also affects the crossing time.

**Breathing or decay?** The second half of 45–105 ns was inconclusive for the bare reference. In a separate run, holding stage two until 225 ns sustained oscillations of nonpump power and dip width with an 8.6 ns period (seed 42). The shifted-reference case settled. This extended control leaves the original schedule unchanged.

Keep the prolonged middle stage separate from the 120 ns switch above. At 60 ns after the respective switches, seed 42 gave widths of 0.178113 and 0.178107 turns for the original and delayed schedules. This tests only whether similar dips formed after the later switch.

**Remove the shifts after formation.** Continue each Fig. 5 endpoint for 100 ns. Keeping the shifts preserved all three spacings. Removing them left two dips at 2 FSR, but both 1 FSR cases returned to a uniform field at fixed laser frequency or fixed effective detuning. The same eight seeds agreed at 129 modes with 2 ps steps, 129 modes with 1 ps steps and 257 modes with 1 ps steps. Reusing seeds across grids does not create additional independent trials.

**What remains to check?** At 2 FSR the pump resonance never moved, so preserving the laser and preserving effective detuning give the same control. Spacing and dip count survived a wider window, while the evolving complex field was more sensitive. For the same eight seeds, fixing the step at 2 ps and the noise band while going from 129 to 257 modes gave a maximum relative field norm difference of $3.84\times10^{-5}$ over time in the shared band. This exceeds $10^{-6}$ and precludes a claim of full-field agreement at that level.

## E07.4 Separate the two rings in the main text and Fig. S10, test initial-state sensitivity and extend the observation window

### Why can the same program give different outcomes?

The Fig. 5 controls branch from a field with established dips. Supplementary Section 5 (pp. 10–11), Fig. S10 asks a harder question. While the spectrum is still evolving, remove the shifts on two distant modes and simultaneously increase detuning. Can a dip survive? The authors show the slow evolution in Fig. S10a and selected spectra and waveforms in b,c. They report a simulated steady dark pulse about 1.1 ps wide. We test how readily that outcome can be recovered with the available information. [@sol-xue-dark]

[Supplementary Fig. S10](https://arxiv.org/pdf/1404.2865#page=29) uses a different ring, the device in Fig. 1a. For this **exploratory control** use 231.3 GHz, normal dispersion of 190.7 ps²/km, [field loss 0.0033978 and power coupling 0.0053613](https://arxiv.org/pdf/1404.2865#page=24). Estimate the nonlinear coefficient from the nominal cross section, with a 0.3 W pump. Apply an additional phase of −0.815 rad per trip to modes −54 and −55. At 60 ns remove it and raise the detuning from 0.030 to 0.0375 rad per trip. Keep the noise band used above.

Recalculate with this device’s parameters. The nonlinear coefficient estimate uses 1549.3 nm and a geometric cross section of $2\,\mu{\rm m}\times550\,{\rm nm}$. The actual effective mode area remains uncertain. Invert the relation between phase per trip $\Delta\phi$ and resonance shift to get

$$
b=-\frac{\Delta\phi}{2\pi t_R}=
\frac{0.815}{2\pi}\,231.3\,{\rm GHz}\simeq+30.0\,{\rm GHz}.
$$

Interpreting −0.815 directly as MHz would give both the wrong sign and the wrong scale. Start from the high-intensity CW with a single noise draw. Continue from the switch at 60 ns to 160 ns. Examine the trajectories over 20–60 ns, then check the endpoint after waiting a further 100 ns.

For seed 42, 129 modes and 1 ps steps, measure relative field distance without phase or position alignment. In the last column, advance the real part of the initial pump amplitude by one floating-point interval.

Write $a_\mu$ for the reference amplitudes at a frame and $\tilde a_\mu$ for the comparison. Use the CPU trajectory for the first denominator and the unperturbed GPU trajectory for the second. Full-field agreement requires the following quantity to stay at or below $10^{-6}$ in every saved frame.

$$
e(t)=\frac{\sqrt{\sum_\mu|\tilde a_\mu(t)-a_\mu(t)|^2}}
          {\sqrt{\sum_\mu|a_\mu(t)|^2}} .
$$

| Time | CPU versus GPU | Perturbed initial field on the same GPU |
|---|---:|---:|
| 0 ns | 0 | 8.03 × 10⁻¹⁷ |
| 20 ns | 9.81 × 10⁻⁸ | 1.80 × 10⁻⁸ |
| 40 ns | 0.860 | 0.116 |
| 60 ns | 1.10 | 0.910 |
| 160 ns | 2.03 × 10⁻¹³ | 2.05 × 10⁻¹³ |

All three runs ended on uniform fields despite failing the full-field comparison. With seed 43, the CPU returned to a uniform field while the GPU retained one stationary dip. Nonlinear amplification can separate trajectories even on one device. This does not prove chaos or exclude step and window effects. Event probabilities require independent samples and convergence checks.

**Further exploration.** At 60 ns, branch into four runs. Remove the shifts, raise detuning, do both or do neither. Which change suppresses sidebands? Also start a run without shifts.

Run `python -m examples.guide.data.s10 --seed 42 --compare-cuda` from the source tree. Omit `--compare-cuda` for a CPU perturbation test. Add `--branches` for all five controls.

**How to read the branches.** In the earlier GPU runs with 129 modes, a 1 ps step and seeds 42–49, removing only the shifts led all eight runs back to CW. Increasing only the detuning gave three CW and five undecided runs. Changing both gave six CW and two candidates for steady dark pulses. Leaving both unchanged gave eight undecided runs, and starting with no shifts gave eight CW runs. Halving the step or expanding the mode window changed some classifications. Verify that the branches share the same 60 ns field before counting surviving dips. Undecided trajectories need longer observation or further diagnostics.

### What the experiment establishes

A continuous pump supplies a uniform background. Local shifts change the mean mismatch of mirror sidebands and allow a particular pair in the noise to grow first. For the Fig. 5 ring, pumping mode 1 first produced relative modes ±1 and eventually one dip per turn. Pumping mode 0 first produced ±2 and finally two dips half a turn apart. Their different responses to removing the shifts separate initiation from persistence. Sensitivity to the initial state in the other ring prevents us from treating the single Fig. S10 trajectory as a reproducible outcome.

Continue to Chapter 29. Once you can count the dips, separate the pump from the new lines to find how much comb power a chosen port delivers per incident watt.
