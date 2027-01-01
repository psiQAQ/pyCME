# 从复场分析到对照实验

[English](en/dynamics.md) · [源码安装](../README_zh.md#从源码安装和启动) · [离线教材](../examples/guide/README_zh.md) · [GPU 配置](cuda.md)

用一个已知周期的案例熟悉工具。打开 **示例 → E09** 中的 Yu 论文归一化预设，按 **F5**。运行结束后打开 **分析 → 时间动力学**。在 **观察区间与谱带** 中保留帧 2000 到 4000，点 **计算读数**。这里对应 $T=\kappa t/2=20$ 到 40，峰值强度和除泵模外的总功率都应以约 1.3386 的周期振荡。换到 $\Delta=8$ 的平稳对照，检查相同时间窗，两种观测量不再共同支持呼吸。

## 先弄清手里的数据

| 数据 | 可以做什么 | 物理限制 |
|---|---|---|
| 工程 JSON | 查看输入、准备初场、运行 | 只有输入还不能测量演化 |
| 单次运行 HDF5 | 重新选帧、截取时间窗、选模、计算读数、保存分析 | 分析不会增加原轨迹的时间分辨率 |
| 单次计算的 `final_state` | 查看末帧频谱、复场和泵浦相位，显式续算 | 测量周期和漂移时请求 `trajectory` 或保存单次 HDF5 |
| 教材脚本的 CSV、SVG | 比较各次运行的输入、读数和趋势 | 汇总表不能重建逐帧复场，不能跨独立计算拼接后做 FFT |

- 首尾帧都计入观察窗。单帧读数用独立的帧索引。拖动选区、更换谱带或重建点数后，重新计算读数。提高快时间采样数可以减小读峰时的格点误差，不能补回未参与积分的物理模式。
- 在模号轴上选择两段闭区间。默认剔除整条路径中功率曾为正的泵浦梳齿，同齿只计一次。两带的慢时间相位差取 $\arg(C_B C_A^*)$，单位 rad。固定时刻的频谱右轴以圈表示光场相位。选择相对相位或泵模 dB 时，以第一束光所驱动的腔内梳齿为参考。
- 持续呼吸需要两个观测量支持相同基频或相容谐波，并且有足够多的采样和完整周期。变驱动窗口、衰减信号或证据不足的轨迹返回原因。看见谱峰时还应检查窗长、谱泄漏和相邻峰。
- 归一化时用 $T$ 和每 $T$ 的周数。知道共同参考模总线宽后，物理频率为 $f_T\kappa_r/2$，其中 $\kappa_r$ 以 rad/s 计。Lucas 对照图用 kHz，CSV 同时给 Hz。可用功率读数取决于外耦合信息，异常、空值和未分辨不应填零。

## 从命令行复算

以下命令在仓库根目录的 PowerShell 中执行。使用已配置好的项目环境，输出文件名必须尚未使用，父目录须已存在。可给任一命令加 `--lang zh-CN` 或 `--lang en`。

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pycme example E09-yu-v1 yu.json
& $py -m pycme run yu.json --output yu.h5 --backend cpu
& $py -m pycme analyze yu.h5 --first 2000 --last 4000 --size 4096 --output window.json --csv curves.csv
& $py -m pycme analyze yu.h5 --record window.json
```

`window.json` 是独立的分析记录，含数据来源、选区与读数。重开时检查原轨迹并重新测量。原 HDF5 要保留。`--record` 和新的分析选项互斥。`curves.csv` 将读数、单位、有效性、原因和采样曲线按行存放。

| 选项 | 含义 |
|---|---|
| `--first`, `--last`, `--frame` | 从 0 起的首帧、末帧和单帧读数位置 |
| `--bands -5 -1 -15 -6` | Bao 的同侧内带与外带。可用 `--include-pump` 保留所选范围内的泵模 |
| `--order 8 --threshold-db -30` | 检验八周期格点。改变门限时复查弱边带 |
| `--main-radius 80 --far-window 360 440` | Cherenkov 的主谱半径和双翼 $\lvert\mu\rvert$ 区间。Herr 扫频改用 30 和 55…80 |

## Python 中保留原始数据

```python
from pycme import analyze, example, run_project

project = example("E09-yu-v1")
result = run_project(project, backend="cpu")
if result.status != "completed":
    raise RuntimeError(result.message)
report = analyze(project, result, first=2000, last=4000, size=4096)
print(report.metrics["period"], report.metrics["reason"])
report.save("yu-analysis.json")
report.export_csv("yu-curves.csv")
```

`report.traces` 的横轴用 `time`，`report.spectra` 用 `frequency`。只有满足数据条件的曲线才会出现。对已有结果用 `pycme.archive.load_result(path)` 读出 `(project, result)`。用 `pycme.analysis.replay_analysis(project, result, path)` 重开分析记录。

## 复算一组文献对照

教材中的 `dynamics.py` 依次调用单次求解器。以 E10 为例，在离线教材中找到选态实验，点击导出脚本，或直接使用仓库内的同一份源码。下面的 PowerShell 命令沿用上文的 `$py`，在仓库根目录执行。脚本创建输出目录，遇到同名文件会停止。

```powershell
& $py examples/guide/scripts/dynamics.py --case selection --out results/selection
```

打开 `dyn-selection.svg`，再看 `dyn-selection.csv`。种子 42、43、44 分别做自由选态和预制选态，只有 ±8 模的预制项不同。每组分母都是 3，未分辨的轨迹也计入分母。按 `inputs` 找到初值和参数，按 `parent` 区分独立制备和继承。需要复场时在对应的单次求解中保留轨迹。

下表是教材实际绘图的计算次数，每个续算段也计一次。`--full` 增加部分对照或网格密度。复制到其他机器时使用与教材配套的 pyCME 源码。

| 案例与 `--case` | 次数 | 先核对什么 |
|---|---:|---|
| E09 `yu` | 3 | 印刷参数、器件换算、平稳对照 |
| E09 `lucas44`, `lucas-fine`, `lucas90` | 12、6、6 | 独立制备与继承的频率曲线，低失谐端可能未定 |
| E09 `bao` | 1 | 镜像带同相，同侧外带减内带约 3.04 rad |
| E10 `selection` | 6 | 相同噪声种子的两种制备 |
| E10 `branch`, `instability` | 10、5 | 继承路径与有限驻留时间 |
| E10 `alternating` | 10 | 八个等角探针分奇偶两组，对照邻脉冲与全环振荡 |
| E11 `shift` | 4 | 固定 B 初场，保留关闭泵模频移的对照 |
| E11 `map-a`, `map-b` | 各 9 | 候选态、外效率和储能项。未稳定点需延长复算 |
| E12 `radiation`, `detuning` | 各 3 | 三阶项换号时检查漂移和远端谱峰，并比较实测与解析速度 |
| E12 `herr` | 4 | 对比峰均比最大处，注明扫速和驻留协议 |

## 何时需要细化

此前对 23 个 v1 预设的双精度 RK4 对照中，CPU 与 RTX 4070 Ti SUPER 在相同网格的全程最大相对复场 L2 差约为 $7.6\times10^{-12}$。其中 11 个教学网格在步长减半或扩窗时超过 $10^{-6}$。这些历史读数只适用于当时的输入和网格。可用 `example(preset, refined=True)` 或下方命令创建细化工程。自定义工程需重新检查。

| 预设 | 复核 N | 归一化步长 | 适用后端 |
|---|---:|---:|---|
| `E09-bao-v1` | 513 | 0.000625 | CPU, CUDA |
| `E09-lucas90-v1` | 1537 | $\pi/6400$ | CPU |
| `E11-a-v1`, `E11-b-v1`, `E11-off-v1`, `E11-s49-v1`, `E11-s51-v1` | 1025 | 0.00125 | CPU, CUDA |
| `E12-weak-v1` | 2049 | 0.0003125 | CPU |
| `E12-strong-v1` | 513 | 0.0003125 | CPU, CUDA |
| `E12-herrplus-v1`, `E12-herrminus-v1` | 385 | 0.00015625 | CPU, CUDA |

```powershell
& $py -m pycme example E11-b-v1 b-fine.json --refined
& $py -m pycme run b-fine.json --output b-fine.h5 --backend cuda
& $py -m pycme analyze b-fine.h5
```

这里 B 的外效率应约为 80.68%。11 个复核配置分别通过了步长和扩窗对照。扩窗采用共同稳定步长，Bao 的 513→769 模对照统一保留 3001 帧，Lucas 的 1537→1793 模对照统一用 $\pi/12800$。局部地图、长时继承和分岔附近要独立验证。尤其是 E09 强驱动的低失谐端、E10 交替振荡的无外加扰动对照，以及 E11 的 A 图，仍有超过复场阈值的记录。保留未定状态，报告观察窗和可重复的物理量。
