<!-- anchor:answers -->

## Selected solutions and independent checks

Write down the model and units before comparing numbers. For questions about experimental design, we offer one approach that distinguishes competing explanations. Research exercises can admit several answers. The key is to identify a result that would overturn your interpretation.

<!-- anchor:reader-key -->

<!-- open:Six independent self-assessment tasks · What to check -->

1. The preset in [Chapter 2](../chapters/02.md) stops sweeping at frame 241 and ends at frame 641. Inspect how the energy, position and width evolve over the final interval. Then check the step and mode window. Counting regions above half maximum cannot determine stability.
2. With $U=\sum_\mu u_\mu e^{i\mu\theta}$, the convolution selected by $p-q+r=\mu$ synthesizes $|U|^2U$, and $-i d_2\mu^2$ becomes $i d_2\partial_\theta^2$. A uniform loss coefficient multiplies the entire field. Pumping mode zero gives a spatially uniform drive. A finite window still requires [projection](../chapters/11.md).
3. In [E01](../chapters/cases/E01.md), $\mu_{\rm opt}\simeq\sqrt{(2\rho-\alpha)/d_2}=\sqrt{70}$. Comparing gains at the neighboring integer modes puts the maximum at $\pm8$. For the other device, [[eq:sol-width]] gives about $0.552$ ps. This estimates the core width only. It does not demonstrate a path to a stable soliton in that device.
4. Take any solution containing sidebands and multiply the modes by $e^{-i\mu\theta_0}$. Under a uniform drive, translation preserves the dynamics and photon-number spectrum. If the distance between two peaks also changes, seek another explanation. See [Chapter 28](../chapters/28.md).
5. Use common initial fields and the same time window after stopping. Specify the criteria and how to report failure and indeterminate fractions in advance. Compare paired transitions between success and failure. Report step halving and mode-window expansion separately so a sampling interval does not obscure systematic shifts. See [Chapter 31](../chapters/31.md).
6. With thermal feedback disabled, you can still test optical multistability, path dependence and whether jumps occur with Kerr nonlinearity alone. Attribution to thermal feedback also requires evidence of absorption, thermal response and an independent measure of temperature or resonance drift. See [Chapter 19](../chapters/19.md).

<!-- close -->

<!-- anchor:answer-01 -->

<!-- open:Chapters 1–4 · A first trajectory -->

1. Under uniform pumping with only mode zero populated, $0-0+0=0$. Vanishing sidebands define an invariant subspace. Seed a weak sideband and repeat to see whether perturbations grow near the zero-sideband solution. For exactly zero initial sidebands, relying on roundoff to initiate growth gives no reproducible noise model for the onset time.
2. The fixed-power example stops sweeping at frame 241. The last frame is 641. First compare waveform and spectrum, then check several late frames for persistence of the peak. One peak region answers only a counting question.
3. The loaded linewidth doubles from 200 to 400 MHz. Converting again at the same 100 MHz detuning reduces the normalized detuning from 1 to 0.5. To keep $\alpha=1$, adjust the physical detuning from 100 to 200 MHz. One detuning unit equals half the loaded linewidth. For a full linewidth of $200\,\mathrm{MHz}$, a detuning of $+310\,\mathrm{MHz}$ gives $\alpha=3.1$ and a physical step of $0.005/(\pi\,200\,\mathrm{MHz})\simeq7.96\,\mathrm{ps}$.
4. Multiplying modal amplitudes by $e^{-i\mu\theta_0}$ leaves every spectral power unchanged and translates the waveform toward larger angular coordinates. Position is undefined for a field containing only mode zero.

<!-- close -->

<!-- anchor:answer-05 -->

<!-- open:Chapter 5 · From linewidth to lifetime -->

