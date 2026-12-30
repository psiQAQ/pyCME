### 在 pyCME 中检验

[归一化 LLE](#units) · [半高全宽](#observations) · [证据范围](#evidence)

在程序中选择下列编号会重新制备相应的初场。只想读图时，选择图上方的参数即可。表格高亮当前工作点，六行彼此独立。

<!-- routes:E05.3 -->

### 用独立制备的六个点核对图 2(a)

1. 在“示例 → E05”中运行单脉冲 X=10、Δ=10。核对末段平均强度或循环功率及同帧波形，确认尾窗持续单峰。比较桌面给出的缩放宽度和缩放峰值。移动游标可逐帧查看波形，尾窗统计仍覆盖同一段时间。
1. 切换下表的读数。选中点缩放宽度为 1.69296。以本例 $d_2=1$ 和 FSR = 100 GHz 还原，物理宽度为 $1.69296\sqrt{d_2}/(\sqrt X D_1)\simeq0.852$ ps。
1. 从菜单重新选 Δ=8、11，再换 X=30 的三个预设。比较相同 Δ/X 时两条曲线的差异。如果直接编辑面板失谐，原先制备的脉冲不会随之重建。

圆点来自整圈 4096 点重建的半高交点。图中另用末帧的 81 个复系数直接求和，画出中心左右各 1 rad 的 401 个强度样本。虚线只含近似核心。看峰顶附近的差异，再看远离中心的尾部，注意实线的背景并没有被扣除。

<!-- lab:scaling -->

<!-- open:脉冲如何制备，收敛如何检验 -->

取连续波方程 $Y_0[1+(\Delta-Y_0)^2]=X$ 的最小正根。背景为 $\sqrt X/[1+i(\Delta-Y_0)]$。在 $\theta=0$ 叠加解析脉冲的周期延拓，按 Fourier 系数给定初态。

$$
\begin{aligned}u_\mu&=\delta_{\mu0}\psi_0+e^{i\phi}\sqrt{\frac{d_2}2}\operatorname{sech}\left(\frac{\pi\mu}{2}\sqrt{\frac{d_2}\Delta}\right)\\ \phi&=\arccos\sqrt{\frac{8\Delta}{\pi^2 X}},\quad 0\le\phi\le\frac{\pi}2\end{aligned}
$$

上式的模系数来自把 $\sqrt{2\Delta}\operatorname{sech}(\theta\sqrt{\Delta/d_2})$ 的周期延拓展开成 Fourier 级数。各周期的积分合并成实轴积分，利用 $\int_{-\infty}^{\infty}\operatorname{sech}(x)e^{-ikx}\,\mathrm dx=\pi\operatorname{sech}(\pi k/2)$，最后除以 $2\pi$。

相位近似来自平衡脉冲损耗和泵浦补给。在忽略弱背景的核心近似下，$\int v^2\,\mathrm d\tau\simeq\sqrt X\cos\phi\int v\,\mathrm d\tau$。代入 $\int v^2\,\mathrm d\tau=4\sqrt{\Delta}$ 和 $\int v\,\mathrm d\tau=\pi\sqrt2$ 即得上式。若根号给出大于 1 的值，就没有满足这一近似的实相位。制备完成还要用完整有驱动、有损耗的方程积分。

取 d₂=1，81 模，RK4 归一化步长 0.00125，保持到 T=30，取 T=25…30 的 51 帧。按 4096 点周期网格从最高点两侧作线性插值，不扣背景。窗口内要求单个半高峰区，能量相对峰峰差小于 10⁻⁵，缩放宽度与峰值的峰峰差各不超过 0.0005。使用滑块查看尾窗，若多峰、呼吸或漂移，应停止作稳态单脉冲解读。

在 RTX 4070 Ti SUPER 上使用 CuPy 14.3.0 重算这六个预设，每个 24000 步。与同一步长的 CPU 对照，逐帧复场相对 L₂ 差最大为 2.90×10⁻¹²，两项缩放观测量的绝对差均小于 7×10⁻¹⁴。这项检查只覆盖给定的制备态。

步长减半、扩至 113 模、快时间增加到 8192 点、保持到 T=45，四类变化最大约 0.000102。以 d₂=0.25、161 模将周期加倍，最大变化约 0.000051。等效尺度同 E01。在预设外自行改变失谐时初始脉冲不会自动重新制备。

<!-- close -->

<!-- open:用 Python 从同一个编号重算宽度和峰值 -->

`example` 接收上表预设的完整编号。在已配置 pyCME 的源码环境中，从仓库根目录运行下列 Python 代码。它在内存中制备脉冲、求解并检查末段。

~~~python
from pycme import example
from pycme.scaling import stationary_shape

project = example("E05-x10d10-v1")
result = project.run()
if result.status != "completed":
    raise RuntimeError(result.message)
shape, scaled = stationary_shape(project, result)
print(shape.count, scaled[0], scaled[1])
~~~

依次得到半高峰区数 1、$W\simeq1.69296189$ 和 $P_{\rm s}\simeq2.10903529$。`stationary_shape` 在尾窗检查不通过时会报错。先核对上面的持续单峰、能量和形状条件。换到 `E05-x30d30-v1` 时要从 `example` 那行重新执行，避免用旧结果和新参数计算缩放量。

<!-- close -->

> 此例只检验可维持单脉冲的形态。无法由这些点推断从噪声起振的成功率或不稳定分支。原图还有其他泵浦水平。

Coen 与 Erkintalo，[Optics Letters 38, 1790 (2013)](https://doi.org/10.1364/OL.38.001790)，式 (1)–(2) 与图 2。制备近似参考 [Herr 等补充材料](https://arxiv.org/pdf/1211.0733#page=12)。
