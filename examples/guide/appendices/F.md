# 孤子渐近解、泵浦相位、存在范围与标度

[耗散 Kerr 孤子的形成](../chapters/19.md)用无耗散方程求出了脉冲核心。本附录保留背景和驱动，说明补偿损耗的相位条件、频谱归一化、估计存在范围和转换效率的共同来源。采用 $F=\sqrt X>0$、$d_2>0$、$\alpha>0$，各模总线宽及耦合占比相同。

## F.1　怎样分开窄脉冲核心与连续波背景？

记 $U(\theta)=\sum_\mu u_\mu e^{i\mu\theta}$ 为一圈场，$\theta_0$ 为脉冲中心，$\theta$ 是弧度坐标。以加载能量衰减率 $\kappa$ 计，取 $\alpha=2(\omega_0-\omega_p)/\kappa$、$d_2=D_2/\kappa$、$T=\kappa t/2$。归一化泵功率为 $X$。用 $\langle f\rangle=(2\pi)^{-1}\int_0^{2\pi}f\,d\theta$ 表示环周平均，故 $u_0=\langle U\rangle$。

核心的三个主导项分别含 $\alpha U$、$d_2\partial_\theta^2U$ 和 $|U|^2U$。若角宽为 $w$，二阶导数约有 $U/w^2$ 的量级。要让三项可比，须有 $w\sim\sqrt{d_2/\alpha}$，峰值场约为 $\sqrt\alpha$ 的量级。以下选择额外的 $\sqrt2$ 因子，使无量纲核心的峰值为 1。

引入 $\xi=(\theta-\theta_0)\sqrt{\alpha/d_2}$ 和 $U=\sqrt{2\alpha}\,V$。把稳态 [[eq:sol-lle]] 除以 $i\alpha\sqrt{2\alpha}$ 得

$$
V_{\xi\xi}-V+2|V|^2V+\frac{i}{\alpha}V
-\frac{iF}{\sqrt{2}\,\alpha^{3/2}}=0 .
$$

这里用到了 $\partial_\theta^2=(\alpha/d_2)\partial_\xi^2$。检验核心形状时，令 $S=\operatorname{sech}\xi$。由 $S'=-S\tanh\xi$ 和 $\tanh^2\xi=1-S^2$ 得 $S''=S-2S^3$，恰好消去前三项。远离核心，场要接到受驱的弱背景。只用这个衰减到零的函数不能满足含泵浦的全方程。

当 $\alpha\gg1$ 且 $X/\alpha$ 为常数量级时，归一化损耗和驱动同为 $O(\alpha^{-1})$。首阶解 $V=e^{i\phi}\operatorname{sech}\xi$ 有任意常相位。加入驱动后，相位自由度受到约束。另一个近似条件是 $2\pi\sqrt{\alpha/d_2}\gg1$，使中心脉冲与相邻周期副本的重叠很小。若只满足大失谐而脉冲在角坐标上仍很宽，用无穷区间代替环周也会失准。

## F.2　泵浦如何选择脉冲相位和存在区间？

把 [[eq:sol-lle]] 乘 $U^*$，取两倍实部再作环周平均。周期边界使 $\langle U^*U_{\theta\theta}\rangle=-\langle|U_\theta|^2\rangle$ 为实数，乘 $i d_2$ 后对能量导数没有贡献。失谐项和 Kerr 项同样只改相位。稳态条件给出 $\langle|U|^2\rangle=F\operatorname{Re}u_0$。

取 $b$ 为低强度 CW 精确根，令 $p=U-b$，$p_0=\langle p\rangle$。从总场的稳态平衡减去 $|b|^2=F\operatorname{Re}b$，得到精确关系。

展开 $|b+p|^2=|b|^2+2\operatorname{Re}(b^*p)+|p|^2$，右侧把 $u_0$ 写成 $b+p_0$。两侧减去相同的背景平衡项。

<!-- eq:sol-excess -->
$$
\langle|p|^2\rangle+2\operatorname{Re}(b^*p_0)
=F\operatorname{Re}p_0 .
$$

对孤立脉冲 $p\simeq e^{i\phi}\sqrt{2\alpha}\operatorname{sech}\xi$，利用 $\int_{-\infty}^{\infty}\operatorname{sech}\xi\,d\xi=\pi$ 与 $\int_{-\infty}^{\infty}\operatorname{sech}^2\xi\,d\xi=2$求两个环周平均。

第一个积分的原函数是 $2\arctan(e^\xi)$，第二个是 $\tanh\xi$。两次换元都要带上 $d\theta=\sqrt{d_2/\alpha}\,d\xi$。于是脉冲的平均复幅度含因子 $\sqrt{2\alpha}\sqrt{d_2/\alpha}\,\pi/(2\pi)$，平均强度含因子 $2\alpha\sqrt{d_2/\alpha}\,2/(2\pi)$。

