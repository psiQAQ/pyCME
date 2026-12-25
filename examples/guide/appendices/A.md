# 光学腔的量子化与输入输出关系

[开放腔与输入输出理论](../chapters/06.md)使用了离散腔模算符、连续输入场和一个场衰减系数。本附录从无损腔的模式能量开始，推导这三者为何分别满足振子对易关系、时间上的 $\delta$ 对易关系和半线宽衰减。

## 把 Maxwell 模式写成振子

先考虑无源、无损、无材料频散、非磁性的封闭腔。取实介电常数 $\varepsilon(\mathbf r)$，选取满足边界条件的一个实矢量势模式 $\mathbf f$，归一化为

$$
\begin{aligned}
\nabla\times\nabla\times\mathbf f
&=\mu_0\varepsilon(\mathbf r)\omega_0^2\mathbf f,\\
\nabla\cdot(\varepsilon\mathbf f)&=0,\qquad
\int \varepsilon|\mathbf f|^2\,dV=1 .
\end{aligned}
$$

取矢量势 $\mathbf A=q(t)\mathbf f$，无自由电荷时可选标量势为零，得到 $\mathbf E=-\dot q\,\mathbf f$ 和 $\mathbf B=q\nabla\times\mathbf f$。将本征方程乘 $\mathbf f$ 积分，边界项因理想导体或周期边界而消失，于是 $\int|\nabla\times\mathbf f|^2dV/\mu_0=\omega_0^2$。代入电磁能量，

$$
H=\frac12\int\left(\varepsilon|\mathbf E|^2+\frac{|\mathbf B|^2}{\mu_0}\right)dV
=\frac12(p^2+\omega_0^2 q^2),\qquad p=\dot q .
$$

令 $[\hat q,\hat p]=i\hbar$，构造无量纲算符

$$
\hat c=\sqrt{\frac{\omega_0}{2\hbar}}\hat q+
\frac{i\hat p}{\sqrt{2\hbar\omega_0}},\qquad
[\hat c,\hat c^\dagger]=1,\qquad
\hat H=\hbar\omega_0\left(\hat c^\dagger\hat c+\frac12\right).
$$

相邻数态的能量差是 $\hbar\omega_0$。两支简并的正弦、余弦驻波经过酉变换可组合成正反两个行波模，归一化和对易关系都不变。若泵浦只沿一个方向入射，并且反向散射可以忽略，后续便只保留该方向。电磁场量子化及相干态的基础可对照 [@cav-walls2008] 第 2 章式 (2.13)–(2.29)。

## 用连续自由度代表波导和内损耗

进入以 $\omega_{\rm ref}$ 转动的参考系，记 $\hat d=e^{i\omega_{\rm ref}t}\hat c$，$\Delta=\omega_0-\omega_{\rm ref}$。环境通道 $j$ 的频率变量 $\Omega$ 也相对 $\omega_{\rm ref}$ 计量。自由场满足

