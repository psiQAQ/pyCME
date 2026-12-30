# 管理仿真参数、色散与扫描

[English](en/projects.md) · **简体中文** · [分析已有结果与运行案例研究](dynamics.md)

## 两种输入与同一个求解器

“文件 → 新建工程”（Ctrl+N）可以选择实际器件或独立归一化工程，设置模式数及线性扫频或固定工作点。工程参数在扫频时固定入射功率 P，归一化参数固定 X = |F|²。两者都改变失谐。

新建对话框按全局默认后端提供模式数。CPU 可输入奇数，GPU 从列表选择。勾选“使用已保存的默认参数”会锁定模板的模式数与演化方式。若 GPU 不支持已保存的模式数，保留原输入，打开后可改用 CPU，或明确选取兼容的模式窗。

| 面板 | 输入方式 |
|---|---|
| 中心频率、FSR、二阶色散 | 依次用 THz、GHz、MHz，均已除以 2π |
| 单光子频移、内损耗、外耦合 | g₀/2π 用 Hz/photon，κ₀/2π 和 κₑₓ/2π 用 MHz |
| 泵浦功率、失谐和相位 | mW、MHz、整周比例。0.25 对应 π/2，红失谐为正 |
| 慢时间与 RK4 步长 | μs 和 ps。相应的无量纲时间为 T = κt/2 |
| 归一化输入 | α = 2Δ₀/κ，d₂ = D₂/κ，X = 8g₀κₑₓP/(κ³ℏωₚ)，κ 取泵浦模总线宽 |

左上角的“工程参数”和“归一化参数”分别保留一份输入、计算结果和采样位置。首次从有效工程切到归一化侧会复制一次输入，使用起扫泵频计算 X。切回即恢复原工程。再次进入归一化侧时，默认继续使用已有参数，也可重新转换、使用归一化默认值或取消。直接打开归一化文件而没有工程草稿时，工程侧从默认值开始。程序不会从无量纲数反推器件。

例如，固定功率扫频在两侧都从 α = −2 扫到 3.1。固定 P 时，X 会随光子能量变化约 2.636 ppm。固定 X 的换算近似和两条轨迹的差异见[固定功率案例](fixed-power.md)。只想看无量纲强度时，可在当前工程的快时间图中改纵轴。切换参数体系会进入另一份算例。

用“文件 → 另存项目”（Ctrl+Shift+S）将当前一侧的输入写入新的 JSON。修改参数后，色散图预览当前输入，其他结果图与 HDF5、频谱 CSV 导出仍对应上次运行。按 F5 重新运行后，再导出新参数的结果。若需在新工程中沿用这组参数，选择“设置 → 将当前参数设为新建工程默认值”。已打开的项目、文献预设和历史结果保留原来的参数。两套都要保留时分别另存。改过的草稿在关闭或替换前会提示处理。

对于没有标定的模型，计算内部的尺度只用来复用同一个 CME 积分器。用下面的例子重建无量纲时间和模态复场。请在包含 pyCME 的环境运行。

```python
from pathlib import Path
from pycme.normalized import normalized_project, scales
from pycme.grid import GridSpec, run_grid, save_grid, load_grid, hold_points

p = normalized_project(modes=97, stop=.05, finish=.1, samples=21)
rate, factor = scales(p.model)
r = p.run()
T, u = r.time * rate, r.amplitudes * factor

spec = GridSpec((-2, 0, 2), (2, 3), duration_s=.1/rate, samples=21,
                units="normalized", mode="scan")
scan = run_grid(p, spec)
path = Path("six-points.h5")
save_grid(path, scan)
loaded = load_grid(path)
held = hold_points(loaded, [0, 3], duration_s=.05/rate, samples=11)
print(len(loaded.points), len(held.points), held.status)
```

首次运行应打印 `6 2 completed`。再次保存前请更换路径。这个短例只验证数据流，11 个停扫样本不足以分类。扫描时间在 Python 接口中以求解器内部秒表示，无量纲时间需除以 rate。桌面直接使用 T。

## 从噪声连续扫到孤子消失

源码启动会打开[孤子形成与消失](../examples/soliton_sweep.json)。输入是 97 个模式和种子 54 对应的复场。按 F5 才会积分。也可在“示例”菜单重新打开。先用默认参数运行一次。

