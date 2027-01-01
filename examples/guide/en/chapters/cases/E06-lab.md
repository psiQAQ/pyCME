### Preparing a dark interval in pyCME

Write $w$ for the normalized initial width and $p=w/W$ for the fraction of one turn on the lower branch. Place the lower state inside $[-w/2,w/2]$ and the upper state outside. This is a uniform upper state plus a rectangle of height $U_l-U_h$. Index modes by $\mu$ relative to the pump and expand in $e^{2\pi i\mu\tau/W}$. Multiply by the conjugate basis and average over one period. The uniform term contributes only at $\mu=0$, giving $U_h\delta_{\mu0}$.

For $\mu\ne0$, the rectangular correction requires integration only over the dip. Evaluate at both ends and combine the exponentials into a sine.

$$
\begin{aligned}
\frac1W\int_{-w/2}^{w/2} e^{-2\pi i\mu\tau/W}\,d\tau
&=\frac{e^{i\pi\mu p}-e^{-i\pi\mu p}}{2\pi i\mu}\\
&=\frac{\sin(\pi\mu p)}{\pi\mu}
=p\,\mathrm{sinc}(\mu p).
\end{aligned}
$$

At $\mu=0$ the integrand is 1, so division by the period gives $p$, in agreement with the limiting sine ratio.

$$
u_\mu(0)=U_h\delta_{\mu0}+(U_l-U_h)p\,\mathrm{sinc}(\mu p),\qquad
\mathrm{sinc}(x)=\frac{\sin(\pi x)}{\pi x},\quad \mathrm{sinc}(0)=1 .
$$

The zero mode is the weighted average of the two complex plateaus. Common modal coefficients can be preserved when the window changes. Finite bandwidth still produces ringing near each edge. Fig. S11 leaves the period, mode window and step insufficiently specified to reconstruct a unique discrete initial field. This example uses $W=32$, 129 modes, a 264-point de-aliased FFT, and double-precision RK4 with step 0.0025 through $T=80$. Frames are saved every 0.1 without random noise.

Try width 6, for which $p=6/32=0.1875$. Find $u_0=(1-p)U_h+pU_l$ first, then use the sine factors for the first two sideband pairs. The complex values below check amplitude and phase together. Centring the rectangle gives $u_{-\mu}=u_\mu$. The two coefficients need not be conjugates.

| Initial width | $u_0$ | $u_{\pm1}$ | $u_{\pm2}$ | Each first sideband relative to the pump |
|---:|---:|---:|---:|---:|
| 6 | $1.75436+0.66865i$ | $-0.35801-0.25805i$ | $-0.29767-0.21456i$ | −12.576 dB |
| 4 | $1.88089+0.75985i$ | $-0.24660-0.17775i$ | $-0.22783-0.16422i$ | −16.487 dB |
| 2 | $2.00742+0.85105i$ | $-0.12572-0.09062i$ | $-0.12330-0.08888i$ | −22.966 dB |

The last column uses $10\log_{10}(|u_1|^2/|u_0|^2)$. Select the original preset, $T=0$ and the spectrum relative to the pump below. If the same width gives a different result, check the period and mode window at the top of the figure. A different duty cycle changes the initial sidebands.

## E06.2 Compare widths 6, 4 and 2 over one observation window using dip width and nonpump power

<!-- routes:E06.2 -->

Switch initial width in the figure and leave all three runs unperturbed. The upper plot shows one turn at the selected instant and the lower plot follows slow time. Intensity is $I=|\psi|^2$. Compare nonpump power using the normalized intracavity quantity $I_c=\sum_{\mu\ne0}|u_\mu|^2$. It vanishes for a uniform CW field and can vary as a single dark pulse breathes.

<!-- lab:darkFront -->

1. In “Examples → E06”, choose the original width 6 preset for front locking and press `F5`. Inspect the fast-time profile and intracavity comb intensity. The desktop readout gives the normalized fast-time width $w$ for a single resolved dip. Estimate when the two fronts stop approaching. Switch the offline plot above to the field modulus used in the paper. The dashed level always corresponds to the **intensity** midpoint.
2. Try widths 4 and 2. Gaps in the total-width trace indicate that no finite dip was resolved. Compare the minimum and comb intensity to distinguish small ripples, sustained breathing and a return to CW.
### Reading the three runs by the same criteria

