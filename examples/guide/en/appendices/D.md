# Fourier projection and a proof of the dealiasing bound

Why does a cubic Kerr term for $N$ retained modes need more sample points? Project the same term twice. Integration gives the desired coefficients and a finite sum gives what the FFT returns. The discrepancy occurs at identifiable mode indices, which lets us predict aliasing by hand.

## D.1 Continuous and discrete orthogonality

The angular coordinate $\theta$ runs once around the ring in radians. The complex amplitude $a_j$ belongs to mode $j$, and $|a_j|^2$ counts its photons. Synthesize the field as $A(\theta)=\sum_{j\in I}a_j e^{ij\theta}$. For integer $h$ the basic projection integral can be evaluated directly.

$$
\frac{1}{2\pi}\int_0^{2\pi} e^{ih\theta}\,d\theta
=\begin{cases}
1,& h=0,\\
(e^{2\pi i h}-1)/(2\pi i h)=0,& h\ne0 .
\end{cases}
$$

Use $M$ distinct, equally spaced points $\theta_n=2\pi n/M$ with $0\le n<M$. Set $z=e^{2\pi i h/M}$. For $z\ne1$, multiplying the geometric sum by $1-z$ cancels its internal terms and leaves $1-z^M=0$. If $z=1$, every term is 1. Thus

$$
\frac1M\sum_{n=0}^{M-1} e^{ih\theta_n}
=\begin{cases}
1,&h=pM,\quad p\in\mathbb Z,\\
0,&h\notin M\mathbb Z .
\end{cases}
$$

Two mode indices that differ by a multiple of $M$ generate identical phase sequences on this sample grid.

## D.2 Which modes can the cubic product generate?

Let $I=\{l,l+1,\ldots,r\}$ and $N=r-l+1$. The lower bound $l$ and upper bound $r$ need not be symmetric about zero. Expand $AA^*A$. Conjugating the middle factor reverses its mode index. Multiply each term by $e^{-i\mu\theta}$ and integrate as in [[eq:fft-project]], using continuous orthogonality with $h=j-k+q-\mu$.

$$
\begin{aligned}
|A|^2A&=\sum_{j,k,q\in I}a_j a_k^*a_q e^{i(j-k+q)\theta},\\
C_\mu&=\sum_{j,k,q\in I}a_j a_k^*a_q\,\delta_{j-k+q,\mu}.
\end{aligned}
$$

Choosing $(j,k,q)=(l,r,l)$ gives the smallest output $2l-r$, and $(r,l,r)$ gives the largest $2r-l$. Sums of consecutive integer intervals remain consecutive. The full output band thus has $(2r-l)-(2l-r)+1=3N-2$ possible positions. Zero amplitudes and cancellations can reduce the occupied subset.

## D.3 When is the retained band clear of folded copies?

In the discrete projection every term satisfying $j-k+q-\mu=pM$ contributes. Denote the coefficients of the full cubic product by $C_\nu$. The discrete result is $\widetilde C_\mu=\sum_{p\in\mathbb Z}C_{\mu+pM}$. Since we request only $\mu\in I$, every copy shifted by a nonzero multiple of the sample count must miss this band. Compare the largest output with the lowest target and repeat in the opposite direction.

$$
|j-k+q-\mu|\le2(r-l)=2N-2.
$$

Thus $M\ge2N-1$ suffices. Take $M=2N-2$ and $N>1$. For the extreme combination $(r,l,r)$ and target $l$, the difference is exactly $M$. Reducing the bound by even one point therefore loses the guarantee for arbitrary inputs. If we want to retain every mode produced by the cubic term, its full support has $3N-2$ entries. The minimum length for dealiasing depends on which output modes we need.

The result assumes consecutive indices, a cubic product, embedding by the residue of each index and extraction of the same retained band. For a quintic term, sparse modes or selected outputs, compare the new support with the requested targets again. When $N=1$, one sample suffices for a constant field.

## D.4 Direct summation and the limits of conservation checks

Take $I=\{-1,0,1\}$ and assign $a=(1,0,1)$ in ascending order. Then $A=e^{-i\theta}+e^{i\theta}$ is real. Its binomial expansion gives

$$
|A|^2A=A^3=e^{-3i\theta}+3e^{-i\theta}+3e^{i\theta}+e^{3i\theta}.
$$

The correct retained result is $(3,0,3)$. With $M=3$ both outside lines $\pm3$ fold to the pump, giving $(3,2,3)$. With $M=4$ they fold to opposite edges, giving $(4,0,4)$. The Euclidean errors are $2$ and $\sqrt2$. Testing only the pump would miss the second error.

The code deliberately allows a circular convolution that is too short. Compare it with enumeration using integer equality. The only external package needed is NumPy.

Array positions and physical indices are distinct. Store negative modes at their nonnegative residues modulo the sample count. NumPy's inverse transform includes $1/M$, so multiply by $M$ to reconstruct the field. Its forward transform is unscaled, so divide by $M$ for projection.

```python
from itertools import product
import numpy as np

modes = np.arange(-1, 2)
a = np.array([1, 0, 1], dtype=complex)
c = np.zeros_like(a)
for j, k, q in product(range(len(a)), repeat=3):
    mu = modes[j] - modes[k] + modes[q]
    if modes[0] <= mu <= modes[-1]:
        c[mu - modes[0]] += a[j] * a[k].conjugate() * a[q]
for m in (3, 4, 5, 8):
    b = np.zeros(m, dtype=complex)
    b[modes % m] = a
    field = m * np.fft.ifft(b)
    got = np.fft.fft(abs(field)**2 * field)[modes % m] / m
    print(m, got, np.linalg.norm(got - c))
    if m >= 5:
        np.testing.assert_allclose(got, c, atol=1e-13)
```

### What a conservation check can detect

Write $N_{\rm ph}=\sum_{\mu\in I}|a_\mu|^2$. Differentiate using $\dot a_\mu=ig_0 C_\mu$ and its conjugate, with real $g_0$, to obtain

$$
\begin{aligned}
\dot N_{\rm ph}
&=2\operatorname{Re}\left(ig_0\sum_{\mu\in I}a_\mu^*C_\mu\right),\\
\sum_{\mu\in I}a_\mu^*C_\mu
&=\frac1{2\pi}\int_0^{2\pi}
\underbrace{\sum_{\mu\in I} a_\mu^*e^{-i\mu\theta}}_{A^*(\theta)}
|A|^2A\,d\theta
=\frac1{2\pi}\int_0^{2\pi}|A|^4\,d\theta .
\end{aligned}
$$

The integral is real. Multiplication by $ig_0$ therefore leaves zero real part. Replacing the integral with a discrete average preserves this argument. In the example the exact and four-point inner products are $6$ and $8$. Both pass the photon-number check. In the [Fourier calculation](#fourier), compare each mode against direct summation before checking conservation. Increasing the display resolution cannot undo a fold that occurred during derivative evaluation.
