# pyCME

pyCME 在本机求解单模式族、单泵浦的 Kerr 耦合模方程。Python、命令行和桌面应用都能运行 CPU 双精度参考求解器。默认使用去混叠 FFT，小系统还可以用直接求和核对。可选的 Windows GPU 后端使用 NumPy、CuPy 和自定义 CUDA 核，适合把相同步序的多条轨迹放在一起计算。

- [固定功率扫频](docs/fixed-power.md)从一次性微弱初场出发，查看停扫后的脉冲形状和能量变化。
- [五组文献示例与离线教程](examples/guide/index.html)涵盖边带增益、功率台阶、峰数统计、工作区间与单脉冲标度。请在本地浏览器打开 HTML，或在源码桌面端从“示例”进入。
- [模型与单位](docs/theory.md)说明光子数、归一化、去混叠、快慢时间和直通端的定义。
- [模式表与扫描项目](docs/projects.md)说明如何导入自己的数据和复查结果。
- [Windows 便携测试版](docs/windows.md)说明如何选择 CPU 或 GPU 包、校验 ZIP、离线运行和复核导出结果。
- [GPU 计算](docs/cuda.md)给出可用算法、硬件条件、源码构建、批量复算和误差检查。
- [版本记录](CHANGELOG.md)列出已验证的构建、文件摘要以及科研记录中应注明的参数。

## 从源码运行