For each frame take the 2nd and 98th percentiles of the 4096 intensities around the ring as estimates of $I_l,I_h$. Use their midpoint $I_m=(I_l+I_h)/2$. For a crossing between samples $I_j,I_{j+1}$, linear interpolation gives the fractional index $j+(I_m-I_j)/(I_{j+1}-I_j)$. Let $a,b$ be the falling and rising crossings. The dip width is $W[(b-a)\bmod4096]/4096$. The remainder keeps the measured arc on the dark side even across the seam.

Figure S11 plots field magnitude. In that view measure width at $\sqrt{I_m}$. The arithmetic mean of the two plateau magnitudes will generally differ. Use the same interval $40\le T\le80$ for all three undisturbed runs and average $I_c$ over its frames.

| Initial width | In Fig. S11 | Tail of the original preset | Mean width | Mean nonpump intensity |
|---:|---|---|---:|---:|
| 6 | Stationary dark pulse | One dip, stationary candidate | 5.873 | 1.204 |
| 4 | Stationary pulse of a different width | Breathing candidate, period about 3.6 | 3.236 | 0.815 |
| 2 | Breathing | CW | No finite dip | About $1.94\times10^{-36}$ |

For width 2 the residual signal lies below the plot precision. Leave the width empty if no finite dip exists. For a stationary candidate require constant dip count, peak-to-peak variations of widths and nonpump intensity within 1% of their means, and a minimum varying by at most 1% of the plateau contrast. A breathing candidate needs at least three cycles in nonpump intensity corroborated by the width or minimum, allowing a resolved second harmonic. Inspect three subwindows and use denser sampling and longer runs to check for decay. Profiles show selected frames. Measurements use the full data.

## E06.3 From a common history, increase only detuning or reduce only the pump amplitude and separate the published test from its extension

In Fig. S11(g,h) a starting width of 2 produces breathing, which the authors then suppress in two different ways. Testing that claim requires breathing before the intervention. Check the starting state before comparing the outcomes.

<!-- routes:E06.3 -->

Open each intervention for width 2. Both share their evolution before the switch with the unchanged control. At $T=33$ one raises only detuning to 5.5. The other lowers only the field drive to 2.45, giving $X=6.0025$. Repeat with the two teaching controls at width 4.

