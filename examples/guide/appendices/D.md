# 傅里叶投影与去混叠的证明

## 从三模乘积回到三重求和

令 $I=\{l,l+1,\ldots,r\}$，$N=r-l+1$。把三次乘积展开，逐项乘 $e^{-i\mu\theta}$ 再积分。根据 [[eq:fft-project]]，有

$$
\begin{aligned}
|A|^2A&=\sum_{j,k,q\in I}a_j a_k^*a_q e^{i(j-k+q)\theta},\\
C_\mu&=\sum_{j,k,q\in I}a_j a_k^*a_q\,\delta_{j-k+q,\mu}.
\end{aligned}
$$

所有可能的输出模号位于 $[2l-r,2r-l]$。用 $M$ 个等距点时，Kronecker 条件改成 $j-k+q-\mu\equiv0\pmod M$。要让它在全部 $\mu\in I$ 上等价于整数等号，需要排除非零的 $M$ 倍数。

$$
|j-k+q-\mu|\le2(r-l)=2N-2.
$$

因此 $M\ge2N-1$ 足够。取 $M=2N-2$ 且 $N>1$，极端组合 $(r,l,r)$ 对目标 $l$ 给出的差恰为 $M$，说明再少一点就不再对所有输入成立。若要同时保留三次项生成的全部模式，完整支集有 $3N-2$ 个位置。去混叠的最小长度取决于所要输出的模集合。

## 独立核对

用下面的代码故意允许过短的周期卷积，与枚举的整数等号比较。运算只需要 NumPy。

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

## 守恒量自检的能力

只保留 Kerr 项和实数 $g_0$，对总光子数求导得 $2\operatorname{Re}(ig_0\sum_\mu a_\mu^*C_\mu)$。从积分形式看，和式等于一圈的 $|A|^4$ 平均值，必为实数，所以导数为零。离散周期卷积也可能保持相应离散实数性质。仅凭总光子数不变仍发现不了某些回卷错误，必须逐项核对模态导数。
