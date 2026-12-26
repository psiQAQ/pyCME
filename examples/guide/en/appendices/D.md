# Fourier projection and a proof of the dealiasing bound

## From a product of three fields to a triple sum

Let $I=\{l,l+1,\ldots,r\}$ and $N=r-l+1$. Expand the cubic product, multiply each term by $e^{-i\mu\theta}$ and integrate. By [[eq:fft-project]],

$$
\begin{aligned}
|A|^2A&=\sum_{j,k,q\in I}a_j a_k^*a_q e^{i(j-k+q)\theta},\\
C_\mu&=\sum_{j,k,q\in I}a_j a_k^*a_q\,\delta_{j-k+q,\mu}.
\end{aligned}
$$

The possible output indices span $[2l-r,2r-l]$. Sampling at $M$ equally spaced points replaces the Kronecker condition with $j-k+q-\mu\equiv0\pmod M$. For this congruence to imply ordinary integer equality at every $\mu\in I$, we have to exclude all nonzero multiples of $M$.

$$
|j-k+q-\mu|\le2(r-l)=2N-2.
$$

Thus $M\ge2N-1$ suffices. Take $M=2N-2$ and $N>1$. For the extreme combination $(r,l,r)$ and target $l$, the difference is exactly $M$. Reducing the bound by even one point therefore loses the guarantee for arbitrary inputs. If we want to retain every mode produced by the cubic term, its full support has $3N-2$ entries. The minimum length for dealiasing depends on which output modes we need.

## Independent check

The code deliberately allows a circular convolution that is too short. Compare it with enumeration using integer equality. The only external package needed is NumPy.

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

## What a conservation check can detect

Retain only the Kerr term with real $g_0$. Differentiating the total photon number gives $2\operatorname{Re}(ig_0\sum_\mu a_\mu^*C_\mu)$. In the integral representation the sum is the average of $|A|^4$ over a round trip, which is real, so the derivative vanishes. A discrete circular convolution may preserve the corresponding discrete reality property too. Conservation of total photon number alone can miss wraparound errors. Check the modal derivatives individually.