1. The two linewidth contributions are each $100\,\mathrm{MHz}$ and the corresponding $Q$ values are each $1.93\times10^6$. Halving the external coupling gives a total linewidth of $150\,\mathrm{MHz}$. Lifetime and finesse both increase by a factor of $4/3$.
2. The exact value is $-\ln 0.8=0.22314$ and the first-order approximation is $0.2$. At fixed $T_R$ the latter overestimates the lifetime by about $11.6\%$.
3. For example, take $n_g=2$ and ring radii of about $239$ and $119\,\mu\mathrm m$. Set each linewidth to $200\,\mathrm{MHz}$. The FSRs are approximately $100$ and $200\,\mathrm{GHz}$, respectively. You also need to measure the mode spacing and know the group index, or independently measure the geometry.

<!-- close -->

<!-- anchor:answer-06 -->

<!-- open:Chapter 6 · Switch-off, switch-on and phase -->

1. Integrate $\kappa_{\rm ex}n_0e^{-\kappa t}$ after switch-off. The recovered fraction is $\kappa_{\rm ex}/\kappa=1/2$.
2. The cavity field builds up as $1-e^{-\kappa t/2}$. At $t=1/\kappa$ the photon number reaches $(1-e^{-1/2})^2\simeq15.48\%$ of its steady value. An input step can change the derivative while the intracavity field remains continuous.
3. The reference phase is $\varphi_i+\omega_i t+vt^2/2$ and the sweep rate is $v$. Writing the phase as $\omega_p(t)t$ would double the sweep rate.

<!-- close -->

<!-- anchor:answer-07 -->

<!-- open:Chapter 7 · Fields and degeneracy factors -->

1. For identical polarization and equal modal overlap, the ratio of cross- to self-phase shift is $2|E_2|^2/|E_1|^2=1/2$.
2. The pump equation contains $a_{+\mu}a_0^*a_{-\mu}$ and $a_{-\mu}a_0^*a_{+\mu}$. Interchanging the two input labels gives distinct terms. The pair-generation term $a_0a_{-\mu}^*a_0$ retains the same ordered triple when the two pump inputs are exchanged.
3. A deterministic classical equation cannot generate sidebands from exact zeros on its own. Positive eigenvalue gain can amplify an existing nonzero projection. Spontaneous quantum initiation needs a separate theory.

<!-- close -->

<!-- anchor:answer-08 -->

<!-- open:Chapter 8 · Mode selection and dispersion -->

1. The new integrated dispersion is $D_{\rm int}'=D_{\rm int}-\mu\epsilon$ and the new amplitudes are $a_\mu'=a_\mu e^{i\mu\epsilon t}$. The extra phases cancel on transforming back to the laboratory frame.
2. Take the index order $j-k+l=\mu$. For mode zero the self-phase term is $(0,0,0)$, the cross terms are $(s,s,0),(0,s,s)$ and the pair terms are $(s,0,-s)$ with $s=\pm1$. For mode +1 the self-phase term is $(1,1,1)$, the cross terms are $(q,q,1),(1,q,q)$ with $q=0,-1$, and the pair term is $(0,-1,0)$. The two groups contain 7 and 6 terms, respectively.
3. Dividing the two-sided average by $10^2/2$ gives $D_2/(2\pi)=1\,\mathrm{MHz}$. Dividing the half-difference by $10^3/6$ gives $D_3/(2\pi)=-6\,\mathrm{kHz}$. Both second- and fourth-order terms enter the average, so one mode separation cannot distinguish them.

<!-- close -->

<!-- anchor:answer-09 -->

<!-- open:Chapter 9 · Conservation and pumping -->

1. The initial rate of change of pump photon number is $+4g_0\epsilon^2$. Each sideband has rate $-2g_0\epsilon^2$. Check the sine of $\arg l+\arg r-2\arg p$ and the sum of the three rates.
2. $a_0=F_0/[\kappa/2+i(\Delta_0-g_0n)]$. Taking the squared modulus and rearranging gives the cubic equation. The complex amplitude also retains the phase relative to the drive.
3. At fixed incident power a falling pump frequency increases the incident photon rate, so $|F_0|$ increases slowly. At constant external coupling, holding the drive amplitude fixed requires $P_{\rm in}\propto\omega_p$.

<!-- close -->

<!-- anchor:answer-10 -->

<!-- open:Chapter 10 · Round-trip dynamics -->