$$
p_0\simeq e^{i\phi}\sqrt{d_2/2},\qquad
\langle|p|^2\rangle\simeq\frac{2}{\pi}\sqrt{d_2\alpha}.
$$

在上述大失谐标度下 $b=O(\alpha^{-1/2})$，交叉项相对脉冲能量为 $O(\alpha^{-1})$。首阶略去它，得到 [@cav-herr2014] 补充材料式 (11)–(12)、(17) 的相位与上界估计。

具体地，由 $b=F/[1+i(\alpha-|b|^2)]$ 可见低支上 $|b|\sim F/\alpha$。在首阶平衡式中用 $F\sqrt{d_2/2}\cos\phi$ 表示输入，用 $2\sqrt{d_2\alpha}/\pi$ 表示损耗。两者相等后约掉 $\sqrt{d_2}$，再要求 $\cos\phi\le1$。

<!-- eq:sol-phase -->
$$
\cos\phi\simeq \frac{\sqrt{8\alpha}}{\pi F},
\qquad
\alpha_{\max}\simeq\frac{\pi^2 X}{8}.
$$

这个推导使用总量平衡，只给出余弦，无法证明任一相位分支的稳定性。用正的 $\arccos$ 构造初场是一种制备选择。接近上界时相位趋近零，小的高阶修正也可能显著改变由反余弦得到的角度。

**检查近似的代价。** 取 $\alpha=X=10,\ d_2=0.02$。由 CW 低根 $\rho_b\simeq0.10102$ 得 $b\simeq0.03195-0.31623i$。首阶相位 $\phi\simeq0.45030$，$p_0\simeq0.09003+0.04352i$。将两者代入 [[eq:sol-excess]]，左侧约 0.26293，右侧约 0.28471。这一约 7.6% 的相对差是把近似脉冲当成精确稳态造成的。即使网格无限细也不会自动消失。先让初场演化，再检查完整方程的残差，才有可能区分近似误差和离散误差。

### 背景折点和存在区间

取固定 $X$，随 $\alpha$ 增大，要找低背景与中支相遇的折点。

折点是固定失谐下输入曲线斜率为零的地方。从 [[eq:sol-cw]] 取 $\partial X/\partial\rho=1+(\alpha-\rho)^2-2\rho(\alpha-\rho)=0$。按 $\rho$ 解这个二次式，选较小的一根，再把它代回驱动关系。

$$
X=\rho_-(\alpha)\left[1+(\alpha-\rho_-(\alpha))^2\right],
\quad
\rho_-(\alpha)=\frac{2\alpha-\sqrt{\alpha^2-3}}3 .
$$

这是较小的腔内折点强度，对应固定失谐下较大的输入折点。在 $\alpha\gg1$ 时 $\rho_-\simeq\alpha/3$，故 $X\simeq4\alpha^3/27$，得到 $\alpha_{\uparrow}\simeq3(X/4)^{1/3}$。在考察远离脉冲的低背景并用大失谐孤立亮脉冲近似时，常把

$$
3(X/4)^{1/3}\ \lesssim\ \alpha\ \lesssim\ \pi^2X/8
$$

作为搜索起点 [@sol-coen] 图 1 与第 1790–1791 页。左端来自背景的折点，右端来自脉冲的净输入，二者都没有检验局域解的线性稳定性。对于较弱驱动，应先精确求 CW 折点，甚至检查它们是否存在。高阶色散、有限环周和脉冲相互作用也可能使真实边界偏离该区间。

## F.3　怎样从脉冲谱计算脉宽、谱宽和时间带宽积？

为避免接缝处截断脉冲，可把 $p$ 的无限直线表达式每隔 $2\pi$ 周期复制并求和。对该周期和取第 $\mu$ 个 Fourier 系数，各周期积分合并为一个无穷区间积分。利用

$$
\int_{-\infty}^{\infty}\operatorname{sech}\xi\,e^{-ik\xi}d\xi
=\pi\operatorname{sech}\left(\frac{\pi k}{2}\right)
$$

可用 $y=e^{2\xi}$ 检查这条变换。它把积分化为 $\int_0^\infty y^{z-1}/(1+y)\,dy$，其中 $z=(1-ik)/2$。用欧拉积分 $\int_0^\infty y^{z-1}/(1+y)\,dy=\pi/\sin(\pi z)$，适用条件 $0<\operatorname{Re}z<1$ 在这里满足。由于 $\sin[\pi(1-ik)/2]=\cosh(\pi k/2)$，得到上式。

