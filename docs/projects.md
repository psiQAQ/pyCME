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

导出时使用同次 `project.run()` 的项目与结果。与轨迹不匹配的输入或已存在的输出路径会被拒绝。大于 100000 个复振幅时，请显式指定文件输出。仅导出 CSV 时不能恢复整段历史。

## 从文献预设复算

在桌面版“示例”菜单中选择 E01。先运行“小信号增益”比较 ±8 模场幅的对数斜率，再运行“小噪声起振”查看主梳间距。点击“推导与操作”可打开[随程序提供的离线实验手册](../examples/guide/index.html#E01)。手册中的滑块只改变解析预测。

保存项目时可选字段 `preset` 标识原始预设与版本，如 `E01-noise-v1`。它只提供参考来源，计算以项目中的实际 SI 参数与初始数组为准。旧版无标识项目沿用载入时的条件作比较。HDF5 中的项目 JSON 保留该标识，带标识项目导出的频谱 CSV 末列也包含它。编辑后的输入通过“另存项目”保存，频谱和 HDF5 对应已经运行的结果。重新载入修改过的预设会列出变化项，可用“恢复文献预设”返回原始条件。
