# 管理仿真参数、色散与扫描

[English](en/projects.md) · **简体中文** · [分析单条结果和复算文献图](dynamics.md) · [脚本目录](../examples/guide/script-index.json)

## 两种输入与同一个求解器

“文件 → 新建工程”（Ctrl+N）可创建实际器件或独立归一化工程。以固定工作点或线性扫描起步，再到“输入光与扫频路径”编辑每束光。器件侧填写功率，归一化侧填写 X = |F|²。

新建对话框按全局默认后端提供模式数。CPU 可输入奇数，GPU 从列表选择。勾选“使用已保存的默认参数”会锁定模板的模式数与演化方式。若 GPU 不支持已保存的模式数，保留原输入，打开后可改用 CPU，或明确选取兼容的模式窗。

| 面板 | 输入方式 |
|---|---|
| 中心频率、FSR、二阶色散 | 依次用 THz、GHz、MHz，均已除以 2π |
| 单光子频移、内损耗、外耦合 | g₀/2π 用 Hz/photon，κ₀/2π 和 κₑₓ/2π 用 MHz |
| 泵浦功率、失谐和相位 | mW、MHz、整周比例。0.25 对应 π/2，红失谐为正 |
| 慢时间与 RK4 步长 | μs 和 ps。归一化慢时间 T = κᵣt/2 |
| 归一化输入 | α = 2Δ/κᵣ，d₂ = D₂/κᵣ，X = 8g₀κₑₓP/(κᵣ³ℏωₚ)。κᵣ 取统一参考齿的加载线宽，κₑₓ 取注入齿的外耦合率 |

“工程参数”和“归一化参数”各有自己的输入、结果和样本位置。首次转换时，每个显式功率节点按该时刻的激光频率换算成 X，再按功率列的到达方式连接。回到工程页可恢复原来的输入。再次进入归一化侧，可继续使用已有参数或重新转换。无量纲量无法唯一反推出实际器件。

例如，固定功率扫频在两侧都从 α = −2 扫到 3.1。固定 P 时，X 会随光子能量变化约 2.636 ppm。固定 X 的换算近似和两条轨迹的差异见[固定功率案例](fixed-power.md)。只想看无量纲强度时，可在当前工程的快时间图中改纵轴。切换参数体系会进入另一份算例。

用“文件 → 另存项目”（Ctrl+Shift+S）将当前一侧的输入写入新的 JSON。修改参数后，色散图预览当前输入，其他结果图与 HDF5、频谱 CSV 导出仍对应上次运行。按 F5 重新运行后，再导出新参数的结果。若需在新工程中沿用这组参数，选择“设置 → 将当前参数设为新建工程默认值”。已打开的项目、文献预设和历史结果保留原来的参数。两套都要保留时分别另存。改过的草稿在关闭或替换前会提示处理。

## 编辑多束输入光

打开[多泵浦工程](../examples/multi_pump.json)，点“编辑节点”。第一束注入 μ = 0，第二、三束共用 μ = 2。两束同齿光先叠加复驱动，再求强度。要看相干干涉，把相位改成相差半圈，对照同相的腔内与端口读数。

1. 用总数旁的 −、+ 删除当前束或追加输入光，用序号旁的箭头切换。编号从 1 开始，删除后补齐。每束可选整个保留窗内的模式。移除某束后，已有曲线会跟随保留的光束，引用已删除光束的选择需重新指定。
2. 首行时间固定为 0，必须有失谐和功率初值。后续行可只填一项。空白以灰色斜体预览本列插值，导出仍为空。提交小数时间后整行自动排序。同一束光的时刻必须互异。
3. 到达方式绑定目标值。默认线性。若需瞬间关泵，把目标功率设为 0，功率到达选“保持后跳变”。失谐列独立设置。每列最后一个值保持到所有束中最晚的节点。预览默认显示当前束，左轴实线是失谐，右轴虚线是功率。选组合可展开多选表，也可选全部。
4. 相位用圈输入，文件用 rad。固定相位沿用输入值，随机后锁定保留抽得的值直到重抽，每次运行随机在提交时重新抽取。要原样重放，保留实际初态和每束实际相位。查看旧结果不会重新抽取。

