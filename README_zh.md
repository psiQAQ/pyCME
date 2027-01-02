# pyCME

[English](README.md) · [中文官网](https://notes.psiqaq.cn/pyCME/zh/) · [下载 Windows 版](https://github.com/psiQAQ/pyCME/releases/latest) · [交互教材](https://notes.psiqaq.cn/pyCME/guide/zh/) · [版本记录](CHANGELOG.md)

**Windows 源码启动** · 在仓库根目录双击 [start-pyCME.cmd](start-pyCME.cmd)，按序号选择语言和计算后端。连续按两次回车即可用英文界面和中央处理器（central processing unit，CPU）后端加载[孤子形成与消失](examples/soliton_sweep.json)的工程参数。按 **F5** 才开始计算。[首次配置](#从源码安装和启动)

**从第一对边带的增长，到微腔里出现局域脉冲，跟踪 Kerr 光频梳的形成过程。** 拖动桌面程序的时间轴查看同一帧的脉冲和频谱。要在后台改变输入、比较轨迹或请 Agent 复算，可从[单次调用](examples/guide/scripts/single.py)、[脚本索引](examples/guide/script-index.json)和[离线教材](examples/guide/README_zh.md)开始。

## 从连续光到微腔孤子

激光耦合进微腔后，沿腔反复循环。光强通过 Kerr 效应改变折射率。当[四波混频](#读懂扫频图 "两个泵浦光子可转换成一对边带光子。")提供的增益足以克服损耗时，泵浦两侧的[边带](#读懂扫频图 "出现在泵浦频率两侧的谱线。")开始增长，继而可能形成一组等间隔的光谱线。频域里的光梳与时域里的波形来自同一个复场。合适的条件下，驱动补偿损耗，色散和非线性共同维持局域脉冲，形成耗散 Kerr 孤子。

微腔光梳可用于相干光通信、频率合成、精密测量和光谱学。相关原理与实验见 [Kippenberg 等的综述，Science，2018](https://doi.org/10.1126/science.aan8083)。

## pyCME 能做什么

pyCME 求解单模式族、单束或多束泵浦的经典 Kerr 耦合模方程（coupled-mode equations，CME）。Python、命令行和双语 Qt 桌面程序共用工程格式与 CPU 双精度参考求解器。既可输入器件参数与实测模式表，也能用无量纲参数建模。

- 在 CPU 上对照直接求和、去混叠快速傅里叶变换（fast Fourier transform，FFT）和分离泵浦模的 FFT。积分可选定步长四阶龙格–库塔法（fourth-order Runge–Kutta method，RK4）或自适应 Dormand–Prince 8(5,3) 方法（DOP853）。
- 在同一张节点表中为每束光分别编辑[失谐](#读懂扫频图 "冷腔谐振频率减去激光频率。")和功率，可反扫、驻留或跳变。多束光可注入同齿或异齿，初相位各自可调。
- 每份配置运行一次。可用 NVIDIA 统一计算设备架构（Compute Unified Device Architecture，CUDA）加速，按需返回曲线、原始复场或五阶段判读。多次计算由[教材脚本](examples/guide/scripts)组织，支持导出 Python 源码、读数表和本机复算图。

## 界面与演化动画

[在线回放全部 4,761 帧](https://notes.psiqaq.cn/pyCME/zh/#sweep)，或在桌面默认工程中按 **F5**。本例用 97 个模式、种子 5，积分 95,200 步，每 20 步保存一帧，另保留初始场。

![默认扫频第 3,941 帧。全程演化图、频谱、快时间波形与功率曲线定位到同一时刻。](docs/assets/desktop-zh.png)

**先看第 3,941 帧。** 演化图中的亮线表示脉冲在环上保持相同的位置。回到第 3,141 帧附近，观察[呼吸孤子](#读懂扫频图 "峰值或形状周期性变化的局域脉冲。")的峰值怎样起伏。再跳到第 4,761 帧，泵浦仍在，脉冲和边带却已消失。

![一次扫频中先后出现主梳、调制不稳定、呼吸孤子、稳定单孤子，最后孤子消失。](docs/assets/sweep-zh.svg)

每列的绿色曲线是一圈内的快时间强度，蓝色谱线以全程最强模功率为共同参考。下方橙色曲线给出归一化平均强度。可在[教材第 18 章](https://notes.psiqaq.cn/pyCME/guide/zh/#fig-solitonPath)检查每个阶段的判据。另一个[固定功率案例](docs/fixed-power.md)用来研究停扫后腔场如何继续演化。

[读懂扫频图](#读懂扫频图)列出了图中常用术语。在[官网](https://notes.psiqaq.cn/pyCME/zh/#sweep)和在线教材中，把鼠标悬停在带点线的词上、用键盘聚焦或用手指点按，即可查看解释。按 Esc 关闭。

## 下载

从 [GitHub 正式版](https://github.com/psiQAQ/pyCME/releases/tag/v1.1.0)下载 [pyCME 1.1.0 Windows x64 便携包](https://github.com/psiQAQ/pyCME/releases/download/v1.1.0/pyCME-1.1.0-windows-x64.zip)和[校验文件](https://github.com/psiQAQ/pyCME/releases/download/v1.1.0/pyCME-1.1.0-windows-x64.zip.sha256)。程序未签名，已包含 Qt。请阅读[第三方组件条款](tools/windows-components.txt)。仅查看或重新构建组件时需要 [Qt 对应源码](https://github.com/psiQAQ/pyCME/releases/download/v1.1.0/pyCME-1.1.0-qt-sources.zip)。

**两种计算后端共用一个 ZIP。** 下载大小为 102.56 MiB（mebibyte，1 MiB 为 1,048,576 字节），首次启动默认使用 CPU。如需使用图形处理器（graphics processing unit，GPU），请在 **仿真 → 计算后端** 选择 **GPU · CUDA**，按可见编号选卡，首次选中 0。[核对驱动、内核和 15 档模式窗](docs/cuda.md)。

| GeForce 系列 | 计算能力 | Windows 源码实测 | 1.1.0 最终程序包 |
|---|---|---|---|
| RTX 20 | 7.5 | RTX 2060 通过（Windows 10） | RTX 2060 通过 |
| RTX 30 | 8.6 | 内核已编译，尚未实卡测试 | 待有实卡后补测 |
| RTX 40 | 8.9 | RTX 4070 Ti SUPER 通过（Windows 11） | RTX 4070 Ti SUPER 通过 |
| RTX 50 | 12.0 | RTX 5090 通过（Windows Server 2022） | 未在 RTX 5090 上测试 |

同一份 ZIP 已通过 [GitHub Actions 自动检查](https://github.com/psiQAQ/pyCME/actions/runs/53274040519)及表中两张显卡的验收。实测仅覆盖表中列出的型号。需要旧版 CPU、GPU 分包时，可前往 [1.0.0 下载页](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0)。

在下载目录打开 PowerShell，按实际文件名核对 256 位安全散列算法（256-bit Secure Hash Algorithm，SHA-256）的校验值。

```powershell
$zip = 'pyCME-1.1.0-windows-x64.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw).Trim() -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Checksum mismatch' }
```

## 快速开始

桌面程序启动时只加载工程参数。

1. 将整个 ZIP 解压到新目录，保留 `pyCME.exe` 和 `_internal` 的相对位置。启动 `pyCME\pyCME.exe`。英文界面可在 **Settings → Language → 简体中文** 切换语言。
2. 按 **F5** 运行默认扫频，应得到 95,200 步、4,761 帧。先选 **单孤子**，再点 **末帧**，观察脉冲消失。
3. 如需快速验证，选择 **示例 → 七模短时验证**，按 **F5**。完成后应有 81 帧。点时间轴左边的 **回到起点** 再播放，观察频谱、快时间波形和慢时间游标如何一起变化。
4. 选择 **示例 → 固定功率扫频**。在 CPU 上保留预设运行，对比第 241 帧和第 641 帧的脉冲形态与频谱，观察停扫后腔场如何继续演化。
5. 选 **文件 → 导出 → 当前帧频谱 CSV** 或 **结果 HDF5**，前者用逗号分隔值（comma-separated values，CSV）保存当前帧读数，后者用分层数据格式第 5 版（Hierarchical Data Format version 5，HDF5）保存整段复场。按 **Ctrl+Shift+S** 另存当前工程输入。在程序目录外选择新文件名。

按 **F1** 打开相应语言的离线教材。随包教材和[在线版](https://notes.psiqaq.cn/pyCME/guide/zh/)都支持悬停、键盘聚焦或轻触带点线的术语查看解释。也可[从源码构建教材](examples/guide/README_zh.md)。启动问题见 [Windows 使用说明](docs/windows.md)。准备导入自己的数据时，参阅[工程、扫频与采样](docs/projects.md)。

## 从源码安装和启动

准备 Git、[uv](https://docs.astral.sh/uv/) 和 Python 3.12。在 PowerShell 中执行下列命令。运行、测试和构建 pyCME 都无需递归下载参考子模块。

```powershell
git clone https://github.com/psiQAQ/pyCME.git
Set-Location pyCME
uv sync --locked --inexact --python 3.12
uv run --no-sync python -m pycme --lang zh-CN validate examples/seven_modes.json
uv run --no-sync python -m pycme run examples/seven_modes.json --output seven.h5 --csv last.csv
```

成功的短程计算会返回 `completed` 和 81 个采样点。程序保护已有结果，重复运行时请改用新路径。`--inexact` 会保留项目中已安装的其他可选组。

**桌面程序**

首次使用先配置图形界面，以后只需运行第二条命令。

```powershell
uv sync --locked --inexact --python 3.12 --extra gui
.\start-pyCME.cmd
```

启动脚本使用仓库的 `.venv`。已激活项目环境时，运行 `python pycme_app.py` 可进入同一菜单。第一步选 **1** 英文或 **2** 简体中文，第二步选 **1** CPU 或 **2** NVIDIA GPU。选择 GPU 后按菜单序号选卡，**1** 对应可见设备 **0**，**2** 对应设备 **1**。任一步输入 **0** 退出。

[默认实验](examples/guide/chapters/18.md)从噪声开始，连续观察主梳、调制不稳定后的不规则起伏、呼吸孤子、稳定单孤子和孤子消失。计算完成后，点阶段名或全程演化图，频谱、快时间波形与功率图会一起切换。先看第 3941 帧的单孤子，再点 **末帧**，对照第 4761 帧。按 **F1** 可回到教材对应小节。

在 **示例** 中可打开七模、固定功率、多泵浦和 E01–E12 单次案例，按 **Ctrl+O** 打开自己的工程。要区分形成后的恢复与从头捕获，按[教材复算说明](examples/guide/README_zh.md)运行 `sweep-stability`、`sweep-initial` 和 `sweep-capture`。

CPU 和 GPU 偏好分别保存在 `build/source/`。默认从 `.venv/cme-device/` 加载与设备匹配的[内核](docs/cuda.md#从源码运行)。环境变量 `PYCME_CUDA_IMAGE` 可指定其他目录或单个可信的 `.cubin` 文件。检查失败会返回菜单。要直接启动，请用 `uv run --no-sync python -m pycme --lang zh-CN gui`。

要生成离线教材或运行桌面测试，还需准备 Node.js 24。第一条命令会按锁文件重装本地教材构建依赖。详见[教材源码说明](examples/guide/README_zh.md)。

```powershell
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
npm.cmd --prefix tools/guide run build
uv run --no-sync python -m pytest -q -W error
```

**可选 GPU**　在 Windows x64 的 Visual Studio 开发者终端中，使用 Microsoft Visual C++（MSVC）14.39、兼容驱动和 CUDA Toolkit 12.8.1。12.3 也可从源码编译前三种架构。将 `CUDA_PATH` 指向相应工具包，每次选用全新的内核目录。

```powershell
uv sync --locked --inexact --python 3.12 --extra gui --extra gpu
if ($env:CUDA_PATH_V12_8) { $env:CUDA_PATH = $env:CUDA_PATH_V12_8 }
.\.venv\Scripts\python.exe -I -B tools\build_cuda.py .venv\cme-device
uv run --no-sync python -m pycme cuda-info --list
uv run --no-sync python -m pycme cuda-info --device 0
uv run --no-sync python -m pycme run examples/seven_modes.json --backend cuda --device 0 --output seven-gpu.h5
```

先核对显卡名称，再将两处 `--device 0` 改成所需编号。Python 接口使用 `simulation.run(backend="cuda", device=0)`。选择的设备不可用时会报错。切回 CPU 时去掉 `device`。E02 的 101 模 RK4 可用两种后端，DOP853 与直接求和请用 CPU。[设备自检和误差判读](docs/cuda.md)。

**在后台运行一次**

在仓库根目录执行 `python -m pycme run examples/multi_pump.json` 可获得一份 JavaScript 对象表示法（JavaScript Object Notation，JSON）记录，默认包含摘要、实际初值和末态。也可以用对象调整参数，只取需要的曲线。

```python
from pycme import Simulation

simulation = Simulation.load("examples/multi_pump.json")
simulation.config["sample_every"] = 10
result = simulation.run(outputs=[
    {"quantity": "input_power", "pump": 3},
    {"quantity": "through_mode", "mode": 2},
])
if result.status != "completed":
    raise RuntimeError(result.message)
print(result.summary["steps"], result.summary["samples"])
print(result.curves["time"][-1], result.final_state.time)
```

这个例子走 2407 步，保存 241 帧。末帧在 12 T，积分末态在 12.035 T。见[节点与结果字段](docs/projects.md)。

## 界面操作

桌面程序最多打开 10 个工程或案例页。每页各自保留输入、计算结果和时间轴位置。点击左侧模块标题可以折叠，拖动标题可调整顺序。

| 任务 | 入口与操作 |
|---|---|
| 建模与读取 | **文件** 可打开工程 JSON 和单次结果 HDF5。从 **文件 → 导入** 选择四列实测模式表 CSV 新建设备，或分别交换[参数与色散 JSON](docs/projects.md)。**编辑** 可恢复载入的参数与初态。 |
| 切换参数体系 | 首次从 **工程参数** 进入 **归一化参数** 时，按每个功率节点的泵频把 W 转为 X。之后可继续使用已有参数或重新转换，两侧分别保存。 |
| 检查色散 | 可选 **手动多项式**（D₂～D₅）、导入 JSON，文献案例另有内置曲线。选择 **积分色散** 图即可预览修改。把 101 模表缩到 97 模时只用 μ = −48…48，表的外侧数据仍保留。 |
| 运行与比较 | **F5** 将任务加入全程序共用的队列，**Shift+F5** 撤回排队任务或请求取消运行。提交后锁定计算输入，按 **Ctrl+Shift+D** 可复制标签页继续调参。修改后本页会标明上次结果的来源。 |
| 自选图表 | 用 **＋ 添加图区** 和 **−** 保留 1 到 3 个图区，各自下拉选择内容。滚轮缩放，拖动平移，右上角 **复位** 只恢复这一幅图。 |
| 读谱与回放 | **腔内频谱** 默认左轴为固定参考的分贝值（decibel，dB），右轴为原始相位（圈）。**φ** 可选相对泵模相位及门限。快时间横轴用 θ/2π，已标定时可切换到皮秒（picosecond，ps）。回放初始为 20 帧/秒，输入负整数倒放。[读图与回放](docs/projects.md#读谱与回放)解释如何逐帧查看切点。 |
| 设置输入光 | 点 **编辑节点**，逐束调模式、相位、功率和失谐。在 **积分设置与采样** 中改步长与 K。淡红表示没落在整步，淡蓝表示只落在整步，淡绿表示落在样本。 |
| 对比功率 | **演化曲线** 的两轴可分别选择腔内、腔外、指定齿或输入光的量。时间轴下可叠加失谐，也可改用指定光束的失谐作横轴。[查看选帧与单位](docs/projects.md#功率读数与分析用-η)。 |
| 分析结果 | 从已保存的复场测量周期、分带相位、漂移和效率。用 [E09–E12 脚本](docs/dynamics.md)复算对照。 |
| 设置与帮助 | **设置** 记住语言、悬停说明、图表布局和两套新建工程默认值。按 **F1** 或点右下角按钮进入对应章节。**帮助** 提供源码版教材构建、版本和手动更新检查。不自动更新，不发送遥测。 |

## 文献实验

各案例均链接到推导、操作步骤和现有证据。验证范围只覆盖表中注明的观测量与操作协议。

| 案例 | 研究问题 | 验证程度与限制 |
|---|---|---|
| [E01 · 边带增益](https://notes.psiqaq.cn/pyCME/guide/zh/#E01) | 哪一对边带最先增长？ | 小信号定量核对。预制 ±8 模对的场幅增长率约为每单位归一化时间 0.193985。 |
| [E02 · 能量台阶](examples/guide/chapters/cases/E02.md) | 台阶与波形变化怎样对应？ | CPU DOP853、种子 42，第 721 至 769 帧的半高峰区从 7 变到 4。读数随步长和模式窗变化。 |
| [E03 · 捕获统计](examples/guide/chapters/cases/E03.md) | 不同微扰能得到同一峰数吗？ | 当前 GPU 八条的末帧有 4、5 或 7 个峰区。小样本只演示计数，未证明捕获概率或逐条收敛。 |
| [E04 · 工作区间](examples/guide/chapters/cases/E04.md) | 同一初场在改变泵浦后如何演化？ | 四个代表点对照末态、梳谱与能量变化。历史 17 × 17 网格另列。 |
| [E05 · 脉宽标度](https://notes.psiqaq.cn/pyCME/guide/zh/#E05) | 预制单脉冲的宽度如何随失谐变化？ | 六个工作点定量对照。红失谐增大时脉宽减小。该协议无法测量从噪声起算的捕获概率。 |

### 暗脉冲实验

以下三组实验可在便携版和源码版的 **示例** 菜单打开。按 **F1** 查看配套交互图。源码版需先[构建教材](examples/guide/README_zh.md)。

| 案例 | 操作 | 证据 |
|---|---|---|
| [E06 · 前沿锁定](examples/guide/chapters/cases/E06.md) | [改变初宽，干预呼吸](examples/guide/chapters/cases/E06-lab.md) | 连续波根一致。按印刷方程复算有差异。单列快时间图轴对照，可得到图 S11 的五种演化。 |
| [E07 · 局域频移](examples/guide/chapters/cases/E07.md) | [编辑分段表，对比一倍和两倍自由光谱范围（free spectral range，FSR）](examples/guide/chapters/cases/E07-lab.md) | 核查首段增益和最终间隔。仅用给定的频移表示另一模族的影响。 |
| [E08 · 泵浦转换](examples/guide/chapters/cases/E08.md) | [比较腔内份额与直通端外效率](examples/guide/chapters/cases/E08-lab.md) | 两种指标的亮暗排序反转。暗组外效率约 50.3%，图 2 为 48.9%。 |

### 动力学与效率实验

从 **示例 → E09** 打开 Yu 的论文归一化预设。按 **F5** 运行，再打开 **分析 → 时间动力学**。[复算指南](docs/dynamics.md)介绍 23 个预设、15 套研究，以及桌面、Python 和命令行三种操作方式。

| 案例 | 操作 | 核对重点 |
|---|---|---|
| [E09 · 呼吸孤子](examples/guide/chapters/cases/E09.md) | [改变失谐，对照不同谱带](examples/guide/chapters/cases/E09-lab.md) | 周期 1.3386 按 Yu 原文精度取 1.34。改从器件量换算得到 1.3330。 |
| [E10 · 图灵选态](examples/guide/chapters/cases/E10.md) | [同一微扰下有无 ±8 预制的配对实验](examples/guide/chapters/cases/E10-lab.md) | ±10 模增长最快。预制组 64 条均形成八周期。自由组 45 条未定，仍计入分母。 |
| [E11 · 泵模频移](examples/guide/chapters/cases/E11.md) | [移动受泵共振，检查功率收支](examples/guide/chapters/cases/E11-lab.md) | 理想 B 点的外转换效率约 80.7%。同一初态关闭频移后接近零。 |
| [E12 · 色散波](examples/guide/chapters/cases/E12.md) | [改变三阶色散符号](examples/guide/chapters/cases/E12-lab.md) | 远端峰在 −405 与 +405 之间翻转，漂移反向。另用 Herr 扫频做趋势对照。 |

## 读懂扫频图

| 图中术语 | 怎样读图 |
|---|---|
| 泵浦与边带 | 激光直接驱动泵浦模。四波混频可将两个泵浦光子转换成另外两个模式上的光子。先找泵浦两侧最早出现的一对谱线。 |
| 归一化失谐 α | 冷腔谐振频率减去激光频率，再除以参考半线宽。正值表示激光在谐振峰的红侧。 |
| 快时间与慢时间 | 快时间图展示一圈内的波形。沿慢时间轴移动，观察它经过许多圈之后怎样变化。 |
| 主梳和调制不稳定性（modulation instability，MI） | 主梳的谱线可以间隔多个腔模。调制不稳定性会放大微小扰动，仅凭不规则起伏还不能认定混沌。 |
| 呼吸孤子与稳定单孤子 | 呼吸孤子的形状或峰值反复起伏。判断单脉冲能否稳定维持，要在观察窗内比较形状、峰值与半高全宽（full width at half maximum，FWHM）。 |
| 去泵功率 | 排除直接注入的模式后，求其余模式的功率之和。观察孤子消失时这条曲线怎样趋近于零。 |

## 理论与教程

以单束光注入中心模为例，在跟随泵浦频率和参考模式间隔旋转的坐标系中，模态振幅满足

$$
\frac{da_\mu}{dt}=-\left(\frac{\kappa_\mu}{2}+i\Delta_\mu\right)a_\mu
+i g_0\sum_{j-k+l=\mu}a_j a_k^* a_l
+\delta_{\mu0}\sqrt{\frac{\kappa_{\mathrm{ex},0}P_{\mathrm{in}}}{\hbar\omega_p}}e^{i\phi}.
$$

其中 $|a_\mu|^2$ 是模态光子数，$\Delta_0=\omega_0-\omega_p$ 在红失谐时取正。[模型与单位](docs/theory.md)给出公式约定。[源码版教材](examples/guide/README_zh.md)从一张光谱讲起，在 32 章中穿插 12 个实验，另有卷首与 10 个附录。按[详目](examples/guide/chapters/preface.md)可从测量、方程推导或文献复核进入。第 9–10 章从逐圈传播推到 Lugiato–Lefever 方程，再投影回腔模。第 15–16、24、31 章检查 FFT 补零、步长和模式窗收敛性。

构建后，复制教材中的示例编号，在“示例 → 查找教材示例…”打开输入。例如 `E05-x10d10-v1` 可用来检查单脉冲的宽度。按 **F1** 返回对应条件和读数。附录 J 和图注列出论文原图各自的来源与许可。

## 仓库结构

```mermaid
flowchart LR
    root["pyCME"] --> py["pycme/ · 模型、求解器、桌面与命令行"]
    root --> native["native/ · CUDA 核"]
    root --> examples["examples/ · 工程示例"]
    examples --> book["guide/ · 教材、实验和教学数据"]
    root --> docs["docs/ · 技术文档和图示"]
    root --> site["site/ · 双语静态网站"]
    root --> tools["tools/ · 构建和打包"]
    root --> qa["tests/ 和 benchmarks/ · 测试与基准"]
    root --> ci[".github/workflows/ · 验证与 Pages"]
    root --> refs[".submodules/ · 可选参考仓库"]
```

## 使用边界

模型假定单一受泵模式族和经典 Kerr 响应，未包含热反馈、拉曼响应、模族间动态耦合与连续量子噪声注入。单峰本身不能证明孤子稳定。作出判断前，请核对测量定义、制备过程、观察时间、积分步长和模式窗口。

[E02 的 101 模对照](docs/cuda.md#e02)使用从中心向外生成微扰的 32 个种子。CPU 和 GPU 运行 RK4 后，末帧均为 1 个半高峰区，**但没有一条轨迹通过全程复场 $10^{-6}$ 的检查**。可用短程受控对照检验算法。对于敏感轨迹，还应报告目标观测量及它在多次试验中的变化。实测配置以外的 GPU 硬件尚未验收。

## 许可证与参考文献

pyCME 源码采用[麻省理工学院许可（Massachusetts Institute of Technology License，MIT 许可证）](LICENSE)。教材中的[论文原图](examples/guide/references/papers.json)沿用[知识共享署名 4.0（Creative Commons Attribution 4.0，CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/) 许可，图下注明出处、作者和处理方式。随包第三方组件沿用各自许可。参阅 [Windows 分发说明](docs/windows.md)和[版本记录](CHANGELOG.md)。引用一次模拟时，请记录软件版本与提交、工程或预设、初始复场或复算清单、后端与设备、观测量及时间窗口。

- [Chembo 与 Yu，2010](https://doi.org/10.1103/PhysRevA.82.033801)　Kerr 光频梳的模态展开。
- [Herr 等，2014](https://doi.org/10.1038/nphoton.2013.343)　光学微腔中的时间孤子。
- [Coen 与 Erkintalo，2013](https://doi.org/10.1364/OL.38.001790)　标度规律。更多资料见[共用书目](examples/guide/references/bibliography.json)。
