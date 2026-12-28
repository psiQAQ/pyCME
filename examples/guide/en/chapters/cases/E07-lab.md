## Check onset, then check periodicity around the ring

Add one random perturbation to the complex CW solution. Interpret approximately 1 pW per mode as a mean circulating modal power at a reference photon energy, giving complex RMS amplitude $\sqrt{10^{-12}t_R/(\hbar\omega_{\rm ref})}$. Draw PCG64 noise from the center outward on modes −64 to 64 including zero. No noise is injected during propagation. This replay uses selected frames from seed 42, 129 modes, a 264-point de-aliased FFT, double-precision RK4 with 2 ps steps and outputs every 0.2 ns.

<!-- lab:darkShift -->

1. Under “Examples → E07”, open the 2 FSR preset with an unshifted pump and press `F5`. Inspect 170, 190, 200 and 280 ns. In this preset, 200 ns is frame 1001. Zoom into the spectrum around the pump, then check for two dips half a round trip apart. Combining both tests helps when weak lines are hard to resolve.
2. Open the 1 FSR bare-pump preset. Inspect 35, 45, 75, 105 and 160 ns. In the original preset, frames 226 and 526 correspond to 45 and 105 ns. Pause at frame 526 and check the slow time of 0.105 µs and detuning of about 601.57 MHz. Switch the fast-time axis to ps. Half a turn spans 2.16 ps. Duplicate the tab and change 0.105 µs to 0.120 µs in the last row. This marks the copy as an exploration. Run again and compare frames 60 ns after each switch, at 165 and 180 ns. The field is continuous at a switch. Frequency readouts use the new row. Restoring the preset affects only the current tab.
3. In the interactive figure in this chapter, select the data with all shifts removed. First preserve the laser trajectory, then the effective detuning. Both controls keep the actual initial field, which may no longer be stationary under the new settings. Early transients alone cannot establish sustained excitation.

The plot in this chapter sets the strongest line in each frame to 0 dB and clips the display at −140 dB. Choose “dB · peak” on the desktop to match the reference. The **φ** threshold controls phase markers only. The current spectrum CSV retains the raw phase in radians for every mode.

Spacing detection references the **strongest nonpump line**, requires at least three consecutive mirror pairs and checks −25, −30 and −35 dB. No spacing is assigned below a comb fraction of $10^{-8}$. With only even modes, every Fourier factor acquires $e^{i\mu\pi}=1$ over half a turn. This motivates measuring odd-mode power as well. Two dips alone cannot establish half-turn repetition.

| Seed 42 | Modes first crossing amplitude 0.001 | Mean width per dip, fraction of one turn in the final tail | Odd fraction of final comb power |
|---|---|---:|---:|
| 2 FSR | ±2 | 16.64% (two dips) | Below 0.001% |
| 1 FSR, bare pump | ±1 | 17.81% | 69.77% |
| 1 FSR, shifted pump | ±1 | 29.34% | 78.43% |

**Level of evidence.** Initial gain is a quantitative check. Final spacing and dip count in Fig. 5 are reproduced qualitatively. Each of the three paths yielded its expected spacing in 8/8 trials for seeds 42–49. None of the matched no-shift controls crossed the onset threshold. Halving the step or expanding to 257 modes at fixed noise bandwidth preserved the spacing. All eight delayed runs retained 1 FSR. These paired checks assess robustness. They do not estimate experimental success probabilities. Check persistence separately near 75 ns. A snapshot cannot establish reproduction of the reported breathing state.

## Testing onset and persistence separately

**When does growth become visible?** For seeds 42–49 the 1 FSR path referenced to the bare pump crossed the threshold at 8.6–10.4 ns. Referencing the shifted pump moved the crossing to 5.6–6.8 ns. The 2 FSR sidebands crossed at 37.2–46.2 ns. The order agrees with the gains. The initial projection onto the growing eigenmode also affects the crossing time.

**Breathing or decay?** The second half of 45–105 ns was inconclusive for the bare reference. In a separate run, holding stage two until 225 ns sustained oscillations of nonpump power and dip width with an 8.6 ns period (seed 42). The shifted-reference case settled.

**Remove the shifts after formation.** Continue each Fig. 5 endpoint for 100 ns. Keeping the shifts preserved all three spacings. Removing them left two dips at 2 FSR, but both 1 FSR cases returned to a uniform field at fixed laser frequency or fixed effective detuning. The same eight seeds agreed at 129 modes (2 and 1 ps) and 257 modes (1 ps).

## Why can the same program give different outcomes?

[Supplementary Fig. S10](https://arxiv.org/pdf/1404.2865#page=29) uses a different ring, the device in Fig. 1a. For this **exploratory control** use 231.3 GHz, normal dispersion of 190.7 ps²/km, [field loss 0.0033978 and power coupling 0.0053613](https://arxiv.org/pdf/1404.2865#page=24). Estimate the nonlinear coefficient from the nominal cross section, with a 0.3 W pump. Apply an additional phase of −0.815 rad per trip to modes −54 and −55. At 60 ns remove it and raise the detuning from 0.030 to 0.0375 rad per trip. Keep the noise band used above.

For seed 42, 129 modes and 1 ps steps, measure relative field distance without phase or position alignment. In the last column, advance the real part of the initial pump amplitude by one floating-point interval.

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
