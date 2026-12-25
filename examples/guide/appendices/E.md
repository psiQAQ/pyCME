# 连续波稳定性矩阵、参量振荡阈值和图灵分岔

本附录从有限模式方程推导[边带增益](../chapters/14.md)，再在单对模式临界的条件下求[图灵分岔](../chapters/15.md)的三次项。前者只需要知道泵浦和一对边带的线性参数，后者还要知道二次谐波怎样反作用于基频。

## 任意镜像模对的线性化

设泵浦模加载线宽为 $\kappa$，定义

$$
\ell_\mu=\kappa_\mu/\kappa,\qquad
\delta_\mu=\alpha+2D_{\rm int}(\mu)/\kappa .
$$

把归一化复场写成 $u_\mu=b\,\delta_{\mu,0}+v_\mu$，其中 $\delta_{\mu,0}$ 是 Kronecker 符号，$b$ 为 [[eq:sol-cw]] 的一个复根。三次项的一阶变分为 $2|b|^2v_\mu+b^2v_{-\mu}^*$。对于非零模号 $m$，记 $\ell_\pm=\ell_{\pm m}$、$h_\pm=\delta_{\pm m}-2\rho$，$\rho=|b|^2$。在同时保留两侧模式的情况下，

<!-- eq:sol-general-pair -->
$$
\dot{\boldsymbol v}=
\begin{pmatrix}
-\ell_+-i h_+ & i b^2\\
-i(b^*)^2 & -\ell_-+i h_-
\end{pmatrix}\boldsymbol v,\qquad
\boldsymbol v=(v_m,v_{-m}^*)^{\mathsf T}.
$$

点表示对 $T=\kappa t/2$ 求导。这个矩阵采用相同 Kerr 耦合系数。若模式重叠不可近似为常数，应回到包含各耦合因子的表达式 [@cav-chembo2010] 式 (32)、(46)–(49)。若人为的非对称模式窗缺少镜像模，在截断方程中单独剩下的那一模失去了这条一阶增益通道。不能据此排除实际腔中的相应失稳。

零模对应 $\ell_\pm=1$，$h_\pm=\alpha-2\rho$，但此时向量两分量互为共轭。写 $v_0=e^{i\arg b}(x+iy)$ 可以直接在两个实自由度上得到

$$
\begin{pmatrix}\dot x\\\dot y\end{pmatrix}=
\begin{pmatrix}-1&\alpha-\rho\\3\rho-\alpha&-1\end{pmatrix}
\begin{pmatrix}x\\y\end{pmatrix}.
$$

行列式 $1+(\alpha-\rho)(\alpha-3\rho)$ 就是 $dX/d\rho$。当 $b=0$ 时相位可任取，两个实分量都按单位速率衰减。

## 奇次色散与不等线宽

由 [[eq:sol-general-pair]] 直接取行列式，得到

$$
(\lambda+\ell_++ih_+)(\lambda+\ell_--ih_-)=\rho^2 .
$$

先令 $\ell_+=\ell_-=\ell$。记 $\bar h=(h_++h_-)/2$，$h_{\rm o}=(h_+-h_-)/2$，则

$$
\lambda_\pm=-\ell-i h_{\rm o}\pm\sqrt{\rho^2-\bar h^2}.
$$

在一对对称模上，奇次色散只进入共同的虚部，改变条纹相位的漂移速率。这个消去只针对均匀背景的线性增长率。多个模对的相位漂移未必等价于同一个刚性平移，因此非线性图案和孤子的运动仍可能受奇次色散影响。

若两侧损耗不相等且为正，在临界点代入 $\lambda=i\Omega$。令虚部为零后再取实部，

<!-- eq:sol-unequal-loss -->
$$
\begin{aligned}
\Omega&=\frac{\ell_+h_--\ell_-h_+}{\ell_++\ell_-},\\
\rho^2&=\ell_+\ell_-
\left[1+\left(\frac{h_++h_-}{\ell_++\ell_-}\right)^2\right].
\end{aligned}
$$

可以把 $\rho^2$ 暂时视为独立的耦合强度，固定两条对角线。零耦合时两个根都在左半平面，上式给出唯一的穿越值，大耦合时有一根实部为正。故对某个指定的 CW 解，将第二行等号换成大于号便是这个模对的线性增长判据。扫描中 $h_\pm$ 也含 $\rho$，必须逐点重新代入。