**显示与锁定。** 正失谐表示激光频率低于参照。显示参照可在该齿冷腔共振和等间隔参考网格之间切换，实际激光路径不变。改变器件时，默认锁定冷腔失谐，激光随谐振峰移动。已标定可改锁实际激光频率。未标定可改锁归一化网格频差。默认以 μ = 0 为统一参考，也可手选正线宽模式。只读局部 α 使用各自注入齿的线宽。

**交换节点。** “导出路径”写入所有光束，建议用 UTF-8 JSON 保存完整节点元数据。用 UTF-8 CSV 在表格中逐行编辑，保留表头、单位、编号和同束重复字段。按小数点记数。导入替换对话框中的路径草稿，应用后才带回工程。路径文件不含器件、初场和积分设置，复算请另存完整工程。

## 积分设置与采样

固定步长 RK4 设步长 h 和正整数 K。终点为 t 时，完整步数 n = floor(t/h)，末态在 nh。输出初始帧，再每 K 步取一帧，实际频率为 1/(Kh)，帧数为 1 + floor(n/K)。末尾不足一步的时间舍去。最后一次采样之后剩下的完整步仍参与积分。上述派生值只读。

例如 h = 0.1、K = 4、t = 1.05 时，十步走到 1.0，只记录 0、0.4、0.8。0.13 为淡红，错过整步。0.2 为淡蓝，落在整步但没有采样。0.4 为淡绿，两者都命中。悬停查看最近整步和样本。可吸附单行或当前光束的全部节点。发生冲突的行保留原时刻。吸附末节点可能改变计划终点。

未吸附时，各级导数直接读取路径，跨过节点不会拆步。阶跃在目标时刻取新值。短时变化可能漏测，需分别减小 h 验证积分、减小 K 验证观察窗。固定实际输入且后端相同时，仅改 K 应保持 RK4 的公共帧和末态。CPU 的 DOP853 按容差选步，在节点分段，用指定输出间隔读数。它没有固定整步对齐要求。

## 从噪声连续扫到孤子消失

源码启动载入[孤子形成与消失](../examples/soliton_sweep.json)。97 个模式，种子 5，默认只加载输入。按 F5 后连续积分 95200 步。

1. 看全程演化图。横轴为慢时间 T，顶端标出各判读窗的失谐 α。切换环内强度与频谱后仍保留当前帧。点击图中任意时刻可联动下方三图。色标在同一视图中全程固定。
2. 依次看主梳、不规则 MI、呼吸、单孤子和消失后的连续波。若检出稳定单孤子，计算后优先选中该窗。默认参考记录共 4761 帧，单孤子代表帧为第 3941 帧。末帧只剩泵附近的连续波，泵仍然开启。修改条件后，可能缺少某一阶段。查看判读依据和阶段 CSV，检查实际窗口、判据与读数。
3. 在编辑节点时比较驻留与反扫。初始值、整步网格和实际相位相同时，先用 K = 20，再试 K = 80。前者记录 4761 帧，后者只有 1191 帧。后者在呼吸等窗口显示未定，意味着样本不足。
4. 先另存工程，再导出结果 HDF5。工程保留节点，结果保留各帧的复场与实际运行条件。

### 已经捕获的孤子能否恢复

从[教材脚本](../examples/guide/scripts/sweeps.py)运行 `--case sweep-stability`。在单孤子代表帧分出同初值的对照和扰动组，保持失谐与输入功率，检查脉冲是否恢复。加 `--full` 覆盖三档幅度。

### 换一个初场能否再捕获

从起点加小扰动用 `--case sweep-initial --full`。从独立噪声开始用 `--case sweep-capture`，默认八个种子。保留未定结果，分别统计捕获单孤子和完整经过五个阶段的次数。操作、图和 CSV 见[脚本目录](../examples/guide/README_zh.md)。

## 在多个标签页比较方案