1. 看全程演化图。横轴为慢时间 T，顶端标出各判读窗的失谐 α。切换环内强度与频谱后仍保留当前帧。点击图中任意时刻可联动下方三图。色标在同一视图中全程固定。
2. 依次看主梳、不规则 MI、呼吸、单孤子和消失后的连续波。若检出稳定单孤子，计算后优先选中该窗。默认参考记录共 4761 帧，单孤子代表帧为第 3941 帧。末帧只剩泵附近的连续波，泵仍然开启。修改条件后，可能缺少某一阶段。查看判读依据和阶段 CSV，检查实际窗口、判据与读数。
3. 在“编辑扫频路径”查看或增删内部节点。在归一化面板输入 T 和 α，在器件面板输入 μs 和 MHz。起点、停扫点和仿真终点在主面板设置。相邻同失谐节点之间保持驱动，其余各段线性连接。整个过程共用同一个复场。五阶段判读要求依次有四段内部驻留和停扫后的观察时间。采样不足会显示未定。
4. 将输入另存为工程 JSON。可选字段 `scan.knots` 是按时间递增的 `[时间（s）, 失谐（rad/s）]` 数组，所有节点须严格位于 `start_s` 和 `stop_s` 之间。未填写时沿用单段线性扫频。用结果 HDF5 保留每帧完整复场，重新打开后会从头判读各段。

### 已经捕获的孤子能否恢复

保留算完的工程或打开其结果 HDF5。在“示例 → 单孤子抗扰稳定性”选择来源、稳定窗内的一帧和续算时长。保留默认值会在该帧的泵和失谐下，计算一个对照和 18 个扰动场。点“运行研究”，选择一行观察原始及沿环平移对齐的复场相对误差。末窗必须持续为单孤子，且对齐后最大误差不超过初始相对扰动的十分之一。详见[教材 20.5](../examples/guide/chapters/20.md)。

### 换一个初场能否再捕获

打开“示例 → 单孤子捕获鲁棒性”。确认使用的工程输入、首个种子、试验数、扰动幅度、后端和预算，再点“运行研究”。默认从头扫 83 次，含原场对照、18 个邻近初场和独立种子 1000–1063。统计分开列出中途捕获和五阶段齐全。已检出单孤子的一次扫描也可能缺少可确认的呼吸段。详见[教材 25.6](../examples/guide/chapters/25.md)。

两项研究都要单独启动。停止后保留已判读的记录。研究 JSON 保存实际初场、设置、运行信息与读数，稳定性研究还保存两条误差曲线和位移。选择“打开选中输入”查看条件，或“复算选中项”重新计算完整轨迹，再导出结果 HDF5。捕获研究的“配对比较”可读取另一份同条件 JSON，核对每条实际初场和两端判读。研究 CSV 包含每一次试验，待算项仍保留。

## 在多个标签页比较方案

- 打开工程、选择普通示例或文献预设会新建标签页。普通页和案例页共用 10 个名额。二维扫描、多种子统计和工作区间复核各有一个额外页。
- 点击“复制页”（Ctrl+Shift+D）复制两侧草稿，修改副本，按 F5 提交。程序按提交次序一次运行一个任务。等待和计算期间源页的计算参数锁定。Shift+F5 在等待页撤回该项，在运行页请求停止。结果留在提交页。
- 用 Ctrl+W 关闭当前页。左侧模块可按标题折叠或拖动排序。按 F1 或点击右下角“离线教程”打开当前页的章节。源码版在“帮助”中还可重新构建教材。

## 选择色散与模式窗

1. 选“手动多项式”输入 D₂ 到 D₅。程序逐项计算 Dᵢₙₜ(μ) = Σ Dⱼ μʲ/j!，工程侧输入各阶 Dⱼ/(2π)，单位见输入框右侧。归一化侧输入 dⱼ = Dⱼ/κ，对应 qμ = 2Σ dⱼ μʲ/j!。未使用的项填零。
2. 选“导入 JSON”或“文件 → 导入 → 色散 JSON”，先看单位、参考频率、覆盖范围和当前窗口。仅导入色散，不替换器件的损耗、中心频率或 FSR。选择“积分色散”图区查看曲线，工程侧可选频谱同款横轴与 MHz、kHz 纵轴，归一化侧为 μ 和 qμ。先看图上方是“当前输入”还是某一帧的结果。
3. 文献页的“内置”只还原预设色散。切换来源后可留在原页探索，条件相同时，虚线标出同一组模号上的预设曲线。“编辑 → 恢复载入的参数与初态”恢复打开的文件。“示例 → 恢复文献预设”还原整套原始条件。
4. 普通 CPU 工程的居中窗口允许 1～32767 模，偶数提交时加一。GPU 只列出[已编译的窗口](cuda.md)，绑定模式数的案例不可更改。实际可用范围还受输入表、初态和内存限制。旧非对称模式表可保留或恢复原窗。
5. 101 模表缩到 97 模时只取 −48…48。完整表仍在，导出时默认保留原表，也能只导出当前窗口。若要求 129 模，左右各缺 14 个模式，须补充数据或缩窗。没有外推或插值。

