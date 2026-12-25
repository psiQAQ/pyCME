# 从逐圈映射到平均场 LLE

[时间型 LLE](../chapters/10.md)把一个连续传播、离散回注的问题写成慢时间上的微分方程。这里把两个近似分开。先用一圈入口的场求传播增量，再把离散差分换成慢时间导数。这样可以独立检查传播相位、每圈损耗和时间离散这三种误差。

## 耦合器的相位与场归一化

在同一个参考平面上，以 $U_j(\tau_f)$、$V_j(\tau_f)$ 分别表示第 $j$ 圈刚离开耦合器和即将再次进入耦合器的场。两者均以 $\sqrt{\mathrm W}$ 计。令 $E_{\rm in}$ 是总线上的入射场，$E_{{\rm out},j}$ 是该次耦合后的直通场。理想、无额外损耗的耦合器可选相位使其矩阵为

$$
\begin{pmatrix}E_{{\rm out},j}\\ U_{j+1}\end{pmatrix}
=
\begin{pmatrix}
\sqrt{1-\Theta}&-\sqrt{\Theta}\\
\sqrt{\Theta}&\sqrt{1-\Theta}
\end{pmatrix}
\begin{pmatrix}E_{\rm in}\\ e^{-i\delta_0}V_j\end{pmatrix}.
$$

两列正交且模长为 1，因此两个输出功率之和等于两个输入功率之和。相位 $e^{-i\delta_0}$ 表示载波每圈的相位余量。写成 $\delta_0=2\pi m_0-\varphi(\omega_p)$，在冷腔共振附近展开，

$$
\delta_0=T_R\Delta_0-\frac12\varphi''(\omega_0)\Delta_0^2+\cdots .
$$

对均匀环，$T_R=L\beta_1$。这个式子说明失谐角频率和每圈相位失谐的量纲不同。若某篇论文用 $\delta_0$ 表示角频率，先检查它有没有乘过往返时间。

## 一圈传播的一阶展开

在随群速度移动的快时间坐标中，传播算符记为

$$
\mathcal N[E]=-\frac{\alpha_i}{2}E
+i\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k E
+i\gamma |E|^2E .
$$

只取物理上需要且可确定的色散阶数。传播初值为 $E_j(0,\tau_f)=U_j(\tau_f)$。将 $\partial_z E_j=\mathcal N[E_j]$ 从 $0$ 积分到 $L$，先得到一个精确恒等式，

$$
V_j=U_j+\int_0^L\mathcal N[E_j(z)]\,dz .
$$

若各系数沿环不变，入口处 $z$ 导数是 $\mathcal N[U_j]$，第二阶导数是 $\mathcal N'[U_j]\mathcal N[U_j]$。这里的导数是对实部、虚部共同求导。例如 $|U|^2U$ 受到微扰 $v$ 时，一阶变化为 $2|U|^2v+U^2v^*$。于是

$$
V_j=U_j+L\mathcal N[U_j]
+\frac{L^2}{2}\mathcal N'[U_j]\mathcal N[U_j]+\cdots .
$$

以 $E_*$ 表示关心的典型场尺度，$\mathcal B$ 表示有显著场分量的频带。一个便于检查的充分条件是下列量都按小参数 $\epsilon$ 缩小，

$$
\alpha_iL,\quad\Theta,\quad|\delta_0|,\quad
|\gamma|L\max|E|^2,\quad
\max_{\Omega\in\mathcal B}\left|L\sum_{k\ge2}\frac{\beta_k\Omega^k}{k!}\right|,\quad
\frac{\sqrt{\Theta}|E_{\rm in}|}{E_*}.
$$

此处把场在关注频带内看成光滑，并假定非线性生成的显著分量也落在检查范围内。驱动是按腔内场尺度衡量的。空腔启动时若用初态零振幅作分母就没有意义，可改用预期建立的腔场量级。对沿环分段、局部色散很强而净变化很小的系统，应检查整个传播映射，不能直接把上述均匀环的局部展开套上去。

## 代入边界条件并保留一阶量

为看清丢掉了什么，先把复回注系数展开到二阶，

$$
\begin{aligned}
\sqrt{1-\Theta}\,e^{-i\delta_0}
={}&1-\Theta/2-i\delta_0\\
&-\Theta^2/8-\delta_0^2/2+i\Theta\delta_0/2
+O(\epsilon^3).
\end{aligned}
$$