- 打开工程或选择单次示例会新建标签页，最多同时打开 10 页。
- 点击“复制页”（Ctrl+Shift+D）复制两侧草稿，修改副本，按 F5 提交。程序按提交次序一次运行一个任务。等待和计算期间源页的计算参数锁定。Shift+F5 在等待页撤回该项，在运行页请求停止。结果留在提交页。
- 用 Ctrl+W 关闭当前页。左侧模块可按标题折叠或拖动排序。按 F1 或点击右下角“离线教程”打开当前页的章节。源码版在“帮助”中还可重新构建教材。

## 选择色散与模式窗

1. 选“手动多项式”输入 D₂ 到 D₅。程序逐项计算 Dᵢₙₜ(μ) = Σ Dⱼ μʲ/j!，工程侧输入各阶 Dⱼ/(2π)，单位见输入框右侧。归一化侧输入 dⱼ = Dⱼ/κ，对应 qμ = 2Σ dⱼ μʲ/j!。未使用的项填零。
2. 选“导入 JSON”或“文件 → 导入 → 色散 JSON”，先看单位、参考频率、覆盖范围和当前窗口。仅导入色散，不替换器件的损耗、中心频率或 FSR。选择“积分色散”图区查看曲线，工程侧可选频谱同款横轴与 MHz、kHz 纵轴，归一化侧为 μ 和 qμ。先看图上方是“当前输入”还是某一帧的结果。
3. 文献页的“内置”只还原预设色散。切换来源后可留在原页探索，条件相同时，虚线标出同一组模号上的预设曲线。“编辑 → 恢复载入的参数与初态”恢复打开的文件。“示例 → 恢复文献预设”还原整套原始条件。
4. 普通 CPU 工程的居中窗口允许 1～32767 模，偶数提交时加一。GPU 只列出[已编译的窗口](cuda.md)，绑定模式数的案例不可更改。实际可用范围还受输入表、初态和内存限制。旧非对称模式表可保留或恢复原窗。
5. 101 模表缩到 97 模时只取 −48…48。完整表仍在，导出时默认保留原表，也能只导出当前窗口。若要求 129 模，左右各缺 14 个模式，须补充数据或缩窗。没有外推或插值。

### 区分四种交换文件

| 操作 | 文件 | 内容 |
|---|---|---|
| 另存项目与打开项目 | 工程 JSON | 精确复算快照，包含初始复场、求解配置和保存所需的完整表 |
| 导入与导出参数 | `*.parameters.json` | `pycme-parameters` v1。工程为 `physical` 与 `SI`，归一化为 `dimensionless` 与 `1`，后者使用 T、X、α 与 u |
| 导入与导出色散 | `*.dispersion.json` | `pycme-dispersion` v1。工程为 `physical`、`Hz`、`dint_hz`，归一化为 `dimensionless`、`1`、`dint_normalized` |
| 节点表中的导入路径与导出路径 | JSON 或 CSV | 全部光束、单位、锁定量与显式节点。JSON 使用 `pycme-pumps` v1 |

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
| 比较不同帧 | 默认 dB 参考为工程侧 1 光子、归一化侧模态强度 1。可改为线性刻度或设置每帧的 0 dB 参考。泵模参考和相对相位都取第一束输入光所驱动的腔内梳齿，另可选择最强线作强度参考。缩放不改变参考。 |
| 读相位差 | 点 **φ** 在原始复场相位和相对腔内泵模之间切换。读数用圈，乘 2π 得弧度。默认显示非零谱线的全部相位。要过滤弱线，可勾选门限并填 `-40` dB，相对最强线低于 −40 dB 的相位点会隐藏，恰好 −40 dB 的点仍在。 |
| 识别空缺 | 零振幅没有相位或有限 dB。泵模为零时，以它为参考的读数无定义。可切回固定参考和原始相位。极弱谱线的相位易受舍入影响。 |
| 观察变化 | 速度填非零整数，默认 20 帧/秒，输入 `-20` 倒放。**逐帧** 按顺序画出每一帧，绘制较慢时回放也变慢。**保持速度** 根据实际经过的时间选帧，可能跨过切点。**循环** 接回另一端。拖动、切页或导出会暂停。 |

一帧对应一个保存的复场样本。查看跳变时用 **逐帧** 或聚焦滑块后按左右键。**文件 → 导出 → 当前帧频谱 CSV** 保存所选帧和全部模式的读数，`phase_rad` 用弧度，零振幅留空。门限和显示参考不改文件。命令行 `run --csv` 导出的是积分末态。要保留完整采样轨迹和末态，用 **结果 HDF5**。

