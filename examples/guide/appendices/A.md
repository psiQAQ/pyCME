# 光学腔的量子化与输入输出关系

[开放腔与输入输出理论](../chapters/05.md)使用了离散腔模算符、连续输入场和一个场衰减系数。本附录从无损腔的模式能量开始，推导这三者为何分别满足振子对易关系、时间上的 $\delta$ 对易关系和半线宽衰减。

## A.1　模式能量为何与一个谐振子相同？

先关掉泵浦并封住所有端口。要找的是一个随时间变化的实坐标，使它与对应的动量就能给出整腔的场能。用 $\mathbf r$ 标位置，$dV$ 是体积元，$\mu_0$ 是真空磁导率。角频率 $\omega_0$ 的单位是 $\mathrm{rad/s}$。下标 0 标记待量子化的那一个共振。

先考虑无源、无损、无材料频散、非磁性的封闭腔。取实介电常数 $\varepsilon(\mathbf r)$，选取满足边界条件的一个实矢量势模式 $\mathbf f$，归一化为

$$
\begin{aligned}
\nabla\times\nabla\times\mathbf f
&=\mu_0\varepsilon(\mathbf r)\omega_0^2\mathbf f,\\
\nabla\cdot(\varepsilon\mathbf f)&=0,\qquad
\int \varepsilon|\mathbf f|^2\,dV=1 .
\end{aligned}
$$

取矢量势 $\mathbf A=q(t)\mathbf f$，点表示对物理时间 $t$ 求导。在上述规范下可取标量势为零。于是 $\mathbf E=-\partial_t\mathbf A=-\dot q\,\mathbf f$ 是电场，$\mathbf B=\nabla\times\mathbf A=q\nabla\times\mathbf f$ 是磁感应强度。用恒等式

$$
\nabla\cdot(\mathbf f\times\nabla\times\mathbf f)
=|\nabla\times\mathbf f|^2
-\mathbf f\cdot(\nabla\times\nabla\times\mathbf f).
$$

对全腔积分。理想导体壁上切向电场为零，周期边界上的通量成对抵消，两种情况下左侧积分都为零。右侧最后一项代入本征方程，得 $\int|\nabla\times\mathbf f|^2dV/\mu_0=\omega_0^2\int\varepsilon|\mathbf f|^2dV=\omega_0^2$。因此电场和磁场的储能分别是 $\dot q^2/2$ 和 $\omega_0^2q^2/2$。取二者之差作为拉格朗日量 $\mathcal L$，动量 $p=\partial\mathcal L/\partial\dot q=\dot q$。两部分相加得到能量，

$$
H=\frac12\int\left(\varepsilon|\mathbf E|^2+\frac{|\mathbf B|^2}{\mu_0}\right)dV
=\frac12(p^2+\omega_0^2 q^2),\qquad p=\dot q .
$$

归一化已把振子的等效质量取成 1，故 $p$ 以 $\sqrt{\mathrm J}$ 计，$q$ 以 $\mathrm s\sqrt{\mathrm J}$ 计。量子化时加帽表示算符，$[X,Y]=XY-YX$，匕首表示厄米共轭，$\hbar$ 为约化普朗克常数。

令 $[\hat q,\hat p]=i\hbar$，构造无量纲算符

$$
\hat c=\sqrt{\frac{\omega_0}{2\hbar}}\hat q+
\frac{i\hat p}{\sqrt{2\hbar\omega_0}},\qquad
[\hat c,\hat c^\dagger]=1,\qquad
\hat H=\hbar\omega_0\left(\hat c^\dagger\hat c+\frac12\right).
$$

可以直接验算后两个等号。令 $X=\sqrt{\omega_0/(2\hbar)}\,\hat q$，$Y=\hat p/\sqrt{2\hbar\omega_0}$，便有 $[X,Y]=i/2$。乘积中交叉项的先后次序不能互换。

$$
\begin{aligned}
[\hat c,\hat c^\dagger]&=[X+iY,X-iY]=-2i[X,Y]=1,\\
\hat c^\dagger\hat c&=(X-iY)(X+iY)=X^2+Y^2+i[X,Y]\\
&=\frac{\omega_0^2\hat q^2+\hat p^2}{2\hbar\omega_0}-\frac12 .
\end{aligned}
$$

相邻数态的能量差是 $\hbar\omega_0$。两支简并的正弦、余弦驻波经过酉变换可组合成正反两个行波模，归一化和对易关系都不变。若泵浦只沿一个方向入射，并且反向散射可以忽略，后续便只保留该方向。电磁场量子化及相干态的基础可对照 [@cav-walls2008] 第 2 章第 10–12 页，式 (2.13)–(2.29)。

## A.2　波导和内损耗各需要哪些连续自由度？

打开端口后，光子既可以进入总线波导，也可以把能量交给未观测的材料或辐射通道。用独立振子族表示每条去路。记 $\kappa_j$ 为光子数通过通道 $j$ 衰减的速率，单位 $\mathrm{s}^{-1}$。一个理想总线和一组内损耗分别对应 $j=\mathrm{ex}$ 与 $j=0$。这里 0 是通道标签，与前面的共振标号由所附的物理量区分。

进入以 $\omega_{\rm ref}$ 转动的参考系，记 $\hat d=e^{i\omega_{\rm ref}t}\hat c$，$\Delta=\omega_0-\omega_{\rm ref}$。环境通道 $j$ 的频率变量 $\Omega$ 也相对 $\omega_{\rm ref}$ 计量。自由场满足