1. The fixed point is $\sqrt\Theta E_{\rm in}/(1-\sqrt{1-\Theta}\,e^{-\alpha_iL/2-i\delta_0})$. Its denominator to first order is $(\alpha_i L+\Theta)/2+i\delta_0$, giving the mean-field steady state.
2. Drift moves the peak from one round trip to the next. Breathing produces slower oscillations in peak height or width. Strict period doubling requires agreement two round trips apart and a difference between adjacent round trips. Saving every second round trip aliases it to a stationary state. If only phase alternates, compare the complex fields.
3. The local phase shift per round trip depends on $\gamma LP_{\rm peak}$. A short pulse can have a low duty cycle and a large local phase shift.
4. Before and after coupling the clock reads $41\,\mathrm{ps}$. The row time advances from $30$ to $40\,\mathrm{ps}$. The sample is $\sin^2(\pi/4)=1/2$ of the peak on its own row. The synchronous injections all have the same shape, even when feedback changes sign.

<!-- close -->

<!-- anchor:answer-11 -->

<!-- open:Chapter 11 · Angular coordinate and modes -->

1. Substitute $\partial_\theta$ by $i\mu$. The phase rate from dispersion alone is $-2D_2\mp 4D_3/3-2D_4/3$, with the upper sign for $\mu=2$. Only the odd-order contributions change sign on reversal. Including pump detuning subtracts $\Delta_0$ from both.
2. The minimum is $-2-1-2=-5$ and the maximum is $1-(-2)+1=4$. With $M=6$, they wrap to $1$ and $-2$, respectively.
3. $U'(\theta)=U(\theta-\theta_0)$. Each multiplier lies on the unit circle, so the squared moduli are unchanged.

<!-- close -->

<!-- anchor:answer-12 -->

<!-- open:Chapter 12 · Restoring physical units -->

1. Halve the detuning, reduce the power to one quarter and double the integration time. To hold $d_2$ fixed, also halve $D_2$. This assumes the device’s cold-cavity frequency or reference detuning can be adjusted accordingly.
2. A constant solution satisfies $F=b[1+i(\alpha-|b|^2)]$. Set $\rho=|b|^2$ and take the squared modulus to obtain the steady-state response.
3. The linewidth sets the scales of slow time and detuning. Recovering the drive power also requires $g_0,\kappa_{\rm ex},\omega_p$. To convert an angular width to a pulse duration, we also need $D_1$.

<!-- close -->

<!-- anchor:answer-13 -->

<!-- open:Chapter 13 · Folds and growth times -->

1. At $\alpha=2$, the two folds occur at $\rho$ values of $1,5/3$, corresponding to $X=2,50/27$, respectively. Three distinct roots require $50/27<X<2$. At $\alpha=-2$ both stationary points lie at negative intensities.
2. At the middle root $\rho=2$, the slope is $-0.75$, giving $\lambda_+=-1+\sqrt{1.75}\simeq0.32288$. If a perturbation has a nonzero projection onto the growing direction, a tenfold increase of that component takes $T\simeq7.13$. The total perturbation also includes a decaying component.
3. With a nonzero input, $\rho=X$ is equivalent to $\alpha=\rho$. The pump is red-detuned from the cold cavity and exactly resonant with the Kerr-shifted pump mode. To test for onset of oscillation, still evaluate the integer sidebands.

<!-- close -->

<!-- anchor:answer-14 -->

<!-- open:Chapter 14 · Discrete sidebands -->

1. The field-amplitude gains for modes $6,7,9,10$ are $-0.011263$, $0.124100$, $0.179661$ and $0.039230$, respectively. The last three pairs grow. Their amplitude increases by a factor of $e$ in about $8.06$, $5.57$ and $25.49$ slow-time units, respectively. Pair 8 remains the fastest.
2. The first row gives $u_{-\mu}^*/u_\mu=(\lambda+1+i h_\mu)/(i b^2)$. At zero mismatch on the growing branch, the sum of the phases is $2\arg b+\pi/2$ modulo $2\pi$.
3. The loaded linewidth increases by a factor of $3/2$. Maintaining the same $X$ requires $27/16$ times the original power, assuming constant photon energy. The value of $d_2$ falls to $2/3$ of its original value. Find the maximum over integer modes again.

