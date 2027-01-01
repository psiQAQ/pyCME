# Kerr coupled-mode equations for a single mode family

[简体中文](../theory.md) · **English**

On a first reading, start with the [reader’s guide](../../examples/guide/en/chapters/preface.md) or the [online guide](https://psiqaq.github.io/pyCME/guide/en/). Use three spectral lines to examine the waveform over one round trip, then put the equations below into dimensionless form. E01–E05 cover parameter conversion, manual reproduction and the limits of the evidence. The [source edition includes twelve experiments](../../examples/guide/en/appendices/J.md), including [dark fronts](../../examples/guide/en/chapters/cases/E06.md), [excitation with prescribed mode shifts](../../examples/guide/en/chapters/cases/E07.md) and [bright versus dark conversion](../../examples/guide/en/chapters/cases/E08.md).

## From mode index to complex amplitude

Start with one pump at $\mu=0$. The array stores consecutive integer indices $\mu$ in ascending order, using mode zero as the origin. The squared modulus of $a_\mu$ counts intracavity photons in that mode. Slow time $t$ is in seconds. Below we extend the drive to several lasers on arbitrary retained teeth.

Write the fixed reference angular frequency spacing as $D_1=2\pi\,\mathrm{FSR}$. Both angular frequencies and detunings in the following definitions are in rad/s.

$$
D_\mathrm{int}(\mu)=\omega_\mu-\omega_0-\mu D_1,\qquad
\Delta_\mu(t)=\underbrace{\omega_0-\omega_p(t)}_{\Delta_0(t)}+D_\mathrm{int}(\mu).
$$

Positive $\Delta_0$ denotes red detuning. The reference phase $\int_0^t\omega_p(s)\,ds+\mu D_1t$ already follows the pump through a sweep, so applying a second sweep phase to the drive would count it twice.

Supply integrated dispersion mode by mode or as a polynomial. The device editor displays $D_j/(2\pi)$. Normalization uses the loaded linewidth $\kappa_r$ of one reference mode $r$, with $r=0$ by default.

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

## How several lasers share one mode family

Laser $j$ drives mode $\mu_j$ at angular frequency $\omega_{L,j}$. Define a fixed grid $G_\mu=\omega_0+\mu D_1$ and an additional resonance shift $s_\mu(t)$. The cold resonance is $G_\mu+D_{\rm int}(\mu)+s_\mu$. Subtract the laser frequency from the grid and the resonance to obtain two detunings.

$$
\Delta_{g,j}=G_{\mu_j}-\omega_{L,j},\qquad
\Delta_{c,j}=\Delta_{g,j}+D_{\rm int}(\mu_j)+s_{\mu_j}.
$$

Let laser 1 set the rotating grid $\Omega_\mu=G_\mu-\Delta_{g,1}$. The linear detuning in the CME becomes $\Delta_\mu=\Delta_{g,1}+D_{\rm int}(\mu)+s_\mu$. Each phase advances at $\Omega_{\mu_j}-\omega_{L,j}=\Delta_{g,j}-\Delta_{g,1}$. Integrate over slow time and sum inputs on the same mode to find the incident amplitude $S_\mu$ and drive $B_\mu$.

$$
\begin{aligned}
\Phi_j(t)&=\phi_j+\int_0^t[\Delta_{g,j}(v)-\Delta_{g,1}(v)]\,dv,\\
S_\mu(t)&=\sum_{j:\mu_j=\mu}\sqrt{\frac{P_j(t)}{\hbar\omega_{L,j}(t)}}\,e^{i\Phi_j(t)},\\
B_\mu(t)&=\sqrt{\kappa_{{\rm ex},\mu}}\,S_\mu(t).
\end{aligned}
$$

Replace the final term in the original equation by $B_\mu$. Evaluate the Kerr sum once for the common field. Two equal, frequency-matched drives on one tooth give squared drive relative to one laser of $|1+e^{i(\phi_2-\phi_1)}|^2=2+2\cos(\phi_2-\phi_1)$. Phase offsets of zero, a quarter and half a turn give factors of 4, 2 and 0. Different frequencies make the phase difference evolve. See the [multiple pump example](../../examples/multi_pump.py) and [Chapter 18](../../examples/guide/en/chapters/18.md).

## Normalized notation and physical inputs

For a reference loaded linewidth $\kappa_r>0$ and $g_0>0$, use the following relations to check the inputs of a paper that uses dimensionless variables.

$$
u_\mu=\sqrt{2g_0/\kappa_r}\,a_\mu,\quad
T=\kappa_r t/2,\quad \zeta_\mu=2\Delta_\mu/\kappa_r,\quad
|f|^2=\frac{8g_0\kappa_{\mathrm{ex},0}P_\mathrm{in}}
{\kappa_r^3\hbar\omega_p}.
$$

For each laser $j$, substitute its own coupling rate, power and laser frequency in the single-pump expression above. Use the same $\kappa_r$ throughout. The local readout $2\Delta_{c,j}/\kappa_{\mu_j}$ uses that mode's linewidth and is undefined at zero linewidth. SI inputs use rad/s for detuning. Normalized inputs use $2\Delta/\kappa_r$. See the [project guide](projects.md).

Convert each explicit power node to $X_j=|f_j|^2$ at the laser frequency at that time. Interpolate $X_j$ in normalized inputs and $P_j$ in physical inputs, independently of detuning. The [fixed-power example](fixed-power.md) has one explicit power node. X remains constant after conversion. The device run follows $X(t)/X(0)=\omega_p(0)/\omega_p(t)$ and differs by about 2.636 ppm at the sweep stop. Keep the initial field and detuning path fixed when comparing these drives.

## Why retain direct summation?

Every index in a triplet and every output index must lie in the finite set of retained modes. In small systems, direct triple summation lets you check each term. The FFT implementation follows [Hansson, Modotto and Wabnitz, p. 2](https://arxiv.org/pdf/1307.3428#page=2), who use a Fourier transform over mode index. pyCME adds zero padding for the finite truncation.

For a retained interval $[l,r]$ with $N=r-l+1$, the full support of the cubic term is $[2l-r,2r-l]$. The largest distance in index between a point in this support and a retained mode is $2N-2$. Choosing $M\ge 2N-1$ prevents any out-of-band term from folding onto a retained mode at a distance equal to a nonzero multiple of $M$. Place the coefficients in bins $\mu\bmod M$, compute $A=M\,\mathrm{IFFT}(a)$ and extract the retained coefficients of $\mathrm{FFT}(|A|^2A)/M$. This bound applies specifically to contiguous modes and the cubic nonlinearity. A longer FFT cannot supply the physics of a wider mode window.

When checking convergence with mode window, the default padded length may change with the number of modes. First fix $M$ at a legal value for both windows and vary $N$. Next, hold $N$ fixed and vary only $M$. Changing $M$ can change the order of rounding operations. For short restarts from a common state and continuous integration, see the [error propagation formula](../../examples/guide/en/chapters/24.md) and the [controlled tests at the three-peak point in E04](../../examples/guide/en/chapters/cases/E04-lab.md).

## Reading the plots

DOP853 uses an extra safeguard for the first trial step of each segment. Let the linear coefficient at the start of the segment be $L_\mu=-\kappa_\mu/2-i\Delta_\mu$. When $\max|L_\mu|>0$, the first step is at most $1/\max|L_\mu|$. The usual tolerance controller chooses subsequent steps. The safeguard keeps a strong, nearly equilibrated pump from obscuring rapid phase rotation in weak modes. When replaying a sensitive trajectory across software versions, compare the actual step count as well as the observables.

- Linear intracavity intensity is $I_\mu=|a_\mu|^2$ in photons or $|u_\mu|^2$ in normalized units. The default display is $10\log_{10}(I_\mu/I_{\rm ref})$, referenced to one photon or unit normalized intensity. A reference to the cavity mode driven by pump 1 or the strongest line changes with the frame. Exports distinguish the cold-cavity frequency $\omega_\mu$ from the reference frequency $\Omega_\mu(t)$. The instantaneous frequency also depends on the time derivative of the modal phase.
- The right axis shows $\arg(a_\mu)/(2\pi)$. The relative option subtracts $\arg(a_{\mu_1})/(2\pi)$ from the same frame and wraps the result into $[-1/2,1/2)$. Values one turn apart represent the same phase. A threshold hides only phase markers, retaining those with $10\log_{10}(I_\mu/\max_\nu I_\nu)\geq G$ for a threshold $G\leq0$ in dB. Zero amplitude has no defined phase.
- Define fast time as $\tau=\theta/D_1$. Over one reference round trip $T_R=2\pi/D_1$, compute $A=\sum_\mu a_\mu e^{i\mu\theta}$ at fixed slow time. A signal at a fixed laboratory observation point requires sampling along $\theta=\phi_\mathrm{obs}-D_1t$. Repeating a single frame cannot reconstruct its evolution. The horizontal coordinate in turns is $x=\theta/(2\pi)=\tau/T_R$. For $L$ reconstruction points, the grid is $x_j=(j-\lfloor L/2\rfloor)/L$ for $j=0,\ldots,L-1$. Circular reordering keeps the origin fixed.
- The fast-time waveform defaults to $|u|^2=(2g_0/\kappa_r)|A|^2$, with the reference linewidth $\kappa_r$. The scale is common to every frame. A calibrated device also offers envelope intensity $|A|^2$ and instantaneous circulating power $\hbar\omega_0|A|^2/T_R$. The period average of the envelope intensity equals the total photon number. The power scale uses a narrowband approximation.
- The slow-time trace sums cold modal energies to obtain average circulating power $P_\mathrm{cav}=\sum_\mu\hbar(\omega_\mu+s_\mu)|a_\mu|^2/T_R$. Its energy $P_\mathrm{cav}T_R$ excludes nonlinear interaction energy. Different photon energies can cause a small difference from the average narrowband waveform power.
- The squared modulus of the through field $b_\mu=S_\mu-\sqrt{\kappa_{\mathrm{ex},\mu}}a_\mu$ is photon flux. Through power $P_\mathrm{out}=\sum_\mu\hbar\Omega_\mu|b_\mu|^2$ uses reference frequencies. Unpumped sums count each mode once and exclude every tooth driven anywhere on the path by default. Dynamic classification excludes only currently driven teeth. Exact cancellation still counts as driven when at least one source has positive input power. See [power and η](projects.md#reading-power-and-saving-eta).
- The half-height count treats the waveform as periodic and counts connected regions strictly above half the global maximum. The full width at half maximum of the main peak uses linear interpolation at the crossings on either side, with the continuous background left in place. The width is undefined if there is no crossing. Two peaks on a high common background can form one region.

Recheck step and window convergence after changing the mode count, dispersion or step. RK4 screens linear stability. The solver reports a failure if a balance check detects a field norm greater than twice the initial norm plus twice the drive bound times elapsed time, or below half its initial value in a closed cavity. This only catches gross imbalance.

Fixed-step RK4 advances $n=\lfloor t_{\rm end}/h\rfloor$ complete steps. Save step zero and then every K steps for $1+\lfloor n/K\rfloor$ frames. Neither sampling nor control nodes split steps. Complete steps after the last sample still enter the final state. An RK stage at a jump uses the new value. Check step refinement separately at jumps. DOP853 integrates each control interval to the left limit, restarts with the new value and samples the dense solution at the chosen spacing. See the [Chapter 31 comparison](../../examples/guide/en/chapters/31.md) and [E04](../../examples/guide/en/chapters/cases/E04-lab.md).


## Checking accuracy when the pump dominates the sidebands

For very small initial perturbations, the pump can dominate the relative error of the full field. When using direct summation in a small mode window as a reference, also compute the relative error with the pump removed. If the reference sidebands vanish, report absolute leakage.

The solver option `nonlinear` defaults to `fft` and also accepts `fft-split`. With $P=a_0$ and $u=A-P$, the cubic term expands as follows.

$$
|A|^2 A=|P|^2P+2|P|^2u+P^2u^*+(u+2P)|u|^2+P^*u^2 .
$$

The split method takes the current value of $P$ at each right-hand-side evaluation. It computes the first three terms directly in mode space. The conjugate term uses the conjugated coefficient at $-\mu$, treating a missing mode as zero. For the remaining terms it applies the same dealiased transform to the sideband field and retains contributions back into the central mode. This reduces the risk of roundoff from transforming a strong continuous background overwhelming weak sidebands. The extra work cannot remove integration or mode-truncation errors.

The split always isolates the center mode. With off-center drives the expansion stays exact, but its numerical benefit for weak sidebands must be checked separately.
