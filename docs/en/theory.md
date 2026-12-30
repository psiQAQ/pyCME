# Kerr coupled-mode equations for a single mode family

[简体中文](../theory.md) · **English**

On a first reading, start with the [reader’s guide](../../examples/guide/en/chapters/preface.md) or the [online guide](https://psiqaq.github.io/pyCME/guide/en/). Use three spectral lines to examine the waveform over one round trip, then put the equations below into dimensionless form. E01–E05 cover parameter conversion, manual reproduction and the limits of the evidence. The [source edition includes twelve experiments](../../examples/guide/en/appendices/J.md), including [dark fronts](../../examples/guide/en/chapters/cases/E06.md), [excitation with prescribed mode shifts](../../examples/guide/en/chapters/cases/E07.md) and [bright versus dark conversion](../../examples/guide/en/chapters/cases/E08.md).

## From mode index to complex amplitude

The pumped mode has physical index $\mu=0$. The array stores consecutive integer indices $\mu$ in ascending order. The pump can lie away from the center of the array. The squared modulus of the complex amplitude $a_\mu$ is the intracavity photon number in that mode. The slow time $t$ is measured in seconds.

Write the fixed reference angular frequency spacing as $D_1=2\pi\,\mathrm{FSR}$. Both angular frequencies and detunings in the following definitions are in rad/s.

$$
D_\mathrm{int}(\mu)=\omega_\mu-\omega_0-\mu D_1,\qquad
\Delta_\mu(t)=\underbrace{\omega_0-\omega_p(t)}_{\Delta_0(t)}+D_\mathrm{int}(\mu).
$$

Positive $\Delta_0$ denotes red detuning. The reference phase $\int_0^t\omega_p(s)\,ds+\mu D_1t$ already follows the pump through a sweep, so applying a second sweep phase to the drive would count it twice.

Supply integrated dispersion mode by mode or as a polynomial. The device editor displays $D_j/(2\pi)$. Normalized inputs refer to the loaded linewidth $\kappa_r$ of the pumped mode.

$$
D_\mathrm{int}(\mu)=\sum_{j=2}^{5}\frac{D_j\mu^j}{j!},
\qquad d_j=\frac{D_j}{\kappa_r},\qquad
q_\mu=\frac{2D_\mathrm{int}(\mu)}{\kappa_r}
    =2\sum_{j=2}^{5}\frac{d_j\mu^j}{j!}.
$$

Even orders contribute equally at opposite mode indices. Odd orders change sign. With quadratic dispersion alone, $q_\mu=d_2\mu^2$. A tabulated curve supplies its values directly, with no extrapolation beyond the endpoints.

$$
\frac{d a_\mu}{dt} =
 \left(-\frac{\kappa_\mu}{2}-i\Delta_\mu(t)\right)a_\mu
 + i g_0 \sum_{\alpha-\beta+\gamma=\mu} a_\alpha a_\beta^* a_\gamma
 + \delta_{\mu0}\sqrt{\kappa_{\mathrm{ex},0}}\,
   \sqrt{\frac{P_{\mathrm{in}}}{\hbar\omega_p(t)}} e^{i\phi}.
$$

The energy decays at rate $\kappa_\mu=\kappa_{0,\mu}+\kappa_{\mathrm{ex},\mu}$. The field amplitude decays at half that rate. The additional input phase is $\phi$, and $g_0$ is the signed single-photon Kerr frequency shift. All modes share one Kerr coupling constant.

[Herr et al., p. 11, Eqs. (4)–(6)](https://arxiv.org/pdf/1111.3071#page=11) derive the mode selection rule, loss terms and normalization. They use $\hbar\omega_0$ as the denominator in the photon flux. Following Zhengyu Wang’s doctoral thesis on thermal effects and frequency stabilization in microresonator frequency combs (University of Science and Technology of China, 2023, pp. 47–48, Eqs. (3.8)–(3.9)), pyCME uses the pump photon energy $\hbar\omega_p$. The two agree at zero detuning. At fixed input power in watts, the photon flux changes slightly during a sweep.

## Normalized variables and physical inputs

For a reference loaded linewidth $\kappa_r>0$ and $g_0>0$, use the following relations to check the inputs of a paper that uses dimensionless variables.

$$
u_\mu=\sqrt{2g_0/\kappa_r}\,a_\mu,\quad
T=\kappa_r t/2,\quad \zeta_\mu=2\Delta_\mu/\kappa_r,\quad
|f|^2=\frac{8g_0\kappa_{\mathrm{ex},0}P_\mathrm{in}}
{\kappa_r^3\hbar\omega_p}.
$$

The SI detuning field of a physical device project takes $\Delta_0$. Entering $\zeta_0$ directly would change the physical input. The [fixed-power example](fixed-power.md) uses these relations to set the sweep range and solves in SI units. See the [project guide](projects.md) for the input convention of an independent normalized project.

When converting device inputs, compute $X=|f|^2$ at the initial pump frequency $\omega_p(0)$ and hold X fixed in the normalized project. Detuning still follows the original ramp. With $P_\mathrm{in}$ fixed on the device side, $X(t)/X(0)=\omega_p(0)/\omega_p(t)$. The two drives differ by about 2.636 ppm at the end of this sweep. To compare them, hold the normalized initial field and detuning history fixed and measure the target observable. A small drive difference does not guarantee the same final capture state.

## Why retain direct summation?

Every index in a triplet and every output index must lie in the finite set of retained modes. In small systems, direct triple summation lets you check each term. The FFT implementation follows [Hansson, Modotto and Wabnitz, p. 2](https://arxiv.org/pdf/1307.3428#page=2), who use a Fourier transform over mode index. pyCME adds zero padding for the finite truncation.

For a retained interval $[l,r]$ with $N=r-l+1$, the full support of the cubic term is $[2l-r,2r-l]$. The largest distance in index between a point in this support and a retained mode is $2N-2$. Choosing $M\ge 2N-1$ prevents any out-of-band term from folding onto a retained mode at a distance equal to a nonzero multiple of $M$. Place the coefficients in bins $\mu\bmod M$, compute $A=M\,\mathrm{IFFT}(a)$ and extract the retained coefficients of $\mathrm{FFT}(|A|^2A)/M$. This bound applies specifically to contiguous modes and the cubic nonlinearity. A longer FFT cannot supply the physics of a wider mode window.

When checking convergence with mode window, the default padded length may change with the number of modes. First fix $M$ at a legal value for both windows and vary $N$. Next, hold $N$ fixed and vary only $M$. Changing $M$ can change the order of rounding operations. For short restarts from a common state and continuous integration, see the [error propagation formula](../../examples/guide/en/chapters/24.md) and the [controlled tests at the three-peak point in E04](../../examples/guide/en/chapters/cases/E04-lab.md).

## Reading the plots

DOP853 uses an extra safeguard for the first trial step of each segment. Let the linear coefficient at the start of the segment be $L_\mu=-\kappa_\mu/2-i\Delta_\mu$. When $\max|L_\mu|>0$, the first step is at most $1/\max|L_\mu|$. The usual tolerance controller chooses subsequent steps. The safeguard keeps a strong, nearly equilibrated pump from obscuring rapid phase rotation in weak modes. When replaying a sensitive trajectory across software versions, compare the actual step count as well as the observables.

- Linear intracavity intensity is $I_\mu=|a_\mu|^2$ in photons or $|u_\mu|^2$ in normalized units. The default display is $10\log_{10}(I_\mu/I_{\rm ref})$, referenced to one photon or unit normalized intensity. A reference to the pump or strongest line changes with the frame. Exports distinguish the cold-cavity frequency $\omega_\mu$ from the reference frequency $\omega_p(t)+\mu D_1$. The instantaneous frequency also depends on the time derivative of the modal phase.
- The right axis shows $\arg(a_\mu)/(2\pi)$. The relative option subtracts $\arg(a_0)/(2\pi)$ from the same frame and wraps the result into $[-1/2,1/2)$. Values one turn apart represent the same phase. A threshold hides only phase markers, retaining those with $10\log_{10}(I_\mu/\max_\nu I_\nu)\geq G$ for a threshold $G\leq0$ in dB. Zero amplitude has no defined phase.
- Define fast time as $\tau=\theta/D_1$. Over one reference round trip $T_R=2\pi/D_1$, compute $A=\sum_\mu a_\mu e^{i\mu\theta}$ at fixed slow time. A signal at a fixed laboratory observation point requires sampling along $\theta=\phi_\mathrm{obs}-D_1t$. Repeating a single frame cannot reconstruct its evolution. The horizontal coordinate in turns is $x=\theta/(2\pi)=\tau/T_R$. For $L$ reconstruction points, the grid is $x_j=(j-\lfloor L/2\rfloor)/L$ for $j=0,\ldots,L-1$. Circular reordering keeps the origin fixed.
- The fast-time waveform defaults to $|u|^2=(2g_0/\kappa)|A|^2$, with the total pump-mode linewidth $\kappa$. The scale is common to every frame. A calibrated device also offers envelope intensity $|A|^2$ and instantaneous circulating power $\hbar\omega_0|A|^2/T_R$. The period average of the envelope intensity equals the total photon number. The power scale uses a narrowband approximation.
- The slow-time plot weights each mode by its cold-cavity photon energy to give mean circulating power $P_\mathrm{cav}=\sum_\mu\hbar\omega_\mu|a_\mu|^2/T_R$. The stored energy $P_\mathrm{cav}T_R$ excludes nonlinear interaction energy. Different modal photon energies can produce a small difference between this power and the average of the narrowband waveform.
- The through field $b_\mu=\delta_{\mu0}s_\mathrm{in}-\sqrt{\kappa_{\mathrm{ex},\mu}}a_\mu$ has photon flux $|b_\mu|^2$. In the pump mode, subtract the complex amplitudes before squaring. Output power $P_\mathrm{out}=\sum_\mu\hbar[\omega_p(t)+\mu D_1]|b_\mu|^2$ uses reference frequencies. Both comb traces sum only $\mu\ne 0$ to retain weak teeth. The model excludes finite filter bandwidth and detector response. See [reading power and saving eta](projects.md#reading-power-and-saving-eta).
- The half-height count treats the waveform as periodic and counts connected regions strictly above half the global maximum. The full width at half maximum of the main peak uses linear interpolation at the crossings on either side, with the continuous background left in place. The width is undefined if there is no crossing. Two peaks on a high common background can form one region.

Check time-step and mode-window convergence again after changing the mode count, dispersion or step size. RK4 first checks linear stability. During integration, a run fails if the field L2 norm at a sample exceeds twice the sum of the initial norm and the maximum drive amplitude times the elapsed time. In a closed cavity, it also fails if the norm drops below half the initial value. This check detects only large imbalances.

For the last RK4 step in each output interval, pyCME subtracts the sum of the preceding steps in that interval from the interval length. Floating-point subtraction can produce different final steps even when the decimal output interval is an exact multiple of the step size. Exact replay of a sensitive trajectory requires the entire numerical protocol, including the output times. To assess the effect of sampling on peak counts, bandwidth or period estimates, first subsample one dense trajectory, then compare new integrations separately. The [E04 sampling comparison](../../examples/guide/en/chapters/cases/E04-lab.md) gives two sets of measurements and code to reproduce them.


## Checking accuracy when the pump dominates the sidebands

For very small initial perturbations, the pump can dominate the relative error of the full field. When using direct summation in a small mode window as a reference, also compute the relative error with the pump removed. If the reference sidebands vanish, report absolute leakage.

The solver option `nonlinear` defaults to `fft` and also accepts `fft-split`. With $P=a_0$ and $u=A-P$, the cubic term expands as follows.

$$
|A|^2 A=|P|^2P+2|P|^2u+P^2u^*+(u+2P)|u|^2+P^*u^2 .
$$

The split method takes the current value of $P$ at each right-hand-side evaluation. It computes the first three terms directly in mode space. The conjugate term uses the conjugated coefficient at $-\mu$, treating a missing mode as zero. For the remaining terms it applies the same dealiased transform to the sideband field and retains contributions back into the central mode. This reduces the risk of roundoff from transforming a strong continuous background overwhelming weak sidebands. The extra work cannot remove integration or mode-truncation errors.
