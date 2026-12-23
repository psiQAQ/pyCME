# pyCME

pyCME 在本机求解单模式族、单泵浦的 Kerr 耦合模方程。Python、命令行和桌面应用共用 CPU 双精度求解器。默认使用去混叠 FFT，也可以用直接求和核对小系统。

## 从源码运行

在仓库根目录准备 Python 3.12 和 uv。以下命令适用于 PowerShell，依赖按 `uv.lock` 安装。桌面用户可直接执行下一节的安装命令。

```powershell
uv sync --locked --python 3.12
uv run --no-sync python -m pycme validate examples/seven_modes.json
uv run --no-sync python -m pycme run examples/seven_modes.json --output run.h5 --csv spectrum.csv
```

这是一个短时合成算例。7 个模式按 μ 从 −3 到 3 排列，初始复场显式给出。成功时状态为 `completed`，保存 81 个慢时间样本。输出路径需要尚不存在，重复运行请另选文件名。CSV 给出最后一个实际样本的频谱，HDF5 保留项目输入、复场、慢时间、模号、单位、实际步数和软件版本。

## 桌面应用

```powershell
uv sync --locked --python 3.12 --extra gui
uv run --no-sync python -m pycme gui
```

启动时显示七模项目的初始复场。点击“运行仿真”后查看腔内光子数和快时间波形。计算过程中可以取消。取消或失败时只保留已取得的样本，导出文件记录实际状态。修改参数后，“另存项目”保存当前输入，“导出 HDF5”和“导出频谱”保留上次计算使用的参数与结果。需要更新结果时请重新运行。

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

`solver.method` 可取自适应 `DOP853` 或定步长 `RK4`。前者使用 `rtol` 和 `atol`，后者使用秒为单位的 `step`，在采样区间末端缩短最后一步。使用 `solver.nonlinear` 选择 `fft` 或 `direct`。如遇 RK4 线性失稳提示，请减小步长。科研计算还需分别减小步长或收紧容差、扩大物理模式窗，检查所关心的观测量是否收敛。

当前项目按小结果内存预算运行。JSON 最多 16 MiB，最多 32768 个模式和 262144 个采样点，估算内存上限 256 MiB，超过任一限制会拒绝启动。未启用热效应或 CUDA。