对整数模号，平移一圈不改傅里叶因子。取 $k=\mu\sqrt{d_2/\alpha}$，将 $e^{-i\mu\theta}=e^{-i\mu\theta_0}e^{-ik\xi}$ 代入投影，换元与平均给出的前因子与 $p_0$ 相同。常数背景只在泵模留下系数。

<!-- eq:sol-coeff -->
$$
u_\mu\simeq b\,\delta_{\mu,0}+
e^{i\phi-i\mu\theta_0}\sqrt{\frac{d_2}{2}}\,
\operatorname{sech}\!\left(\frac{\pi\mu}{2}\sqrt{\frac{d_2}{\alpha}}\right).
$$

把这一式当成制备初场时，频域截断是对周期和做投影。把它当成物理解时，还包含未计入脉冲形变的误差。[@cav-herr2014] 补充材料式 (20)–(22) 与 [@sol-lucas] 式 (2)–(3) 可用于对照。

从这里可以依次分清三种相位。

1. $\phi$ 是脉冲分量相对于**入射驱动**的相位。若驱动相位从零改为 $\chi$，整个稳态也应乘 $e^{i\chi}$。
2. 腔内**泵浦梳齿**是 $u_0=b+p_0$。其相对于其他梳齿线性相位外推值的偏离为 $\arg(b+p_0)-\phi$，通常不等于 $\arg b$ 或 $\phi$。上面的算例给出约 $-1.60\,{\rm rad}$，这只是该近似初场的结果。
3. **直通端泵光**是入射与腔泄漏场的相干和，还要经过端口变换。Wang 等在有下载端的器件上改变泵浦梳齿相位并测量自相关 [@sol-wang] 图 5–6。在其相位约定和具体器件下，推得腔内泵浦梳齿相对梳谱偏移约 $+0.42\,{\rm rad}$。比较不同实验前应核对正频指数、参考端口、复场整体相位和线性相位的去除方式。

### 半高宽与光谱采样

这里 $c=\operatorname{arcosh}\sqrt2\simeq0.88137$ 是无量纲常数。由 $\operatorname{sech}^2 c=1/2$，时域两个半高点满足 $|\theta-\theta_0|=c\sqrt{d_2/\alpha}$。除以 $D_1=2\pi\,\mathrm{FSR}$ 再乘 2，得物理快时间的强度全宽 $\Delta\tau_{\rm FWHM}=2c\sqrt{d_2/\alpha}/D_1$。在 [[eq:sol-coeff]] 的脉冲谱中，令 $\pi|\mu|\sqrt{d_2/\alpha}/2=c$，同样取两侧半高点之差，连续包络的强度全宽为

$$
\Delta\mu_{\rm FWHM}\simeq\frac{4c}{\pi}\sqrt{\frac{\alpha}{d_2}},
\qquad
\Delta f_{\rm FWHM}=\frac{D_1}{2\pi}\Delta\mu_{\rm FWHM}.
$$

与 [[eq:sol-width]] 相乘得 $\Delta f_{\rm FWHM}\Delta\tau_{\rm FWHM}\simeq4c^2/\pi^2\simeq0.31483$。这要求使用普通频率和强度全宽。若改用角频率，乘积还要乘 $2\pi$。若半高只有几个模间隔，须说明是由连续包络拟合、离散邻点插值，还是按某个梳齿作参照。[@sol-gartner] 第 IV 节按首个非泵浦模功率的一半定义离散宽度，适合与连续包络作对照。

