# Windows x64 便携版 · v1.0.0

[English](en/windows.md) · **简体中文**

打开 [v1.0.0 Windows 下载页](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0)。一般使用中央处理器（central processing unit，CPU）版。有[兼容的 NVIDIA 显卡](cuda.md)时可选图形处理器（graphics processing unit，GPU）版。两包均未签名。请从可信来源获取文件，保留系统的安全检查。256 位安全散列算法（256-bit Secure Hash Algorithm，SHA-256）用于核对文件完整性，不能代替发布者签名。

使用或转发便携版前，请阅读[第三方组件条款](../tools/windows-components.txt)。微软运行库与可选的 NVIDIA 统一计算设备架构（Compute Unified Device Architecture，CUDA）组件的条款各自适用于相应组件。Qt 及其 Python 绑定的对应源码和动态库替换方法也列在该文件中。pyCME 自身的源码继续采用 [麻省理工学院（Massachusetts Institute of Technology，MIT）许可证](../LICENSE)。

## 在哪里找便携包

运行程序只需下载**一个 Windows ZIP 和同名的 `.zip.sha256` 校验文件**。Qt、PySide/Shiboken 的源码包和校验清单、GitHub 自动提供的项目源码供核对或重新构建使用。便携包已包含所需的运行库。下载完成后可[直接解压试算](#解压与试算)。

自行打包时，打开仓库根目录下的 `dist\`。CPU 和 GPU 便携包都放在这里，每个 ZIP 旁边都有同名的 `.zip.sha256` 校验文件。按文件名末尾选择版本，手动解压到独立目录。重新打包不会更新已解压的程序。

自行构建时，先按[教材构建说明](../examples/guide/README_zh.md)准备 Node.js 和排版工具。`tools/build_windows.py` 默认在 `build\cpu\` 下按时间新建目录，加 `--gpu` 则使用 `build\gpu\`。要指定目录，请选择仓库 `build\` 下尚不存在的路径。每次在此目录重新生成并校验 `guide\zh\index.html` 和 `guide\en\index.html`。构建失败会停止，不会回退到源码预览。构建目录保留中间文件、教材的 `guide.log`、PyInstaller 的 `build.log` 和 GPU 版的 `nvcc.log`。将这次构建目录与审核过的许可目录传给 `tools/package_windows.py`，校验完成后才会更新根目录 `dist\` 中的成品。

### 自行构建便携包

在 Windows x64 上准备 Git、uv、Python 3.12.13 和 Node.js 24。在干净的 Git 仓库根目录打开 PowerShell。构建器会核对组件的确切版本，从已装的微软 x64 运行库 14.44.35211 的安装包缓存读取原件。也可以将 `PYCME_CRT_DIR` 指向包含 [windows_runtime.py](../tools/windows_runtime.py) 所列五个动态链接库（dynamic-link library，DLL）原件的目录。对外分发前请核对相应的再分发权限。

以下命令为两个目标准备独立的构建环境。只构建 CPU 版可去掉 `--extra gpu`。首条命令保留额外的包，构建时会核对环境是否与锁文件一致。若提示存在额外包，可换用新检出的仓库。npm 会替换 `tools/guide/node_modules`。最后两条命令下载缺失的源码和许可材料，保留已有文件。

```powershell
uv sync --locked --inexact --python 3.12.13 --extra gui --extra gpu --group build
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe -B tools/windows_sources.py --fetch
.\.venv\Scripts\python.exe -B tools/windows_notices.py build/notice-inputs
```

审核许可后按顺序执行，每条命令成功后再执行下一条。每次为构建指定新目录。打包验证成功会替换 `dist` 中同版本、同类型的 ZIP 和校验文件。若旧实验依赖某次具体构建，请先保留对应的 ZIP 和校验文件。

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py build/cpu/v1.0.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/cpu/v1.0.0 build/notice-inputs
```

打包 GPU 版时，在 x64 Visual Studio 2022 开发者 PowerShell 中启用 Microsoft Visual C++（MSVC）14.39，将 `CUDA_PATH` 指向 CUDA Toolkit 12.3.2。详见 [GPU 运行条件](cuda.md)。

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py --gpu build/gpu/v1.0.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/gpu/v1.0.0 build/notice-inputs
```

核对 ZIP 后，按下文步骤验收解压程序。分发时应一并提供 `build/redistribution` 中五份未修改的对应源码与校验文件。

## 选择一个包

定步长四阶龙格–库塔法（fourth-order Runge–Kutta method，RK4）可以用快速傅里叶变换（fast Fourier transform，FFT）计算 Kerr 混频。需要自适应 Dormand–Prince 8(5,3) 方法（DOP853）或直接求和时选 CPU。

| 文件名结尾 | 使用条件 | 启动后 |
|---|---|---|
| `-cpu.zip` | Windows x64，无需另装 Python 或 CUDA | 使用 CPU，可选直接求和、FFT、分泵 FFT 和 DOP853 |
| `-gpu.zip` | Windows x64、NVIDIA 设备 0 计算能力恰好为 8.9、能加载所附内核的驱动。已在 GeForce RTX 4070 Ti SUPER 上实测 | 默认 GPU，支持双精度 RK4 和两种 FFT。E02 的 RK4 预设可用 GPU，DOP853 预设需手动切换 CPU |

GPU 包含 CPU 路径和预编译的设备核。CPU 包不带 CuPy 运行库。两个包的目录名都是 `pyCME`，同时试用请分别解压到两个新目录。GPU 的可用模式数、算法限制和排错步骤见 [GPU 计算](cuda.md)。

## 解压与试算

在 ZIP 和校验文件所在目录打开 PowerShell。下面以 CPU 包为例。核对 GPU 包时，把第一行末尾的文件名改为 `pyCME-1.0.0-windows-x64-gpu.zip`。若命令报错或两份摘要不符，请停止使用这份文件。

```powershell
$zip = '.\pyCME-1.0.0-windows-x64-cpu.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'ZIP 校验失败'
}
'ZIP 校验通过'
```

1. 右键 ZIP，选“全部解压”，目标选择一个新目录。保留 `pyCME.exe` 旁边的 `_internal` 子目录和其中的运行库。
2. 双击 `pyCME.exe`，按 **F5** 运行默认单孤子扫频，完成后应显示 95,200 步、4,761 帧。快速验证可选“示例 → 七模短时验证”，按 F5 运行 80 步，得到 81 帧。选择“示例 → 固定功率扫频”可打开[另一组固定功率实验](fixed-power.md)。
3. 用“文件 → 另存项目”保存输入参数。在“文件 → 导出”中，选择“结果 HDF5”，用分层数据格式第 5 版（Hierarchical Data Format version 5，HDF5）保存整条轨迹。选择“当前帧频谱 CSV”，用逗号分隔值（comma-separated values，CSV）保存选中时刻的频谱。在程序目录外选择新文件名。中止后可以导出已计算的样本。
4. 关闭程序后可移除解压出的 `pyCME` 文件夹。保留另存的项目和结果。

## 语言、设置与更新

首次运行时按系统语言选择界面。通过“设置 → 语言”切换简体中文或英语。“全局偏好”管理显示和计算选项。“将当前参数设为新建工程默认值”按实际器件和独立归一化项目分别保存。若有实测数据，在当前源码版从“文件 → 导入 → 模式表 CSV”开始，见[项目与扫描指南](projects.md)。

当前源码版可在同一工作区打开 10 个工程或案例，手动提交的计算按顺序排队。按 F5 提交，按 Shift+F5 可撤回或取消本页任务。调参比较时用 Ctrl+Shift+D 复制页面。多次对照可在源码环境运行教材脚本。此前解压的便携版保留打包时的界面和文件格式，不能直接使用新版工程或内核。

“帮助 → 关于 pyCME”显示当前版本和构建信息。只有点击“帮助 → 检查更新”才会查询 GitHub 正式版本，启动和仿真时不会自动检查。若有新版，请自行下载、核对校验值并解压到新目录。离线时仍可运行仿真和查阅教材。

## 复核程序运行

在解压出的 `pyCME` 目录打开 PowerShell。以下命令会在程序目录旁新建“自检 结果”。如果它已经存在，先改用新的目录名。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\自检 结果"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码 0 且 `report.json` 中的 `status` 为 `passed`，表示七模轨迹已与直接求和参考比较，固定功率扫频已完成取消、重新运行和结果回读。完整扫频应有 641 个采样点、32000 步。取消时保留的样本数会随计算机调度而变化。

另请核对 `runtime.backend`，CPU 包应为 `cpu`，GPU 包应为 `cuda`。后者还会记录设备、CuPy 版本、驱动接口、运行时版本和内核标识。GPU 自检需要真实设备。没有兼容显卡时请用 CPU 包自检。

可将自检选项换成 `--self-test-panel` 并指定新目录。它会检查归一化、三路泵浦路径、回读和末态续算。通过时 `report.json` 中 `pumps` 为 3，`hold_steps` 为 10。单次 HDF5 可通过“文件 → 打开项目”重读。

退出码 1 时查看报告中的 `error`。退出码 2 时检查参数个数、路径、同名目录和写入权限。若程序未能启动，先核对 ZIP 校验值和解压目录是否完整。排查环境差异时，`BUILD.json` 记录了源码提交、Python 和构建环境，`binaries.json` 记录了本地运行库的相对来源。CPU 包的构建环境可能装有 GPU 依赖，实际解压目录不带 CuPy 和设备核。

## 使用文献示例与教材脚本

从“帮助 → 离线教程”或 F1 开始，先看模振幅、归一化、数值计算和观测量，再选 E01 至 E12。在案例页按 F1 或点右下角的“离线教程”，可直达对应章节。如果浏览器关联不可用，可在解压出的 `pyCME` 文件夹中打开 `_internal\examples\guide\zh\index.html` 或 `_internal\examples\guide\en\index.html`。两份超文本标记语言（HyperText Markup Language，HTML）文件可各自离线阅读，公式、练习和数据无需网络，论文原文链接需另行访问。按斜杠搜索术语、公式和作者。打印整书时可按 A4 排版，纸版会展开推导和书末选答。在线入口为[中文版](https://notes.psiqaq.cn/pyCME/guide/zh/)和[英文版](https://notes.psiqaq.cn/pyCME/guide/en/)。在线版中可悬停、用键盘聚焦或轻触带点线的词查看解释。v1.0.0 随包教材早于这次更新，未包含该功能。

只想读图时，可以在手册 E03 选择观察时刻，点“载入 1000 条频数”。再切换到“累计比例”，观察实测分布与论文估读的最大差。E04 在判读练习后提供四条截线，标注程序未定的区域。这两项都使用手册内已有的数据，打开页面不会启动仿真。

要自己计算，打开当前教材的 E03 或 E04，点击“导出 .py”。在安装好 pyCME 的源码环境中运行导出的脚本，或按[项目指南](projects.md#e03-与-e04-的脚本)从仓库运行同一份源代码。便携程序可供阅读与单次计算，运行 Python 脚本还需要独立的源码环境。

### 可选的文献预设自检

在解压出的 `pyCME` 目录执行。程序逐一打开 E01–E12 内置预设，检查中英文教材定位、单次运行及 HDF5 保存和重开，运行时间可能较长。自适应 E02 使用 CPU，其余按所选后端。为每项存档留出空间，输出目录须为新目录。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\示例 自检"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码含义同上。查看新目录内的 `report.json`。`presets` 记录各预设的步数、帧数、后端、文件名和 `reopened` 状态。检查 `worker_stopped` 为 `true`。自检范围限于操作流程与数据一致性，数值收敛、孤子稳定性和文献对照另行验收。
