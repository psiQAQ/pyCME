# 三阶非线性哈密顿量、模式重叠与单光子频移

本附录要回答两个容易被藏在耦合常数里的问题。为什么正 Kerr 折射率对应哈密顿量里的负号？为什么单光子频移公式里会出现有效体积，而四个不同模式之间还要算重叠？

以下限于无磁、透明、局部、瞬时响应的标量介质，忽略材料在所用窄带内的频散对模能量归一化的修正。对于强色散、各向异性或强纵向场的结构，需要从相应能量密度和张量响应重新计算。单一的标量有效面积未必足够。

## B.1　固定电位移，非线性能量为什么带负号？

先固定空间位置。$E$ 是电场强度，单位 $\mathrm{V/m}$，$D$ 是电位移，单位 $\mathrm{C/m^2}$，$\varepsilon_0$ 是真空介电常数，$n$ 是线性折射率，$\chi^{(3)}$ 是标量三阶电极化率，单位 $\mathrm{m^2/V^2}$。以下只跟踪小量 $|\varepsilon_0\chi^{(3)}E^2/\varepsilon|\ll1$ 的一阶影响。

在一点上写本构关系 $D=\varepsilon E+\varepsilon_0\chi^{(3)}E^3$，其中 $\varepsilon=\varepsilon_0 n^2$。用电位移 $D$ 和磁感应强度 $B$ 表示能量，电场部分满足 $du_e=E\,dD$。下一步要求出电场关于电位移的三阶近似。

设 $E=aD+bD^3+O(D^5)$。将其代入本构关系，三次方中凡是含 $b$ 的项都至少是五阶。把一次和三次系数分别与左侧比较，

$$
\begin{aligned}
D&=\varepsilon aD+(\varepsilon b+\varepsilon_0\chi^{(3)}a^3)D^3+O(D^5),\\
a&=1/\varepsilon,\qquad
b=-\varepsilon_0\chi^{(3)}a^3/\varepsilon .
\end{aligned}
$$

当 $\chi^{(3)}>0$ 时，在相同的电位移下，所需电场的绝对值比线性情形小。把求出的系数代回，

$$
E(D)=\frac{D}{\varepsilon}
-\frac{\varepsilon_0\chi^{(3)}}{\varepsilon^4}D^3
+O(D^5).
$$

代回原本构关系，两个三次项刚好抵消。积分得到

<!-- eq:cav-energy-density -->

$$
u_e(D)=\int_0^D E(D')\,dD'
=\frac{D^2}{2\varepsilon}
-\frac{\varepsilon_0\chi^{(3)}}{4}
\left(\frac{D}{\varepsilon}\right)^4+O(D^6).
$$

因此一阶非线性修正为负。也可以把同一能量写成物理电场 $E$ 的函数，此时 $\int_0^E E'(dD/dE')dE'$ 给出正的 $3\varepsilon_0\chi^{(3)}E^4/4$。两式等价，前提是把线性储能里的变量也一并变换。若在后一式中直接把完整物理电场当作自由振子的线性组合，就会错过这一步。参看 [@cav-quesada2017] 预印本式 (6d)、(8)–(10)。

作一次反向检查。把 $D(E)$ 代回第一项，$D^2/(2\varepsilon)=\varepsilon E^2/2+\varepsilon_0\chi^{(3)}E^4+O(E^6)$。第二项贡献 $-\varepsilon_0\chi^{(3)}E^4/4$，相加正好给出 $3/4$。能量密度 $u_e$ 的单位始终是 $\mathrm{J/m^3}$。

## B.2　四模重叠与简并因子怎样进入方程？

