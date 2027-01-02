# Windows x64 便携版 · 1.1.0

[English](en/windows.md) · **简体中文**

[下载 1.1.0](https://github.com/psiQAQ/pyCME/releases/tag/v1.1.0)。中央处理器（central processing unit，CPU）和图形处理器（graphics processing unit，GPU）共用一个 102.56 MiB（mebibyte，1 MiB 为 1,048,576 字节）的程序包，首次启动默认使用 CPU。程序未签名，请保留系统安全检查。256 位安全散列算法（256-bit Secure Hash Algorithm，SHA-256）用于核对文件完整性。

**1.1.0 的验证范围。** 从英伟达（NVIDIA）GeForce RTX 20、40、50 系消费级显卡中各选一张，均通过 Windows [源码自检](cuda.md)。同一份 ZIP 已通过 [GitHub Actions 自动检查](https://github.com/psiQAQ/pyCME/actions/runs/53274040519)，并在 Windows 10 的 20 系和 Windows 11 的 40 系显卡上通过验收。50 系仅测了源码。30 系内核已随包提供，尚未实卡测试，待有资源后补测。

使用或转发便携版前，请阅读[第三方组件条款](../tools/windows-components.txt)。微软运行库与可选的 NVIDIA 统一计算设备架构（Compute Unified Device Architecture，CUDA）组件的条款各自适用于相应组件。Qt 及其 Python 绑定的对应源码和动态库替换方法也列在该文件中。pyCME 自身的源码继续采用 [麻省理工学院（Massachusetts Institute of Technology，MIT）许可证](../LICENSE)。

## 在哪里找便携包

运行 1.1.0 只需要前两项。GitHub 自动生成的项目源码另列。

| 文件 | 用途 |
|---|---|
| `pyCME-1.1.0-windows-x64.zip` | 程序、全部四种内核、中英文离线教材和显卡自检脚本 |
| `pyCME-1.1.0-windows-x64.zip.sha256` | 核对下载完整性 |
| `pyCME-1.1.0-qt-sources.zip` | 五份未修改的 Qt、PySide 和 Shiboken 对应源码压缩包及内部校验清单 |

[解压与试算](#解压与试算)无需另装 Python。自行构建时，成品位于仓库 `dist\`。每次构建使用 `build\windows\` 下的新目录，保留 `guide.log`、`build.log` 和 `nvcc.log`。打包会重新生成并核对两种语言的离线教材。

### 自行构建便携包

在 Windows x64 上准备 Git、uv、Python 3.12.13 和 Node.js 24。在干净的 Git 仓库根目录打开 PowerShell。构建器会核对组件的确切版本，从已装的微软 x64 运行库 14.44.35211 的安装包缓存读取原件。也可以将 `PYCME_CRT_DIR` 指向包含 [windows_runtime.py](../tools/windows_runtime.py) 所列五个动态链接库（dynamic-link library，DLL）原件的目录。对外分发前请核对相应的再分发权限。

按[教材构建说明](../examples/guide/README_zh.md)准备工具。在 Visual Studio 2022 的 x64 开发者 PowerShell 中选择 Microsoft Visual C++（MSVC）14.39 或 14.29。将 `CUDA_PATH` 指向 CUDA Toolkit 12.8.1 的安装目录，核对 `nvcc --version` 显示 V12.8.93。第一条命令保留额外的软件包，构建器会检查锁定环境。建议用干净的检出目录。npm 会替换 `tools/guide/node_modules`。最后两条命令下载缺失的源码和许可文件。

```powershell
uv sync --locked --inexact --python 3.12.13 --extra gui --extra gpu --group build
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
.\.venv\Scripts\python.exe -B tools/windows_sources.py --fetch
.\.venv\Scripts\python.exe -B tools/windows_notices.py build/notice-inputs
```

审核许可后按顺序执行，每条命令成功后再执行下一条。每次为构建指定新目录。打包验证成功会替换 `dist` 中同版本、同类型的 ZIP 和校验文件。若旧实验依赖某次具体构建，请先保留对应的 ZIP 和校验文件。

```powershell
.\.venv\Scripts\python.exe -B tools/build_windows.py build/windows/v1.1.0
.\.venv\Scripts\python.exe -B tools/package_windows.py build/windows/v1.1.0 build/notice-inputs
.\.venv\Scripts\python.exe -B tools/check_windows_release.py dist
```

最后一条命令要求目录中恰好有上述三项。请使用独立的检出目录，避免改动其他版本或研究文件。

### 核对同一份程序包的两份实卡报告

GitHub Actions 用 `--exercise` 运行 CPU 自检、三泵浦与续算、56 个预设和五阶段扫频，检查无可用驱动时 GPU 请求会明确失败。要核对 1.1.0 的实卡结果，在指定的 RTX 20 系和 40 系实卡上分别用同一份 ZIP [运行显卡自检](#复核程序运行)。发布校验器会核对两台验收设备的具体型号。把两份 `report.json` 保存在 `dist` 之外，在构建该 ZIP 的 Git 提交下运行以下命令。将示例路径换成实际位置。

```powershell
$series20 = '.\reports\rtx-20\report.json'
$series40 = '.\reports\rtx-40\report.json'
.\.venv\Scripts\python.exe -B tools/check_windows_release.py dist --reports $series20 $series40
```

报告顺序不限。校验器会核对程序包摘要、提交、显卡型号、内核和数值结果。两张卡均通过时退出码为 0。源码报告、重复型号或其他版本的报告会被拒绝。更换 ZIP 后需在两张卡上重测。机器报告只保留在本地。

## 选择计算设备

定步长四阶龙格–库塔法（fourth-order Runge–Kutta method，RK4）可以用快速傅里叶变换（fast Fourier transform，FFT）计算 Kerr 混频。需要自适应 Dormand–Prince 8(5,3) 方法（DOP853）或直接求和时选 CPU。

首次启动选中 CPU，无需 NVIDIA 驱动。若有[符合条件的显卡](cuda.md)，打开 **仿真 → 计算后端 → GPU · CUDA**，核对设备列表中从 0 开始的编号和型号。CUDA 只运行支持的双精度 RK4 与两种 FFT。没有对应内核、驱动或设备时，任务会明确失败。请排查设备或手动选择 CPU。

## 解压与试算

在 ZIP 和校验文件所在目录打开 PowerShell。以下命令以 1.1.0 为例。使用旧版时把文件名换成实际下载的文件名。若命令报错或摘要不符，请停止使用这份文件。

```powershell
$zip = '.\pyCME-1.1.0-windows-x64.zip'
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

首次运行时按系统语言选择界面。通过“设置 → 语言”切换简体中文或英语。“全局偏好”管理显示和计算选项。“将当前参数设为新建工程默认值”按实际器件和独立归一化项目分别保存。若有实测数据，从“文件 → 导入 → 模式表 CSV”开始，见[项目与扫描指南](projects.md)。

1.1.0 可在同一工作区打开 10 个工程或案例，手动提交的计算按顺序排队。按 F5 提交，按 Shift+F5 可撤回或取消本页任务。调参比较时用 Ctrl+Shift+D 复制页面。多次对照可在源码环境运行教材脚本。此前解压的便携版保留打包时的界面和文件格式，不能直接使用新版工程或内核。

“帮助 → 关于 pyCME”显示当前版本和构建信息。只有点击“帮助 → 检查更新”才会查询 GitHub 正式版本，启动和仿真时不会自动检查。若有新版，请自行下载、核对校验值并解压到新目录。离线时仍可运行仿真和查阅教材。

## 复核程序运行

在解压出的 `pyCME` 目录打开 PowerShell。以下命令会在程序目录旁新建“自检 结果”。如果它已经存在，先改用新的目录名。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\自检 结果"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码 0 且 `report.json` 中的 `status` 为 `passed`，表示七模轨迹已与直接求和参考比较，固定功率扫频已完成取消、重新运行和结果回读。完整扫频应有 641 个采样点、32000 步。取消时保留的样本数会随计算机调度而变化。

默认的 `--self-test` 使用 CPU，报告的 `runtime.backend` 应为 `cpu`。检查指定的显卡时，请保留原始程序 ZIP，在解压出的 `pyCME` 目录运行下列命令。按实际位置调整 ZIP 路径，使用尚未创建的输出目录，放在程序目录之外。

```powershell
.\test-gpu.ps1 -Device 0 -Archive ..\pyCME-1.1.0-windows-x64.zip -Output "..\GPU 0"
```

脚本核对实际文件和内核后，检查七模、取消与回读、多泵浦、续算、30 种窗口与算法组合以及五阶段扫频。它会计算一次 CPU 参考。检查 `summary.md` 和 `report.json`，确认 `device_index`、`compute`、驱动接口、绑定版本、内核和 ZIP 摘要。查看 `trajectory.svg` 和 `trajectory.csv`，查看全程轨迹敏感性。长轨迹越过 10⁻⁶ 只标记分离时刻。[数值验收](cuda.md#数值验收与轨迹敏感性)分别检查短窗和物理观测量。若本机策略限制脚本执行，可按随包的《使用说明》直接运行可执行文件的 `--self-test-gpu` 入口。

可将自检选项换成 `--self-test-panel` 并指定新目录。它会检查归一化、三路泵浦路径、回读和末态续算。通过时 `report.json` 中 `pumps` 为 3，`hold_steps` 为 10。单次 HDF5 可通过“文件 → 打开项目”重读。

退出码 1 时查看报告中的 `error`。退出码 2 时检查参数个数、路径、同名目录和写入权限。若程序未能启动，先核对 ZIP 校验值和解压目录是否完整。排查环境差异时，`BUILD.json` 记录了源码提交、Python 和构建环境，`binaries.json` 记录了本地运行库的相对来源。

## 使用文献示例与教材脚本

从“帮助 → 离线教程”或 F1 开始，先看模振幅、归一化、数值计算和观测量，再选 E01 至 E12。在案例页按 F1 或点右下角的“离线教程”，可直达对应章节。如果浏览器关联不可用，可在解压出的 `pyCME` 文件夹中打开 `_internal\examples\guide\zh\index.html` 或 `_internal\examples\guide\en\index.html`。两份超文本标记语言（HyperText Markup Language，HTML）文件可各自离线阅读，公式、练习和数据无需网络，论文原文链接需另行访问。按斜杠搜索术语、公式和作者。打印整书时可按 A4 排版，纸版会展开推导和书末选答。在线入口为[中文版](https://notes.psiqaq.cn/pyCME/guide/zh/)和[英文版](https://notes.psiqaq.cn/pyCME/guide/en/)。1.1.0 的离线版和在线版均可悬停、用键盘聚焦或轻触带点线的词查看解释。v1.0.0 随包教材早于这次更新，未包含该功能。

只想读图时，可以在手册 E03 选择观察时刻，点“载入 1000 条频数”。再切换到“累计比例”，观察实测分布与论文估读的最大差。E04 在判读练习后提供四条截线，标注程序未定的区域。这两项都使用手册内已有的数据，打开页面不会启动仿真。

要自己计算，打开当前教材的 E03 或 E04，点击“导出 .py”。在安装好 pyCME 的源码环境中运行导出的脚本，或按[项目指南](projects.md#e03-与-e04-的脚本)从仓库运行同一份源代码。便携程序可供阅读与单次计算，运行 Python 脚本还需要独立的源码环境。

### 可选的文献预设自检

在解压出的 `pyCME` 目录执行。程序逐一打开 E01–E12 内置预设，检查中英文教材定位、单次运行及 HDF5 保存和重开，运行时间可能较长。自适应 E02 使用 CPU，其余默认用 CPU，在参数末尾加 `--device 0` 可指定显卡。为每项存档留出空间，输出目录须为新目录。

```powershell
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\示例 自检"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode
```

退出码含义同上。查看新目录内的 `report.json`。`presets` 记录各预设的步数、帧数、后端、文件名和 `reopened` 状态。检查 `worker_stopped` 为 `true`。自检范围限于操作流程与数据一致性，数值收敛、孤子稳定性和文献对照另行验收。