在仓库根目录准备 Python 3.12 和 uv。以下命令适用于 PowerShell，依赖按 `uv.lock` 安装。桌面用户可直接执行下一节的安装命令。`--inexact` 会保留当前项目环境中已安装的其他可选组。需要 GPU 时，请按 [GPU 计算](docs/cuda.md#从源码运行)同时准备 `gui` 和 `gpu` 两组。

```powershell
uv sync --locked --inexact --python 3.12
uv run --no-sync python -m pycme validate examples/seven_modes.json
uv run --no-sync python -m pycme run examples/seven_modes.json --output run.h5 --csv spectrum.csv
```

这是一个短时合成算例。7 个模式按 μ 从 −3 到 3 排列，初始复场显式给出。成功时状态为 `completed`，保存 81 个慢时间样本。输出路径需要尚不存在，重复运行请另选文件名。CSV 给出最后一个实际样本的频谱，HDF5 保留项目输入、复场、慢时间、模号、单位、实际步数和软件版本。

## 桌面应用

```powershell
uv sync --locked --inexact --python 3.12 --extra gui
uv run --no-sync python -m pycme gui
```

启动时显示七模项目的初始复场。也可以在“示例”菜单选择“固定功率扫频”。点击“运行仿真”，拖动下方滑块查看不同慢时间的腔内光子数和快时间波形。光谱可切换到以一个光子为参考的 dB 视图，零光子模式没有有限的 dB 值，在该视图隐藏。切换视图不影响导出的原始数据。

计算过程中可以取消。取消或失败时只保留已取得的样本，导出文件记录实际状态。修改参数后，“另存项目”保存当前输入，“导出 HDF5”和“导出频谱”保留上次计算使用的参数与结果。需要更新结果时请重新运行。

### 文献示例的适用范围

从“示例 → 共用基础与离线教程”打开模型、归一化、数值计算和观测量四章。每个案例另列研究背景、推导、读图练习和适用范围。先试 E01 的小信号增益，按“推导与操作”核对 ±8 模的场幅增长率，随后再更改色散。E02 用 101 模展示功率台阶，峰数依赖初始场和数值设置。E05 从制备好的单脉冲出发，只在尾窗检查通过后对照六个取样点的宽度和峰值。

在“示例”菜单选择 E03 多种子统计或 E04 工作区间与复核。E03 快速教学和科研规模使用相同的数值设置，默认样本数分别为 2 和 1000。单条轨迹对步长敏感，当前分布仅作描述。E04 先制备一次，再分别跳到目标点。程序建议和论文标签默认隐藏。独立判读时，先保存自己的意见，再勾选“显示候选与论文标签”。

**新批次默认仅保存种子与环境。** 新目录里的 `seeds.json` 同时记录重建初态与演化所需的参数和计算协议。统计结果和最近四条完整轨迹留在内存中。关闭或切换批次前，请按需导出统计。重开目录只读输入，选“复算选中”或“整批复算”才开始计算。环境不一致时会列出差异。详见[复算步骤和适用条件](docs/projects.md#用一份种子清单复算-e03-和-e04)。

| CPU 可选的保存方式 | 关闭后可直接查看的内容 |
|---|---|
| 分层保存 | 所有任务的时间、能量、峰数及末段复场。E03 第一条、E04 代表点及指定编号另存全程复场 |
| 全部完整 | 所有任务实际计算到的每帧复场和观测量 |

这两种方式请保留包含 `batch.json` 的整个目录，旧批次也能重开。CPU 批次默认用一个进程，可选 2 或 4 个进程。GPU 批次只用一个主机进程，每组最多同时计算 64 条，仅保存种子和环境。建议先跑一组估计成本。运行多组时，首组完成后按本次实测更新剩余时间估计。估算内存超过 1 GiB 或可用空间不足会拒绝启动。

## 用 Python 复核

在同一项目环境中读取上面生成的 `run.h5`。

```python
import numpy as np
from pycme.archive import load_result

project, saved = load_result("run.h5")
assert saved.status == "completed"
replay = project.run()
np.testing.assert_array_equal(saved.time, replay.time)
np.testing.assert_allclose(saved.amplitudes, replay.amplitudes, rtol=1e-11, atol=1e-12)
print(saved.amplitudes.shape)  # (81, 7)
```

`model_si` 的角频率、失谐和色散使用 rad/s，损耗率使用 s⁻¹，泵浦功率使用 W。红失谐为正。复振幅的模方是模态光子数。频谱中的冷腔频率与泵浦参考频率分别列出。空相位表示该模振幅为零。

`solver.method` 可取自适应 `DOP853` 或定步长 `RK4`。前者使用 `rtol` 和 `atol`，后者使用秒为单位的 `step`，在采样区间末端缩短最后一步。`solver.nonlinear` 默认使用 `fft`。观察强泵浦下的微弱边带时，可选[分离泵浦模的 `fft-split`](docs/theory.md)。小系统可用 `direct` 直接求和核对。如遇 RK4 线性失稳提示，请减小步长。科研计算还需分别减小步长或收紧容差、扩大物理模式窗，检查所关心的观测量是否收敛。

当前项目按小结果内存预算运行。JSON 最多 16 MiB，最多 32768 个模式和 262144 个采样点，估算内存上限 256 MiB，超过任一限制会拒绝启动。本模型没有热效应。

## 使用 GPU

在 Windows x64 的 GPU 测试包中，初始选择为“GPU · CUDA”。源码版默认 CPU。GPU 支持 `complex128`、居中模式窗和采用 `fft` 或 `fft-split` 的 RK4。E02 使用 DOP853，请手动切换到 CPU。GPU 不可用时会报告原因。换后端会改变浮点运算顺序，同种子的长时轨迹可能出现不同峰数。跨后端比较请另建批次，保留各自的清单。

## 验证范围

已在 Windows 11 x64 的源码环境中运行 CPU 和 Qt 桌面测试。可在上述项目环境内运行 `uv run --no-sync python -m pytest -q -W error`。桌面测试需要 `gui` 依赖。

此前的 Windows x64 CPU 便携测试版已在未安装 Python 和 CUDA 的 Windows 11 专业版 25H2 虚拟机中完成离线解压、启动、计算、取消、导出和退出验证。移除程序目录后，项目及结果仍可保留。该记录仅适用于此前的测试包，不覆盖新加入的文献示例。当前测试包未签名，尚未正式发布。GPU 源码路径已在 Windows 11 和 RTX 4070 Ti SUPER 上验证。其他设备、计算能力和操作系统尚未验收。
