# References, teaching data and conditions for reproduction

## How to check a claim in this book

Bracketed numbers in the text link to the bibliography. The numbers following each entry take you back to the relevant chapters. Key figures, equations or pages are indicated beside the citations. Numbering can differ between a preprint and the published article, so check the plot axes, preparation method and observation time too. The reference links are for optional further reading. The text, formulas, figures, tables and teaching experiments all work offline.

| Type | How this book identifies it | What you can cite |
|---|---|---|
| Published result | Authors, figure number, original parameters and reference number | The authors’ conclusions in that version |
| Analytic derivation | Reference frame, omitted terms, boundary conditions and units | The formula or asymptotic relation under the stated assumptions |
| Estimate from a figure | Where the value was read, rounding and uncertainty | Differences resolvable at the precision of the reading |
| pyCME calculation | Preset, device, seed, numerical settings and observation time | Inputs and metrics covered by the test |
| Teaching illustration | Analytic curve, hypothetical example or interactive demonstration | A way to understand a relationship or design an experiment. Keep it distinct from measured data. |

## Reading figures and repeating calculations

The figures use independently drawn schematics, analytic functions and experimental data. To check the histogram counts read from the paper in E03, the operating map in E04 or the scaled readings in E05, consult the paper versions cited in the respective chapters. The book includes no third-party paper PDFs, scanned pages or private annotations.

- [E01](../chapters/cases/E01.md) uses analytic growth rates and controlled initial sidebands. Find the maximum gain again after changing dispersion. Run `python -m examples.guide.data.sidebands` to recalculate six spectra from the two presets. The normalized modal intensities are stored to ten significant digits.
- [E02](../chapters/cases/E02.md) uses a local sweep schedule. The linked plots store mean intensity and energy weighted by cold-cavity frequencies (pJ) for all 1,001 frames. DOP853 preserves seven normalized modal snapshots per seed. CPU and GPU RK4 at h = 0.005 store 13 each for seed 42, including the transitions at frames 933–944. Each stores real and imaginary parts to 11 decimal places in order $\mu=-50,\ldots,50$. The waveform uses 1,024 equidistant angles. From the source root, `python -m examples.guide.data.staircase` replaces the DOP853 table. Adding `--rk4` replaces only the RK4 table and needs a working GPU. Retain the published data for comparison before regenerating either table.
- [GPU windows](#gpuWindows) lists medians in ms from `python -m benchmarks.mode_cost --batches 1 8 32 64`. It prints raw timing samples for each N. Compare the same group sizes and step counts.
- [E03](../chapters/cases/E03.md) and [E04](../chapters/cases/E04.md) share the [traveling-wave cavity parameters](#ringUnits). Check preparation history, measurement conditions, undetermined points and classification rules individually. In a GPU environment, `python -m examples.guide.data.atlas` recalculates the [full E04 map](#fig-atlas), comprising 289 grid points and 51 supplementary points. Each record contains a candidate, final peak-region count, energy and relative variation in the final window. It omits the full trajectory.
- [E05](../chapters/cases/E05.md) starts from a prepared pulse. The scaling comparison covers only the six listed points.
- The small CPU control study in [Chapter 32](../chapters/32.md) includes separate source code. Earlier CPU/GPU readings and the current CPU comparison are reported separately to avoid pooling samples from different studies.

Controls in the offline HTML use analytic expressions or prepared teaching data. Changing them neither launches a lengthy CME batch calculation nor modifies your desktop project. Use the corresponding software presets or supplied code to rerun numerical experiments. When citing a calculation, include the pyCME version, parameters, computational backend and original paper.

## Where the dynamics data come from

Figures use late trajectories for Yu and Bao in [E09](#E09), 64 pairs and one train control in [E10](#E10), 22 shift controls and two 9 × 9 grids in [E11](#E11), and three fixed-detuning presets in [E12](#E12). Each spectrum sets 0 dB at its strongest non-pump line and uses −120 dB only as a display floor. Waveforms display 256 evenly spaced samples out of 4096. Band measurements, peak locations and velocities precede this subsampling.

From the source root, run `python -m tools.guide.dynamics_data measurements.json` to reproduce the data in a new file on CPU. The bundled data use CUDA only for the 64 pairs of E10. Add `--selection-backend cuda` to reproduce that choice. The book reports observables from local protocols. For a published curve, check the cited figure, inputs, normalization and graph-reading precision in the relevant chapter.

<!-- anchor:reader-check -->

## Close the book and try a small study on your own

First record your software version, device, preset and the fields you modified. Keep a figure, a derivation or a verifiable number for each question. Give your notes to a colleague. Can they tell what you measured and which step needs more evidence?

| Task | Record to share with a colleague |
|---|---|
| Run a first trajectory | Use the fixed-power sweep and identify the sweep stop and the simulation end. Keep a segment of the final trace and explain whether one peak region establishes a stable soliton. |
| Derive the LLE from the CME | Write the index relation for one four-wave mixing term. Project loss, second-order dispersion, Kerr nonlinearity and the pump into the angular domain one by one. State the transform direction and approximations. |
| Make two independent estimates | Find the integer mode pair of maximum gain at $\rho=1.2$ in E01. Separately, take $D_1/2\pi=100$ GHz, $d_2=0.12$ and $\alpha=3.1$ and estimate the intensity FWHM of a narrow pulse core. These are two different parameter sets. |
| Explain identical spectra with different fields | Construct two solutions with identical modal photon-number spectra and different complex fields. Then give a change in an observable that a global translation cannot explain. |
| Compare two sweep rates | Specify the single-soliton criterion, how you pair seeds, when you measure after stopping and how you report unknowns and failures. Estimate sampling uncertainty and check discretization error separately. |
| Choose an appropriate model | A paper attributes steps during a reverse sweep to thermal feedback. List controls you can run without thermal effects and the mechanisms that such a model cannot identify. |

Record where you first got stuck. If you had to look something up, identify the formula or figure that helped you revise your judgment. Finally check the [self-assessment guide](#reader-key) and try again with another set of parameters.

[Go directly to selected exercise solutions](#answers)

## References

<!-- references -->

<!-- solutions -->
