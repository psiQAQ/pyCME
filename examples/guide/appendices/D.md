# 傅里叶投影与去混叠的证明

在环上只保留 $N$ 个模，为什么算一次三次 Kerr 项却要更多的采样点？先把同一项投影两次。连续积分给出需要的系数，有限求和给出 FFT 实际返回的系数。两者只在某些模号上有差别，这正是可以用手算找出的混叠。

## D.1　连续积分和离散求和各自保留什么？

$\theta$ 是绕环一周的角坐标，单位为弧度。$a_j$ 是模号 $j$ 的复幅度，$|a_j|^2$ 是该模式的光子数。用 $A(\theta)=\sum_{j\in I}a_j e^{ij\theta}$ 合成场。给定整数 $h$，投影的基本积分可以直接计算。

$$
\frac{1}{2\pi}\int_0^{2\pi} e^{ih\theta}\,d\theta
=\begin{cases}
1,& h=0,\\
(e^{2\pi i h}-1)/(2\pi i h)=0,& h\ne0 .
\end{cases}
$$

换成 $M$ 个不同的等距点 $\theta_n=2\pi n/M$，其中 $0\le n<M$。令 $z=e^{2\pi i h/M}$。当 $z\ne1$ 时，用 $1-z$ 乘以几何级数会消去中间各项，剩下 $1-z^M=0$。当 $z=1$ 时，每项都是 1。因此

$$
\frac1M\sum_{n=0}^{M-1} e^{ih\theta_n}
=\begin{cases}
1,&h=pM,\quad p\in\mathbb Z,\\
0,&h\notin M\mathbb Z .
\end{cases}
$$

两个模号只要相差整数个 $M$，就会在这组采样点上产生相同的相位序列。

## D.2　三次乘积会生成哪些模号？

令 $I=\{l,l+1,\ldots,r\}$，$N=r-l+1$，下界 $l$ 与上界 $r$ 无须关于零对称。展开 $AA^*A$，中间的共轭把模号的符号反转。逐项乘 $e^{-i\mu\theta}$，按 [[eq:fft-project]] 积分，用上式中的连续正交性取 $h=j-k+q-\mu$，得到

$$
\begin{aligned}
|A|^2A&=\sum_{j,k,q\in I}a_j a_k^*a_q e^{i(j-k+q)\theta},\\
C_\mu&=\sum_{j,k,q\in I}a_j a_k^*a_q\,\delta_{j-k+q,\mu}.
\end{aligned}
$$

选择 $(j,k,q)=(l,r,l)$ 得最小输出 $2l-r$，选择 $(r,l,r)$ 得最大输出 $2r-l$。由于输入是连续整数，每个取值区间的和仍是连续整数区间。故完整输出带共有 $(2r-l)-(2l-r)+1=3N-2$ 个可能位置。个别振幅为零或相互抵消，只会减少实际非零的位置。

## D.3　保留带在什么条件下不碰到折回复本？

在离散投影中，$j-k+q-\mu=pM$ 的每一项都会贡献。若把完整三次乘积的系数记为 $C_\nu$，离散结果就是 $\widetilde C_\mu=\sum_{p\in\mathbb Z}C_{\mu+pM}$。我们只取 $\mu\in I$，因此只需保证向左右平移了非零整数倍采样长度的复本落在保留带外。比较最大输出与最小目标模号，反向同理。

$$
|j-k+q-\mu|\le2(r-l)=2N-2.
$$

因此 $M\ge2N-1$ 足够。取 $M=2N-2$ 且 $N>1$，极端组合 $(r,l,r)$ 对目标 $l$ 给出的差恰为 $M$，说明再少一点就不再对所有输入成立。若要同时保留三次项生成的全部模式，完整支集有 $3N-2$ 个位置。去混叠的最小长度取决于所要输出的模集合。

上述条件只适用于连续模号、三次乘积、按模号余数嵌入再取回同一保留带的计算。若换成五次非线性、稀疏模号或只问某几个输出，要重新求支集和目标集合的距离。若 $N=1$，常数场用一个采样点就能准确投影。

## D.4　用直接求和与守恒量分别检查什么？

取 $I=\{-1,0,1\}$，按升序给出 $a=(1,0,1)$。则 $A=e^{-i\theta}+e^{i\theta}$ 是实函数。用二项式展开，

$$
|A|^2A=A^3=e^{-3i\theta}+3e^{-i\theta}+3e^{i\theta}+e^{3i\theta}.
$$

保留带的正确结果为 $(3,0,3)$。若 $M=3$，两条带外线 $\pm3$ 都折回零模，故得到 $(3,2,3)$。若 $M=4$，它们各自折回另一侧的边缘，得到 $(4,0,4)$。两种错误的二范数分别是 $2$ 与 $\sqrt2$。这也解释了为什么只检查泵模会漏掉第二种错误。

用下面的代码故意允许过短的周期卷积，与枚举的整数等号比较。运算只需要 NumPy。

这里数组位置与模号分开。负模号按除以采样长度的非负余数写入数组。NumPy 的逆变换自带 $1/M$，恢复场时要乘 $M$。正变换不带比例，做投影时再除以 $M$。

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

### 守恒量自检的能力

记 $N_{\rm ph}=\sum_{\mu\in I}|a_\mu|^2$。微分时用 $\dot a_\mu=ig_0 C_\mu$ 与它的共轭，且 $g_0$ 为实数，得到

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

积分是实数，乘 $ig_0$ 后实部为零。把积分换成采样点的平均，推导仍成立。上例中准确结果与四点结果给出的内积分别是 $6$ 和 $8$，两者都是实数，都能通过总光子数检查。回到[傅里叶计算](#fourier)时，先按模号逐项与直接求和比较，再检查守恒量。增加显示波形的采样点无法修复求导时已经折回的分量。