在[脉宽实验](#E05)中固定色散和自由光谱范围。若两点都能用孤立脉冲近似，失谐乘 3 时，时域宽度乘 $1/\sqrt3$，连续谱宽乘 $\sqrt3$。比较前先去掉背景，或单独标明总场半高和脉冲分量半高的差别。

## F.4　从端口场求外效率，暂态要加哪一项？

以单总线为例，入射振幅 $s_{\rm in}$ 的模方为光子流。按本书的耦合相位约定，$s_{{\rm out},\mu}=s_{\rm in}\delta_{\mu,0}-\sqrt{\kappa_{\rm ex}}a_\mu$。记 $\eta=\kappa_{\rm ex}/\kappa$。

先把 $a_\mu=\sqrt{\kappa/(2g_0)}u_\mu$ 与 $F=\sqrt{8g_0\kappa_{\rm ex}/\kappa^3}\,s_{\rm in}$ 代入。泄漏场与输入场之比为 $\sqrt{\kappa_{\rm ex}}a_\mu/s_{\rm in}=2\eta u_\mu/F$。非泵浦模没有直达场，故只需将这个比值取模平方再求和。Parseval 等式给出 $\sum_{\mu\ne0}|u_\mu|^2=\langle|U|^2\rangle-|u_0|^2$。

<!-- eq:sol-conversion -->
$$
\begin{aligned}
\frac{s_{{\rm out},0}}{s_{\rm in}}&=1-\frac{2\eta u_0}{F},\\
\eta_{\rm comb}^{(N)}
&=\frac{\sum_{\mu\ne0}|s_{{\rm out},\mu}|^2}{|s_{\rm in}|^2}
=\frac{4\eta^2}{X}\left(\langle|U|^2\rangle-|u_0|^2\right).
\end{aligned}
$$

上标 $N$ 表示光子流比。精确的输出光功率比须将分子逐模乘 $\hbar\omega_{{\rm out},\mu}$，分母乘 $\hbar\omega_p$。在窄带近似下可用光子流比估计功率比。实际输出频率需有物理依据，尤其不能自动用冷腔本征频率代替。各模外耦合不同的情况下，应保留求和中的 $\kappa_{{\rm ex},\mu}$。[@sol-xue-efficiency] 式 (1) 用除去残余泵的总线输出功率定义转换效率，[@sol-gartner] 式 (8)、(11) 区分了腔内和外部口径。

**怎样在计算后改变 η？** 在未标定、各模线宽与外耦合分别相同的模型中，保留复驱动 $F=\sqrt X\,e^{i\chi}$，这里 $\chi$ 是入射相位。用同一份归一化复场和 $0<\eta\le 1$、$X>0$ 代入 [[eq:sol-conversion]]，按 Parseval 关系得到两条相对输出曲线。

$$
R_{\rm comb}=\frac{4\eta^2}{X}\sum_{\mu\ne0}|u_\mu|^2,\qquad
R_{\rm total}=R_{\rm comb}+\left|1-\frac{2\eta u_0}{F}\right|^2.
$$

在固定复驱动下，η 从 0.25 增至 0.5，梳齿项增至原来的四倍。总量还包含泵浦干涉项，不遵循简单的平方律。以上换算对瞬态也成立。实际器件改变外耦合时还可能改变线宽、驱动和复场。

接下来取泵浦相位为参考，使 $F>0$，在稳态下利用 [[eq:sol-balance]] 配方，

$$
\langle|U|^2\rangle-|u_0|^2
=F\operatorname{Re}u_0-|u_0|^2
=\frac{X}{4}-|u_0-F/2|^2 .
$$

因此在本节假设下 $\eta_{\rm comb}^{(N)}\le\eta^2$，取等要求 $u_0=F/2$，物理系统未必能实现。若临界耦合 $\eta=1/2$，上界为 25%。直通泵光消失也不能单独证明发生了转换。临界耦合、有效共振上的单模 CW 就有 $u_0=F$，直通泵光为零，而且全部非泵浦模也为零，输入只补偿内禀损耗。

**若测量时腔内还在储能或放能呢？** 记 $S(T)=\langle|U|^2\rangle$。由 [[eq:sol-balance]] 得 $S=F\operatorname{Re}u_0-\dot S/2$，其中点表示对归一化慢时间 $T$ 求导。用它代替上面的稳态等号，得到

$$
\eta_{\rm comb}^{(N)}(T)
=\eta^2-\frac{4\eta^2}{X}|u_0-F/2|^2
-\frac{2\eta^2}{X}\frac{dS}{dT}.
$$

在恒定驱动下，若 $\dot S<0$，释放的光子也会流向输出端，瞬时值可能超出稳态上界。对长度为 $\Delta T$ 的窗口求平均，导数的平均等于 $[S(T_2)-S(T_1)]/\Delta T$。只有窗口首尾储量相等时这项才消失。比较[亮暗脉冲外效率](#E08)和[移频效率图](#E11)时，同时核对稳态性、入射功率分母和外耦合占比。

最后对孤立脉冲代入 [[eq:sol-coeff]]。非泵浦模不含背景，故其总归一化光子数约为 $2\sqrt{d_2\alpha}/\pi-d_2/2$。在 $\alpha=X=10,\ d_2=0.02,\ \eta=1/2$ 时，光子流转换效率约为 2.75%。随脉冲变窄，峰值高并不保证平均提取功率高。较大占空比的暗脉冲梳提供了另一种权衡，见[正常色散与暗脉冲](../chapters/27.md)。

<!-- anchor:practice-F -->

### 自检

1. 用 $\alpha=X=10$ 的近似复场同时计算腔内泵浦梳齿相位与临界耦合时的直通泵浦相位。二者能否互换？
2. 保持 $X$ 不变，比较 $\alpha$ 与 $4\alpha$ 的脉冲宽度和包络带宽。先检查二者是否都满足 [[eq:sol-phase]]。
3. 对已经进入周期呼吸的轨迹，把 [[eq:sol-balance]] 在一个完整呼吸周期上积分。说明转换效率中为什么要平均 $|u_0|^2$，而不能将它换成平均复场的模方。

[核对本组练习](#answer-F)
