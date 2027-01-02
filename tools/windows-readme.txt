pyCME 1.1.0 · Windows x64

使用前请阅读 COMPONENTS.txt 和 NOTICE.txt 中的第三方组件条款。
核对同名 .zip.sha256 后，完整解压 ZIP。保留 pyCME.exe 旁边的 _internal 目录。
双击 pyCME.exe。在“设置 → 语言”选择简体中文或 English。按 F1 打开离线教材。
“帮助 → 检查更新”仅在点击后访问 GitHub，不会自动下载或安装。
请将项目和导出结果保存在程序目录之外。关闭窗口后可移除解压目录。

{GPU}

第一次运行
默认加载“孤子形成与消失”，按 F5 才开始计算。
先在“示例”选择“七模短时验证”，再按 F5。应完成 80 步，得到 81 个样本。
从“示例”选择“固定功率扫频”，运行后应得到 641 个样本和 32000 步。
拖动滑块查看各时刻的频谱与快时间波形。示例为合成数据，峰数不能直接判定孤子数。
按 Shift+F5 取消会保留已算出的样本。从“文件”导出 HDF5 保存整段结果，导出频谱保存当前时刻的 CSV。
修改参数后先重新运行，再导出对应结果。保存时请使用新文件名。

新建与输入光路径
“新建”可选择实际器件或独立归一化工程，在节点表分别设置入射功率或驱动强度 X。
首次从工程切到归一化时复制当前参数。两侧分别编辑和保存，切回工程保留原值。
工程功率用 mW，失谐用 MHz，泵浦相位填整周的比例。可输入 D₂ 至 D₅ 或导入色散 JSON。
最多开 10 个工程或案例页。F5 提交后锁定输入，Ctrl+Shift+D 复制一份继续改。
所有标签页共用队列。Shift+F5 可撤回本页的排队任务或取消运行。
在“示例”选择“多泵浦独立路径”。每束光都可指定梳齿、初相位、失谐和功率节点。
在“积分设置与采样”选择 RK4 步长和每隔多少步输出一帧。仅改变采样间隔不会改变积分步数。
选中一个已保存帧，可从该帧的复场和累计泵浦相位继续停扫计算。

十二组文献示例
选“帮助 → 离线教程”。从模振幅、归一化、数值计算和测量读起，
也可以直接选择 E01 至 E12。每个案例都列出文献背景、公式推导、操作和判读限制。
在案例页按 F1 或点右下角的“离线教程”，进入对应章节。
用斜杠搜索术语、公式或作者。打印整书会展开推导与选答。
教材内含全部数学字体和读图数据。阅读无需网络，外部论文链接除外。
若本机没有关联浏览器，请用浏览器打开 _internal\examples\guide\zh\index.html 或对应的 en\index.html。

在教材附录 J 选择脚本，点“导出 .py”。同页可查看源代码、环境与命令，下载复算图的数据。
计算需另备对应版本的 pyCME 源码和 Python 环境。仿真程序只载入单次工程，不执行下载的脚本。
复算时保留初场、相位、版本和实际使用的设备信息。峰区数不能单独证明孤子稳定。

自检
在解压出的 pyCME 目录打开 PowerShell，使用现有父目录下尚不存在的输出路径。
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\自检 结果"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

退出码 0 表示成功。请在自检目录查看 report.json、项目、结果和扫频图。
退出码 1 表示计算或读写检查失败，请查看报告中的 error。
退出码 2 表示参数或输出目录不可用，请检查权限、路径和同名文件。
如未生成报告，请确认已完整解压，并核对 ZIP 旁的 SHA-256 记录。

可选的参数面板、多泵浦与续算自检
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-panel "..\扫描 自检"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

可选的文献预设自检
这项检查耗时较长，只在明确执行下列命令时启动。请保留一个新的输出目录名。
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\示例 自检"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

程序检查双语离线章节、教学预设、运行与回读。输出包括 report.json 和各预设的 HDF5。
退出码含义同上。
程序运行通过只说明这些操作能完成。科研结论、数值收敛和人工判读请另看各章。

本包未签名。请保持系统安全功能开启。
应用源码版本、构建环境和运行库清单见 BUILD.json、binaries.json 和 NOTICE.txt。

可选的显卡自检

请保留原始程序 ZIP，在 pyCME.exe 所在目录打开 PowerShell，按实际位置指定
原始压缩包。输出目录必须在程序目录之外，且尚未创建。

.\test-gpu.ps1 -Device 0 -Archive ..\pyCME-1.1.0-windows-x64.zip -Output "..\显卡 0"

如脚本策略限制执行，请保留策略，直接运行程序的自检入口。
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-gpu "..\显卡 0" --device 0 --archive "..\pyCME-1.1.0-windows-x64.zip"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

自检会逐项核对解压文件，运行 15 种模式窗的两种 FFT 算法，并检查默认扫频
和短时间停扫。阅读 summary.md 和 report.json。trajectory.csv 和 trajectory.svg
保留未对齐的 CPU 与 GPU 全程误差。全程误差越过 1e-6 只用于定位分离时刻。
短时停扫须满足 1e-6，呼吸周期变化须在 2% 内，峰值、宽度和能量各在 1% 内。
