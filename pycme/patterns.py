"""Qi et al. (2019), Fig. 5. Preparations and finite-time pattern diagnostics."""

from dataclasses import dataclass
import math
from statistics import NormalDist

import numpy as np
from scipy.optimize import root
from scipy.special import betaincinv

from .dark import cw_levels
from .fourier import _field, fft_length
from .instability import equivalent_cavity
from .model import complex_state, mode_numbers
from .normalized import scales
from .project import CENTER_NOISE, Perturbation, Project, check_budget
from .units import scalar


PRESETS = {
    "E10-roll-v1": ("图灵卷 · 预制 ±8", "Turing rolls · seed ±8"),
    "E10-free-v1": ("自由选态 · 仅微扰", "Free selection · noise only"),
    "E10-train-v1": ("高失谐 · 八脉冲", "High detuning · eight pulses"),
    "E10-cw-v1": ("高失谐 · 连续波", "High detuning · CW"),
}
D2 = (math.tau/50)**2  # D₂/κ, for one round trip of length L=50.


def _stationary_train(mu, f):
    """Eight identical cells at alpha=4, with the first pulse centered at zero."""
    # Work only on multiples of 8. Reflection fixes the free translation.
    k = mu[mu % 8 == 0]
    middle = len(k)//2
    phase = np.arccos(np.sqrt(32)/(np.pi*f))
    guess = (8*np.sqrt(D2/2)*np.exp(1j*phase)
             / np.cosh(.5*np.pi*k[middle:]*np.sqrt(D2/4)))
    guess[0] += cw_levels(4., f**2)[0]

    def residual(x):
        half = x.view(np.complex128)
        u = np.r_[half[:0:-1], half]
        # Full linear convolutions, restricted to the retained Fourier modes.
        full = np.convolve(np.convolve(u, u[::-1].conj()), u)
        cubic = full[len(u)-1:2*len(u)-1]
        rhs = -(1+1j*(4+D2*k**2))*u+1j*cubic+f*(k == 0)
        return rhs[middle:].view(float)

    solution = root(residual, guess.view(float), tol=1.e-12)
    half = solution.x.view(np.complex128)
    error = np.max(abs(residual(solution.x).view(np.complex128)))
    if not np.isfinite(error) or error > 1.e-11 or abs(half[1]) < .01:
        raise ValueError("could not prepare a stationary eight-pulse train")
    field = np.zeros(len(mu), complex)
    field[mu % 8 == 0] = np.r_[half[:0:-1], half]
    return field


def qi(case="roll", *, modes=257, step=.005, seed=42, end=None, sample=1.,
       alpha=None, f=None, initial=None, order=8, rms=1e-6, kick=0.):
    """Prepare a Fig. 5 point or continue from a previous Project's amplitudes.

    f is the real normalized driving amplitude, not X. Time arguments are in T.
    With initial supplied, copy that entire SI field without adding a seed.
    The alternating experiment applies a real +4 amplitude only on its first segment.
    Use 385 modes for the study, 513 or 641 for its width checks (641 is CPU only).
    """
    if case not in ("roll", "free", "train", "cw", "alternating"):
        raise ValueError("unknown Qi preparation")
    if type(modes) is not int or modes < 129 or modes % 2 == 0:
        raise ValueError("expected an odd mode count covering at least ±64")
    if type(order) is not int or not 1 <= order <= modes//2:
        raise ValueError("order must be a positive mode index in the window")
    high = case in ("train", "cw")
    if alpha is None:
        alpha = 4.4 if high else 1.
    if f is None:
        f = 2.3 if high else 1.15
    if end is None:
        end = 80. if high else 160.
    alpha = scalar(alpha, "alpha")
    f = scalar(f, "f", positive=True)
    end = scalar(end, "end", positive=True)
    sample = scalar(sample, "sample", positive=True)
    step = scalar(step, "step", positive=True)
    intervals = max(1, math.ceil(end/sample))
    check_budget(modes, intervals+1)
    mu = np.arange(modes) - modes//2
    model = equivalent_cavity(mu, alpha, -2*D2, f**2, math.tau*200e6)
    rate, factor = scales(model)
    if case == "alternating":
        if alpha != 4. or f not in (2.38, 2.39, 2.40) or order != 8 or modes not in (385, 513, 641):
            raise ValueError("alternating probes require the eight-pulse Fig. 6 control")
        if kick != 0 and initial is not None:
            raise ValueError("the mode +4 kick is only applied to the initial stationary field")
        if initial is None:
            field = _stationary_train(mu, f)
            field[mu == 4] += scalar(kick, "kick")
            initial = field/factor
    elif kick != 0:
        raise ValueError("the mode +4 kick applies only to the alternating train")
    if initial is None:
        noise = Perturbation(seed=seed, rms=rms, mu_min=-64, mu_max=64, algorithm=CENTER_NOISE)
        field = noise.field(mu)
        background = cw_levels(alpha, f**2)
        field[model.pump_index] += background[0]
        if case == "roll":
            field[abs(mu) == order] += .01
        elif case == "train":
            if len(background) != 3 or 8*alpha > np.pi**2*f**2:
                raise ValueError("pulse train requires a lower CW branch and a real pulse phase")
            # Translated E05 pulses retain only multiples of the pulse count.
            selected = mu % order == 0
            phase = np.arccos(np.sqrt(8*alpha)/(np.pi*f))
            z = np.exp(-np.pi/2 * abs(mu[selected]) * np.sqrt(D2/alpha))
            field[selected] += order*np.sqrt(D2/2)*np.exp(1j*phase)*2*z/(1+z*z)
        initial = field/factor
    return Project(model, initial, np.linspace(0., end, intervals+1)/rate,
                   normalized=True, method="RK4", nonlinear="fft-split", step=step/rate)