<!-- close -->

<!-- anchor:answer-15 -->

<!-- open:Chapter 15 · Competing periods -->

1. The two values of $G_7$ are about $-1.0402\times10^{-4}$ and $8.7861\times10^{-5}$, respectively. The ideal phase-matched point in a continuous spectrum has positive gain in both trials, but an integer mode need not coincide with it.
2. Since $|4-6.4|=2.4$ is smaller than $|9-6.4|=2.6$, choose 2. Rounding $\sqrt{6.4}$ directly would give 3.
3. Retain the original solution and enlarge the subspace of allowed perturbations. Inject weak sidebands only into pair 9, successively halving their amplitude. Compare the early difference from the unperturbed trajectory, then inspect the full dynamics. A calculation restricted to multiples of 8 cannot probe these directions.

<!-- close -->

<!-- anchor:answer-16 -->

<!-- open:Chapter 16 · Peak height, pulse width and bandwidth -->

1. Write $f=A\operatorname{sech}(k\theta)$. Then $f''=k^2f-2k^2f^3/A^2$. Balancing terms gives $k^2=\alpha/d_2$ and $A^2=2\alpha$. With positive detuning and negative $d_2$, there is no real inverse width for a localized bright pulse in this approximation.
2. The peak stays nearly constant, the pulse width halves and the spectral width doubles. To keep the same relative spectral cutoff, approximately double the maximum mode index on each side and then check window convergence.
3. The photon number in each mode, the total photon number, the energy weighted by modal frequencies and all spectral intensity moments are unchanged. The waveform depends on cross terms, so peak height and pulse width may change substantially.

<!-- close -->

<!-- anchor:answer-17 -->

<!-- open:Chapter 17 · Stability, accessibility and breathing -->

1. Starting from the exact low background can leave the system on its CW solution. A localized initial field may approach the pulse branch, but transients, basins and stability need separate checks. Compare the residuals and late-time energy for both inputs first, then test recovery from perturbations.
2. Sampling once per period gives an apparently constant signal. At $0.9$ times the period, the phase effectively moves backward by $0.2\pi$ per sample and repeats after ten samples. The apparent frequency is $1/9$ of the original.
3. Differentiate the stationary equation with respect to $\theta$. A uniform drive has zero derivative, so the linearized operator annihilates $\partial_\theta U_s$. A fixed spatial pattern in the drive phase leaves a drive derivative, and translation need no longer be a zero-eigenvalue direction.

<!-- close -->

<!-- anchor:answer-18 -->

<!-- open:Chapter 18 · Distinguishing multiple pulses by extinction ratio -->

1. $|S_\mu|^2=2+2\cos(2\pi\mu/3)$ gives 4 for multiples of three and 1 otherwise. Three equally spaced pulses give 9 and 0, respectively. First look for modes above the noise floor whose indices are not divisible by three.
2. The principal comb lines have amplitude 23, while the other modes have amplitude 1, giving an intensity ratio of $529:1$. A global shift changes only the modal phases.
3. Relative to a single pulse, the intensities are $0.04$ for odd modes and $3.24$ for even modes. Their ratio is $1/81$, a difference of about $19.1\,\mathrm{dB}$. Limited detector dynamic range can make this look like complete cancellation.

<!-- close -->

<!-- anchor:answer-19 -->

<!-- open:Chapter 19 · Preparation paths and thermal response -->

1. The crossing times are 40 and 20 slow-time units. Neglecting saturation, the amplitude factors are $e^8\simeq2981$ and $e^4\simeq54.6$, respectively. The slower sweep is more sensitive to pump depletion.
2. Pair identical initial complex fields. In the first set keep the sweep rate fixed and vary the stop point. In the second, keep the endpoint fixed and vary the rate. After the same waiting time at the endpoint, record peak-region count, peak height, width and energy variation. Extend the hold to check again. Record the difference in absolute arrival times at the stop point.
3. $\Omega_{\rm th}=\chi_{\rm th}[P_2+(P_1-P_2)e^{-t/\tau_{\rm th}}]$. At the two times, about $9.52\%$ and $99.33\%$ of the thermal shift have occurred, respectively. Even at identical cold-cavity detuning, the two protocols may give substantially different effective detunings.

