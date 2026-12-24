# 单模式族 Kerr 耦合模方程

## 从模号到复振幅

令泵浦模的物理编号为 $\mu=0$。数组按连续整数 $\mu$ 升序排列，零模未必位于数组中心。复振幅 $a_\mu$ 的模方是腔内该模式的光子数。$t$ 是慢时间，单位为秒。

记固定参考角频率间隔 $D_1=2\pi\,\mathrm{FSR}$。频率与失谐都用 rad/s，

$$
D_\mathrm{int}(\mu)=\omega_\mu-\omega_0-\mu D_1,\qquad
\Delta_\mu(t)=\underbrace{\omega_0-\omega_p(t)}_{\Delta_0(t)}+D_\mathrm{int}(\mu).
$$

正的 $\Delta_0$ 表示红失谐。模型使用 $D_2\mu^2/2$ 或完整的实测 $D_\mathrm{int}$ 表。参考相位取 $\int_0^t\omega_p(s)\,ds+\mu D_1t$，因此扫频时泵浦项无需再乘一次扫频相位。

$$
\frac{d a_\mu}{dt} =
 \left(-\frac{\kappa_\mu}{2}-i\Delta_\mu(t)\right)a_\mu
 + i g_0 \sum_{\alpha-\beta+\gamma=\mu} a_\alpha a_\beta^* a_\gamma
 + \delta_{\mu0}\sqrt{\kappa_{\mathrm{ex},0}}\,
   \sqrt{\frac{P_{\mathrm{in}}}{\hbar\omega_p(t)}} e^{i\phi}.
$$

$\kappa_\mu=\kappa_{0,\mu}+\kappa_{\mathrm{ex},\mu}$ 是能量衰减率，场振幅按一半速率衰减。$\phi$ 是额外输入相位，$g_0$ 是有符号的单光子 Kerr 频移。各模共用一个 Kerr 耦合常数。

[Herr 等的推导，第 11 页式 (4)–(6)](https://arxiv.org/pdf/1111.3071#page=11)给出了模号选择规则、损耗与归一化。该文把光子流分母取为 $\hbar\omega_0$。pyCME 采用王正瑜《微腔光梳的热效应以及稳频研究》（中国科学技术大学，2023 年）第 47–48 页式 (3.8) 至 (3.9) 的泵浦光子能量 $\hbar\omega_p$。两者在零失谐处相同。固定入射瓦数扫频时，光子流会轻微改变。

## 归一化记号与物理输入

若参考加载线宽 $\kappa_r>0$ 且 $g_0>0$，可用下式核对采用无量纲输入的文献。

$$
u_\mu=\sqrt{2g_0/\kappa_r}\,a_\mu,\quad
T=\kappa_r t/2,\quad \zeta_\mu=2\Delta_\mu/\kappa_r,\quad
|f|^2=\frac{8g_0\kappa_{\mathrm{ex},0}P_\mathrm{in}}
{\kappa_r^3\hbar\omega_p}.
$$

项目文件中的失谐需要填 $\Delta_0$，直接填 $\zeta_0$ 会改变物理输入。[固定功率示例](fixed-power.md)用这套关系设定扫描区间，并按 SI 单位求解。

## 为什么保留直接求和

所有三元组和输出索引都限制在保留的有限模式集合内。小系统可用三重求和逐项检查。FFT 路径采用[Hansson、Modotto 与 Wabnitz 的模号 Fourier 变换思路，第 2 页](https://arxiv.org/pdf/1307.3428#page=2)。pyCME 为实现有限截断另做零填充。

若保留区间为 $[l,r]$、$N=r-l+1$，三次项的完整支集是 $[2l-r,2r-l]$。它与任一保留模的最大索引距离为 $2N-2$。因此取 $M\ge 2N-1$ 后，不会有带外项相差非零整数倍 $M$ 落回保留模。频槽按 $\mu\bmod M$ 排列，先算 $A=M\,\mathrm{IFFT}(a)$，再取 $\mathrm{FFT}(|A|^2A)/M$ 的保留系数。该界限只针对这里的连续模式和三次非线性。增加 FFT 长度不能替代扩大物理模式窗。

## 怎样读图

DOP853 的每段首个试步有额外保护。设段首线性系数为 $L_\mu=-\kappa_\mu/2-i\Delta_\mu$。若 $\max|L_\mu|>0$，首步不超过 $1/\max|L_\mu|$，随后由通常的容差控制选步。这样可以避免接近平衡的强泵浦掩盖弱模的快速相位旋转。换版本重放敏感轨迹时请同时核对实际步数和观测量。

- 腔内频谱显示 $|a_\mu|^2$。冷腔频率 $\omega_\mu$ 与参考频率 $\omega_p(t)+\mu D_1$ 分别导出，二者都不直接给出瞬时梳齿频率。
- 快时间取 $\tau=\theta/D_1$，在一个参考往返周期 $T_R=2\pi/D_1$ 内计算 $A=\sum_\mu a_\mu e^{i\mu\theta}$。此时慢时间固定。固定实验室观察位置的信号需要沿 $\theta=\phi_\mathrm{obs}-D_1t$ 取值，不能靠重复一帧推断演化。
- 波形显示 $|A|^2$。其周期平均值等于总光子数。等效循环峰值功率使用窄带近似 $\hbar\omega_0\max|A|^2/T_R$。腔内能量曲线按冷腔模能量 $\sum_\mu\hbar\omega_\mu|a_\mu|^2$ 求和，未计非线性相互作用能。
- 直通端可在 Python 中调用 `through_port(model, amplitudes, detuning=delta)`。复振幅为 $\delta_{\mu0}s_\mathrm{in}-\sqrt{\kappa_{\mathrm{ex},\mu}}a_\mu$，模方是光子流率。泵浦模须先相干相减再取模方。
- 半高峰区按全局峰值一半以上的周期连通区计数。主峰半高全宽在两侧跨阈值处线性插值，不扣连续背景。没有跨越阈值时不报宽度。双峰共用较高背景时可能被计为一个峰区。

改变模式数、色散或步长后，应重新验证时间和模式窗收敛。RK4 预检线性稳定性。求解中，在样本处若场二范数超过“初始二范数加最大驱动幅值乘经过时间”的两倍，或闭腔降到初始值一半以下，计算标为失败。这项检查只能发现严重的失衡。


## 泵浦远强于边带时怎样核对精度

对于很小的初始微扰，整场相对误差可能主要受泵浦模控制。用小模式窗的直接求和作参照时，另算去掉泵浦模后的相对误差。若参考边带为零，则看绝对泄漏量。

项目求解参数 `nonlinear` 默认仍用 `fft`，可选 `fft-split`。令 $P=a_0$，$u=A-P$，展开得到

$$
|A|^2 A=|P|^2P+2|P|^2u+P^2u^*+(u+2P)|u|^2+P^*u^2 .
$$

分离算法在每次求右端时取当时的 $P$。前三项直接在模式域求值，共轭项使用 $-\mu$ 处的共轭系数，缺失模式取零。余项对边带场做同样的去混叠变换，保留回到中心模的贡献。这样可以避免将强连续波背景一起变换时的舍入噪声淹没弱边带。它增加了运算量，无法消除积分误差和模式截断误差。
