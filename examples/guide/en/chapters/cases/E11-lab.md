## A controlled comparison starting from B

1. Select **Examples → E11 → B · Shifted pump** and press `F5`. Check the last frame for one narrow pulse. In **Analysis → Power and efficiency**, read the intracavity share, external efficiency and residual pump transmission.
2. Repeat with **B · Shift removed**. The B series changes only $s$ and keeps the initial complex field fixed. Do the new lines survive? Try −4.9 and −5.1 to examine the local response to a small shift.
3. Run **A · Unshifted** last. The drive, detuning and preparation all change between A and B. Use the control in step 2 to isolate the shift.

<!-- open:How long does a run take? -->

Local measurements on Windows 11 with an i5-13600KF and RTX 4070 Ti SUPER. Seconds cover the entire experiment, including double-precision RK4, all requested frames and 4096-point fast-time analysis. Inputs were ready before timing. Plotting and file output were excluded. Each backend started in a new process. After the first run and one warm-up, the table reports the median of 3 to 7 repeats. CPU libraries used one thread per process.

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

<!-- open:How do we prepare the same launch? -->


Use the lower-branch continuous wave and periodic pulse of [E05](#E05). A uses its own drive. For B first use auxiliary intensity $X_{\rm aux}=5.32$ and detuning 5.32 to create a seed $v_\mu$. Apply a common phase rotation,

$$
u_\mu(0)=v_\mu\exp\!\left[-i\arg\left(\sqrt{X_{\rm aux}}+i s_{\rm ref}v_0\right)\right],
\qquad s_{\rm ref}=-5.
$$

This brings the auxiliary drive, including compensation for the pump shift, onto the positive real axis. Integrate with the actual drive in the table and leave the compensation fixed. This preparation is a choice for this experiment. Accessing the same basin of attraction in the laboratory is a separate question.

<!-- close -->

## Two checks on an efficiency map

Select **Research** in **Analysis → Case study**. First sweep the B shift from −5.5 to −4.5 in steps of 0.05 with a separate zero-shift control. Then select the local efficiency map for A or B. Each 9 × 9 grid extends 0.2 either side of the central $\Delta_c$ and 10% either side of $X$. Every point starts independently from its group's launch. To explore a single point, edit the three parameters, check $\Delta_p$ and the bare and effective dispersion, and select **Open point in new tab**.

<!-- lab:efficiency -->

**Check storage first.** On map A choose $\Delta_c=2.14$, $X=2.331$. Final external efficiency is about 105.58% and the storage term is about −6.58%. Including pump transmission closes the balance. At $T=120$ the efficiency drops to about 99.65%. Three points on map A show such transients above the input power. They cannot establish a ranking of steady-state efficiencies.

**Check the state next.** Maps A and B have 43 and 65 single-pulse candidates. A has 38 unsettled points. B has 14 continuous-wave and 2 unsettled points. Replay a point to inspect its pulse count, total intensity and peak-to-mean ratio over time. The paper uses a round-trip map with up to 80000 trips followed by a 10000-trip record. Here $T=60$ corresponds to about 19108 trips, with a different preparation and decision window. This supports the high-efficiency mechanism qualitatively. Each map describes a particular launch and observation time.

**Check the observation window.** Extend all 40 unsettled points to $T=120$. All 38 points on map A remain unsettled. The two on map B become single-peak candidates. Some map A runs are sensitive to rounding. Average the external efficiency over the last 30 time units at 1025 modes and step 0.00125. Among those 38 points and the center of map A the largest CPU–GPU difference is about 0.000184 percentage points, yet 28 field histories differ by more than $10^{-6}$. This average addresses only a port-power question.

From each original E11 page, use **Analysis → Case study → Refine preset in a new tab** to check A, B and the three controls. B gives 80.68046% external efficiency. Its maximum relative field differences are about $5.09\times10^{-9}$ when halving the step at 1025 modes and $1.77\times10^{-8}$ when widening to 1281 modes at step 0.00125.

**Try next.** Locate neighbouring high-efficiency and continuous-wave points on map B. Keep the launch fixed, refine the shift interval, then double the observation time. How precisely can you locate the boundary? To predict absolute efficiency in a device, how would you include intrinsic loss consistently in the evolution and at the port?
