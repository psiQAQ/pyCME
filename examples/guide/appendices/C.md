# 从 Ikeda 映射推导平均场 LLE

[时间型 LLE](../chapters/09.md)把一个连续传播、离散回注的问题写成慢时间上的微分方程。这里把两个近似分开。先用一圈入口的场求传播增量，再把离散差分换成慢时间导数。这样可以独立检查传播相位、每圈损耗和时间离散这三种误差。

## C.1　耦合器如何规定场的相位和归一化？

把微环看成长度 $L$ 的波导，坐标 $z$ 从耦合器出口起沿传播方向增加。圈号 $m$ 是整数，快时间 $\tau_f$ 标记一圈内的位置，往返时间 $T_R$ 以秒计。所求的映射是同一位置的复场从一次经过耦合器到下一次怎样更新。

在同一个参考平面上，以 $U_m(\tau_f)$、$V_m(\tau_f)$ 分别表示第 $m$ 圈刚离开耦合器和即将再次进入耦合器的场。两者均以 $\sqrt{\mathrm W}$ 计。令 $E_{\rm in}$ 是总线上的入射场，$E_{{\rm out},m}$ 是该次耦合后的直通场。理想、无额外损耗的耦合器可选相位使其矩阵为

$$
\begin{pmatrix}E_{{\rm out},m}\\ U_{m+1}\end{pmatrix}
=
\begin{pmatrix}
\sqrt{1-\Theta}&-\sqrt{\Theta}\\
\sqrt{\Theta}&\sqrt{1-\Theta}
\end{pmatrix}
\begin{pmatrix}E_{\rm in}\\ e^{-i\delta_0}V_m\end{pmatrix}.
$$

$\Theta$ 是单次交叉耦合的功率比例，取值在 $[0,1]$。将矩阵的第二行单独读出，便是 [[eq:cav-ikeda]] 的边界条件 $U_{m+1}=B+c_r V_m$，其中 $B=\sqrt{\Theta}E_{\rm in}$ 是本次新增的场，$c_r=\sqrt{1-\Theta}\,e^{-i\delta_0}$ 是复回注系数。第一行中返回场前面的负号保证两列的内积为零。

两列正交且模长为 1，因此两个输出功率之和等于两个输入功率之和。相位 $e^{-i\delta_0}$ 表示载波每圈的相位余量。写成 $\delta_0=2\pi m_0-\varphi(\omega_p)$，在冷腔共振附近展开。

这里 $\varphi(\omega)$ 是一圈积累的线性传播相位，$m_0$ 是纵模序号，满足 $\varphi(\omega_0)=2\pi m_0$。由于红失谐定义为 $\Delta_0=\omega_0-\omega_p>0$，泵浦角频率应代为 $\omega_p=\omega_0-\Delta_0$。先展开 $\varphi(\omega_p)=2\pi m_0-\varphi'(\omega_0)\Delta_0+\varphi''(\omega_0)\Delta_0^2/2+\cdots$，再整体相减。

$$
\delta_0=T_R\Delta_0-\frac12\varphi''(\omega_0)\Delta_0^2+\cdots .
$$

二阶展开以冷腔基准 $T_R=\varphi'(\omega_0)=L\beta_1(\omega_0)$ 为准，最后一个等号适用于均匀环。传播因子在泵频处展开，对应 $L\beta_1(\omega_p)=T_R-L\beta_2(\omega_0)\Delta_0+\cdots$。本章在对齐快时间时忽略这项群延迟差。若累积滑移可测，就要保留参考系之间的漂移。这个式子说明失谐角频率和每圈相位失谐的量纲不同。若某篇论文用 $\delta_0$ 表示角频率，先检查它有没有乘过往返时间。

若仅有环路反馈且不驱动，$\Theta=0$ 时场只多一个相位，$\Theta=1$ 时旧场完全流入总线。后一个极限能检查边界矩阵，但不满足下文的弱耦合假设。