## 功率读数与分析用 η

打开多泵浦工程，保留快时间波形、腔内循环功率和波导输出功率。每张演化图有两组独立下拉框，左轴必选，右轴可选“无”。腔内、腔外各有总功率、去泵浦、泵浦齿和指定齿四项。指定齿用实际模号。输入光功率和失谐按光束编号选择，两边的编号可不同。相同单位可勾选“同刻度”。

- 横轴为时间时可左选功率、右选失谐。改用任意一束输入光的失谐作为横轴后，两侧都不再列失谐。瀑布图始终按时间。
- 反扫和驻留保留经过顺序。点曲线选近邻帧，在相同失谐的候选间前后切换，或展开“局部时间”定位。转折和跳变处只使用真实样本。曲线与其他图区共用帧号。
- 默认泵浦齿为全程中曾有正功率的注入齿，按模号去重。“动态泵浦齿”只统计当时仍有正输入的齿。最后一路关断时，该齿转入去泵浦类。同齿相消不算关闭。任意时刻总量等于两类之和，切换分类不重新积分。

| 选择 | 工程参数 | 独立归一化工程，尚未标定 |
|---|---|---|
| 快时间波形 | 默认横轴 θ/2π（圈），可改为 ps。默认纵轴为归一化强度，可改为包络强度或瞬时循环功率 W | 横轴 θ/2π，纵轴为归一化强度。只保留有效刻度 |
| 腔内 | 以 μs 为横轴，显示往返平均功率 W。除以 FSR（Hz）可还原能量 J | 以 T 为横轴，显示归一化平均强度 |
| 波导 | 直通端的平均输出功率 mW，按各模参考频率换算 | 归一化输出功率 `X_out`，须填 η。单泵开启时除以 X 得相对光子流 |

快时间横轴覆盖 −0.5 至 +0.5 圈，零点在中间。每圈只取一次端点，跨边界的同一脉冲仍算一个峰区。g₀ 或参考齿线宽为零时，归一化无定义。

用 **＋ 添加图区** 与 **−** 调整为 1 至 3 图。可以在两图中放同一波形，分别缩放。右上角 **复位** 只恢复该图的范围。实际器件和独立归一化工程各自记住图种、顺序和选项。给后者补充参考尺度仍沿用其布局。**设置 → 显示悬停说明** 默认开启，停留在坐标轴、参数或选项上可查看含义。首次载入旧布局时，频谱保留原横轴并采用固定参考 dB 与原始相位。若习惯线性显示，重新选择一次即可。

**外耦合占比。** 在未标定的单泵工程中，选“归一化输出功率”。固定复驱动和腔内场，若各模线宽相同，把 η 从 0.25 改成 0.5，去泵浦读数变为原来的四倍。总量还包含残余泵的干涉。改变分析用 η 只会重算读数。即使关泵，`X_out` 仍能显示泄漏。要研究固定入射瓦数下更换器件耦合，需要重新求解。

未标定的 η 需满足 0 < η ≤ 1，可留空。工程 JSON 用 `postprocess.eta`，HDF5 用 `postprocess_eta`。Python 用 `p.with_analysis_eta(0.5)` 建立副本。机器调用可在 `Simulation` 的 `outputs` 选 `through_total` 等曲线，单位查 `result.units`。

## 用配置做一次仿真

以下命令从源码根目录运行，使用已激活的项目环境。第一条验证输入，第二条请求五阶段判读，第三条保留采样轨迹并把积分末态频谱另存为 CSV。文件名必须尚未占用。

```powershell
python -m pycme validate examples/multi_pump.json
python -m pycme run examples/soliton_sweep.json --outputs stage_metrics
python -m pycme run examples/multi_pump.json --output multi.h5 --csv final.csv
```

将下面代码存到根目录运行。它只在内存中修改第二束光的功率。注意文件和 Python 列表从下标 0 开始，`pump` 参数从 1 开始。

