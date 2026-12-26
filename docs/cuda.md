# 用 GPU 计算和复算

[English](en/cuda.md) · **简体中文**

许多种子共用一套积分步序时，可以并排推进各自的场。一次长扫频中，每一步都依赖上一步的结果，因此一条轨迹能利用的并行度较低。先用同一批任务测量墙钟时间，单条延迟和整批吞吐量分别比较。

## 从哪里开始

使用 [Windows 便携版](windows.md)时，解压 `-gpu.zip`，启动后确认“仿真 → 计算后端”为“GPU · CUDA”。选择“示例 → 七模短时验证”，点“运行仿真”，应有 81 个样本。点“示例 → E03 多种子统计”，先用快速教学的两个种子。程序只会在你选择新目录并启动后积分。批次窗口可单独选择后端。

当前的设备核面向计算能力 8.9 的 NVIDIA 设备 0。此前在 Windows 11 x64、RTX 4070 Ti SUPER、驱动 572.83 上做过实测。没有验证其他设备或最低驱动版本。可选包包含 CuPy 和设备核，显卡驱动由运行机器提供。宿主装有 CUDA Toolkit，移除搜索路径的隔离测试不能代替在没有 Toolkit 的另一台显卡机器上验收。下文实测记录只适用于所列环境，不代表 v0.1.0 发布候选包已通过分发验收。

| 要运行的内容 | 选择 |
|---|---|
| 七模验证、固定功率扫频、E01、E03、E04、E05 | CPU 或 GPU。保持相同初场、窗口、步长和输出时刻 |
| E02、直接求和、DOP853、非居中窗口 | CPU |
| 保存多条完整轨迹或分层归档 | CPU 批次，主动选择保存方式 |
| 已有 HDF5 的读取和物理量分析 | CPU 环境即可 |

### 窗口和算法

GPU 使用 `complex128`、固定步长 RK4、`fft` 或分离泵浦模的 `fft-split`。泵浦在模式窗中心。表中的 M 是防止三次项混叠的计算网格长度。增加 M 不会增加保留的物理模式。表中没有的窗口请用 CPU。

| N | 7 | 33 | 65 | 81 | 97 | 129 | 193 | 257 | 513 | 769 | 1025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M | 14 | 66 | 132 | 162 | 196 | 264 | 385 | 525 | 1029 | 1540 | 2058 |

NumPy 从 SI 参数构造共同的每步长度和各 RK4 阶段的泵浦与失谐。区间端点、扫频折点和末步余量与 CPU 规则一致。CuPy 管理设备数组、显存池、流和同步。预编译 CUDA 核在设备上计算混合基 FFT、Kerr 项和 RK4 更新，每次提交最多 16 步，每 256 步以内同步检查并回读新样本。每条轨迹占用一个线程块。纯 FFT 基准另用 cuFFT，不能用它代替上述求解器的计时。

窗口中的内存估算用于检查计算数组和输出的预算。Python、Qt、显示驱动和运行库还会占用内存。在这台 Windows 主机上，E03 的 1000 条科研任务分组运行，程序预估约 530 MiB。包含统计复核的源码进程实际工作集峰值已达约 979 MiB。请单独给运行环境预留内存，并检查显卡可用显存。

## 从源码运行

在 Windows x64 的 Visual Studio x64 Developer PowerShell 中进入仓库根目录。实测编译环境为 CUDA Toolkit 12.3、MSVC 14.39 和 Python 3.12。以下命令将 GPU 和界面依赖装入项目环境，只需源码用户执行。第一个命令不会移除已有的其他可选组。

```powershell
uv sync --locked --inexact --python 3.12 --extra gui --extra gpu
if ($env:CUDA_PATH_V12_3) { $env:CUDA_PATH = $env:CUDA_PATH_V12_3 }
Get-Command cl.exe
& "$env:CUDA_PATH\bin\nvcc.exe" --version
```

若没有 `CUDA_PATH_V12_3`，请在当前终端将 `CUDA_PATH` 设为本机 12.3 的安装目录。确认上面两项工具可用，再在不存在的输出目录编译。已有目录请另取新名称，下一行同样修改。

```powershell
.\.venv\Scripts\python.exe -I -B tools\build_cuda.py .venv\cme-device
$env:PYCME_CUDA_IMAGE = (Resolve-Path .venv\cme-device\pycme_sm89.cubin).Path
.\.venv\Scripts\python.exe -m pycme cuda-info
```

