# 单模式族 Kerr 耦合模方程

[English](en/theory.md) · **简体中文**

初次使用可先打开[卷首导读](../examples/guide/chapters/preface.md)或[在线教材](https://psiqaq.github.io/pyCME/guide/zh/)。用三条谱线观察一圈波形，再把下文的方程换成无量纲形式。教材里的 E01–E05 分别给出原文目标、参数换算、手动复算和结论的适用范围。[源码版的十二个实验](../examples/guide/appendices/J.md)还包括[暗脉冲的前沿](../examples/guide/chapters/cases/E06.md)、[给定模式频移下的激发](../examples/guide/chapters/cases/E07.md)与[亮暗脉冲的转换效率](../examples/guide/chapters/cases/E08.md)。

## 从模号到复振幅

先讨论一束泵浦注入 $\mu=0$ 的情况。数组按连续整数 $\mu$ 升序排列，零模为编号原点。复振幅 $a_\mu$ 的模方是该模式的腔内光子数。慢时间 $t$ 的单位为秒。下文把驱动推广到多束光和任意保留的梳齿。

记固定参考角频率间隔 $D_1=2\pi\,\mathrm{FSR}$。频率与失谐都用 rad/s，

$$
D_\mathrm{int}(\mu)=\omega_\mu-\omega_0-\mu D_1,\qquad
\Delta_\mu(t)=\underbrace{\omega_0-\omega_p(t)}_{\Delta_0(t)}+D_\mathrm{int}(\mu).
$$

正的 $\Delta_0$ 表示红失谐。参考相位取 $\int_0^t\omega_p(s)\,ds+\mu D_1t$，因此扫频时泵浦项无需再乘一次扫频相位。

可以逐模提供积分色散，也可以使用多项式。器件侧显示 $D_j/(2\pi)$。归一化以选定模 $r$ 的加载线宽 $\kappa_r$ 为共同参考，默认 $r=0$。

$$
D_\mathrm{int}(\mu)=\sum_{j=2}^{5}\frac{D_j\mu^j}{j!},
\qquad d_j=\frac{D_j}{\kappa_r},\qquad
q_\mu=\frac{2D_\mathrm{int}(\mu)}{\kappa_r}
    =2\sum_{j=2}^{5}\frac{d_j\mu^j}{j!}.
$$

偶数阶对两侧给出相同的贡献，奇数阶对两侧的贡献符号相反。单独保留二阶项时，$q_\mu=d_2\mu^2$。导入逐模表时直接使用表值，端点外不作外推。

$$
\frac{d a_\mu}{dt} =
 \left(-\frac{\kappa_\mu}{2}-i\Delta_\mu(t)\right)a_\mu
 + i g_0 \sum_{\alpha-\beta+\gamma=\mu} a_\alpha a_\beta^* a_\gamma
 + \delta_{\mu0}\sqrt{\kappa_{\mathrm{ex},0}}\,
   \sqrt{\frac{P_{\mathrm{in}}}{\hbar\omega_p(t)}} e^{i\phi}.
$$

$\kappa_\mu=\kappa_{0,\mu}+\kappa_{\mathrm{ex},\mu}$ 是能量衰减率，场振幅按一半速率衰减。$\phi$ 是额外输入相位，$g_0$ 是有符号的单光子 Kerr 频移。各模共用一个 Kerr 耦合常数。

[Herr 等的推导，第 11 页式 (4)–(6)](https://arxiv.org/pdf/1111.3071#page=11)给出了模号选择规则、损耗与归一化。该文把光子流分母取为 $\hbar\omega_0$。pyCME 采用王正瑜《微腔光梳的热效应以及稳频研究》（中国科学技术大学，2023 年）第 47–48 页式 (3.8) 至 (3.9) 的泵浦光子能量 $\hbar\omega_p$。两者在零失谐处相同。固定入射瓦数扫频时，光子流会轻微改变。

## 如何让多束激光共用同一套腔模

把第 $j$ 束光的目标模记为 $\mu_j$，激光角频率为 $\omega_{L,j}$。定义固定网格 $G_\mu=\omega_0+\mu D_1$，额外的共振频移记作 $s_\mu(t)$。腔模的冷腔频率是 $G_\mu+D_{\rm int}(\mu)+s_\mu$。分别用网格和冷腔频率减去激光频率，得到两种失谐。

$$
\Delta_{g,j}=G_{\mu_j}-\omega_{L,j},\qquad
\Delta_{c,j}=\Delta_{g,j}+D_{\rm int}(\mu_j)+s_{\mu_j}.
$$

选第一束光确定旋转网格 $\Omega_\mu=G_\mu-\Delta_{g,1}$，于是上式 CME 中的线性失谐改为 $\Delta_\mu=\Delta_{g,1}+D_{\rm int}(\mu)+s_\mu$。每束光与其目标参考频率的差 $\Omega_{\mu_j}-\omega_{L,j}=\Delta_{g,j}-\Delta_{g,1}$ 是相位的变化率。对慢时间积分，并把同齿输入相加，得到入射复振幅 $S_\mu$ 和驱动项 $B_\mu$。

$$
\begin{aligned}
\Phi_j(t)&=\phi_j+\int_0^t[\Delta_{g,j}(v)-\Delta_{g,1}(v)]\,dv,\\
S_\mu(t)&=\sum_{j:\mu_j=\mu}\sqrt{\frac{P_j(t)}{\hbar\omega_{L,j}(t)}}\,e^{i\Phi_j(t)},\\
B_\mu(t)&=\sqrt{\kappa_{{\rm ex},\mu}}\,S_\mu(t).
\end{aligned}
$$

将原方程最后一项换成 $B_\mu$，Kerr 三重和仍只计算一次。两束等强同频光驱动同一梳齿时，合成驱动模方相对单束为 $|1+e^{i(\phi_2-\phi_1)}|^2=2+2\cos(\phi_2-\phi_1)$。相差 0、四分之一、半圈依次给出 4、2、0 倍。异频时相位差随时间演化。可用[多泵浦例](../examples/multi_pump.py)和[第 18 章](../examples/guide/chapters/18.md)验证。

## 归一化记号与物理输入

若参考加载线宽 $\kappa_r>0$ 且 $g_0>0$，可用下式核对采用无量纲输入的文献。

$$
u_\mu=\sqrt{2g_0/\kappa_r}\,a_\mu,\quad
T=\kappa_r t/2,\quad \zeta_\mu=2\Delta_\mu/\kappa_r,\quad
|f|^2=\frac{8g_0\kappa_{\mathrm{ex},0}P_\mathrm{in}}
{\kappa_r^3\hbar\omega_p}.
$$

上式给出单泵结果。第 $j$ 束光只需换用自己的耦合率、功率、激光频率。所有泵均用同一 $\kappa_r$。单独显示的 $2\Delta_{c,j}/\kappa_{\mu_j}$ 是以本模线宽衡量的失谐，线宽为零时无定义。工程 SI 失谐使用 rad/s，归一化输入使用 $2\Delta/\kappa_r$。参见[项目指南](projects.md)。

每个有功率的节点按当时的激光频率换算 $X_j=|f_j|^2$。归一化路径按 $X_j$ 插值，工程路径按 $P_j$ 插值，失谐独立插值。[固定功率示例](fixed-power.md)只有一个显式功率节点。归一化时 X 恒定，器件侧则有 $X(t)/X(0)=\omega_p(0)/\omega_p(t)$，扫末相差约 2.636 ppm。比较两种驱动时固定初场和失谐路径。

## 为什么保留直接求和

所有三元组和输出索引都限制在保留的有限模式集合内。小系统可用三重求和逐项检查。FFT 路径采用[Hansson、Modotto 与 Wabnitz 的模号 Fourier 变换思路，第 2 页](https://arxiv.org/pdf/1307.3428#page=2)。pyCME 为实现有限截断另做零填充。

若保留区间为 $[l,r]$、$N=r-l+1$，三次项的完整支集是 $[2l-r,2r-l]$。它与任一保留模的最大索引距离为 $2N-2$。因此取 $M\ge 2N-1$ 后，不会有带外项相差非零整数倍 $M$ 落回保留模。频槽按 $\mu\bmod M$ 排列，先算 $A=M\,\mathrm{IFFT}(a)$，再取 $\mathrm{FFT}(|A|^2A)/M$ 的保留系数。该界限只针对这里的连续模式和三次非线性。增加 FFT 长度不能替代扩大物理模式窗。

核对模式窗收敛时，默认的补零长度可能随模式数改变。建议在两组均合法的同一 $M$ 下比较不同 $N$，再固定 $N$ 单独改变 $M$。改变 $M$ 可以改变舍入顺序。同态短时重启与连续积分的差异见[误差传播公式](../examples/guide/chapters/24.md)与[E04 三峰点的控制试验](../examples/guide/chapters/cases/E04-lab.md)。

## 怎样读图

DOP853 的每段首个试步有额外保护。设段首线性系数为 $L_\mu=-\kappa_\mu/2-i\Delta_\mu$。若 $\max|L_\mu|>0$，首步不超过 $1/\max|L_\mu|$，随后由通常的容差控制选步。这样可以避免接近平衡的强泵浦掩盖弱模的快速相位旋转。换版本重放敏感轨迹时请同时核对实际步数和观测量。

- 腔内频谱的线性强度为 $I_\mu=|a_\mu|^2$，归一化时用 $|u_\mu|^2$。默认显示 $10\log_{10}(I_\mu/I_{\rm ref})$，分别以一个光子或单位归一化强度为参考。改用同帧第一束光所驱动的腔模或最强线时，$I_{\rm ref}$ 随帧改变。冷腔频率 $\omega_\mu$ 和参考频率 $\Omega_\mu(t)$ 分别导出。瞬时频率还取决于模态相位的时间导数。
- 右轴显示 $\arg(a_\mu)/(2\pi)$。若选相对泵模，减去同帧 $\arg(a_{\mu_1})/(2\pi)$ 后折回 $[-1/2,1/2)$。相差整圈的点表示同一相位。门限只影响图上的相位点，判据为 $10\log_{10}(I_\mu/\max_\nu I_\nu)\geq G$，其中 $G\leq0$ 以 dB 计。零场的相位没有定义。
- 快时间取 $\tau=\theta/D_1$，在一个参考往返周期 $T_R=2\pi/D_1$ 内计算 $A=\sum_\mu a_\mu e^{i\mu\theta}$。此时慢时间固定。固定实验室观察位置的信号需要沿 $\theta=\phi_\mathrm{obs}-D_1t$ 取值，不能靠重复一帧推断演化。 图中的圈数坐标为 $x=\theta/(2\pi)=\tau/T_R$，取 $x_j=(j-\lfloor L/2\rfloor)/L$，$j=0,\ldots,L-1$。这里 $L$ 表示波形重建点数。周期重排保持零点固定。
- 快时间波形默认显示 $|u|^2=(2g_0/\kappa_r)|A|^2$，$\kappa_r$ 取共同参考模总线宽。比例对所有帧相同。已标定时还可看包络强度 $|A|^2$ 或瞬时循环功率 $\hbar\omega_0|A|^2/T_R$。包络强度的周期平均值等于总光子数。功率刻度使用窄带近似。
- 慢时间图按冷腔模能量求和，给出平均循环功率 $P_\mathrm{cav}=\sum_\mu\hbar(\omega_\mu+s_\mu)|a_\mu|^2/T_R$。能量为 $P_\mathrm{cav}T_R$，未计非线性相互作用能。各模光子能量不同，该值可与窄带波形的周期平均功率略有差别。
- 直通场 $b_\mu=S_\mu-\sqrt{\kappa_{\mathrm{ex},\mu}}a_\mu$ 的模方是光子流率。输出功率 $P_\mathrm{out}=\sum_\mu\hbar\Omega_\mu|b_\mu|^2$ 采用参考频率近似。去泵曲线按模式去重。默认排除整条路径中曾经开启的泵浦梳齿。动态分类只排除当时仍有输入功率的齿。同齿完全相消时，只要仍有一束设置了正功率，该齿仍属泵浦。参阅[读取功率和保存 η](projects.md#功率读数与分析用-η)。
- 半高峰区按严格高于全局峰值一半的周期连通区计数。主峰半高全宽在两侧跨阈值处线性插值，不扣连续背景。没有跨越阈值时不报宽度。双峰共用较高背景时可能被计为一个峰区。

改变模式数、色散或步长后，要重新验证时间和模式窗收敛。RK4 预检线性稳定性。求解中若场的 L2 范数超过“初始范数加驱动上界乘经过时间”的两倍，或闭腔降到初始值一半以下，计算在检测到失衡时报告失败。这项检查只能发现严重的失衡。

固定步长 RK4 走 $n=\lfloor t_{\rm end}/h\rfloor$ 个整步。第 0 步保存初场，之后每 K 步保存一帧，帧数为 $1+\lfloor n/K\rfloor$。采样点和控制节点均不拆步。未到下一采样点的完整步仍进入末态。阶跃按各级时刻读取，恰好落在跳点时用新值，需另做步长细化。DOP853 在控制节点分段，段末用左极限，下一段以新值开始，按输出间隔取稠密解。见[第 31 章的同网格实验](../examples/guide/chapters/31.md)和 [E04 对照](../examples/guide/chapters/cases/E04-lab.md)。


## 泵浦远强于边带时怎样核对精度

对于很小的初始微扰，整场相对误差可能主要受泵浦模控制。用小模式窗的直接求和作参照时，另算去掉泵浦模后的相对误差。若参考边带为零，则看绝对泄漏量。

项目求解参数 `nonlinear` 默认仍用 `fft`，可选 `fft-split`。令 $P=a_0$，$u=A-P$，展开得到

$$
|A|^2 A=|P|^2P+2|P|^2u+P^2u^*+(u+2P)|u|^2+P^*u^2 .
$$

分离算法在每次求右端时取当时的 $P$。前三项直接在模式域求值，共轭项使用 $-\mu$ 处的共轭系数，缺失模式取零。余项对边带场做同样的去混叠变换，保留回到中心模的贡献。这样可以避免将强连续波背景一起变换时的舍入噪声淹没弱边带。它增加了运算量，无法消除积分误差和模式截断误差。

这里始终分离中心模。即使泵浦注入其他齿，代数展开仍然成立，但对弱边带精度的改善需要另行检验。
