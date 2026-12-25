# 积分收敛和统计不确定度

## 单步误差如何逐步累积

对线性方程 $\dot a=sa$，令 $z=sh$。RK4 的一步因子 $R_4(z)$ 是指数函数的四次 Taylor 截断。局部差为 $e^z-R_4(z)=z^5/120+O(z^6)$。重复 $n$ 次后，振幅比和相位差分别为

$$
r_n=\exp\left[n\left(\ln|R_4(z)|-\operatorname{Re}z\right)\right],
\quad \Delta\phi_n=n\left[\arg R_4(z)-\operatorname{Im} z\right].
$$

相位需在与精确旋转对应的连续分支上比较。虚轴上 $|R_4(iy)|^2=(1-y^2/2+y^4/24)^2+(y-y^3/6)^2$，故非零 $|y|\le\sqrt8$ 时不放大，区间内部仍有额外衰减。[实测高模阻尼](#damping)展示了它的积累。

若目标量 $Q_h=Q+C h^p+o(h^p)$，则 $Q_{h/2}-Q\approx (Q_h-Q_{h/2})/(2^p-1)$。与 [[eq:observed-order]] 一起用。只有领先项确实主导时才可据此估误差。若两个均值来自独立随机样本，差还含抽样误差。

## 一次命中与没有命中

对固定协议、独立同分布的 Bernoulli 试验，设 $k$ 次成功、样本数 $n$、双侧置信水平 $1-\gamma$。对二项尾概率反演，Clopper–Pearson 区间为 [@lab-cp]

$$
\begin{aligned}
L&=\begin{cases}0,&k=0,\\B^{-1}_{\gamma/2}(k,n-k+1),&k>0,\end{cases}\\
U&=\begin{cases}1,&k=n,\\B^{-1}_{1-\gamma/2}(k+1,n-k),&k<n.\end{cases}
\end{aligned}
$$

$B_q^{-1}(a,b)$ 表示 Beta 分布的 $q$ 分位数。若 $k=0$，由 $(1-U)^n=\gamma/2$ 得上限 $1-(\gamma/2)^{1/n}$。两次试算均未命中时上限约 84.2%。用独立 SciPy 实现核对 11/1000 的区间如下。

```python
from scipy.stats import binomtest
print(binomtest(11, 1000).proportion_ci(confidence_level=0.95, method="exact"))
```

置信区间描述在相同抽样方案下反复使用区间构造规则的覆盖性质。它不会自动覆盖器件标定误差、噪声模型的不确定性和分类偏差。

## 配对比较与转移矩阵

对第 $i$ 份初场，记 $Z_i=Y_{Bi}-Y_{Ai}$，其取值为 $-1,0,1$。若 $n_{01}$ 表示 A 失败、B 成功的对数，则

$$
\widehat\Delta=\frac{n_{01}-n_{10}}{n},\quad
\widehat{\mathrm{SE}}=\sqrt{\frac{n_{01}+n_{10}-n\widehat\Delta^2}{n(n-1)}}.
$$

这个式子利用了 $Z_i^2$ 只在不一致时为 1。要求不同对独立，且 $n>1$。第 31 章的教学例子给出 $\widehat\Delta=0.10$，标准误约 0.0522。若检验两方向不一致的概率是否相同，给定不一致总数，在零假设下一个方向的计数服从 $\operatorname{Binomial}(n_{01}+n_{10},1/2)$。当没有不一致对时不做这个条件检验。

多种峰数时保留完整转移矩阵。边际分布相同仍可有许多非对角项。跨后端若只保留了两份频数，不能据此恢复逐个种子的转移配对。

## 累计分布的误差带

经验累计分布记为 $\hat F_n$。在独立同分布条件下，DKW 不等式给出 [@lab-dkw]

$$
\Pr\left(\sup_x|\hat F_n(x)-F(x)|>\epsilon\right)\le 2e^{-2n\epsilon^2}.
$$

给两组数据分别分配总失败概率的一半，取 $\gamma=0.05$，每组误差半径为 $\sqrt{\ln(80)/(2n)}$。用三角不等式把两个半径与已论证的数字化误差上限相加，就得到 [E03 对照](#checkCounts)中的保守分辨尺度。对同一组种子作配对时，两列各自仍须满足相应抽样条件。若原论文未公开尾部的处理、判据或采样分布，不能把这条界当作等价证明。
