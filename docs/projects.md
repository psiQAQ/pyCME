# 创建模式表项目并复查扫描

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

`mu` 必须由小到大连续排列，包含 0。第二列为相对于同一 ω₀、D₁ 的积分色散，单位 rad/s，零模处应为零。最后两列以 s⁻¹ 表示，必须非负。若仪器给出 Hz，先辨明列的物理意义，对普通频率乘 2π 得角频率。请保留原始测量文件，并在转换后的副本中处理仪器误差。读取器拒绝缺失、重复或乱序模式，未执行插值或拟合。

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

项目 JSON 格式 1 包含 `model_si`、完整初态 `initial.real/imag`、采样轴 `time_s` 与 `solver`。可选的 `scan` 从初始失谐线性变到 `end_rad_s`，在 `start_s` 之前和 `stop_s` 之后分别保持初值与终值。使用随机初场时，项目同时保存种子、生成算法、NumPy 版本、模号范围和均方根幅度。

HDF5 格式 1 的 `amplitudes` 为 [慢时间样本, 模式] 的 complex128 复场。固定泵浦的 `reference_omega` 是一维模式轴，扫频时为每个采样时刻分别保存一行。重读时会核对初态、坐标、形状、精度及状态。请先查 `status`，`failed` 或 `cancelled` 时只使用实际保存的时间范围。当前没有断点续算功能。

导出时使用同一次运行的项目与结果。HDF5 根属性 `backend` 区分 CPU 与 CUDA，读入后可用 `result.runtime["backend"]` 查看。读取 GPU 结果和分析已有场数据可以使用 CPU 环境。用 `project.run()` 复算时执行 CPU 方法。上面的五模示例只支持 CPU。要用 GPU，请从[七模示例](cuda.md#从源码运行)开始，先核对可用窗口、RK4 和设备环境。与轨迹不匹配的输入或已存在的输出路径会被拒绝。大于 100000 个复振幅时，请显式指定文件输出。仅导出 CSV 时不能恢复整段历史。

## 从文献预设复算

在桌面版“示例”菜单中选择 E01。先运行“小信号增益”比较 ±8 模场幅的对数斜率，再运行“小噪声起振”查看主梳间距。点击“推导与操作”可打开[随程序提供的离线实验手册](../examples/guide/index.html#E01)。手册中的滑块只改变解析预测。

保存项目时可选字段 `preset` 标识原始预设与版本，如 `E01-noise-v1`。它只提供参考来源，计算以项目中的实际 SI 参数与初始数组为准。旧版无标识项目沿用载入时的条件作比较。HDF5 中的项目 JSON 保留该标识，带标识项目导出的频谱 CSV 中也有 `preset` 列。CUDA 结果还会在末尾加上 `backend` 和 `device` 两列。请按列名读取。编辑后的输入通过“另存项目”保存，频谱和 HDF5 对应已经运行的结果。重新载入修改过的预设会列出变化项，可用“恢复文献预设”返回原始条件。

## 用一份种子清单复算 E03 和 E04

需要重算一百次扫频时，可以只记录起始种子、样本数和复算所需的条件。每批只写一个 `seeds.json`。E03 为连续种子，E04 为一个制备种子和按顺序排列的目标坐标。文件中还记录以下信息。

- 预设版本、腔参数、泵浦和失谐协议、保留模式、补零长度、噪声模式与幅度、输出时间网格、积分方法、步长和精度。
- pyCME 的版本和计算代码标识、Python、NumPy、SciPy、系统、处理器、线程相关设置。源码版标识来自计算与分析所用的源码，便携版标识来自可执行文件。
- CPU 清单记录进程上限。[CUDA 清单](cuda.md)另记分组宽度、显卡、驱动接口、CuPy、运行时、GPU 代码和实际内核标识。复算沿用清单中的后端。

**种子只确定抽样的起点。** 要重建初态，程序还需按相同顺序为每个模式抽取两个正态变量。要重建轨迹，积分步长和采样时刻也须相同。RK4 为命中采样点会缩短区间末步。单独保存一个整数无法恢复这组条件。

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

先核对 `status`、`completed`、`failed`。有有效 E03 样本时，`peak_counts[k]` 包含全部恰有 k 个峰区的样本，`peak_cdf[k]` 为不超过 k 个的累计比例，均从 0 峰起。核对频数之和等于完成数。`peak_mode` 列出全部众数，`single_ci_95` 给出单峰比例的精确二项 95% 区间，`figure_cdf_distance` 是与图 1(b) 估读累计比例的最大绝对差。统计口径与[离线教程 E03](../examples/guide/index.html#E03)一致。

要手工复核，在桌面窗口选“导出 → 复制峰区频数”，或复制上面命令返回的 `peak_counts` 数组，粘贴到[教程的频数练习](../examples/guide/index.html#checkCounts)。在这里的 CPU 环境中，种子 42、43 对应的教学频数为 `[0, 0, 0, 0, 0, 2, 0, 0, 0]`。两条都在 5 峰一档，单峰比例的 95% 区间为 0 至 84.19%，累计比例的最大绝对差为 0.4500。部分完成时只会复制已计数的频数，需另行核对完成数和原计划数。这一步无需写结果文件。也可以在教程里选取观察时刻，点击“载入 1000 条频数”查看 GPU 科研样本，再用“恢复 CPU 教学”切回这两个 CPU 种子。载入和恢复会替换输入框中的内容，不影响桌面端数据。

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