def example(preset):
    """Build one of the four versioned teaching inputs."""
    if preset not in PRESETS:
        raise ValueError("unknown Qi preset")
    # Narrow pulses need a wider window to resolve the initial transient.
    if preset == "E10-train-v1":
        project = qi("train", modes=385, step=.0025)
    else:
        project = qi(preset.split("-")[1])
    project.preset = preset
    return project


@dataclass(frozen=True)
class PatternMetrics:
    """Single-frame observations. Circular peak gaps are in turns."""

    spacing: int | None
    peak_count: int
    gaps: tuple[float, ...]
    strongest_pair: int | None
    harmonic_ratio: float | None
    off_lattice: float | None
    comb_fraction: float


def pattern_metrics(mu, amplitudes, *, order=None, size=None, threshold_db=-30.):
    """Measure a pump-centred comb without assuming that its strongest pair is fundamental.

    Require a resolved fundamental pair and no resolved line off its lattice.
    The threshold is relative to the strongest non-pump power. For diagnostics
    on a specified lattice, order overrides the ratio and off-lattice reference
    only. The ratio is P(+2k)/P(+k), and both fractions use the total field.
    """
    modes = mode_numbers(mu)
    state = complex_state(amplitudes, modes.size)
    if order is not None and (type(order) is not int or order <= 0):
        raise ValueError("order must be a positive integer")
    threshold_db = scalar(threshold_db, "threshold_db")
    if threshold_db >= 0:
        raise ValueError("expected a negative dB threshold")
    size = fft_length(max(8192, 8*modes.size) if size is None else size, modes.size)
    scale = np.max(np.maximum(abs(state.real), abs(state.imag)))
    if scale == 0:
        return PatternMetrics(None, 0, (), None, None, None, 0.)
    state = state/scale
    power = abs(state)**2
    total = power.sum()
    pump = -int(modes[0])
    power[pump] = 0.
    comb_fraction = float(power.sum()/total)
    if comb_fraction <= 1e-8:
        return PatternMetrics(None, 0, (), None, None, None, comb_fraction)

    radius = min(pump, int(modes[-1]))
    strongest = None
    if radius:
        pair_power = power[pump+1:pump+1+radius] + power[pump-radius:pump][::-1]
        if pair_power.max() > 0:
            strongest = int(np.argmax(pair_power)) + 1
    cutoff = power.max()*10**(threshold_db/10)
    lines = modes[(power >= cutoff) & (power > 0)]
    fundamental = int(abs(lines).min())
    spacing = None
    if fundamental in lines and -fundamental in lines and not (lines % fundamental).any():
        spacing = fundamental
    k = spacing if order is None else order
    harmonic_ratio = off_lattice = None
    if k is not None:
        off_lattice = float(power[modes % k != 0].sum()/total)
        if 2*k <= modes[-1] and power[pump+k] >= cutoff and power[pump+k] > 0:
            harmonic_ratio = float(power[pump+2*k]/power[pump+k])

    intensity = abs(_field(state, modes % size, size))**2
    gaps = ()
    if np.ptp(intensity) > 1e-12*intensity.max():
        middle = (intensity.min()+intensity.max())/2
        peaks = np.flatnonzero((intensity > np.roll(intensity, 1))
                               & (intensity >= np.roll(intensity, -1))
                               & (intensity > middle))
        if len(peaks):
            gaps = tuple(float(x) for x in np.diff(peaks, append=peaks[0]+size)/size)
    return PatternMetrics(spacing, len(gaps), gaps, strongest, harmonic_ratio,
                          off_lattice, comb_fraction)