看到设备名、`sm_89`、CuPy 版本和内核标识，表示该设备已加载镜像。新开终端请重新设置 `PYCME_CUDA_IMAGE`。只使用自己编译或已核验的设备代码。先试算，再按需启动 GUI。

```powershell
.\.venv\Scripts\python.exe -m pycme run examples/seven_modes.json --backend cuda --output seven-gpu.h5
.\.venv\Scripts\python.exe -m pycme gui
```

Python 的 `project.run()` 和命令行 `run` 省略 `--backend` 时都选 CPU。下面的代码比较相同七模输入的两个后端，在每个输出时刻对模式轴取 L₂ 范数。

```python
import numpy as np
from pycme import Project, run_project

p = Project.load("examples/seven_modes.json")
cpu = p.run()
gpu = run_project(p, backend="cuda")
assert cpu.status == gpu.status == "completed"
np.testing.assert_array_equal(cpu.time, gpu.time)
delta = np.linalg.norm(gpu.amplitudes - cpu.amplitudes, axis=1)
print(gpu.runtime["device"], gpu.runtime["backend"], delta.max())
```

### 只记录种子与环境

E03、E04 的 GPU 批次在一个主机进程中每组最多同时计算 64 条。1000 次科研扫描分 16 组，最后一组 40 条。E04 将一次制备得到的同一复场作为所有分支的初态。在仓库根目录使用已配置的 GPU 环境，运行下面的 Python 代码创建教学清单。路径须为新目录。

```python
from pycme.cuda_replay import CudaBatch
from pycme.study import Study

CudaBatch.create("two-gpu", Study(seed=42, count=2))
```

先检查 `backend` 为 `cuda` 且 `differences` 为空，再决定是否复算。第二条命令会实际积分两条轨迹，耗时可达数分钟。只需第二条轨迹时以 `--task 2` 替代 `--all`。

```powershell
.\.venv\Scripts\python.exe -m pycme replay two-gpu
.\.venv\Scripts\python.exe -m pycme replay two-gpu --all
```