**固定的时间坐标决定了导数的含义。** 设 $\widetilde A(z,t_{\rm lab})$ 已经扣去载波。将 [[eq:cav-clocks]] 代入这个包络，得到

<!-- eq:cav-moving -->

$$
\begin{aligned}
E_m(z,\tau_f)&=\widetilde A(z,mT_R+\beta_1z+\tau_f),\\
\left.\partial_zE_m\right|_{m,\tau_f}
&=\left.\partial_z\widetilde A\right|_{t_{\rm lab}}
+\beta_1\left.\partial_{t_{\rm lab}}\widetilde A\right|_z .
\end{aligned}
$$

右端正好把实验室坐标中的一阶群延迟项并入沿程导数。色散仍在，因为不同频率的群延迟不同。当 $z=L$，时间参数成为 $(m+1)T_R+\tau_f$，恰好是下一圈的入口时间。因此回注时复用同一个 $\tau_f$，不必再平移一次波形。连续波驱动每次给出相同的 $B$。若驱动随实验室时间变，就要取同一到达时刻的驱动值。

## C.2　如何按一圈的变化量展开传播？

记 $\beta(\omega)$ 为传播常数，$\beta_k=d^k\beta/d\omega^k$ 在泵频附近取值，单位 $\mathrm{s^k/m}$。一阶项给出群延迟，已由移动坐标吸收。$\alpha_i$ 是单位长度的功率衰减系数，单位 $\mathrm{m^{-1}}$，因为功率与场模平方成正比，场方程只取它的一半。$\gamma$ 是单位长度、单位功率的非线性相移，单位 $\mathrm{W^{-1}m^{-1}}$。

在随群速度移动的快时间坐标中，传播算符记为

<!-- eq:C-3 -->

$$
\mathcal N[E]=-\frac{\alpha_i}{2}E
+i\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k E
+i\gamma |E|^2E .
$$

把 $E=e^{-i\Omega\tau_f}$ 代进去，$i\partial_{\tau_f}$ 只给出因子 $\Omega$。因此每个色散系数与导数的乘积都带有逆长度量纲，$\mathcal N$ 的输出是每米的场增量。这个单谐波检查还能发现奇数阶项的符号错误。

只取物理上需要且可确定的色散阶数。传播初值为 $E_m(0,\tau_f)=U_m(\tau_f)$。将 $\partial_z E_m=\mathcal N[E_m]$ 从 $0$ 积分到 $L$，先得到一个精确恒等式，

<!-- eq:C-4 -->

$$
V_m=U_m+\int_0^L\mathcal N[E_m(z)]\,dz .
$$

若各系数沿环不变，入口处 $z$ 导数是 $\mathcal N[U_m]$，第二阶导数是 $\mathcal N'[U_m]\mathcal N[U_m]$。这里的导数是对实部、虚部共同求导。例如 $|U|^2U$ 受到微扰 $v$ 时，一阶变化为 $2|U|^2v+U^2v^*$。

具体地，令实参数 $h$ 趋零，展开 $(U+hv)^2(U^*+hv^*)=|U|^2U+h(2|U|^2v+U^2v^*)+O(h^2)$。取 $v=\partial_zE_m|_{z=0}$ 就能求入口处的二阶空间导数。将沿程泰勒级数在 $z=L$ 处取值。

<!-- eq:C-5 -->

$$
V_m=U_m+L\mathcal N[U_m]
+\frac{L^2}{2}\mathcal N'[U_m]\mathcal N[U_m]+\cdots .
$$

以 $E_*$ 表示关心的典型场尺度，$\mathcal B$ 表示有显著场分量的频带。一个便于检查的充分条件是下列量都按小参数 $\epsilon$ 缩小，

<!-- eq:C-6 -->