def wilson(count, n):
    """Two-sided 95% Wilson score interval for a single binomial proportion."""
    if type(count) is not int or type(n) is not int or n < 1 or not 0 <= count <= n:
        raise ValueError("expected an integer count between 0 and a positive sample size")
    z = NormalDist().inv_cdf(.975)
    center = count + z*z/2
    half = z*math.sqrt(count*(1-count/n) + z*z/4)
    return (0. if count == 0 else (center-half)/(n+z*z),
            1. if count == n else (center+half)/(n+z*z))


def _conservative_difference(gains, losses, n):
    # Each direction of discordance has a binomial marginal. Two 97.5%
    # Clopper-Pearson intervals cover both probabilities with at least 95%.
    def bounds(count):
        lo = 0. if count == 0 else betaincinv(count, n-count+1, .0125)
        hi = 1. if count == n else betaincinv(count+1, n-count, .9875)
        return lo, hi

    gain_lo, gain_hi = bounds(gains)
    loss_lo, loss_hi = bounds(losses)
    return float(gain_lo-loss_hi), float(gain_hi-loss_lo)


def paired_statistics(before, after, *, target="8", seed=42, draws=10000):
    """Compare the same ordered seeds, counting all outcomes in the denominator.

    Use explicit labels for unresolved and failed trajectories. The probability
    difference is after minus before. Bootstrap entire pairs, not two samples.
    """
    if isinstance(before, str) or isinstance(after, str):
        raise ValueError("expected two sequences of classification labels")
    before, after = list(before), list(after)
    n = len(before)
    if n == 0 or n != len(after):
        raise ValueError("expected equal nonempty lists of paired results")
    if not all(isinstance(s, str) and s.strip() for s in [target, *before, *after]):
        raise ValueError("each outcome needs an explicit nonempty label")
    if type(seed) is not int or seed < 0 or type(draws) is not int or draws < 2:
        raise ValueError("expected a nonnegative seed and at least two bootstrap draws")

    transitions = {}
    gains = losses = 0
    for left, right in zip(before, after, strict=True):
        row = transitions.setdefault(left, {})
        row[right] = row.get(right, 0) + 1
        gains += int(left != target and right == target)
        losses += int(left == target and right != target)

    def summary(labels):
        count = labels.count(target)
        return dict(count=count, rate=count/n, interval=wilson(count, n))

    # Per-seed differences take only -1, 0, +1. Drawing the counts is the
    # same paired bootstrap and avoids allocating a draws × n index table.
    probabilities = np.array([losses, n-gains-losses, gains])/n
    rng = np.random.Generator(np.random.PCG64(seed))
    samples = rng.multinomial(n, probabilities, size=draws)
    limits = np.quantile((samples[:, 2]-samples[:, 0])/n, [.025, .975])
    interval = (float(limits[0]), float(limits[1]))
    method = "paired-bootstrap"
    if interval[0] == interval[1]:
        interval = _conservative_difference(gains, losses, n)
        method = "bonferroni-clopper-pearson"
    return dict(n=n, transitions=transitions, target=target,
                before=summary(before), after=summary(after),
                gains=gains, losses=losses, difference=(gains-losses)/n,
                interval=interval, method=method, seed=seed, draws=draws)
