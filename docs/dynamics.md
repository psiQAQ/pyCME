# 从复场分析到对照实验

[English](en/dynamics.md) · [源码安装](../README_zh.md#从源码安装和启动) · [离线教材](../examples/guide/README_zh.md) · [GPU 配置](cuda.md)

用一个已知周期的案例熟悉工具。打开 **示例 → E09** 中的 Yu 论文归一化预设，按 **F5**。运行结束后打开 **分析 → 时间动力学**。在 **观察区间与谱带** 中保留帧 2000 到 4000，点 **计算读数**。这里对应 $T=\kappa t/2=20$ 到 40，峰值强度和除泵模外的总功率都应以约 1.3386 的周期振荡。换到 $\Delta=8$ 的平稳对照，检查相同时间窗，两种观测量不再共同支持呼吸。

## 先弄清手里的数据

| 数据 | 可以做什么 | 物理限制 |
|---|---|---|
| 工程 JSON | 查看输入、准备初场、运行 | 只有输入还不能测量演化 |
| 单次运行 HDF5 | 重新选帧、截取时间窗、选模、计算读数、保存分析 | 分析不会增加原轨迹的时间分辨率 |
| 扫描点末帧或研究快照 | 看单帧光谱、空间结构和功率 | 复算完整轨迹后再测周期和漂移 |
| 批次保留帧、停扫段 | 按实际保存的连续数据分析 | 不连续的保留帧不用于时间动力学。不对不均匀采样直接做 FFT |

- 首尾帧都计入观察窗。单帧读数用独立的帧索引。拖动选区、更换谱带或重建点数后，重新计算读数。提高快时间采样数可以减小读峰时的格点误差，不能补回未参与积分的物理模式。
- 在模号轴上选择两段闭区间。默认剔除 $\mu=0$。两带的慢时间相位差取 $\arg(C_B C_A^*)$，单位 rad。固定时刻腔内光谱右轴给出的则是光场相位，单位为圈。
- 持续呼吸需要两个观测量支持相同基频或相容谐波，并且有足够多的采样和完整周期。变驱动窗口、衰减信号或证据不足的轨迹返回原因。看见谱峰时还应检查窗长、谱泄漏和相邻峰。
- 归一化时用 $T$ 和每 $T$ 的周数。知道泵模总线宽后，物理频率为 $f_T\kappa/2$，其中 $\kappa$ 以 rad/s 计。Lucas 研究表用 kHz，CSV 同时给 Hz。可用功率读数取决于外耦合信息，异常、空值和未分辨不应填零。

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

## 复算一组对照

在 E09–E12 的案例页中打开 **分析 → 案例研究**，选择研究、模式和后端。各研究用自己的论文协议。更改普通工程参数不会悄悄改写一组对照的输入。先选空目录，结果写入后点图或表格选一行，再点 **查看完整轨迹**。仅保存末帧时这一步会重算。附带轨迹当前的读数可在 **分析所选轨迹** 中检查。

下表为默认任务数。每个续算段也占一项。科研模式增加对照或采样范围，单次积分的数值收敛仍须另行检查。

| 案例与命令名 | 教学 | 科研 | 先核对什么 |
|---|---:|---:|---|
| E09 `yu` | 3 | 4 | 印刷参数、器件换算、平稳对照，科研模式增加 321 模 |
| E09 `lucas44`, `lucas-fine`, `lucas90` | 各 6 | 46、42、34 | 分别检查独立制备与继承的频率曲线。低失谐端可能未定 |
| E09 `bao` | 1 | 2 | 镜像带同相，同侧外带减内带约 3.04 rad。CPU 用单进程 |
| E10 `selection` | 6 | 128 | 同一种子的两个初态只相差 ±8 预制项。统计分母为 3 对或 64 对 |
| E10 `branch`, `instability` | 10、5 | 36、9 | 继承路径与有限驻留时间。在局部失稳研究中延长演化还会加密控制点 |
| E10 `alternating` | 6 | 50 | 八个等角度探针分成奇偶两组，对照相邻脉冲与全环的振荡 |
| E11 `shift` | 4 | 22 | 固定同一 B 初场，保留关闭泵模频移的控制组 |
| E11 `map-a`, `map-b` | 各 9 | 各 81 | 分别查看候选态、外效率和储能项，再把未稳定点延长复算 |
| E12 `radiation`, `detuning` | 3、3 | 11、6 | 三阶项换号时漂移和远端谱峰一同换号。失谐图上比较实测与解析速度 |
| E12 `herr` | 4 | 4 | 在各轨迹峰均比最大时测量。比较固定扫速、减半扫速和延长驻留时，须分别说明协议 |

下面的 E10 命令为 42、43、44 各运行一次自由选态和一次预制选态。`--task 2` 读取或复算种子 42 的预制组。任务编号从 1 开始，Python 下标从 0 开始。

```powershell
& $py -m pycme case-study selection pairs --mode teaching --seed-start 42 --pairs 3 --workers 2 --backend cpu --csv pairs.csv
& $py -m pycme case-study selection pairs --inspect
& $py -m pycme case-study selection pairs --task 2 --output seeded.h5
```

```python
from pycme.case_study import load_case_study

study = load_case_study("pairs")
print(study.statistics)
project, result = study.replay(1)
```

也可以在 Python 中用 `pycme.run_case_study("selection", folder="new-pairs", mode="research", backend="cpu")` 新建独立研究。Windows 多进程脚本应将入口放在 `if __name__ == "__main__":` 下。

- `--seed-start` 与 `--pairs` 仅用于 `selection`，允许 1–512 对连续种子。`--grid-size`、`--delta-span`、`--power-span` 仅用于两张效率图，分别指定 3–31 的奇数边长、失谐半宽和相对功率半宽。命令行的 `0.1` 对应界面的 10%。
- CPU 可用 1、2、4 个进程。CUDA 使用一个主机进程，按可用工作空间分组。相邻点继承时须先得到父点末场。工作预算超过 1 GiB 时减少进程数。选择 `--extended` 前先检查任务量和采样。
- 配对统计默认保存种子、制备协议、环境、复算标识和读数，其他研究还保存末态复场。`--full` 为每项另存完整 HDF5。保留整个研究目录。中断后以相同参数添加 `--resume`，使用新的 CSV 文件名或略去导出选项。`--inspect` 和 `--task` 使用已记录条件，不重复传入后端等选项。环境改变时，可以读汇总或已有完整结果。需要重新计算时，新建研究目录。

## 何时需要细化

23 个 v1 工程在相同输入和输出点上，用 CPU 与 RTX 4070 Ti SUPER 双精度 RK4 计算，全程最大相对复场 L2 差约为 $7.6\times10^{-12}$。其中 11 个教学网格在步长减半或扩窗时超过 $10^{-6}$。核对下表中的结果时，使用 **分析 → 案例研究 → 新建预设细化复核工程** 或 `example(preset, refined=True)`。新标签从原预设重新制备。自定义工程需根据自己的参数重做检查。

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