乘以前一节的传播结果时，$-(\Theta/2+i\delta_0)L\mathcal N[U_j]$ 也属于二阶。加上注入项，保留到一阶得到

<!-- eq:cav-map-increment -->

$$
\begin{aligned}
U_{j+1}-U_j
={}&\sqrt{\Theta}E_{\rm in}-(\ell+i\delta_0)U_j\\
&+iL\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k U_j
+i\gamma L|U_j|^2U_j+O(\epsilon^2 E_*),\\
\ell={}&\frac{\alpha_iL+\Theta}{2}.
\end{aligned}
$$

精确关断振幅的对数衰减量是 $[\alpha_iL-\ln(1-\Theta)]/2$。它与 $\ell$ 的差从 $\Theta^2/4$ 开始。若单独把 $\ell$ 换成精确值，传播与回注的其他二阶项仍然缺失，整体精度并不会自动提高一阶。

## 为什么能把圈数当作时间

定义一条穿过各圈入口场的慢变曲线 $E(jT_R,\tau_f)=U_j(\tau_f)$。若曲线在若干圈内光滑，展开有

$$
U_{j+1}-U_j=T_R\partial_t E+\frac{T_R^2}{2}\partial_t^2 E+\cdots .
$$

令 $T_R\partial_t E=O(\epsilon E_*)$ 且 $T_R^2\partial_t^2 E=O(\epsilon^2 E_*)$。与 [[eq:cav-map-increment]] 的精度一致，舍去二阶项后得到广义时间型平均场方程，

<!-- eq:cav-general-lle -->

$$
\begin{aligned}
T_R\partial_t E
={}&-(\ell+i\delta_0)E+\sqrt{\Theta}E_{\rm in}\\
&+iL\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k E+i\gamma L|E|^2E,\\
E(t,\tau_f+T_R)&=E(t,\tau_f).
\end{aligned}
$$

从离散边界到连续慢时间的推导亦见 [@cav-hansson2016] 第 232–234 页式 (1)–(6)。保留 $k=2$ 时，$i(i\partial_{\tau_f})^2=-i\partial_{\tau_f}^2$，恰好给出 [[eq:cav-power-lle]]。快时间上的周期边界允许的角频率偏移为 $2\pi\mu/T_R$。若模拟窗口误取为两圈而仍把相邻频率格点解释成一个 FSR，就会人为插入半个 FSR 的模式。

## 例题　不用求解微分方程也能检验误差阶

取连续单频驱动、$\gamma=0$，场与 $\tau_f$ 无关。直接由映射的不动点和平均场的稳态，分别得到

$$
\frac{U_{\rm map}}{E_{\rm in}}
=\frac{\sqrt{\Theta}}{1-\sqrt{1-\Theta}\,e^{-\alpha_iL/2-i\delta_0}},
\qquad
\frac{U_{\rm mf}}{E_{\rm in}}
=\frac{\sqrt{\Theta}}{\ell+i\delta_0}.
$$

下表同时缩小损耗、耦合和相位失谐。把 $E_{\rm in}$ 取实，列出复场本身，避免仅比较功率时漏掉相位误差。

| $\Theta=\alpha_iL$ | $\delta_0$ | $U_{\rm map}/E_{\rm in}$ | $U_{\rm mf}/E_{\rm in}$ | 复场相对误差 |
| --- | --- | --- | --- | --- |
| 0.0100 | 0.020 | $2.05310-3.99581i$ | $2-4i$ | 1.186% |
| 0.0050 | 0.010 | $2.86594-5.65396i$ | $2.82843-5.65685i$ | 0.594% |
| 0.0025 | 0.005 | $4.02651-7.99798i$ | $4-8i$ | 0.297% |

误差定义为 $|U_{\rm mf}-U_{\rm map}|/|U_{\rm map}|$。每次把小参数减半，稳态相对误差也约减半。单圈忽略项是二阶，求不动点时还要除以一个一阶小量，因此两种说法相容。这个线性例题不能给出非线性分岔附近的长期轨迹误差上界。

## 练习

1. 令 $\delta_0=0$，将两个稳态解的比值展开到一阶，判断在 $\Theta=\alpha_iL$ 时哪一个给出的腔场更大。
2. 构造一条每圈乘以 $-1$ 的复振幅序列。其强度逐圈相同，为什么仍不能用上述慢变曲线的一阶差分近似？

[核对练习与思考题](#answer-A)