<!-- close -->

<!-- anchor:answer-20 -->

<!-- open:Chapter 20 · Asymmetric mode pairs and intensity plateaus -->

1. The mean mismatch changes from zero to $0.8$. The real part is $-1+\sqrt{1.2^2-0.8^2}\simeq-0.10557$ and the pair ceases to grow. The differential mismatch of the pair also changes the rotation rate.
2. Let the plateau intensity be $I$. Removing mode zero leaves $4p(1-p)I$, giving $0.36I$ and $I$ in the two examples. Constant intensity does not constrain phase jumps.
3. A positive early separation rate demonstrates amplification only along that direction during that interval. Observe the final state longer, reapply small perturbations, exclude the translation direction, compare growth rates over separate intervals and independently refine the step and mode window.

<!-- close -->

<!-- anchor:answer-21 -->

<!-- open:Chapters 21–32 · Checking numerical experiments -->

- Check the transform sign from the phase direction of one mode. Direct summation for the three-mode input and the five-point FFT both give $[3,0,3]$. This symmetric input alone cannot catch every phase error.
- For the pure rotation in Chapter 23, $|R_4(2.7i)|\simeq0.72281$ for a full step and $|R_4(1.35i)|^2\simeq0.93508$ for two half steps. The analytic value is 1. A simple check for divergence would miss this substantial damping.
- At constant small-signal gain $G>0$, reducing the amplitude by a factor of ten delays the same threshold crossing by $\ln(10)/G$. For gain that varies through the sweep, compare accumulated gain.
- Chapter 26. At low power, track the cold-cavity resonances of two mode families as temperature changes. If nearby frequencies repel and exchange slopes, investigate mode hybridization. If a peak drifts with a smooth dispersion table, first test single-family dispersion. Increase the power and sweep in both directions at fast and slow rates. Check whether delay and hysteresis vary with absorbed power. The current version can test spectral shifts using different static frequency tables. Separate calculations with such tables cannot identify dynamical temperature changes or energy exchange between two mode families. Kerr multistability can also give hysteresis, so obtain independent measurements of temperature or the thermal time constant.
- Chapter 27. At fixed $M=2058$, widening the window from 769 to 1025 modes gives a maximum difference of about $1.83\times10^{-8}$. At fixed $N=769$, increasing the FFT length from 1540 to 2058 gives about $1.10\times10^{-5}$. Changing both together also gives about $1.10\times10^{-5}$. Only the first two comparisons isolate the effect of one setting under the given conditions. When testing the operator, fix the complex field, pad the outer modes with zeros and compare only the common output modes. In an integration test, let the added modes become excited during evolution.
- Chapter 28. Choose a common nonzero sideband direction $v$ and use the initial fields $a\pm\epsilon v$ with everything else fixed. Check whether the early separations divided by $2\epsilon\|v\|_2$ coincide as $\epsilon$ decreases. Then record the final classifications. Make separate paired comparisons with half the step and a longer hold. If a boundary shifts, report an interval and retain unresolved samples. Neither short-time growth nor separation into different final states alone proves chaos.
- Chapter 29. For the shape experiment, prepare and hold a single peak at each detuning with fixed dispersion. Test for an approximate slope of $-1/2$ in log width versus log detuning. For the access experiment, fix the initial-state distribution, sweep to the same endpoint and hold for the same duration. Estimate the fractions of successful access, undetermined results and failures over all trials. The first experiment conditions on a pulse already being present. The second includes trials with no pulse in its denominator.
- Chapter 30. Sample the initial sidebands from a prespecified distribution and reuse the same initial fields for every sweep rate. Study linewidth sensitivity separately using independently calibrated uncertainty. When halving the step, keep the same inputs. You can repeatedly add detector noise to the same output. Report the initial-state sampling interval, device uncertainty, discretization shift and measurement misclassification rate separately. Drawing more seeds cannot remove step-size bias.
- When comparing two-peak separations, fix the peak-position interpolation and circular distance definition. Report the numbers of mergers, splits and unresolved cases. Compare angular sampling on the same frame first, then vary step size and mode window independently. Analyzing only surviving pairs introduces selection bias.
- To study the effect of sweep rate on access probability, specify the initial-state distribution, endpoint dwell time, single-soliton criterion and treatment of unresolved outcomes in advance. Use paired differences to estimate the effect and step-size controls to estimate discretization error. These are separate sources of uncertainty.