```python
from pycme import Simulation

sim = Simulation.load("examples/multi_pump.json")
sim.config["pumps"][1]["nodes"][0]["power"] = 0.1
sim.config["sample_every"] = 10
sim.project()
result = sim.run(outputs=[
    "cavity_total", "cavity_pump", "cavity_comb",
    {"quantity": "through_mode", "mode": 2, "name": "line"},
    {"quantity": "input_power", "pump": 2, "name": "source"},
    {"quantity": "detuning", "pump": 3, "name": "offset"},
    "final_spectrum",
])
if result.status != "completed":
    raise RuntimeError(result.message)
print(result.summary["steps"], result.summary["samples"])
print(result.curves["time"][-1], result.final_state.time, result.units["time"])
print(result.curves["source"][0], result.units["source"])
print(result.metrics["final_spectrum"])
continued = Simulation(result.hold(duration=1.)).run()
print(continued.status, continued.final_state.time)
```

预期 2407 步、241 帧，末帧 12 T，末态 12.035 T，第二束光初值 0.1 X。最后一行在固定控制量下从末态继续 1 T。每束光保留已累积相位，异频泵可能继续拍频。若要从中间帧开始，请按[第 18 章](../examples/guide/chapters/18.md)用完整轨迹和 `result.project.hold(...)`，传入从 0 计数的帧下标与内部秒数。

若直接用 `r = p.run()` 运行 `Project`，可以用 `actual = p.for_result(r)` 取得这一次的实际工程。选了“每次运行随机”的输入光也会保留本次抽到的相位，`actual.run()` 可以按原相位复算。再次调用 `p.run()` 才会重新抽取。停扫、分析和保存结果时可以直接传原工程与这条轨迹，其他输入必须仍与运行时一致。

| 所需内容 | 配置或调用 | 返回处 |
|---|---|---|
| 默认 | `Simulation(config).run()` 或 `Simulation.load(path).run()` | `RunResult` 的 `status`、`message`、`summary`、`initial_conditions`、`pump_phases`、`final_state`、`units`。不自动写文件 |
| 观测量 | `cavity_` 或 `through_` 加 `total`、`comb`、`pump`、`mode`，另有 `input_power`、`detuning` | `curves` 以 `time` 共用采样轴。每条曲线名须不同。单齿默认 μ = 0，输入光默认第 1 束 |
| 指标 | `final_spectrum`、`stage_metrics` | `metrics`。前者按模号顺序给模方。后者用于符合五阶段条件的轨迹 |
| 原始采样复场 | `outputs=["trajectory"]` | `trajectory.time`、`trajectory.amplitudes` 保持求解器内部单位。`record()` 或 `to_json()` 按工程表示换算并拆开实虚部，`include_trajectory=False` 可略去历史 |
| 保存文件 | `output="run.h5"`、`csv="final.csv"` | `artifacts`。只请求文件时无须把完整历史再传回调用方 |

单次调用可额外在配置顶层设 `backend`（`cpu` 或 `cuda`）、`outputs` 和 `dynamic_pumps`（布尔值）。方法参数优先，CLI 可用 `--backend`、`--outputs`。修改配置后用 `project()` 检查，运行时会再次验证并确定随机相位。Python 可传 `cancelled` 回调请求停止。先检查状态，完整成功才计作有效试验。命令行 `validate`、`run` 向标准输出写一份 JSON，诊断写标准错误，退出码 0 表示成功，1 为未完成，2 为输入或调用错误。

**按编号选显卡。** 顶层设 `"backend": "cuda"` 时，可选填非负整数 `"device": 1`。这里的 1 指第二张可见的卡。先用 `python -m pycme cuda-info --list` 核对可见顺序，用 `python -m pycme cuda-info --device 1` 检查所选设备和已编译的内核。未指定时 CUDA 使用设备 0。命令行的 `--backend cuda --device 1` 与 Python 的 `simulation.run(backend="cuda", device=1)` 均能覆盖配置。给 CPU 显式传入设备号会报错。设备号是运行选项，仿真的物理输入保持不变。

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
from pycme import CME, Node, Project, Pump, Simulation

model = CME.from_csv("modes.csv", omega0=1000, d1=10, g0=0.1)
pump = Pump((Node(0., detuning=0.4, power=1e-33),
             Node(0.5, detuning=1.), Node(1., detuning=1.)))