先把能量密度对体积积分，再从场的四次乘积中找出每一组模式的系数。下标 $j,k,l,m$ 遍历保留的模式，$\omega_j$ 是正的冷腔角频率，$\hat c_j$ 是[模式振子](#A)的湮灭算符。此处归一化权重用相对介电常数，故 $f_j$ 的量纲为 $\mathrm{m^{-3/2}}$。

记 $\hat E_{\rm lin}=\hat D/\varepsilon$，它是未扰动的线性场。取模函数 $f_j(\mathbf r)$ 满足 $\int n^2 f_j^*f_k\,dV=\delta_{jk}$。把恒定的相位吸收入算符，在本节采用

$$
\hat E_{\rm lin}^{(+)}
=\sum_j\sqrt{\frac{\hbar\omega_j}{2\varepsilon_0}}\,f_j\hat c_j,
\qquad
\hat E_{\rm lin}=\hat E_{\rm lin}^{(+)}+\hat E_{\rm lin}^{(-)},\qquad
\hat E_{\rm lin}^{(-)}=(\hat E_{\rm lin}^{(+)})^\dagger .
$$

这里正频部分与[实场三次方](../chapters/07.md)中的峰值复振幅相差因子 2。在线性场中，正频和负频相乘后做空间积分，自由场的电能和磁能共同给出每个光子 $\hbar\omega_j$ 的能量。

把上式代入 [[eq:cav-energy-density]] 的四次项。若所有保留模式都在同一个光频带，含三个产生算符和一个湮灭算符等项在相互作用绘景中快速振荡。旋波近似只保留两次产生、两次湮灭的组合。四个位置选两个有 $\binom42=6$ 种排法。转成正规序时低阶修正并入共振频率和能量零点，四次项为

$$
\hat H_K=-\frac{6\varepsilon_0}{4}\int\chi^{(3)}(\mathbf r)
\left(\hat E_{\rm lin}^{(-)}\right)^2
\left(\hat E_{\rm lin}^{(+)}\right)^2dV .
$$

两个负频因子给出 $f_j^*f_k^*$ 和两个产生算符，两个正频因子给出 $f_l f_m$ 和两个湮灭算符。四个根号与原来的系数相乘，

$$
-\frac{6\varepsilon_0}{4}
\frac{\hbar^2\sqrt{\omega_j\omega_k\omega_l\omega_m}}{4\varepsilon_0^2}
=-\frac{\hbar}{2}
\frac{3\hbar\sqrt{\omega_j\omega_k\omega_l\omega_m}}{4\varepsilon_0}.
$$

提取 $-\hbar/2$ 后，剩余系数与空间积分的乘积定义为 $g_{jklm}$，其单位是角频率。

<!-- eq:cav-overlap -->

$$
\begin{aligned}
\hat H_K&=-\frac{\hbar}{2}\sum_{j,k,l,m}
g_{jklm}\,\hat c_j^\dagger\hat c_k^\dagger\hat c_l\hat c_m,\\
g_{jklm}&=\frac{3\hbar\sqrt{\omega_j\omega_k\omega_l\omega_m}}{4\varepsilon_0}
\int \chi^{(3)}(\mathbf r) f_j^* f_k^* f_l f_m\,dV .
\end{aligned}
$$

对实 $\chi^{(3)}$，交换两组模式指标满足 $g_{jklm}=g_{lmjk}^*$，这是哈密顿量厄米性的直接检查。若环的非线性和横向截面沿方位角均匀，积分自带 $j+k=l+m$ 的限制。若已在 $g_{jklm}$ 里保留完整角向积分，就无须另算一遍角向重叠。

为什么哈密顿量里还要除以 2？求某个模式 $r$ 的运动时，对易子可以击中任一个产生算符。由于交换 $j,k$ 不改变积分，两项贡献相同。

$$
\begin{aligned}
[\hat c_r,\hat c_j^\dagger\hat c_k^\dagger]
&=\delta_{rj}\hat c_k^\dagger+\delta_{rk}\hat c_j^\dagger,\\
\left.\dot{\hat c}_r\right|_K
&=\frac{[\hat c_r,\hat H_K]}{i\hbar}
=i\sum_{k,l,m}g_{rklm}\hat c_k^\dagger\hat c_l\hat c_m .
\end{aligned}
$$

取相干场近似，将三个算符乘积的平均值分解为三个平均幅度的乘积。角向因子 $e^{i(l+m-r-k)\theta}$ 在一圈上积分，只留下 $l-k+m=r$。若 $l\ne m$，交换两个入射模式在有序求和中出现两次。若 $l=m$，只有一项。于是两个不同模式间的交叉相位调制在等重叠近似下有两倍权重。

## B.3　何时可以把重叠积分换成常数 g₀？

设整个光场所在区域具有近似相同的 $n_0$ 与 $\chi^{(3)}$，四个频率都接近 $\omega_0$，且横向模式形状可以用同一个未归一化场 $u$ 表示。以下只考虑满足角向匹配的组合。

由归一化条件，$f_0=u/(n_0\sqrt{\int|u|^2dV})$。将它取模四次方再积分，任意非零的场标度都会约掉。

$$
\int |f_0|^4dV
=\frac{\int |u|^4dV}{n_0^4\left(\int|u|^2dV\right)^2}
=\frac{1}{n_0^4 V_{\rm eff}}.
$$

此时 $n_2$ 由折射率增量 $\Delta n=n_2 I$ 定义，$I$ 是周期平均光强，单位 $\mathrm{W/m^2}$。用 [[eq:cav-kerr-index]] 中的 $\chi^{(3)}=4\varepsilon_0 c n_0^2 n_2/3$ 替换极化率。这里 $c$ 为真空光速。得到

<!-- eq:cav-single-photon -->

$$
g_0=\frac{3\hbar\omega_0^2\chi^{(3)}}{4\varepsilon_0 n_0^4 V_{\rm eff}}
=\frac{\hbar\omega_0^2 c n_2}{n_0^2 V_{\rm eff}},\qquad
V_{\rm eff}=\frac{\left(\int|u|^2dV\right)^2}{\int|u|^4dV}.
$$

均匀行波环有 $V_{\rm eff}\simeq L A_{\rm eff}$。这个四次方重叠体积与用峰值场强定义的腔模体积一般不同。若非线性只在芯层，分子中的能量归一化仍要包括包层的场，非线性积分则按 $\chi^{(3)}(\mathbf r)$ 加权。模式跨度变大时，[[eq:cav-overlap]] 里的频率因子和横向重叠也会改变。有关常数近似，可对照 [@cav-brasch2016] 第 31–32 页式 (2.27)–(2.32) 和 [@cav-chembo2010] 式 (25)–(32)。

对照[模式方程](#cme)检查符号。只保留一模并暂时去掉泵浦与损耗，$\dot a=ig_0|a|^2 a$ 保持光子数 $N=|a|^2$ 不变，因此 $a(t)=a(0)e^{ig_0Nt}$。乘回 $e^{-i\omega_0t}$ 后，正 $g_0$ 使光频向低频移动 $g_0N$。此处的频移由经典平均场方程给出。

## B.4　用传播相移独立检查单位与数值

### 例题　与传播系数交叉核对

取 $\nu_0=193\,\mathrm{THz}$，$L=1.499\,\mathrm{mm}$，$A_{\rm eff}=1.00\,\mu\mathrm m^2$，$n_0=n_g=2.00$，$n_2=2.4\times10^{-19}\,\mathrm{m}^2/\mathrm W$。得 $V_{\rm eff}=1.499\times10^{-15}\,\mathrm m^3$，从 [[eq:cav-single-photon]] 算出 $g_0/(2\pi)\simeq0.296\,\mathrm{Hz}$ 每光子。

另一条路径从传播相移入手。群折射率 $n_g$ 决定往返时间 $T_R=n_gL/c$。传播非线性系数 $\gamma=n_2\omega_0/(cA_{\rm eff})$ 以 $\mathrm{W^{-1}m^{-1}}$ 计。一个光子的能量为 $\hbar\omega_0$，在均匀行波环中对应循环功率 $P_1=\hbar\omega_0/T_R$。每圈相移 $\gamma L P_1$ 除以往返时间就给出相位变化率。

$$
\frac{\gamma L\hbar\omega_0}{T_R^2}
=\frac{\hbar\omega_0^2 c n_2}{n_g^2 L A_{\rm eff}} .
$$

代入上面的数据，$T_R\simeq10.00\,\mathrm{ps}$，$\gamma\simeq0.971\,\mathrm{W^{-1}m^{-1}}$，$P_1\simeq12.79\,\mathrm{nW}$。每圈相移约 $1.861\times10^{-11}\,\mathrm{rad}$，除以 $T_R$ 得 $1.861\,\mathrm{rad/s}$，最后再除以 $2\pi$ 才能与每光子的赫兹值比较。

当 $n_g=n_0$ 且体积取法相同，两个估计完全一致。若两者差异显著，应先核对色散介质的储能、功率归一化和有效面积定义。只把公式中的 $n_0$ 换成 $n_g$ 无法自动修正不一致的场归一化。

<!-- anchor:practice-B -->

### 练习

1. 保持横向模式形状和材料不变，把环周长加倍。预测 $g_0$、$\gamma$、$T_R$ 和单个光子产生的每圈相移各怎样变化。
2. 对空间上不重叠的两个模式，检查 [[eq:cav-overlap]] 中 $g_{1122}$ 和 $g_{1212}$。即使方位角匹配，还需什么条件才会有可观的耦合？

[核对本组练习](#answer-B)