$$
\alpha_iL,\quad\Theta,\quad|\delta_0|,\quad
|\gamma|L\max|E|^2,\quad
\max_{\Omega\in\mathcal B}\left|L\sum_{k\ge2}\frac{\beta_k\Omega^k}{k!}\right|,\quad
\frac{\sqrt{\Theta}|E_{\rm in}|}{E_*}.
$$

此处把场在关注频带内看成光滑，并假定非线性生成的显著分量也落在检查范围内。驱动是按腔内场尺度衡量的。空腔启动时若用初态零振幅作分母就没有意义，可改用预期建立的腔场量级。对沿环分段、局部色散很强而净变化很小的系统，应检查整个传播映射，不能直接把上述均匀环的局部展开套上去。

## C.3　把传播结果代回边界，再取慢时间差商

将 $V_m$ 的展开式放到耦合器第二行。先分开写 $\sqrt{1-\Theta}=1-\Theta/2-\Theta^2/8+\cdots$ 与 $e^{-i\delta_0}=1-i\delta_0-\delta_0^2/2+\cdots$。各自的一阶项相乘，贡献正的虚部 $i\Theta\delta_0/2$。

为看清丢掉了什么，先把复回注系数展开到二阶，

<!-- eq:C-7 -->

$$
\begin{aligned}
\sqrt{1-\Theta}\,e^{-i\delta_0}
={}&1-\Theta/2-i\delta_0\\
&-\Theta^2/8-\delta_0^2/2+i\Theta\delta_0/2
+O(\epsilon^3).
\end{aligned}
$$

把上式中一阶项的和记为 $c_1=-\Theta/2-i\delta_0$，二阶项的和记为 $c_2$。将 $c_r=1+c_1+c_2+\cdots$ 与传播级数相乘，减去旧场。用 $U=U_m$ 简记这一圈的初值，

<!-- eq:cav-cross-terms -->

$$
\begin{aligned}
U_{m+1}-U_m
={}&B+c_1U+L\mathcal N[U]+R_2+O(\epsilon^3 E_*),\\
R_2={}&c_2U+c_1 L\mathcal N[U]
+\frac{L^2}{2}\mathcal N'[U]\mathcal N[U].
\end{aligned}
$$

三个二阶项分别来自耦合器、耦合与传播的乘积、圈内波形的变化。注入场在传播完成后才加入，本次回注没有 $c_1 B$。将 $c_1U$ 和传播中的 $-\alpha_iLU/2$ 相加，保留一阶得

<!-- eq:cav-map-increment -->

$$
\begin{aligned}
U_{m+1}-U_m
={}&\sqrt{\Theta}E_{\rm in}-(\ell+i\delta_0)U_m\\
&+iL\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k U_m
+i\gamma L|U_m|^2U_m+O(\epsilon^2 E_*),\\
\ell={}&\frac{\alpha_iL+\Theta}{2}.
\end{aligned}
$$

精确关断振幅的对数衰减量是 $[\alpha_iL-\ln(1-\Theta)]/2$。它与 $\ell$ 的差从 $\Theta^2/4$ 开始。若单独把 $\ell$ 换成精确值，传播与回注的其他二阶项仍然缺失，整体精度并不会自动提高一阶。

### 为什么能把圈数当作时间

给耦合后的每一行标上时刻，$\mathcal U(mT_R,\tau_f)=U_m(\tau_f)$。能穿过离散样本的曲线很多，平滑插值本身不足以推出方程。要再假设复场经过约 $1/\epsilon$ 圈才积累量级为 $E_*$ 的变化，且没有快速交替的分量。用无量纲慢变量 $s=\epsilon t/T_R$ 写 $\mathcal U=E_*F(s,\tau_f)$，则每过一圈只增加 $\epsilon$。固定快时间，若 $F$ 对 $s$ 的前几阶导数有界，

<!-- eq:cav-two-times -->