**算例。** 取 $\ell_+=0.5,\ \ell_-=2$，并令 $h_+=0.8,\ h_-=-0.8$。临界强度是 $\rho=1$，穿越频率为 $\Omega=-0.8$。此时损耗的几何平均为 1，算术平均为 1.25。直接把平均线宽代入等损耗式会错估阈值。

## 从腔内临界值到器件优化

对于常数线宽和纯二阶色散，令 $s_m=\alpha+d_2m^2$。把 [[eq:sol-gain]] 的正增益条件展开，

$$
-3\rho^2+4s_m\rho-s_m^2-1>0 .
$$

这是开口向下的抛物线。两个不同的正根要求 $s_m>\sqrt3$。每一对边带都有自己的起始和终止强度，分别由 $(2s_m\mp\sqrt{s_m^2-3})/3$ 给出。应在实际能到达的 CW 支上找首次过零点。跨过单模折点后，继续对数学上的中支排序并不能预测实验跳转。

再看器件的耦合。保持内禀损耗 $\kappa_0$、$g_0$ 和泵频不变，设 $K=\kappa_{\rm ex}/\kappa_0>0$。以理想最小 $X=1$ 为下界，[[eq:sol-power]] 化为

$$
P_{\rm min}^{\rm ideal}
=\frac{\hbar\omega_p\kappa_0^2}{8g_0}\frac{(1+K)^3}{K}.
$$

对最后的因子求对数导数得到 $3/(1+K)-1/K$，其零点 $K=1/2$ 给出下界的最小值。物理上，耦合太弱时泵浦难以进入腔，太强时加载线宽变宽。该优化假定每换一个 $K$ 都能重新满足最佳失配条件。实际 $d_2$ 也在变，且泵浦光的通过率和非泵浦梳齿的提取效率还有各自的优化目标。

## 阈值附近的图案振幅方程

现在限制为均匀线宽、二阶反常色散、$0<2-\alpha$，固定 $\alpha$。假设存在整数 $k>0$，满足 $d_2k^2=2-\alpha$，其他模在 $\rho=1$ 时都衰减，并且模式窗至少保留 $\pm2k$。将场写成 $U=b(1+w)$，其中 $b$ 随控制参数沿 CW 支变化，但各次求稳态时固定。利用 $F=[1+i(\alpha-\rho)]b$ 消去常数项，

$$
\dot w=-(1+i\alpha)w+i d_2 w_{\theta\theta}
+i\rho(2w+w^*+w^2+2|w|^2+|w|^2w).
$$

取 $w=x+iy$。在临界点 $\rho=1$，第 $n$ 个余弦谐波的线性矩阵和实空间的二次、三次非线性项为

$$
\begin{aligned}
q_n&=2-\alpha-d_2n^2,\qquad
L_n=\begin{pmatrix}-1&1-q_n\\1+q_n&-1\end{pmatrix},\\
B(x,y)&=(-2xy,\ 3x^2+y^2)^{\mathsf T},\\
C(x,y)&=(x^2+y^2)(-y,\ x)^{\mathsf T}.
\end{aligned}
$$

此处 $q_k=0$，故 $L_k$ 的零特征向量是 $e=(1,1)^{\mathsf T}$，归一化左特征向量为 $p=e/2$。正弦与余弦对应移动同一幅图案，选好角原点后只需求实振幅 $A$。令 $\varepsilon=\rho-1=O(A^2)$，展开

$$
\begin{pmatrix}x\\y\end{pmatrix}
=Ae\cos k\theta+
A^2\left(H_0+H_{2k}\cos 2k\theta\right)+O(A^3).
$$

为什么要同时保留零模和二倍模？因为 $\cos^2k\theta=(1+\cos2k\theta)/2$，而 $B(e)=(-2,4)^{\mathsf T}$。二阶平衡给出 $L_nH_n=(1,-2)^{\mathsf T}$，即

$$
H_n=\frac{1}{q_n^2}
\begin{pmatrix}1-2q_n\\1-q_n\end{pmatrix},
\qquad n=0,2k.
$$

