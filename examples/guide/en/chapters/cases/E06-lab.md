## Prepare a dip in pyCME

Place the lower state on $[-w/2,w/2]$ and the upper one elsewhere. Integrate against the conjugate Fourier basis. Only the zero mode receives the constant background. Subtract the endpoint exponentials for the rectangle and put $p=w/W$ to obtain

$$
u_\mu(0)=U_h\delta_{\mu0}+(U_l-U_h)p\,\mathrm{sinc}(\mu p),\qquad
\mathrm{sinc}(x)=\frac{\sin(\pi x)}{\pi x},\quad \mathrm{sinc}(0)=1 .
$$

The zero mode is the weighted average of the two complex plateaus. Common modal coefficients can be preserved when the window changes. Finite bandwidth still produces ringing near each edge. Fig. S11 leaves the period, mode window and step insufficiently specified to reconstruct a unique discrete initial field. This example uses $W=32$, 129 modes, a 264-point de-aliased FFT, and double-precision RK4 with step 0.0025 through $T=80$. Frames are saved every 0.1 without random noise.

<!-- lab:darkFront -->

1. In “Examples → E06”, choose the original width 6 preset for front locking and press `F5`. Inspect the fast-time profile and intracavity comb intensity. The desktop readout gives the normalized fast-time width $w$ for a single resolved dip. Estimate when the two fronts stop approaching. Switch the offline plot above to the field modulus used in the paper. The dashed level always corresponds to the **intensity** midpoint.
2. Try widths 4 and 2. Gaps in the total-width trace indicate that no finite dip was resolved. Compare the minimum and comb intensity to distinguish small ripples, sustained breathing and a return to CW.
3. Open each intervention for width 2. Both share their evolution before the switch with the unchanged control. At $T=33$ one raises only detuning to 5.5. The other lowers only the field drive to 2.45, giving $X=6.0025$. Repeat with the two teaching controls at width 4.

## Read the trajectories with one rule

| Preparation and action | Fig. S11 | pyCME, second half of final segment |
|---|---|---|
| 6, unchanged | Stationary dark pulse | One dip, mean width 5.873 |
| 4, unchanged | Stationary pulse of another width | Breathing candidate, mean width 3.236, period about 3.6 |
| 2, unchanged | Breathing | CW |
| 2, raise detuning or lower drive | Breathing settles | CW in both |
| 4, raise detuning or lower drive | Additional teaching control | Stationary candidates, mean widths 2.820 and 2.993 respectively |

For each frame use the 2nd and 98th percentiles on a 4096-point reconstruction as plateau estimates. Interpolate crossings of their midpoint across the periodic seam. Inspect the latter half of the last segment and its thirds. For a stationary candidate require a fixed dip count, peak-to-peak variations of widths and comb intensity within 1% of their means, and a minimum varying by at most 1% of the contrast. A breathing candidate needs at least three cycles with corroborating variation of width or minimum. Check denser sampling and longer runs for decay. Profiles show selected frames. Measurements use the full data.

## Could the scale in Fig. S11 explain the discrepancy?

A dip measured with two different time units has two different numerical widths. The normal-dispersion term in [Supplementary Eqs. (S2) and (S4)](https://arxiv.org/pdf/1404.2865#page=19) is $-i\partial_\tau^2\psi$. Let $y=\tau/\sqrt{2}$. The chain rule gives

$$
-i\partial_\tau^2\psi=-\tfrac{i}{2}\partial_y^2\psi,\qquad d_2=-c\left(\frac{2\pi}{W}\right)^2 .
$$

Here $c$ denotes the magnitude of the dispersion coefficient in the chosen coordinate. Use $c=1$ in the original coordinate and $c=1/2$ in the alternative one. For example, [Chembo and Menyuk, Eq. (9)](https://publiweb.femto-st.fr/tntnet/entries/6143/documents/author/data#page=3) write the term in the angular coordinate as $-i(\beta/2)\partial_\theta^2$. Compare the definition of $\beta$ as well as the denominator.

**Changing units alone leaves the solution invariant.** To express the same solution first in $\tau$ and then in $y$, divide both the period and the initial width by $\sqrt{2}$. This preserves $d_2$. Now ask a different question. Which coordinate do the plotted numbers 6, 4, 2 and the apparent period of about $100/3$ represent? Holding those numbers and the duty cycle fixed while changing $c$ changes $d_2$ and preserves every complex initial mode.

Switch between **Matched** and **Axis** in the replay. Both use 257 modes, a 525-point de-aliased transform and a step of 0.00125. Compare the field modulus at $T=0$ and at the last frame. Run the five **Axis check** presets in Examples → E06 on the desktop. The readout gives the plotted width $\Delta y$. The fast-time axis shows $x=\theta/(2\pi)$. One turn spans $100/3$ on the plotted coordinate.

### Check the reference and width on the desktop

1. Under “Examples → E06”, choose “Axis check · initial width 6” and press `F5`. After the run, click “First frame”. With the fixed dB reference and raw phase, the pump mode $\mu=0$ should read about +5.555 dB and +0.05836 turns. The interactive spectrum in this chapter uses the pump reference. Choose “dB · pump” on the desktop to put the pump at 0 dB. The entire spectrum shifts and the phase markers stay in place. Then click **φ** and choose “Relative to cavity pump”. Now its phase reads zero. Set the threshold to `-40` dB, then restore all phases.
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

## How many widths can one drive sustain?

In the figure, compare width 6 with the three extra preparations. Keep $\alpha=5, S=2.55$ throughout. Inspect the initial field at $T=0$, then compare the late part of each width trace.

| Initial width | 6 | 8 | 10 | 12 |
|---|---:|---:|---:|---:|
| Mean width in the final window | 5.873 | 5.873 | 8.678 | 11.456 |

Widths 6 and 8 approach the same separation. Widths 10 and 12 reach two others. Halving the step, expanding to 257 modes and independently extending to $T=120$ preserve the three branches. The last digit can change when reconstructing on 8192 points instead of 4096. This shows coexistence without counting every possible solution. The extra preparations are teaching controls. The original Fig. S11 comparisons stand as recorded above.

In Python run `from pycme.dark import fronts`, then `fronts(10).save("width10.json")` to create a new project. Use **File → Open project** and press F5 to inspect the waveform on a standard normalized tab.

## Separating integration error from preparation

For the three original widths, we halved the step twice, widened the window to 257 and 513 modes, and separately extended the run to $T=120$. The outcomes persisted, even with $W=100/3$ as suggested by [S11b](https://arxiv.org/pdf/1404.2865#page=31). A symmetric split-step Fourier solution of the LLE agreed at 512 points with steps of 0.000625 and 0.0003125. Quartering the step per grid doubling preserved all three outcomes up to 2048 points and a step of 0.0000390625. The original discrete field remains unknown.

At 512 points and $W=32$, a split step of 0.00125 gives the highest mode a linear phase of about 3.15 rad. Excess power appeared near the spectral edge and all three classifications changed. A finer grid admits faster modes. Reduce the step and recheck the edge.

**Next experiment.** The CW roots agree quantitatively. Several outcomes differ from Fig. S11. At width 4, either intervention damps the oscillations. Vary the initial width at fixed period, then refine the step and window separately. Which widths lock at the same distance? Which boundaries depend on edge smoothing?