### 区分三种 JSON

| 操作 | 文件 | 内容 |
|---|---|---|
| 另存项目与打开项目 | 工程 JSON | 精确复算快照，包含初始复场、求解配置和保存所需的完整表 |
| 导入与导出参数 | `*.parameters.json` | `pycme-parameters` v1。工程为 `physical` 与 `SI`，归一化为 `dimensionless` 与 `1`，后者使用 T、X、α 与 u |
| 导入与导出色散 | `*.dispersion.json` | `pycme-dispersion` v1。工程为 `physical`、`Hz`、`dint_hz`，归一化为 `dimensionless`、`1`、`dint_normalized` |

色散文件要求连续递增整数 `mu`，含 μ=0 且该模色散为零。数值逐项有限，`active_window` 给出闭区间首尾模号，必须落在表内并含零。可加 `source`、`notes`、`date`、`case`、`description`，工程侧另可给 `omega0_hz` 和 `d1_hz`。两种表示不能混用。已有四列 CSV 用于同时导入色散与损耗，详见下文。两列无表头 CSV 不属于任何一种格式。见[五模文件示例](../examples/guide/chapters/06.md)。

以下从仓库根目录运行，输出文件名须尚不存在。第 51 个零基索引是 μ = +1，12 MHz 除以 100 MHz 的半线宽得到 0.12。输出应为 `97 (-48, 48)`。

```python
from pathlib import Path
import numpy as np
from pycme import (Project, Dispersion, configure_modes, dispersion_curve,
                   save_parameters, load_parameters)
from pycme.normalized import from_device

p = Project.load("examples/fixed_power.json")
device = configure_modes(p, modes=101)
path = Path("full.dispersion.json")
dispersion_curve(device).save(path)
curve = Dispersion.load(path, normalized=False)
small = configure_modes(device, curve=curve, modes=97)
assert dispersion_curve(small).mu.size == 101
again = configure_modes(small, modes=101)
np.testing.assert_array_equal(again.initial, device.initial)
np.testing.assert_allclose(again.model.dint, device.model.dint, rtol=1e-15)
q = from_device(small)
np.testing.assert_allclose(dispersion_curve(q).values[51], 0.12)
save_parameters(q, "sweep.parameters.json")
copy = load_parameters("sweep.parameters.json", normalized=True)
print(len(copy.model.mu), dispersion_curve(copy).active_window)
```

## 读谱与回放

用 **示例 → 固定功率扫频** 运行一次。轨迹结束时选中第 641 帧。点时间轴左边的 **回到起点**，再点播放。在第 241 帧附近暂停。扫频此时停止，脉冲和功率仍会变化。

| 想查什么 | 操作与判读 |
|---|---|
| 同时读强度与相位 | 在 **腔内频谱** 上悬停查看同一模号的两项读数。左侧绿色表示强度，右侧紫色点表示相位。可关掉 **强度** 或 **相位** 中的一项。右轴固定在 ±0.5 圈，横轴缩放对两条曲线同时生效。 |
| 比较不同帧 | 默认 dB 参考为工程侧 1 光子、归一化侧模态强度 1。可改为线性刻度，或把本帧腔内泵模、最强线设为 0 dB。两种逐帧参考都从所有模式取值，局部放大不改变零点。 |
| 读相位差 | 点 **φ** 在原始复场相位和相对腔内泵模之间切换。读数用圈，乘 2π 得弧度。默认显示非零谱线的全部相位。要过滤弱线，可勾选门限并填 `-40` dB，相对最强线低于 −40 dB 的相位点会隐藏，恰好 −40 dB 的点仍在。 |
| 识别空缺 | 零振幅没有相位或有限 dB。泵模为零时，以它为参考的读数无定义。可切回固定参考和原始相位。极弱谱线的相位易受舍入影响。 |
| 观察变化 | 速度填非零整数，默认 20 帧/秒，输入 `-20` 倒放。**逐帧** 按顺序画出每一帧，绘制较慢时回放也变慢。**保持速度** 根据实际经过的时间选帧，可能跨过切点。**循环** 接回另一端。拖动、切页或导出会暂停。 |