<!-- close -->

<!-- anchor:answer-A -->

<!-- open:Appendices A–C · Quantization and the round-trip model -->

- **A**　Retaining only the waveguide input noise makes the commutator tend to $\kappa_{\rm ex}/\kappa=1/2$ at long times, indicating an inconsistent quantum description. Each of the two ports satisfies $s_{j,\rm out}=s_{j,\rm in}-\sqrt{\kappa_j}a$. Driving port 1 alone gives a resonant photon-flux fraction $4\kappa_1\kappa_2/\kappa^2$ at port 2.
- **B**　Doubling the ring length doubles the effective volume, halves $g_0$, leaves $\gamma$ unchanged and doubles $T_R$. The round-trip phase shift per photon is proportional to $g_0T_R$ and remains unchanged. Without spatial overlap both integrals vanish. Angular matching must be accompanied by spatial overlap and the appropriate polarization selection.
- **C**　Write $s=\Theta=\alpha_i L$. On resonance the denominator is $1-\sqrt{1-s}\,e^{-s/2}=s-s^2/4+O(s^3)$, giving $U_{\rm map}/U_{\rm mf}=1+s/4+O(s^2)$. Reversing the phase every round trip gives a difference of $-2U_m$. The intensity remains constant, but the round-trip increment of the complex field is too large.

<!-- close -->

<!-- anchor:answer-E -->

<!-- open:Appendices E–G and I · Bifurcation, phase and position -->

- **E**　For equal losses, the boundary is $\rho^2=1+h_\mu^2$. With $\alpha=1,d_2=1/49$ we obtain $k=7$ and a cubic coefficient of $-11/9$. From $A^2\simeq9(\rho-1)/11$ we get $|A|\simeq0.0286$. Changing the dispersion to $0.02$ moves integer mode 7 away from exact matching. Discarding feedback from the second harmonic changes the coefficient to $2(2\alpha-3)/(2-\alpha)^2$ and moves its zero to $3/2$. Truncation removes the channel that takes the fundamental to the second harmonic and mixes it back.
- **F**　For the approximate solution at $\alpha=X=10$ in the main text, $u_0\simeq0.1220-0.2727i$. The pump phases inside the cavity and at the through port under critical coupling are approximately $-1.150$ and $0.0895$ rad, respectively. Before quadrupling $\alpha$ check $4\alpha\lesssim\pi^2X/8$. If both points lie in the asymptotic regime, the pulse width halves and the bandwidth doubles. The net change in stored energy averages to zero over a breathing period, but $\langle|u_0|^2\rangle-|\langle u_0\rangle|^2$ is the variance of the complex field and is generally positive.
- **G**　At $\mu=1$ the two structure factors are approximately $0.3660-1.3660i$ and $1-i$, and at $\mu=2$ they are $2$ and $1-i\sqrt3$. The intensities agree at each index. The error definition in the appendix requires $\delta=-\pi/3$. For even modes alone, adding $\pi$ also works. The squared modulus of the weighted structure factor is $\sum_{j,k}c_jc_k^* e^{-i\mu(\theta_j-\theta_k)}$. Unequal amplitudes or phases can also break cancellation.
- **I**　Removing $1/2$ from the original expression gives $d_2=0.02$. At $\mu=10$ the normalized detuning becomes $3+2=5$.

<!-- close -->