$$
\begin{aligned}
\frac{U_{m+1}-U_m}{E_*}
&=F(s+\epsilon,\tau_f)-F(s,\tau_f)\\
&=\epsilon\partial_s F+\frac{\epsilon^2}{2}\partial_s^2 F+O(\epsilon^3),\\
T_R\partial_t\mathcal U&=\epsilon E_*\partial_s F .
\end{aligned}
$$

所以 $T_R\partial_t\mathcal U=O(\epsilon E_*)$ 而 $T_R^2\partial_t^2\mathcal U=O(\epsilon^2 E_*)$。换回有量纲的慢时间，写出前两阶，

<!-- eq:C-9 -->

$$
U_{m+1}-U_m=T_R\partial_t\mathcal U+\frac{T_R^2}{2}\partial_t^2\mathcal U+\cdots .
$$

与 [[eq:cav-cross-terms]] 比较可见，求 $T_R\partial_t\mathcal U$ 时，二阶修正包含 $R_2-T_R^2\partial_t^2\mathcal U/2$。它同时涉及圈内传播和圈间变化。用一圈内冻结慢演化的周期场 $E$ 近似插值场 $\mathcal U$，两边只取一阶，把差分代入 [[eq:cav-map-increment]]，得到广义时间型平均场方程，

<!-- eq:cav-general-lle -->

$$
\begin{aligned}
T_R\partial_t E
={}&-(\ell+i\delta_0)E+\sqrt{\Theta}E_{\rm in}\\
&+iL\sum_{k\ge2}\frac{\beta_k}{k!}(i\partial_{\tau_f})^k E+i\gamma L|E|^2E,\\
E(t,\tau_f+T_R)&=E(t,\tau_f).
\end{aligned}
$$

