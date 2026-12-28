# Windows x64 便携版 · v0.1.0 发布候选

[English](en/windows.md) · **简体中文**

以下步骤适用于 v0.1.0 本地候选包。正式版及可用的 CPU、GPU 附件以 [GitHub 最新正式发布](https://github.com/psiQAQ/pyCME/releases/latest)页面实际列出的文件为准。候选包未签名。请从可信来源获取 ZIP 和校验文件，保留系统的安全检查。SHA-256 用于核对文件完整性，不能代替发布者签名。

使用或转发便携版前，请阅读[第三方组件条款](../tools/windows-components.txt)。微软运行库与可选 CUDA 组件的条款各自适用于相应组件。Qt 及其 Python 绑定的对应源码和动态库替换方法也列在该文件中。pyCME 自身的源码继续采用 [MIT 许可证](../LICENSE)。

## 在哪里找便携包

本地打包完成后，打开仓库根目录下的 `dist\`。CPU 和 GPU 便携包都放在这里，每个 ZIP 旁边都有同名的 `.zip.sha256` 校验文件。按文件名末尾选择版本，手动解压到独立目录。重新打包不会更新已解压的程序。

自行构建时，先按[教材构建说明](../examples/guide/README_zh.md)准备 Node.js 和排版工具。`tools/build_windows.py` 默认在 `build\cpu\` 下按时间新建目录，加 `--gpu` 则使用 `build\gpu\`。要指定目录，请选择仓库 `build\` 下尚不存在的路径。每次在此目录重新生成并校验 `guide\zh\index.html` 和 `guide\en\index.html`。构建失败会停止，不会回退到源码预览。构建目录保留中间文件、教材的 `guide.log`、PyInstaller 的 `build.log` 和 GPU 版的 `nvcc.log`。将这次构建目录与审核过的许可目录传给 `tools/package_windows.py`，校验完成后才会更新根目录 `dist\` 中的成品。

### 自行构建便携包

在 Windows x64 上准备 Git、uv、Python 3.12.13 和 Node.js 24。在干净的 Git 仓库根目录打开 PowerShell。构建器会核对组件的确切版本，从已装的微软 x64 运行库 14.44.35211 的安装包缓存读取原件。也可以将 `PYCME_CRT_DIR` 指向包含 [windows_runtime.py](../tools/windows_runtime.py) 所列五个 DLL 原件的目录。对外分发前请核对相应的再分发权限。

以下命令为两个目标准备独立的构建环境。只构建 CPU 版可去掉 `--extra gpu`。首条命令保留额外的包，构建时会核对环境是否与锁文件一致。若提示存在额外包，可换用新检出的仓库。npm 会替换 `tools/guide/node_modules`。最后两条命令下载缺失的源码和许可材料，保留已有文件。

```powershell
uv sync --locked --inexact --python 3.12.13 --extra gui --extra gpu --group build
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe -B tools/windows_sources.py --fetch
.\.venv\Scripts\python.exe -B tools/windows_notices.py build/notice-inputs
```

审核许可后按顺序执行，每条命令成功后再执行下一条。每次为构建指定新目录。打包验证成功会替换 `dist` 中同版本、同类型的 ZIP 和校验文件。若旧实验依赖某次具体构建，请先保留对应的 ZIP 和校验文件。

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py build/cpu/v0.1.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/cpu/v0.1.0 build/notice-inputs
```

打包 GPU 版时，在 x64 Visual Studio 2022 开发者 PowerShell 中启用 MSVC 14.39，将 `CUDA_PATH` 指向 CUDA Toolkit 12.3.2。详见 [GPU 运行条件](cuda.md)。

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py --gpu build/gpu/v0.1.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/gpu/v0.1.0 build/notice-inputs
```

核对 ZIP 后，按下文步骤验收解压程序。分发时应一并提供 `build/redistribution` 中五份未修改的对应源码与校验文件。

## 选择一个包

| 文件名结尾 | 使用条件 | 启动后 |
|---|---|---|
| `-cpu.zip` | Windows x64，无需另装 Python 或 CUDA | 使用 CPU，可选直接求和、FFT、分泵 FFT 和 DOP853 |
| `-gpu.zip` | Windows x64、NVIDIA 设备 0 计算能力 8.9、能加载所附内核的驱动。本机验收目标为 RTX 4070 Ti SUPER | 默认 GPU，支持双精度 RK4 和两种 FFT。E02 的 RK4 预设可用 GPU，DOP853 预设需手动切换 CPU |

GPU 包含 CPU 路径和预编译的设备核。CPU 包不带 CuPy 运行库。两个包的目录名都是 `pyCME`，同时试用请分别解压到两个新目录。GPU 的可用模式数、算法限制和排错步骤见 [GPU 计算](cuda.md)。

## 解压与试算

在 ZIP 和校验文件所在目录打开 PowerShell。下面以 CPU 包为例。核对 GPU 包时，把第一行末尾的文件名改为 `pyCME-0.1.0-windows-x64-gpu.zip`。若命令报错或两份摘要不符，请停止使用这份文件。

```powershell
$zip = '.\pyCME-0.1.0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP 校验失败'
}
'ZIP 校验通过'
```

1. 右键 ZIP，选“全部解压”，目标选择一个新目录。保留 `pyCME.exe` 旁边的 `_internal` 子目录和其中的运行库。
2. 双击 `pyCME.exe`，选择“示例 → 七模短时验证”，再点“运行仿真”或按 F5。完成后应显示 81 个样本、80 步。选择“示例 → 固定功率扫频”可运行[完整案例](fixed-power.md)。
3. 用“文件 → 另存项目”保存当前参数。在当前源码版，点“文件 → 导出”，选“结果 HDF5”保存轨迹，或选“当前帧频谱 CSV”保存选中时刻。较早的便携包直接列出“导出 HDF5”和“导出频谱”。在程序目录外另选新文件名。中止后可以导出已经计算的样本。
4. 关闭程序后可移除解压出的 `pyCME` 文件夹。保留另存的项目和结果。

## 语言、设置与更新

首次运行时按系统语言选择界面。通过“设置 → 语言”切换简体中文或英语。“全局偏好”管理显示和计算选项。“将当前参数设为新建工程默认值”按实际器件和独立归一化项目分别保存。若有实测数据，在当前源码版从“文件 → 导入 → 模式表 CSV”开始，见[项目与扫描指南](projects.md)。

源码版可在同一工作区打开 10 个工程或案例，以及二维扫描、多种子统计和工作区间复核各一页。计算按提交顺序排队。按 F5 提交，按 Shift+F5 可撤回或取消本页任务。调参比较时用 Ctrl+Shift+D 复制页面。此前解压的便携版仍保留打包时的界面。

“帮助 → 关于 pyCME”显示当前版本和构建信息。只有点击“帮助 → 检查更新”才会查询 GitHub 正式版本，启动和仿真时不会自动检查。若有新版，请自行下载、核对校验值并解压到新目录。离线时仍可运行仿真和查阅教材。

## 复核程序运行

在解压出的 `pyCME` 目录打开 PowerShell。以下命令会在程序目录旁新建“自检 结果”。如果它已经存在，先改用新的目录名。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\自检 结果"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码 0 且 `report.json` 中的 `status` 为 `passed`，表示七模轨迹已与直接求和参考比较，固定功率扫频已完成取消、重新运行和结果回读。完整扫频应有 641 个采样点、32000 步。取消时保留的样本数会随计算机调度而变化。

另请核对 `runtime.backend`，CPU 包应为 `cpu`，GPU 包应为 `cuda`。后者还会记录设备、CuPy 版本、驱动接口、运行时版本和内核标识。GPU 自检需要真实设备。没有兼容显卡时请用 CPU 包自检。

将自检选项换成 `--self-test-panel` 并指定一个新的结果目录，可以检查工程参数到独立归一化参数的单向转换、二维扫描和停扫续算。通过时 `report.json` 内的 `grid_points` 和 `hold_points` 均为 4。主窗口中用“文件 → 打开项目”重读单次 HDF5，在“二维扫描”页用“文件 → 打开结果”重读扫描或停扫文件。

退出码 1 时查看报告中的 `error`。退出码 2 时检查参数个数、路径、同名目录和写入权限。若程序未能启动，先核对 ZIP 校验值和解压目录是否完整。排查环境差异时，`BUILD.json` 记录了源码提交、Python 和构建环境，`binaries.json` 记录了本地运行库的相对来源。CPU 包的构建环境可能装有 GPU 依赖，实际解压目录不带 CuPy 和设备核。

## 使用文献示例与复算清单

从“帮助 → 离线教程”或 F1 开始，先看模振幅、归一化、数值计算和观测量，再选 E01 至 E05。在案例页按 F1 或点右下角的“离线教程”，可直达对应章节。如果浏览器关联不可用，可在解压出的 `pyCME` 文件夹中打开 `_internal\examples\guide\zh\index.html` 或 `_internal\examples\guide\en\index.html`。两份 HTML 可各自离线阅读，公式、练习和数据无需网络，论文原文链接需另行访问。按斜杠搜索术语、公式和作者。打印整书时可按 A4 排版，纸版会展开推导和书末选答。在线入口为[中文版](https://psiqaq.github.io/pyCME/guide/zh/)和[英文版](https://psiqaq.github.io/pyCME/guide/en/)。

只想读图时，可以在手册 E03 选择观察时刻，点“载入 1000 条频数”。再切换到“累计比例”，观察实测分布与论文估读的最大差。E04 在判读练习后提供四条截线，标注程序未定的区域。这两项都使用手册内已有的数据，打开页面不会启动仿真。

要自己计算，在源码版的“示例 → E03 → 多种子统计”中先用两个种子快速试算，或从“示例 → E04 → 工作区间与复核”选四个代表点。默认只在新建目录生成 `seeds.json`。关闭后清单保留输入与环境，重开需按“复算选中”或“整批复算”。若要直接查看上次统计，关闭前请主动导出。清单依赖原运行环境，使用便携版时请一并保留这次构建的 ZIP 和校验文件。请勿用同名新版本覆盖旧版。

### 可选的五例自检

在解压出的 `pyCME` 目录执行。脚本只预览 1000 条科研任务，实际运行教学规模。CPU 包为 E03 使用 2 个工作进程，为 E04 使用 4 个工作进程。GPU 包在同一主机进程中批量运行，E02 的两种预设分别用 CPU DOP853 和 GPU RK4。两者均检查取消、复算、重开和轨迹一致性。需要数分钟或更久。输出目录必须尚不存在。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\示例 自检"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码含义同上。完成后在“示例 自检”查看 `report.json` 和 E03、E04 子目录下的清单。报告中 `batch_cancelled`、`replay_equal`、`worker_stopped` 都应为 `true`，分别代表中断生效、从清单复算的单条 E03 复场与并行计算逐项相同、运行线程已停止。自检不判定统计收敛、孤子稳定性或原文复现等级。