一帧对应一个保存的复场样本。积分子步数和相邻样本的物理间隔都可能不同。查看分段跳变时，用 **逐帧** 或聚焦滑块后按左右键。打开 **文件 → 导出 → 当前帧频谱 CSV** 时会固定所选帧。导出保留全部模式的原始读数，`phase_rad` 用弧度，零振幅留空。显示门限、相位参考与缩放不改变文件。完整轨迹另存为 **结果 HDF5**。

扫描、停扫和批次页按当前记录提供读图功能。连续扫频最初定位在所选工作点，移动播放游标不改变停扫的初态。尾段回放沿用原来的帧号和时间。仅有一个复场时只看该点，只有统计量时需先复算或打开带场的存档。E03 的本次分布和论文估读默认同刻度，E04 的复核意见始终属于所选工作点。

## 功率读数与分析用 η

在同一帧对照脉冲和两个测量位置。右侧保留三个图区，依次选择 **快时间波形**、**腔内循环功率** 和 **波导输出功率**。后两图选 **总量与梳齿**，拖动公共时间轴。左轴实线给出总量，右轴虚线只加总非泵浦模。默认两轴独立缩放，在某侧纵轴滚动只调整该侧。要比较高度，先勾选 **同刻度**。色散与可用的参考曲线默认同刻度。泵浦模包含入射光与腔泄漏的干涉，直通端的总量和腔内总量可能向不同方向变化。见[固定功率扫频的两帧读数](fixed-power.md)和[公式](theory.md#怎样读图)。

| 选择 | 工程参数 | 独立归一化工程，尚未标定 |
|---|---|---|
| 快时间波形 | 默认横轴 θ/2π（圈），可改为 ps。默认纵轴为归一化强度，可改为包络强度或瞬时循环功率 W | 横轴 θ/2π，纵轴为归一化强度。只保留有效刻度 |
| 腔内 | 以 μs 为横轴，显示往返平均功率 W。除以 FSR（Hz）可还原能量 J | 以 T 为横轴，显示归一化平均强度 |
| 波导 | 直通端的平均输出功率 mW，按各模参考频率换算 | 相对入射光子流的比值，无量纲。先填 η |

快时间横轴覆盖 −0.5 至 +0.5 圈，零点固定在中间，两端在腔内相接。每个周期只取一次端点，跨边界的同一脉冲仍算一个峰区。历史文件若已带归一化标定，仍按所存比例和耦合计算，不会自动生成反向工程参数。g₀ 或泵浦模线宽为零时归一化无定义。

用 **＋ 添加图区** 与 **−** 调整为 1 至 3 图。可以在两图中放同一波形，分别缩放。右上角 **复位** 只恢复该图的范围。实际器件和独立归一化工程各自记住图种、顺序和选项。给后者补充参考尺度仍沿用其布局。**设置 → 显示悬停说明** 默认开启，停留在坐标轴、参数或选项上可查看含义。首次载入旧布局时，频谱保留原横轴并采用固定参考 dB 与原始相位。若习惯线性显示，重新选择一次即可。

**切换外耦合占比。** 在未标定工程中，选择相对输出光子流，计算后把 η 从 0.25 改为 0.5。固定复驱动 F 且 X = |F|² > 0，各模线宽和外耦合分别相同时，去泵浦读数变为原来的 4 倍。总量还包含相干泵浦项。改变 η 不会重新积分，也不能解释为在固定入射瓦数下改变了真实器件。标定后，程序使用器件给出的耦合。

**保留这次分析。** 仅接受 0 < η ≤ 1，留空会移除记录。另存工程 JSON 写入可选字段 `postprocess.eta`。导出单次 HDF5 在根属性 `postprocess_eta` 记录该结果的分析条件。工程使用当前输入，结果使用上一次计算的输入与复场。要把工程交给不识别该字段的旧程序，清空 η 后另存一个新文件。没有该字段的旧文件重开后，η 仍为空。

Python 中用 `p = p.with_analysis_eta(0.5)` 得到带分析条件的工程副本，`p.save(path)` 保存当前副本。`p.to_json()` 仍返回计算快照，含分析条件的序列化使用 `p.to_json(include_analysis=True)`。`pycme.observables` 中的 `circulating_power(p.model, r.amplitudes)` 和 `through_power(p, r.time, r.amplitudes)` 对已标定结果均返回以 W 为单位的 `.total` 和 `.comb`。未标定时使用 `relative_output(p, r.amplitudes, p.postprocess_eta)` 读取光子流比。

## 通用二维扫描

1. 在工程或案例页选择“仿真 → 二维扫描”。扫描页记录来源和打开时的输入，再次点击会返回原页。要采用别页的输入，先保存扫描和停扫结果，在来源页选“仿真 → 用本页参数更新二维扫描”。确认后替换旧网格、停扫结果和未保存的复核。
2. 为两轴设置范围和点数。独立起算每点使用相同初态，共用制备态先演化一次再分支。连续扫频的时长按每行每程填写，点间继承按单点填写。后两种可选择正向、反向或往返，各行互不继承。
3. 核对步长、采样、尾窗和预算。CPU 可按独立任务启用多进程，GPU 在兼容的工作点间合批。连续扫频固定项目的泵浦协议，另一套坐标由各点实际参数换算。折返点可在两个方向分别查看。
4. 在连续扫频图层单击或拖框，可用“全选”覆盖两个方向。“停扫续算”从每个选中的实际复场单独开始。原图与停扫结果分开保存。选择能量、峰区数、谱宽或波动等图层，并分别记录候选与人工意见。动态样本不能直接用于判断稳定性。
5. 在扫描窗口保存及重开网格 HDF5 文件。默认保留每点复场和统计，轻量模式重开后需复算才能恢复点场，完整模式保留请求的采样轨迹。主窗口打开单次工程 JSON 或单次轨迹 HDF5。E03、E04 的文献批次仍走单独的种子清单流程。

旧工程 JSON 版本 1、2 继续可读。高阶色散、完整初场或扩展模式数据按需使用版本 3。保存的 `locks` 是历史元数据。未标定的单次 HDF5 版本 2 将时间记录为 T，内部双精度复场乘根属性 `amplitude_to_u` 得到 u。CSV 和命令行使用无量纲输出。已标定的历史 HDF5 使用 SI 数组，固定驱动协议记为 `fixed_X`。

## 从实测色散和损耗开始

把模式编号、积分色散和两种能量损耗率写入 UTF-8 CSV。下面用五个合成模式说明列的顺序和单位。将内容保存为 `modes.csv`。

```csv
mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv
-2,4,0.1,0.2
-1,1,0.2,0.2
0,0,0.3,0.2
1,1,0.4,0.2
2,4,0.5,0.2
```

`mu` 必须由小到大连续排列，包含 0。第二列为相对于同一 ω₀、D₁ 的积分色散，单位 rad/s，零模处必须严格为零。最后两列以 s⁻¹ 表示，必须非负。若仪器给出 Hz，先辨明列的物理意义，对普通频率乘 2π 得角频率。请保留原始测量文件，并在转换后的副本中处理仪器误差。读取器拒绝缺失、重复或乱序模式，不执行插值或拟合。

### 在桌面应用中导入

1. 保存要保留的修改，再选择“文件 → 导入 → 模式表 CSV”。在预览中对照原始 SI 列和除以 2π 后的 MHz 列。替换示例中的中心频率、FSR、单光子频移和泵浦设置。冷腔频率须为正并严格递增。
2. 核对 PCG64 种子、振幅 RMS、扫频时序、输出点数与积分设置。修改后点击“重新检查并预览”。微扰覆盖表中与 μ = −32…32 重合的模式，确认提示中的范围。桌面导入使用分离泵浦模的 FFT。下方五模 Python 示例用指定复场演示格式，初态与此处的随机微扰不同。
3. 选择“确认并新建工程”，再用“文件 → 另存项目”写入新的 JSON。五模示例请选 CPU。若 RK4 线性稳定性预检未通过，先核对单位和最大失谐，再减小步长。通过预检后仍需验证时间步长和模式窗收敛。

### 用 Python 创建项目

把下列脚本放在仓库根目录，在项目环境里运行它。示例中的频率和时间是为检查公式选择的合成数值，换用实测表时应同时修改中心频率、参考间隔、初态、功率及时间。

```python
from pycme import CME, Project, Scan
from pycme.archive import save_result

model = CME.from_csv("modes.csv", omega0=1000, d1=10, g0=0.8,
                     detuning=0.4, power=1e-33)
ramp = Scan(start_s=0, stop_s=0.5, end_rad_s=1.0)
project = Project(model, [0, 0.2j, 1, 0.1, 0], [0, 0.25, 0.5, 0.75, 1], scan=ramp)
project.save("five.json")
result = project.run()
save_result("five.h5", project, result)
print(result.status, result.amplitudes.shape)  # completed (5, 5)
```

打开 `five.json` 可查看这一项目。表格原文嵌在项目和 HDF5 中，后续重放不依赖 CSV 的路径。使用表格时，模式编号、色散及损耗由同一张表给出，不能再指定 `d2` 等重复来源。若使用解析模型，可参考 [seven_modes.json](../examples/seven_modes.json)。

## 复查停扫后的波动

先用[固定功率案例](fixed-power.md)生成 `scan.h5`。在同一个目录执行下例，统计最后 65 个样本。若使用其他文件，请按物理问题选择观察窗口。

```python
from pycme.archive import export_spectrum, load_result
from pycme.observables import hold_statistics

project, result = load_result("scan.h5")
assert result.status == "completed", result.message
tail = hold_statistics(project, result, start_s=result.time[-65])
print(tail.samples, tail.count_range)  # 65 (1, 1)
export_spectrum("stop.csv", project, result, index=240)
```

`energy_span_j`、`peak_span_w`、`width_span_s` 分别是腔内能量、等效循环峰值与主峰半高全宽的峰峰差。当区间中有一帧没有半高宽时，宽度波动返回 `None`。区间不足两个样本或没有扫频时，统计函数返回 `None`。

## 文件与错误

在仓库根目录运行以下命令，可先检查项目而不积分。`--lang zh-CN` 与 `--lang en` 切换提示和帮助语言，JSON 字段名保持不变。七模示例应返回 `status` 为 `valid`、`modes` 为 7、`samples` 为 81。

```powershell
uv run --no-sync python -m pycme --lang zh-CN validate examples/seven_modes.json
uv run --no-sync python -m pycme --lang en validate examples/seven_modes.json
```

项目 JSON 格式 1 包含 `model_si`、完整初态 `initial.real/imag`、采样轴 `time_s` 与 `solver`。可选的 `scan` 从初始失谐线性变到 `end_rad_s`，在 `start_s` 之前和 `stop_s` 之后分别保持初值与终值。使用随机初场时，项目同时保存种子、生成算法、NumPy 版本、模号范围和均方根幅度。

HDF5 格式 1 的 `amplitudes` 为 [慢时间样本, 模式] 的 complex128 复场。固定泵浦的 `reference_omega` 是一维模式轴，扫频时为每个采样时刻分别保存一行。重读时会核对初态、坐标、形状、精度及状态。请先查 `status`，`failed` 或 `cancelled` 时只使用实际保存的时间范围。当前没有断点续算功能。

导出时使用同一次运行的项目与结果。HDF5 根属性 `backend` 区分 CPU 与 CUDA，读入后可用 `result.runtime["backend"]` 查看。读取 GPU 结果和分析已有场数据可以使用 CPU 环境。用 `project.run()` 复算时执行 CPU 方法。上面的五模示例只支持 CPU。要用 GPU，请从[七模示例](cuda.md#从源码运行)开始，先核对可用窗口、RK4 和设备环境。与轨迹不匹配的输入或已存在的输出路径会被拒绝。大于 100000 个复振幅时，请显式指定文件输出。仅导出 CSV 时不能恢复整段历史。

## 从文献预设复算

在桌面版“示例”菜单中选择 E01。先运行“小信号增益”比较 ±8 模场幅的对数斜率，再运行“小噪声起振”查看主梳间距。在对应页按 F1 可打开[随程序提供的离线实验手册](../examples/guide/chapters/cases/E01.md)。手册中的滑块只改变解析预测。

保存项目时可选字段 `preset` 标识原始预设与版本，如 `E01-noise-v1`。它只提供参考来源，计算以项目中的实际 SI 参数与初始数组为准。旧版无标识项目沿用载入时的条件作比较。HDF5 中的项目 JSON 保留该标识，带标识项目导出的频谱 CSV 中也有 `preset` 列。CUDA 结果还会在末尾加上 `backend` 和 `device` 两列。请按列名读取。编辑后的输入通过“另存项目”保存，频谱和 HDF5 对应已经运行的结果。重新载入修改过的预设会列出变化项，可用“恢复文献预设”返回原始条件。

### 从分段工程重建一帧

当前源码中的 [E06](../examples/guide/chapters/cases/E06-lab.md) 干预组和 [E07](../examples/guide/chapters/cases/E07-lab.md) 使用分段工程。选择“示例 → E07 → 1 FSR · 裸泵模参照”，按 F5 后查看 0.105 µs。切换时只有一帧。复场由前段连续传入，频率与失谐已采用第三行。按 Ctrl+Shift+D 复制到新页，在副本中改为 0.120 µs 并重算，可对照两种时序。

- “文件 → 另存项目”保留完整的版本 4 JSON。`time_s` 保存请求时刻，程序合并切点后得到实际输出格。`protocol.reference` 指明 `bare`（裸泵模）或 `shifted`（移频后的泵模）。各行 `start_s` 用秒，`detuning` 用 rad/s，`shifts_hz` 为相对模号与绝对频移 Hz 的数对。归一化干预用 `drive_x` 记录驱动强度。编辑器显示的 µs 和 MHz 不能直接填进这些字段。
- “文件 → 导出 → 结果 HDF5”保留本次计算结果。分段格式为版本 3，每帧的 `segment_index` 从 0 起算。实际器件的 `cold_omega` 和 `reference_omega` 每段各一行。未标定归一化结果的 `alpha`、`drive_x` 和 `dint_normalized` 按段索引，时间用 T。若轨迹中断，先检查状态和实际输出前缀。
- “文件 → 导出 → 当前帧频谱 CSV”使用当前结果的选定帧。静态参数或色散表不能表达整段时序，请保存工程。对 [E08](../examples/guide/chapters/cases/E08-lab.md)，改变分析用 η 后只更新输出读数。η 偏离 1 时，无内损耗的直通端判据不再适用。

## 用一份种子清单复算 E03 和 E04

需要重算一百次扫频时，可以只记录起始种子、样本数和复算所需的条件。每批只写一个 `seeds.json`。E03 为连续种子，E04 为一个制备种子和按顺序排列的目标坐标。文件中还记录以下信息。

- 预设版本、腔参数、泵浦和失谐协议、保留模式、补零长度、噪声模式与幅度、输出时间网格、积分方法、步长和精度。
- pyCME 的版本和计算代码标识、Python、NumPy、SciPy、系统、处理器、线程相关设置。源码版标识来自计算与分析所用的源码，便携版标识来自可执行文件。
- CPU 清单记录进程上限。[CUDA 清单](cuda.md)另记分组宽度、显卡、驱动接口、CuPy、运行时、GPU 代码和实际内核标识。复算沿用清单中的后端。

**种子只确定抽样的起点。** 要重建初态，程序还需按相同顺序为每个模式抽取两个正态变量。要重建轨迹，积分步长和采样时刻也须相同。RK4 为命中采样点会缩短区间末步。单独保存一个整数无法恢复这组条件。 新随机初态用 `PCG64-center-out-v2`，在指定微扰带内按 0、+1、−1、+2、−2… 分配独立复高斯数，保存和计算仍按 μ 递增排列。旧存档的 `PCG64-normal-pairs-v1` 按模号递增抽样。重开旧工程继续使用原数组。复算清单若报告运行环境或实现变化，应先检查差异。

### 用命令行重算一条

在仓库根目录使用已有 Python 环境。下面的例子新建一个包含种子 42 和 43 的 E03 CPU 清单。创建和检查时都不积分，路径须尚不存在。

```powershell
uv run --no-sync python -c "from pycme.replay import SeedBatch; from pycme.study import Study; SeedBatch.create('two-seeds', Study(seed=42, count=2, workers=2))"
uv run --no-sync python -m pycme replay two-seeds
```

看到 `inputs_only` 表示只有输入。确认 `differences` 为空，再按从 1 开始的编号重算第二条。默认 513 模、2.5 ps、801 帧，单条可能需要数分钟。

```powershell
uv run --no-sync python -m pycme replay two-seeds --task 2
```

完成后核对种子 43、实际步数 `steps`、采样点数 `samples` 和末时刻 `end_s`。本例应有 801 帧，结束于 2 µs。末帧的 `peaks` 是周期半高连通区数，`width_s` 是最强峰的半高宽，缺少交点时为 `null`。程序还报告能量 `energy_j`、等效峰值功率 `peak_w` 和光子数加权的频率标准差 `bandwidth_hz`。E04 的 `delta`、`x` 对应跳变后的目标坐标。

E03 保持入射瓦数不变。失谐变化时，泵浦光子的能量也会变化。命令行的 `scan_end_delta` 为预定终点失谐 12.42，`initial_x` 为初始归一化泵浦强度约 18.90520。末态的 X 约为 18.90527。逐条 CSV 沿用 `delta` 和 `x` 两列，E03 分别取上述终点失谐与初始强度，E04 则同为目标点坐标。

需要统计两条时，用 `--all` 从头重算。下面的命令不写结果文件。

```powershell
uv run --no-sync python -m pycme replay two-seeds --all
```

先核对 `status`、`completed`、`failed`。有有效 E03 样本时，`peak_counts[k]` 包含全部恰有 k 个峰区的样本，`peak_cdf[k]` 为不超过 k 个的累计比例，均从 0 峰起。核对频数之和等于完成数。`peak_mode` 列出全部众数，`single_ci_95` 给出单峰比例的精确二项 95% 区间，`figure_cdf_distance` 是与图 1(b) 估读累计比例的最大绝对差。统计口径与[离线教程 E03](../examples/guide/chapters/cases/E03.md)一致。

要手工复核，在桌面窗口选“导出 → 复制峰区频数”，或复制上面命令返回的 `peak_counts` 数组，打开[离线教材](../examples/guide/README_zh.md)，在 E03 的频数练习（`#checkCounts`）中粘贴数组。在这里的 CPU 环境中，种子 42、43 对应的教学频数为 `[0, 0, 0, 0, 1, 1, 0, 0, 0]`。按中心向外分配初场后，4 峰和 5 峰各一条，单峰比例的 95% 区间为 0 至 84.19%，累计比例的最大绝对差为 0.2380。部分完成时只会复制已计数的频数，需另行核对完成数和原计划数。这一步无需写结果文件。也可以在教程里选取观察时刻，点击“载入 1000 条频数”查看 GPU 科研样本，再用“恢复 CPU 教学”切回这两个 CPU 种子。载入和恢复会替换输入框中的内容，不影响桌面端数据。

要同时保存逐条统计，在**开始运行前**加上 `--csv`。单独执行下例会再算一遍。已有文件受到保护。若只算一条，表内其余行标记为 `not_run`。E04 命令行 CSV 包含程序候选和论文对照，独立判读请使用桌面窗口的隐藏模式。

```powershell
uv run --no-sync python -m pycme replay two-seeds --all --csv two-seeds.csv
```

### 用 Python 读取复场

Python API 的行号从 0 开始。将下列代码放在仓库根目录的 Python 脚本中运行。批次使用多个进程时应保留主入口保护，避免子进程重新启动整批计算。

```python
from pycme.cuda_replay import open_seed_batch

if __name__ == "__main__":
    batch = open_seed_batch("two-seeds")
    batch.run(index=1)
    row = batch.report().rows[1]
    if row.status != "completed":
        raise RuntimeError(row.message or row.status)
    record = batch.record(1)
    print(row.seed, record.fields.shape, record.time[-1])
```

正常输出对应种子 43，复场形状为 (801, 513)，末时刻为 2 × 10⁻⁶ s。可从 `record.project.model.mu` 读取对应的模号。E04 每次重算先从种子重新制备 200 ns，再从同一复场分别跳到请求的工作点。CPU 批次用 `from pycme.replay import SeedBatch` 和 `from pycme.study import representatives`，在新目录以 `SeedBatch.create("four-points", representatives(seed=42))` 创建四点清单。

### 能找回哪些信息

当前会话保留各行状态、观测量和最近四条轨迹。更早的 `record(i)` 会返回 `None`，可用 `run(index=i)` 单独重算。重新计算一行会替换该行，整批重算会重新统计。取消、中断、失败和未启动分开显示。重开文件后，所有计算行都回到未运行状态，无法从清单判断上次跑完了多少。需要保留统计或独立判读时，主动导出或保存复核。人工判读绑定原清单和目标顺序。

发现环境差异时，程序会阻止按原条件重算。运行不带 `--task` 和 `--all` 的检查命令，将输出的 `current_values` 与 `seeds.json` 中 `environment` 的同名项比较。若只有 `settings` 不同，逐一核对启动终端中的线程设置和 NumPy 的 CPU 特性开关。未设置与显式指定 1 会分别记录。请使用原版程序和原环境，保持清单原样。若有意换环境，请另建批次并独立比较。

清单不包含解释器、库文件或计算结果。版本标签相同也不能保证不同机器的浮点运算逐位相等。**同环境复算一致、减小步长后收敛、与论文一致是三项独立检查。**