Stop each run at frame 331. Check the side-mode intensity and total width at $T=33$. The field carries through the switch. The last RK4 stage of the step already reads the new value, so the runs agree through frame 330 but small differences can appear at 331. The original width-2 runs are already uniform. All three width-4 paths have width about 3.698 and side intensity around 0.945. Check each arrival rule in **Edit nodes** and compare the [longer evolution](#script-E06-profiles).

Average the intervention runs over the latter half of the final segment, $56.5\le T\le80$. Both original width 2 runs remain CW, so they cannot demonstrate suppression of breathing. For a teaching extension apply the changes to the breathing width 4 case. Increasing only detuning gives mean width 2.820 and nonpump intensity 0.761. Reducing only the drive gives 2.993 and 0.719. Both are stationary candidates, but their final controls differ. To test for multiple widths at a common drive, hold the controls fixed throughout.

## E06.4 Recheck the axis, period and dispersion coefficient in the supplement, then isolate coordinate, preparation, step and truncation effects

<!-- routes:E06.4 -->

### Could the fast-time scale of Fig. S11 explain the mismatch?

A dip measured with two different time units has two different numerical widths. The normal-dispersion term in [Supplementary Eqs. (S2) and (S4)](https://arxiv.org/pdf/1404.2865#page=19) is $-i\partial_\tau^2\psi$. Let $y=\tau/\sqrt{2}$, giving $\partial_\tau=(1/\sqrt{2})\partial_y$. Differentiating again introduces the factor twice. Write $c$ for the magnitude of the second-derivative coefficient and $W$ for the period in the current coordinate.

$$
-i\partial_\tau^2\psi=-\tfrac{i}{2}\partial_y^2\psi,\qquad d_2=-c\left(\frac{2\pi}{W}\right)^2 .
$$

Here $c$ denotes the magnitude of the dispersion coefficient in the chosen coordinate. Use $c=1$ in the original coordinate and $c=1/2$ in the alternative one. For example, [Chembo and Menyuk, Eq. (9)](https://publiweb.femto-st.fr/tntnet/entries/6143/documents/author/data#page=3) write the term in the angular coordinate as $-i(\beta/2)\partial_\theta^2$. Compare the definition of $\beta$ as well as the denominator.

**Changing units alone leaves the solution invariant.** To express the same solution first in $\tau$ and then in $y$, divide both the period and the initial width by $\sqrt{2}$. This preserves $d_2$. Now ask a different question. Which coordinate do the plotted numbers 6, 4, 2 and the apparent period of about $100/3$ represent? Holding those numbers and the duty cycle fixed while changing $c$ changes $d_2$ and preserves every complex initial mode.

Check width 6 by hand. Both matched and axis runs take $W=100/3$, so $p=0.18$ and each first sideband starts at −12.974 dB relative to the pump. Yet $c=1$ gives $d_2\simeq-0.035531$ and $c=1/2$ gives $d_2\simeq-0.017765$. A pure unit conversion of the first run would require period $(100/3)/\sqrt2$ and width $6/\sqrt2$. Substitution then recovers the first value of $d_2$.

Switch between **Matched** and **Axis** in the replay. Both use 257 modes, a 525-point de-aliased transform and a step of 0.00125. Compare the field modulus at $T=0$ and at the last frame. Run the five **Axis check** presets in Examples → E06 on the desktop. The readout gives the plotted width $\Delta y$. The fast-time axis shows $x=\theta/(2\pi)$. One turn spans $100/3$ on the plotted coordinate.

### Check the reference and width on the desktop

1. Under “Examples → E06”, choose “Axis check · initial width 6” and press `F5`. After the run, click “First frame” to inspect frame 1. With the fixed dB reference and raw phase, the pump mode $\mu=0$ should read about +5.555 dB and +0.05836 turns. The interactive spectrum in this chapter uses the pump reference. Choose “dB · pump” on the desktop to put the pump at 0 dB. The entire spectrum shifts and the phase markers stay in place. Then click **φ** and choose “Relative to cavity pump”. Now its phase reads 0. Set the threshold to `-40` dB, then restore all phases.
2. Open “Axis check · initial width 2” without intervention. After the run, enter `-20`, play backward and pause near frame 331. Focus the slider and step with the arrow keys. Check $T=33$ and $\alpha=5$. The minimum is about 1.450 and the dip spans about 0.07047 turns. The same two crossings give $\Delta y=(100/3)\Delta x\approx2.349$. This width belongs to a single frame. To test for breathing, resume playback and compare widths across the entire final window.

| Initial width and change | Matched equation, $c=1$ | Axis check, $c=1/2$ |
|---|---|---|
| 6, hold | Steady candidate | Steady candidate, mean width 6.159 |
| 4, hold | Breathing candidate | Steady candidate, mean width 4.181 |
| 2, hold | CW | Breathing candidate, period about 3.6 |
| 2, raise detuning | CW | Steady candidate, mean width 2.027 |
| 2, reduce drive | CW | Steady candidate, mean width 2.147 |

The axis check yields all five behaviors in the figure. Halving the step, widening to 513 modes, separately extending to $T=120$ and solving the LLE by split steps agreed on the classifications. In Python, run `from pycme.dark import fronts`. Then `fronts(4, period=100/3, modes=257, step=.00125)` gives the matched reference. Add `dispersion_scale=.5` for the axis check.

<!-- open:Check the horizontal scale against both the profile and the spectrum -->

Switch the upper plot from field modulus to **Pump-relative spectrum**. Move the frame slider and follow the comb intensity below. The plot covers $-60\leq\mu\leq60$, with the pump in each frame at 0 dB and a display floor of −160 dB.

Read the two crossings of $|\psi|=1.5$ on the black curves in [S11c and e](https://arxiv.org/pdf/1404.2865#page=31). This fixed amplitude is convenient for reading a plot. The table above uses the intensity midpoint. From each blue comb line in S11d and f, subtract its own pump line in dB. Compare the final frame at $T=80$ without fitting the axis or shifting the pulse. The spectral error is the root mean square of the dB differences over 60 lines on each side of the pump.

| Initial width | Plot spacing | Axis check spacing | Matched spectral error | Axis check error |
|---|---:|---:|---:|---:|
| 6 | About 5.83 | 5.83 | 16.8 dB | About 0.2 dB |
| 4 | About 3.85 | 3.85 | 19.6 dB | About 0.1 dB |

These readings used a 9720-pixel long edge for the supplementary PDF page. At 4860 pixels, the axis check gives about 0.23 and 0.28 dB. The matched width-4 solution oscillates, so the discrepancy depends on the frame. Digitization limits the precision of both comparisons. The ripples and spectra make the axis convention worth investigating. The authors’ actual code and grid remain unknown, and the discrepancies under the printed equation still stand.

<!-- close -->

### How many widths persist at fixed drive?

In the figure, compare width 6 with the three extra preparations. Keep $\alpha=5, S=2.55$ throughout. Inspect the initial field at $T=0$, then compare the late part of each width trace.

| Initial width | 6 | 8 | 10 | 12 |
|---|---:|---:|---:|---:|
| Mean width in the final window | 5.873 | 5.873 | 8.678 | 11.456 |

Widths 6 and 8 approach the same separation. Widths 10 and 12 reach two others. Halving the step, expanding to 257 modes and independently extending to $T=120$ preserve the three branches. The last digit can change when reconstructing on 8192 points instead of 4096. This shows coexistence without counting every possible solution. The extra preparations are teaching controls. The original Fig. S11 comparisons stand as recorded above.

In Python run `from pycme.dark import fronts`, then `fronts(10).save("width10.json")` to create a new project. Use **File → Open project** and press F5 to inspect the waveform on a standard normalized tab.

### Separating integration error from preparation differences

For the three undisturbed cases, reduce the step to 0.00125 and 0.000625, widen the window to 257 then 513 modes and separately extend the original run to $T=120$. The outcomes for widths 6, 4 and 2 persist. The scale in [S11b](https://arxiv.org/pdf/1404.2865#page=31) suggests a period of about 33.3. Taking $W=100/3$ preserves the same ordering. An independent symmetric split-step Fourier solution of the LLE agrees at 512 points with steps of 0.000625 and 0.0003125. Quartering the step per grid doubling preserves the three outcomes up to 2048 points and a step of 0.0000390625. Both methods support the findings for this preparation. The authors’ discrete initial field remains unknown.

**Check the fields even if classifications agree.** For the three undisturbed original cases, take the maximum relative two-norm difference of the complex fields on common modes at matching output times, then take the largest of the three. Halving the step with 129 modes gives $1.13\times10^{-4}$. Widening from 129 to 257 modes at step 0.00125 gives $5.89\times10^{-3}$. Initializing the added modes at zero instead gives $1.19\times10^{-3}$. The rectangle edges give finite initial contributions at high frequencies. Reproducing periods and classifications alone cannot establish full-trajectory convergence.

At 512 points and $W=32$, a split step of 0.00125 gives the highest mode a linear phase of about 3.15 rad. Excess power appeared near the spectral edge and all three classifications changed. A finer grid admits faster modes. Reduce the step and recheck the edge.

Estimate that phase directly. The largest angular wavenumber on a uniform grid is $k_{\max}=\pi M/W$ with $M$ samples per turn. The second derivative multiplies this harmonic by $-k_{\max}^2$, so a step $h$ produces a phase of magnitude $h c(\pi M/W)^2$. Substitute $h=0.00125$, $c=1$, $M=512$ and $W=32$ to recover the value above. Doubling $M$ while dividing $h$ by four preserves this phase.

**Next experiment.** The CW roots agree quantitatively. Several outcomes differ from Fig. S11. At width 4, either intervention damps the oscillations. Vary the initial width at fixed period, then refine the step and window separately. Which widths lock at the same distance? Which boundaries depend on edge smoothing?

Under the original equation, period 32 and these preparations, at least three persistent widths can be distinguished. The axis check shows how another scale can reproduce the five behaviours in the supplement. The authors’ actual discretization remains uncertain. Chapter 28 asks what happens before preparation, when shifts of a few resonances can change which sidebands grow first.