清单保留协议、种子或目标坐标与运行环境。重新打开后没有已完成的统计或断点。关闭前请按需[导出统计或保存人工复核](projects.md#用一份种子清单复算-e03-和-e04)。不同构建、设备、驱动接口或内核标识会影响复算资格。源码版与便携版也要分开建批次。

在上述实测环境，第二条命令返回 `completed` 为 2、`failed` 为空，`peak_counts` 为 `[0, 1, 0, 1, 0, 0, 0, 0, 0]`。两条轨迹分别有 1 和 3 个半高峰区。打开[离线教材](../examples/guide/README_zh.md)，把数组粘贴到 E03 的频数练习（`#checkCounts`）。同一输入用 CPU 计算的读数见[项目指南](projects.md#用一份种子清单复算-e03-和-e04)。

## 在同一台电脑上选用后端

下表为一台 Windows 11 x64 主机的实测值。CPU 为 i5-13600KF，GPU 和驱动见上文。Python 3.12.13、NumPy 2.5.5、SciPy 1.18.1 和 CuPy 14.3.0。每个 CPU 进程的数值库各限 1 线程。每组在新解释器里先测 CPU 再测 GPU，首次之后再预热一次。热测 3 次，变异系数超过 5% 时追加至最多 7 次。表中时间为整批墙钟秒数，含求解、输出回到主机和同步，省略 GUI 和写文件。首次含进程池首次派发或设备初始化。倍数用未取整的 CPU 热中位数除以 GPU 热中位数。

|任务|CPU 进程|CPU 首次 / 热中位 s|GPU 首次 / 热中位 s|加速倍数|最大全场相对 L₂ 差|
|---|---:|---:|---:|---:|---:|
|97 模完整扫频 1 条|1|2.658 / 2.682|1.445 / 1.009|2.66|1.640×10⁻³|
|97 模完整扫频 32 条|4|24.306 / 23.088|1.693 / 1.270|18.18|9.776×10⁻³|
|513 模短程 1 条|1|0.186 / 0.188|0.586 / 0.181|1.04|2.006×10⁻¹⁶|
|513 模短程 4 条|4|0.899 / 0.186|0.624 / 0.191|0.97|2.006×10⁻¹⁶|
|513 模短程 16 条|4|1.430 / 0.735|0.676 / 0.235|3.12|8.269×10⁻¹⁶|
|513 模短程 64 条|4|3.773 / 3.047|0.852 / 0.422|7.22|8.269×10⁻¹⁶|

- **单条与多种子扫频**　[固定功率算例](fixed-power.md)采用 97 模、M=196、常规 FFT、归一化步长 0.005、32000 步、641 帧。种子从 42 起连续取值，两端采用相同输入。计算所有输出时刻的复场误差，分母是该时刻 CPU 场的 L₂ 范数。32 条的末态峰区数全部相同，逐轨迹全程 10⁻⁶ 检查却全部失败。提速本身不能说明结果可以互换。
- **短时批量**　513 模只取 E03 零失谐制备前 2.5 ns，180 mW、M=1029、分离泵浦模、步长 2.5 ps、1000 步，比较起止两帧。种子同样从 42 起。4 条时两端热测范围重叠，16 和 64 条合批更适合 GPU。这些倍率不能外推到完整 E03 扫频。
- **独立小 FFT**　在 33、66、257、525、1025、2058 点单条复数正变换中，SciPy 的热中位数为 2.84 至 13.65 µs，CuPy 含往返为 110.34 至 192.24 µs。每档 10 批，CPU 每批 256 次，GPU 往返每批 128 次。输入和输出都在主机时优先用 CPU。完整仿真会在同一线程块内多次使用设备上的数据，避免每次变换都上传和下载。

在上述源码终端中，按需分别运行以下命令。每条命令输出含原始时间和误差的 JSON。`--modes` 使用 32 步合成输入，另测 FFT、Kerr 和右端函数。它不使用扫频案例。纯 FFT 测试还需要 Toolkit 提供的 cuFFT。

```powershell
$env:PATH = "$env:CUDA_PATH\bin;$env:PATH"
$env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:OMP_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --modes 257
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --batch 64
.\.venv\Scripts\python.exe -B -m benchmarks.cuda --scan 32
```

## 怎么判断结果

在上述 RTX 4070 Ti SUPER 上，用同一输入和步长比较 CPU 与 GPU 的双精度 RK4 结果。[E01](../examples/guide/chapters/cases/E01.md) 两个预设分别推进 400 和 10000 步，[E05](../examples/guide/chapters/cases/E05.md) 六个预设各推进 24000 步。两组逐帧复场相对 L₂ 差的最大值分别为 5.81×10⁻¹⁶ 和 2.90×10⁻¹²。E01 首先增长的模号和 E05 末段的单峰判读均一致。其他制备过程仍需独立检查。

以 E03 的 42、43、44 号为例，同一批次倒序放入重复输入，三条共 2403 帧与原顺序逐元素全等。把初场每个非零实部和虚部改成朝正无穷方向的下一个浮点数，初始相对差约 1.6×10⁻¹⁶。在 297.5 至 325 ns 之间，三条轨迹都已经观测到超过 10⁻⁶ 的差别。在 2 µs 的峰区数分别从 1、3、7 变为 6、6、5。同样未经改动的 CPU 输入得到 5、5、6。这个实验说明只改初态就能造成末态分离。它不能证明 CPU 与 GPU 的每处差异都来自同一原因。

- 先查实际后端、精度、完成状态、步数、输出时刻和初始复场。中断后只使用已验证的前缀。内存不足时减少输出或分批计算，不能靠增大步长规避。
- 再用七模直接求和、短时参考和步长减半检查实现。长时非线性演化会放大很小的差别。跨后端比较时保留原始复场误差，不先平移或调相。峰数相同也可能有不同的脉冲位置、间距和相位。
- 研究出现频率时，用相同的种子集合、扫描历史、观测窗口和计数定义。检查步长、模式窗和样本量，再解释两组分布。不能把某个种子的峰数当作跨设备保证。详见[峰区统计](../examples/guide/chapters/cases/E03.md)和[工作区间](../examples/guide/chapters/cases/E04.md)。

若设备不可见、内核缺失或算法不兼容，显示失败后请检查上述条件。源码用户可重新运行 `cuda-info`。便携版请先核对 ZIP 和完整解压目录。需要改用 CPU 时请手动选择并确认后端。程序不会为运行不支持的输入而更改积分算法或精度。