$$
[\hat b_j(\Omega),\hat b_k^\dagger(\Omega')]=
\delta_{jk}\delta(\Omega-\Omega') .
$$

$\hat b_j(\Omega)$ 湮灭通道内的频率分量，$\delta_{jk}$ 只保留同一通道，狄拉克分布 $\delta(\Omega-\Omega')$ 用来对频率积分取样。若用宽度 $\Delta\Omega$ 的频格逼近，格内振子的算符为 $\hat b_{j,n}\simeq\sqrt{\Delta\Omega}\,\hat b_j(\Omega_n)$，连续关系就还原为 $[\hat b_{j,n},\hat b^\dagger_{k,m}]=\delta_{jk}\delta_{nm}$。由此可见频率归一化的算符带有 $\sqrt{\mathrm s}$ 的单位。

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

## A.3　消去环境，求出阻尼和输入输出关系

令 $v_j=\sqrt{\kappa_j/(2\pi)}$。海森堡方程写作 $\dot X=[X,\hat H]/(i\hbar)$。对 [[eq:cav-bath]] 用 $[X,YZ]=[X,Y]Z+Y[X,Z]$。例如 $[\hat d,\hat d^\dagger\hat b_j]=\hat b_j$，而 $[\hat b_j(\Omega),\hat b_k^\dagger(\Omega')\hat d]=\delta_{jk}\delta(\Omega-\Omega')\hat d$。第二项在哈密顿量中带负号，因而得到

$$
\dot{\hat d}=-i\Delta\hat d+\sum_j v_j\int\hat b_j(\Omega,t)\,d\Omega,\qquad
\dot{\hat b}_j=-i\Omega\hat b_j-v_j\hat d .
$$

为解第二式，两边乘 $e^{i\Omega t}$，左侧移项后成为 $\partial_t(e^{i\Omega t}\hat b_j)$。从早于观察时间的 $t_0$ 积分，再除以同一指数，得到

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

这里 $\hat s_{j,\rm in}$ 的单位为 $\mathrm s^{-1/2}$，$\langle\hat s^\dagger_{j,\rm in}\hat s_{j,\rm in}\rangle$ 是每秒光子数。求它与伴随场的对易子时，两个积分中的频率被同一个狄拉克分布锁定，起始时刻的相位恰好抵消。

$$
\begin{aligned}
[\hat s_{j,\rm in}(t),\hat s^\dagger_{k,\rm in}(t')]
&=\frac{\delta_{jk}}{2\pi}\int e^{-i\Omega(t-t')}\,d\Omega\\
&=\delta_{jk}\delta(t-t').
\end{aligned}
$$

环境解中的第二项代回腔方程，产生记忆积分。先把频带限制为 $[-W,W]$，积分核为 $\int_{-W}^{W}e^{-i\Omega u}d\Omega=2\sin(Wu)/u$，其中 $u=t-s$。核关于零点对称，宽带极限按分布收敛到 $2\pi\delta(u)$。积分只包含中心的一侧，故端点权重为 $1/2$。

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

取 $t_0<t<t_1$，用晚时刻的环境场自由反推，定义输出。先代入从 $t_0$ 到 $t_1$ 的环境解，再做频率积分。

$$
\begin{aligned}
\hat s_{j,\rm out}(t)
&=\frac{1}{\sqrt{2\pi}}\int e^{-i\Omega(t-t_1)}\hat b_j(\Omega,t_1)\,d\Omega\\
&=\hat s_{j,\rm in}(t)-\sqrt{2\pi}\,v_j
\int_{t_0}^{t_1}\delta(t-s)\hat d(s)\,ds .
\end{aligned}
$$

这一次 $s=t$ 在区间内部，权重为 1。用 $\sqrt{2\pi}\,v_j=\sqrt{\kappa_j}$ 即得

$$
\hat s_{j,\rm out}(t)=\hat s_{j,\rm in}(t)-\sqrt{\kappa_j}\hat d(t).
$$

这套推导可对照 [@cav-gardiner1985] 第 II 节式 (2.1)–(2.22)。原文边界条件中腔项取正号，和这里相差一个腔算符的常相位。选 $j=\mathrm{ex},0$ 即得到正文中的波导与内损耗通道。

## A.4　真空平均和对易关系如何同时满足？

### 例题　真空输入的平均值为零，能否删掉它

下式局部沿用字母 $q$ 表示复衰减率，单位 $\mathrm{s}^{-1}$。振子坐标已改用湮灭算符表示。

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

回到[腔场与端口](#ports)，令 $a=\langle\hat d\rangle$，由一个总线以恒定相干幅度 $s_{\rm in}$ 驱动线性腔。在泵浦参考系取稳态，方程左侧为零。消去腔场即可对照直通端。

$$
a=\frac{\sqrt{\kappa_{\rm ex}}\,s_{\rm in}}{\kappa/2+i\Delta},
\qquad
\frac{s_{\rm out}}{s_{\rm in}}=1-\frac{\kappa_{\rm ex}}{\kappa/2+i\Delta}.
$$

共振时若 $\kappa_0=\kappa_{\rm ex}>0$，两项等大反号，直通平均场消失。若 $\kappa_0=0$ 且总线仍耦合，场比为 $-1$，功率全部返回总线。两次检查可同时发现漏掉的半因子和错误的输出符号。

<!-- anchor:practice-A -->

### 练习

1. 在临界耦合下保留总线输入算符，却略掉内损耗通道输入，求长时间后的腔算符对易子。
2. 对两个独立波导和一个内损耗通道，写出两条波导各自的输出关系。只驱动第一条波导，求第二条波导在共振时收到的光子流比例。

[核对本组练习](#answer-A)