接着只收集与 $\cos k\theta$ 同频的三阶项并左乘 $p^{\mathsf T}$。线性矩阵对 $\rho$ 的导数作用在 $e$ 上给出 $(-1,3)^{\mathsf T}$，投影为 1。直接三次项满足 $p^{\mathsf T}C(e)=0$。二次项的交叉贡献满足 $p^{\mathsf T}DB(e)H=2H_x$，而 $\cos k\theta\cos 2k\theta$ 只有一半振幅回到基频。于是三次系数为 $2H_{0,x}+H_{2k,x}$。将 $q_0=2-\alpha$、$q_{2k}=-3(2-\alpha)$ 代入，

<!-- eq:sol-turing -->
$$
\dot A=\varepsilon A+
\frac{30\alpha-41}{9(2-\alpha)^2}A^3
+O(A^5,\varepsilon A^3,\varepsilon^2 A).
$$

系数的绝对值依赖 $A$ 的定义，零点 $41/30$ 与 [@sol-godey] 图 6–7 一致。若把场限制为泵浦和第一对边带，会漏掉 $H_{2k,x}$，甚至会改变分岔方向的预测。在 $\alpha=41/30$ 必须继续算五阶项。在 $\alpha$ 接近 2 时，零模的衰减也变慢，二阶修正可能不再小。若只有非整数的连续临界波数，则应先重新确定真实临界点和本征向量。

## 用完整 CME 检查两条增长方向

选取[连续波例题](../chapters/13.md)的高强度支和[正常色散例题](../chapters/20.md)的低强度支。两者在选定模号 $m$ 上都有 $h_m=0$。因此 [[eq:sol-pair]] 的增长本征值为 $\rho-1$，本征矢满足 $u_{-m}^*/u_m=\rho/(ib^2)$。这给出无需随机噪声的初场制备方法。

1. 从 [[eq:sol-cw]] 计算 $X$ 和复数 $b$。设 $u_0=b$，$u_m=10^{-6}$，$u_{-m}=[\rho/(ib^2)]^*10^{-6}$，其余模置零。
2. 为换回物理单位，取 $\kappa/(2\pi)=200\,{\rm MHz}$、$g_0/(2\pi)=1\,{\rm Hz/photon}$、$\eta=1/2$、$\omega_0/(2\pi)=193.5\,{\rm THz}$ 和 $D_1/(2\pi)=100\,{\rm GHz}$。用 $\omega_p=\omega_0-\alpha\kappa/2$ 和 [[eq:sol-power]] 求入射功率，以 $a_\mu=\sqrt{\kappa/(2g_0)}\,u_\mu$ 起步。
3. 保持驱动和失谐不变，用 CPU 双精度 DOP853 积分。相对容差取 $10^{-11}$，模态光子数振幅的绝对容差取 $10^{-13}$。从 $T=0$ 到 2 每隔 0.1 输出一次，拟合 $\ln\sqrt{|u_m|^2+|u_{-m}|^2}$ 对 $T$ 的斜率。

下表给出 pyCME 直接求和与扩窗后分离泵浦的去混叠 FFT 的两次计算。表内用相同位数保留场幅斜率。

| $(\alpha,d_2,\rho,m)$ | 解析值 | 直接求和，$-10\le\mu\le10$ | FFT，$-20\le\mu\le20$ |
|---|---|---|---|
| $(2.5,0.1,2.5,5)$ | 1.5 | 1.49999999993 | 1.49999999995 |
| $(4,-0.025,1.2,8)$ | 0.2 | 0.19999999999 | 0.20000000000 |

第二组的二倍边带 $\pm16$ 只在大窗中出现。短时斜率仍相符，因为这些模在一阶线性化中不参与增益。若继续演化到图案饱和，二倍模的反馈就不能靠这张表排除。

## 自检

1. 令 $\ell_+=\ell_-=1$、$D_{\rm int}(\mu)=D_2\mu^2/2$，核对 [[eq:sol-unequal-loss]] 与 [[eq:sol-gain]] 的零增益曲线。
2. 取 $\alpha=1,\ d_2=1/49$，求临界模和三次系数。在 $\rho=1.001$ 时估计小振幅支上的 $A$，再把色散换成 0.02，解释为何不能原样套用。
3. 只截取 $0,\pm k$ 时求新的三次系数零点。比较它与 $41/30$，指出是哪条四波混频通道造成差异。

[核对练习与思考题](#answer-E)