$$
[\hat b_j(\Omega),\hat b_k^\dagger(\Omega')]=
\delta_{jk}\delta(\Omega-\Omega') .
$$

取保留光子交换项的旋波近似，并选择耦合相位使输入驱动为正。在线宽附近将环境态密度并入耦合常数，可写出宽带近似下的哈密顿量

<!-- eq:cav-bath -->

$$
\begin{aligned}
\frac{\hat H}{\hbar}={}&\Delta\hat d^\dagger\hat d+
\sum_j\int \Omega\hat b_j^\dagger(\Omega)\hat b_j(\Omega)\,d\Omega\\
&+i\sum_j\sqrt{\frac{\kappa_j}{2\pi}}\int
\left[\hat d^\dagger\hat b_j(\Omega)-\hat b_j^\dagger(\Omega)\hat d\right]d\Omega.
\end{aligned}
$$

真实光频为正。把偏移频率的积分延伸到整条实轴，要求关注带宽远小于载频，并且通道响应在相关带宽内近似平坦。这是得到局域时间方程的关键。若外部还有明显延迟反馈或狭窄共振，通常应保留环境的频率依赖或增加动态变量。

## 消去环境产生阻尼

令 $v_j=\sqrt{\kappa_j/(2\pi)}$。对 [[eq:cav-bath]] 取对易子，

$$
\dot{\hat d}=-i\Delta\hat d+\sum_j v_j\int\hat b_j(\Omega,t)\,d\Omega,\qquad
\dot{\hat b}_j=-i\Omega\hat b_j-v_j\hat d .
$$

从早于观察时间的 $t_0$ 积分第二式，

$$
\hat b_j(\Omega,t)=
e^{-i\Omega(t-t_0)}\hat b_j(\Omega,t_0)
-v_j\int_{t_0}^te^{-i\Omega(t-s)}\hat d(s)\,ds .
$$

第一项的积分定义输入场

$$
\hat s_{j,\rm in}(t)=\frac{1}{\sqrt{2\pi}}\int
e^{-i\Omega(t-t_0)}\hat b_j(\Omega,t_0)\,d\Omega .
$$

由环境模对易关系立即得到 $[\hat s_{j,\rm in}(t),\hat s^\dagger_{k,\rm in}(t')]=\delta_{jk}\delta(t-t')$。第二项代回腔方程，产生记忆积分。在宽带极限，$\int e^{-i\Omega(t-s)}d\Omega=2\pi\delta(t-s)$。积分端点正好穿过核的中心，用对称带宽极限取端点权重 $1/2$，故

$$
-v_j^2\int_{t_0}^t ds\int d\Omega\,e^{-i\Omega(t-s)}\hat d(s)
=-\frac{\kappa_j}{2}\hat d(t).
$$

这就是振幅阻尼的来源。把各通道结果相加，$\kappa=\sum_j\kappa_j$，有

<!-- eq:cav-langevin -->

$$
\dot{\hat d}=-\left(i\Delta+\frac{\kappa}{2}\right)\hat d
+\sum_j\sqrt{\kappa_j}\,\hat s_{j,\rm in}(t).
$$

若起点换成晚于观察时间的 $t_1$，用 $\hat b_j(\Omega,t_1)$ 自由反推到 $t$ 来定义输出场。把从 $t_0$ 到 $t_1$ 的环境解代入，此时 $\delta(t-s)$ 落在积分区间内部，得到完整权重，

$$
\hat s_{j,\rm out}(t)=\hat s_{j,\rm in}(t)-\sqrt{\kappa_j}\hat d(t).
$$

这套推导可对照 [@cav-gardiner1985] 第 II 节式 (2.1)–(2.22)。原文边界条件中腔项取正号，和这里相差一个腔算符的常相位。选 $j=\mathrm{ex},0$ 即得到正文中的波导与内损耗通道。

## 例题　真空输入的平均值为零，能否删掉它

令 $t_0=0$、$q=\kappa/2+i\Delta$。直接积分 [[eq:cav-langevin]] 得

$$
\hat d(t)=e^{-qt}\hat d(0)
+\sum_j\sqrt{\kappa_j}\int_0^t e^{-q(t-s)}\hat s_{j,\rm in}(s)\,ds.
$$

初始腔和输入通道是不同自由度。利用对易关系，交叉项消失，剩下

$$
[\hat d(t),\hat d^\dagger(t)]
=e^{-\kappa t}+\sum_j\kappa_j\int_0^t e^{-\kappa(t-s)}ds
=e^{-\kappa t}+1-e^{-\kappa t}=1 .
$$

若去掉所有输入算符，对易子会随时间趋向零。真空中的平均输入光子流为零，与输入场具有非零对易子完全相容。对相干驱动求平均时可以去掉零均值涨落，对量子关联函数则不能这样处理。

## 练习

1. 在临界耦合下保留总线输入算符，却略掉内损耗通道输入，求长时间后的腔算符对易子。
2. 对两个独立波导和一个内损耗通道，写出两条波导各自的输出关系。只驱动第一条波导，求第二条波导在共振时收到的光子流比例。

[核对练习与思考题](#answer-A)