把方程除以 $T_R$，一阶下 $\ell/T_R\simeq(\kappa_0+\kappa_{\rm ex})/2$，$\delta_0/T_R\simeq\Delta_0$。若要对照[光子数归一化的模式方程](#cme)，单频下用 $a=E\sqrt{T_R/(\hbar\omega_p)}$ 和 $s_{\rm in}=E_{\rm in}/\sqrt{\hbar\omega_p}$。注入项由此成为 $\sqrt{\Theta/T_R}\,s_{\rm in}\simeq\sqrt{\kappa_{\rm ex}}s_{\rm in}$。这一步用到了 $\Theta\simeq\kappa_{\rm ex}T_R$，不能把功率耦合比例直接当成速率。

从离散边界到连续慢时间的推导亦见 [@cav-hansson2016] 第 232–234 页式 (1)–(6)。保留 $k=2$ 时，$i(i\partial_{\tau_f})^2=-i\partial_{\tau_f}^2$，恰好给出 [[eq:cav-power-lle]]。快时间上的周期边界允许的角频率偏移为 $2\pi\mu/T_R$。若模拟窗口误取为两圈而仍把相邻频率格点解释成一个 FSR，就会人为插入半个 FSR 的模式。

**两种首尾连接。** 把一条连续、平滑的端口记录切开，第 $m$ 行末端接着第 $m+1$ 行的开头。平均场表示把一圈看成同一慢时刻的环形快照。冻结慢演化后，快坐标绕环一周回到同一点，故在固定 $t$ 取周期边界。两种连接在切口处的差正是相邻两行的变化量。

<!-- eq:cav-seam -->

$$
\begin{aligned}
U_m(T_R^-)&=U_{m+1}(0),\\
E(t,T_R)&=E(t,0),\\
E(t+T_R,0)-E(t,0)&=O(\epsilon E_*).
\end{aligned}
$$

第一行针对按实验室时钟切开的连续信号。第二行没有要求 $E(t+T_R,\tau_f)=E(t,\tau_f)$。在出口处按时间顺序重建一行，慢时间也随采样点推进。在慢变假设下可以估计冻结它所引入的差，

<!-- eq:cav-freeze -->

$$
\begin{aligned}
U_m(\tau_f)&\simeq E(mT_R+\tau_f,\tau_f),\\
E(mT_R+\tau_f,\tau_f)-E(mT_R,\tau_f)
&=\int_0^{\tau_f}\partial_t E(mT_R+v,\tau_f)\,dv\\
&=O(\epsilon E_*).
\end{aligned}
$$

沿第一行从左向右读到末尾，慢时间已经到了下一行。冻结慢时间才得到周期快照。这也解释了为何不能把逐行插值场 $\mathcal U$ 和平均场 $E$ 在切口两侧都当成完全相同的函数。若逐圈计算从一开始就用周期傅里叶窗口，已经选定了圈内的周期表示，后续仍要逐圈更新窗口里的场。把慢时间步长减半可以减小积分误差，无法恢复这里丢掉的快速变化。

## C.4　线性空腔怎样检验误差阶？

### 例题　不用求解微分方程也能检验误差阶

取连续单频驱动、$\gamma=0$，场与 $\tau_f$ 无关。传播只留下损耗，故 $V_m=e^{-\alpha_i L/2}U_m$。在映射中令 $U_{m+1}=U_m=U_{\rm map}$，将返回项移至左边。在平均场方程中令 $\partial_t E=0$，保留损耗、失谐与注入。分别解这两个线性方程，

<!-- anchor:eq-C-11 -->

<!-- eq:cav-linear-steady -->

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

例如第一行，$\ell=0.0100$，平均场比值为 $0.1/(0.01+0.02i)=2-4i$。精确映射要先算 $\sqrt{0.99}\exp(-0.005-0.020i)$，再用 1 减它作分母。用两种复数结果作差，不能先各自取模再相减。

误差定义为 $|U_{\rm mf}-U_{\rm map}|/|U_{\rm map}|$。每次把小参数减半，稳态相对误差也约减半。单圈忽略项是二阶，求不动点时还要除以一个一阶小量，因此两种说法相容。这个线性例题不能给出非线性分岔附近的长期轨迹误差上界。

条件检查器 [[fig:meanField]] 用总线功率 $P_{\rm in}$ 和腔内峰值 $P_{\rm peak}$ 估计驱动大小。令 $f_b$ 为距泵最远的显著频率偏移的绝对值。只保留二阶色散时，以下各量可以直接用工程单位核对。

<!-- eq:cav-estimates -->

$$
\begin{aligned}
T_R&=1/\mathrm{FSR},\quad
\delta_0\simeq 2\pi\,[\Delta_0/(2\pi)]\,T_R,\\
a&=\kappa_0T_R,\quad
\Theta=1-e^{-\kappa_{\rm ex}T_R},\quad a=\alpha_iL,\\
\Phi_D&=\tfrac12|\beta_2|L(2\pi f_b)^2,\quad
\Phi_K=|\gamma|LP_{\rm peak},\\
\epsilon_{\rm inj}&=\sqrt{\Theta P_{\rm in}/P_{\rm peak}} .
\end{aligned}
$$

线宽和失谐输入按普通频率给出，换成角频率只乘一次 $2\pi$。计算 $\Phi_D$ 时，若 $\beta_2$ 用 $\mathrm{ps}^2/\mathrm{km}$，频偏用 $\mathrm{THz}=\mathrm{ps}^{-1}$，则长度要用千米。$\Phi_K$ 中的非线性系数按米给出，长度就用米。改变 FSR 或周长时还要核对两者是否对应实际器件的群速度。

检查器再用同一损耗、耦合和相位失谐，对一个假想的弱连续波探针比较两种线性传递函数。取 $r=\sqrt{1-\Theta}\,e^{-a/2}$，由 [[eq:cav-linear-steady]] 消去驱动，复场相对误差是

<!-- eq:cav-linear-error -->

$$
\left|\frac{1-r e^{-i\delta_0}}{\ell+i\delta_0}-1\right|.
$$

在[移频泵模实验](#E11)中，若要把角频率偏移换算为单圈相移，先按本附录的失谐定义确定符号，再乘 $T_R$。这只能检验相移的大小。若辅助腔的场需要独立演化，还要检查单一移频参数能否描述其响应。

因此改变带宽或峰值并不会改变这条单频对照的误差。它只检查回注近似和线性稳态。外耦合为零时，探针无法注入，两种传递函数的相对误差无定义。表中三行直接指定相位失谐，检查器则在近共振下从频率失谐估算它。

<!-- open:从逐圈干涉条纹到连续波双稳态 -->

保留 Kerr 非线性，考虑连续波不动点 $U$。令 $P=|U|^2$ 为耦合器出口的腔内功率。将传播方程乘以共轭场并加上共轭方程，再取对数导数的虚部，得到功率和相位沿程的演化，

<!-- eq:cav-effective -->

$$
\begin{aligned}
\frac{d|E|^2}{dz}&=-\alpha_i|E|^2,\qquad
\frac{d\arg E}{dz}=\gamma P e^{-\alpha_i z},\\
L_{\rm eff}&=\int_0^L e^{-\alpha_i z}\,dz
=\frac{1-e^{-\alpha_i L}}{\alpha_i},\\
V&=U\exp(-\alpha_iL/2+i\gamma L_{\rm eff}P).
\end{aligned}
$$

无内损耗时极限为 $L_{\rm eff}=L$。将返回场代入 [[eq:cav-ikeda]]，把正比于 $U$ 的两项合并，取模平方。用 $|1-r e^{-ix}|^2=(1-r)^2+4r\sin^2(x/2)$ 得到

<!-- eq:cav-cw-fringe -->

$$
\Theta P_{\rm in}
=P\left[(1-r)^2+
4r\sin^2\left(\frac{\delta_0-\gamma L_{\rm eff}P}{2}\right)\right].
$$

小损耗时 $1-r\simeq\ell$。在一条选定的共振附近，若失谐与非线性相移分别都小，则 $L_{\rm eff}\simeq L$，正弦可用自变量代替。令 $g=\gamma L$，得到熟悉的三次方程和它的转折条件。

显式地，对右侧的 $P[\ell^2+(\delta_0-gP)^2]$ 求导，得到 $\ell^2+(\delta_0-gP)^2-2gP(\delta_0-gP)$。展开后令导数为零，再按 $gP$ 解二次方程。

<!-- eq:cav-cw-folds -->

$$
\begin{aligned}
\Theta P_{\rm in}&\simeq P[\ell^2+(\delta_0-gP)^2],\\
0&=\ell^2+\delta_0^2-4\delta_0gP+3g^2P^2,\\
gP_\pm&=\frac{2\delta_0\pm\sqrt{\delta_0^2-3\ell^2}}{3}.
\end{aligned}
$$

对 $g>0$，只有 $\delta_0>\sqrt3\,\ell$ 时才有两个不同的正转折点。输入功率落在两个转折点所对应的输入功率之间时，三次方程才有三个不同的正根。判定哪些根能稳定存在，还要检查均匀扰动与边带增益。若每圈相移大到能跨过多条共振，原式中的周期性会给出单个三次方程没有的分支。Hansson 与 Wabnitz 在 [@cav-hansson2015] 图 6–8 中讨论了多稳态和高功率局域脉冲（super cavity solitons）。这里的连续波不动点只给出背景候选，不能单独证明脉冲存在。

<!-- close -->

<!-- anchor:practice-C -->

### 练习

1. 令 $\delta_0=0$，将两个稳态解的比值展开到一阶，判断在 $\Theta=\alpha_iL$ 时哪一个给出的腔场更大。
2. 构造一条每圈乘以 $-1$ 的复振幅序列。其强度逐圈相同，为什么仍不能用上述慢变曲线的一阶差分近似？

[核对本组练习](#answer-C)