project = Project(model, [0, 0.2j, 1, 0.1, 0], pumps=[pump],
                  method="RK4", step=0.01, sample_every=25)
project.save("five.json")
result = Simulation(project).run(outputs=["trajectory"], output="five.h5")
print(result.status, result.trajectory.amplitudes.shape)  # completed (5, 5)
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

当前节点工程 JSON 为第 5 版。`model_si` 描述器件，`initial` 记录初始复场和所用的噪声规则，`pumps` 保存完整控制路径，`units` 标注节点单位。实际器件使用 s、rad/s、W，归一化工程使用 T、α、X。相位为 rad。`solver` 的 RK4 步长随时间坐标换算，顶层 `sample_every` 是正整数。DOP853 使用 `output_interval`。

单次结果 HDF5 第 4 版保存 `project_json`、`initial`、`mu`、`time`、`amplitudes`（样本 × 模式）、`pump_detuning` 和 `pump_power`（光束 × 样本），另存 `final_field`、`final_time`、`final_phase`。请读每个数据集的单位。波形为 complex128。未标定的原始场以内部尺度保存，可用 `pycme.normalized.scales` 的第二项换算为 u。

根属性 `backend` 区分 CPU 与 CUDA。CPU 环境可读取 GPU 的结果。先检查 `status`，失败或取消时只分析实际保存的时间段。使用新文件名，已有结果文件、与轨迹不匹配的输入会被拒绝。仅靠 CSV 无法还原整段复场。

1.1.0 的 CUDA 结果记录所选设备编号 `device_index`、型号 `device`、架构 `compute`、驱动接口版本 `cuda_driver`、Python 绑定版本 `cuda_bindings` 和内核摘要 `kernel`。旧版结果仍能读取，原有 `cupy`、`cuda_runtime` 保持不变。没有记录设备编号的旧文件不会凭空补入编号。

## 从文献预设复算

在桌面版“示例”菜单中选择 E01。先运行“小信号增益”比较 ±8 模场幅的对数斜率，再运行“小噪声起振”查看主梳间距。在对应页按 F1 可打开[随程序提供的离线实验手册](../examples/guide/chapters/cases/E01.md)。手册中的滑块只改变解析预测。

保存项目时可选字段 `preset` 标识原始预设与版本，如 `E01-noise-v1`。它只提供参考来源，计算以项目中的实际 SI 参数与初始数组为准。旧版无标识项目沿用载入时的条件作比较。HDF5 中的项目 JSON 保留该标识，带标识项目导出的频谱 CSV 中也有 `preset` 列。CUDA 结果还会在末尾加上 `backend` 和 `device` 两列。请按列名读取。编辑后的输入通过“另存项目”保存，频谱和 HDF5 对应已经运行的结果。重新载入修改过的预设会列出变化项，可用“恢复文献预设”返回原始条件。

### 从带跳变的工程重建一帧

[E06](../examples/guide/chapters/cases/E06-lab.md) 的干预组和 [E07](../examples/guide/chapters/cases/E07-lab.md) 用时间节点保存切换。选择“示例 → E07 → 1 FSR · 裸泵模参照”，按 F5 后查看 0.105 µs。切换时只有一个样本，读数使用目标节点的参数。按 Ctrl+Shift+D 复制，在副本中把该时刻改为 0.120 µs 再比较。另存整个工程可保留频移、锁定量和节点。

### E03 与 E04 的脚本

在项目环境中从根目录执行下列命令。第一条用两个种子演示固定功率统计。第二条复制同一制备末场，在四个工作点独立保持。每条命令生成 CSV、SVG，第二条另存四点末帧复场。默认是 CPU，配好 CUDA 后可加 `--backend cuda`。

```powershell
python examples/guide/scripts/sweeps.py --case E03-study --count 2 --out results/e03
python examples/guide/scripts/sweeps.py --case E04-study --out results/e04
```

复算时保留配置、种子、噪声分布、实际初相位、设备和版本信息。每种精度设置单独统计。比较单个类别之前，先读峰区数、测量窗口和未定理由。
