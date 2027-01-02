# 实验索引与资料来源

从问题出发查[实验](#example-index)，拿到编号直接查[工程和研究方案](#step-J-2)。找图时可用[全书图目](#step-J-3)。复算先读[数据说明](#step-J-4)。练习后再查[独立自测](#reader-check)、[按章选答](#answers)或[书目](#bibliography)。

<!-- anchor:example-index -->

## J.1　按现象、作者和实验编号查阅

下表按全书阅读顺序排列。作者栏列出切入问题的论文。每个实验开头说明论文研究了什么、证据来自哪几幅图。方括号回到文末条目，条目后的章号再带回引用处。

| 实验 | 想解释的现象 | 查论文 | 先读原理 |
|---|---|---|---|
| [E01](#E01) | 哪对侧带先增长？ | Herr, Godey [@cav-herr2012] [@sol-godey] | [13](#threshold) |
| [E05](#E05) | 脉宽怎样随失谐缩放？ | Coen & Erkintalo [@sol-coen] | [19](#pulse) |
| [E09](#E09) | 单峰在呼吸吗？ | Yu, Lucas, Bao [@sol-yu] [@case-lucas2017] [@case-bao2016] | [20](#stability) |
| [E02](#E02) | 台阶对应几个脉冲？ | Herr, Guo [@cav-herr2014] [@sol-guo-switch] | [21](#multiple) |
| [E12](#E12) | 峰为何漂移？ | Cherenkov, Herr [@sol-cherenkov] [@sol-herr-mode] | [22](#recoil) |
| [E03](#E03) | 千次统计的分母是什么？ | Jaramillo-Villegas [@sol-jaramillo] | [25](#statistics) |
| [E04](#E04) | 怎样判断工作区间？ | Jaramillo-Villegas, Qi [@sol-jaramillo] [@case-qi2019] | [26](#grid) |
| [E10](#E10) | 初始增益决定最终周期吗？ | Qi [@case-qi2019] | [14](#turing) |
| [E06](#E06) | 暗谷可以有几种宽度？ | Xue, Parra-Rivas [@sol-xue-dark] [@sol-parra-fronts] | [27](#states) |
| [E07](#E07) | 移频怎样改变起振？ | Xue [@sol-xue-dark] | [28](#crossing) |
| [E08](#E08) | 新梳光从哪个端口取出？ | Xue [@sol-xue-efficiency] | [29](#conversion) |
| [E11](#E11) | 只移动泵模能提高效率吗？ | Helgason [@case-helgason2023] | [29](#conversion) |

想看一趟扫描中脉冲的来去，先选默认的[孤子形成与消失](#run-soliton_sweep)。练习读单帧用[七模短时验证](#run-seven_modes)。对比停扫之后的演化，用[固定功率扫频](#run-fixed_power)。若只想核对量纲，可直接查[附录 I](#I)。

## J.2　按任务选工程或脚本

**只想看结果。** 点击下方标题就能读正文、实算图和图注。教材离线可用，查看和下载均不会执行代码。

**在桌面程序运行一次。** 这里有四个基础工程和 56 个文献预设。按 `/` 搜索作者或标题，复制工程编号，在“示例 → 查找教材示例…”中粘贴。按 F5 运行，F1 回到相应参数行。要对照同齿两束光，打开[多泵浦独立路径](#run-multi_pump)。

**重画对照图。** [脚本目录](#script-index)列出三条单次调用、[续算误差](#script-controlled-restart)和[采样间隔](#script-controlled-grid)两组数值实验，以及 28 组附图和 CSV 的本机对照。33 个入口共用七个 Python 文件。点“导出 .py”，展开“运行环境与命令”，用该条目的参数运行。同名文件内容相同，只下载一次即可。[抗扰稳定性](#script-sweep-stability)从同一单孤子开始，[初场微扰](#script-sweep-initial)给同一初场加扰动，[捕获鲁棒性](#script-sweep-capture)则从不同噪声开始。三组的分母分开计算。正文的短程序也可就地导出。

**交给 Agent。** 从仓库根目录读取 UTF-8 文件 `examples/guide/script-index.json`。按 `id` 找到 `scripts` 中的案例，用 `chapter` 匹配 `chapters` 的 `id`。`files["zh-CN"]` 和 `files["en"]` 指向两版正文及实验材料。`anchor` 定位离线超文本标记语言（HyperText Markup Language，HTML）页面。`examples` 给出单次输入的 `path` 或 `preset`，`snippets` 的 `source` 保留各段短程序。

例如选择 `E04-study`。先读 `purpose` 和 `caption`，打开 `table` 看能量与分类，打开 `fields` 看复振幅，`figure` 是原样放进书里的可缩放矢量图（Scalable Vector Graphics，SVG）。要重新计算，先检查 `path` 指向的脚本和 `args`。由项目解释器按参数数组运行脚本，保留退出码、标准错误、实际后端、输出记录和未定结果。每次用新的输出目录。无需解析整本 HTML 或从图中反推数值。

**运行环境。** 脚本需要同版 pyCME 源码和 Python 3.12 或更高版本。下面均以仓库根目录为当前目录。已有项目环境可直接运行验证命令。若首次配置，请在允许安装依赖的环境用项目锁文件配置 CPU 环境。

```text
uv sync --frozen --no-dev
```

Windows PowerShell 在源码根目录核对环境并做一次七模短算。

```powershell
.\.venv\Scripts\python.exe -c "import pycme, numpy, scipy, h5py"
.\.venv\Scripts\python.exe -m pycme run examples/seven_modes.json
```

macOS 或 Linux 把解释器换为 `./.venv/bin/python`。先确认状态为 `completed`、80 步、81 帧。CUDA 仅用于已配好设备和同版内核的环境，详见[后端选择](#gpuWindows)。同一脚本可去掉 `--backend cuda` 用 CPU 跑。若出现模块缺失，先核对当前目录和解释器。若输出文件已存在，改用新目录保留上一次结果。

<!-- directory -->

## J.3　图表、原文位置与使用说明

**本教材公开供学习和研究使用。** 文献中的研究问题、方法和结论用本书语言讲解。各实验在关键处用引号保留英文原词或短句，紧接中文释义及出处。引号外对条件的分析、反例与换算由本书补充。论文作者的判断、从图上估读的值、复算和教学假设各自标明。读数不同，先比论文版本、图号、横纵轴、制备方法与观察时间。

| 类型 | 本书如何标记 | 适合引用的范围 |
|---|---|---|
| 原文结果 | 列作者、图号、原文参数和文献编号 | 原作者在该版本中给出的结论 |
| 解析推导 | 写清参考系、减掉的项、边界条件和单位 | 假设成立时的公式或渐近关系 |
| 图上估读 | 说明读数位置、取整和误差 | 估读分辨率允许的差异 |
| pyCME 实算 | 标明预设、设备、种子、数值设置和时刻 | 该项试验已覆盖的输入与指标 |
| 教学示意 | 解析曲线、假想示例或交互演示 | 理解关系或设计实验，不能冒充实测 |

### 原图怎样使用

九篇论文的 19 幅原图按各自标明的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 条件收入。每幅图下列作者、题名、图号、来源、许可和处理方式。图下的中文或英文读图说明由本书另写。Guo 等的四幅图由出版版 PDF 整图渲染，保留分图和标签。需要看细节时，点图或用键盘聚焦后按回车，按 Esc 返回。

再次使用这些图时，请保留相应署名、来源和许可链接，并标出自己的改动。学习用途说明不改变单项素材的许可。无明确转载依据的图只给出定位、关键读法和可独立计算的图示。例如[台阶实验](#E02)按 Herr 等的论文说明读图，用本地扫描复算，[暗谷实验](#E06)另从两支连续波制备初态。书内不附整篇论文、扫描页或私人批注。

### 全书图目

图号属于本书。带论文图号和许可标识的条目可跳到原图，其余条目指向推导图、仪器示意、读数或教学实验。

<!-- illustrations -->

## J.4　教学数据和复算条件

阅读本书只需当前语言的 HTML。图内的交互使用解析公式或预存数组，控件不会改动桌面项目。要另做实验，按各节的预设行进入程序。手工更改后另记参数、版本、求解器、后端、初态、种子、时间网格、模式窗和运行状态。

下面的命令只供有源码的读者复算。在已配置的项目 Python 环境中，从仓库根目录运行。带“替换”的命令会改动 `examples/guide/data/` 中同名教学数据，在独立的工作副本中运行，保留原读数作对照。重新生成数据不会自动改变已构建的 HTML。

| 读数 | 内容与条件 | 复算入口和输出 |
|---|---|---|
| [3](#seven) | 7 模的 81 帧复场，教学输入 | `python -m examples.seven_modes` 打印 JSON，原表 `seven.json` |
| [18.1](#step-18-1) | 固定功率扫频。97 模、641 帧、32 000 步，保留七个代表帧的复场 | `python -m examples.guide.data.scan` 替换 `scan.json` |
| [18.6](#step-18-6)、[20.5](#step-20-5)、[25.6](#step-25-6) | CPU 与 CUDA 各一条 4761 帧连续扫频、18 条恢复记录及 27 条捕获记录（含 1 条基准、18 条初场微扰、8 条新噪声） | `python -m tools.guide.soliton_data measured.json --compute` 另写一份数据，须有两个后端。仅检查主例用 `python -m examples.soliton_sweep --run` |
| [18.8](#step-18-8) | 4,761 对同帧复场、7 组 CPU 重启对照、8 个增长率估计、含种子 5 的 36 条扫频 | [导出脚本和两张表](#script-sweep-sensitivity)。示范种子单列。`trajectory.csv` 的 `aligned_L2` 留空表示该帧没有做平移。 |
| [24](#sensitivity) | 从停扫帧接续的 401 个时刻，局部与连续半步 | `python -m examples.guide.data.restart` 替换 `restart.json` |
| [31](#goals) | 两个种子，各四组 CPU 计算 | `python -m examples.guide.data.controlled` 打印对照。加 `--write-traces` 替换 `controlled.json` |
| [32](#evidence) | 两种扫速的预检与独立示例 | `python -m examples.guide.data.scanrate` 替换 `scanrate.json` |

### E01–E05 的来源

- [E01](#E01) 受控组两帧，噪声组五帧，另有 201 个时刻的最强非泵强度。`python -m examples.guide.data.sidebands` 替换 `sidebands.json`。模强度保存十位有效数字。
- [E02](#E02) 在论文器件参数上补充扫描时序。`python -m examples.guide.data.staircase --out steps` 计算 CPU 的 DOP853（种子 42、43）与 RK4（42），加 `--backend cuda` 补一条 GPU RK4（42）。每条 1001 帧。CSV 和 SVG 位于 `steps`，两个 JSON 另保留所选帧的复场。
- [E03](#E03) 的 `histograms.json` 和 `seed-transitions.json` 保留历史统计与配对汇总。`python -m examples.guide.data.histograms --paired 2` 用相同两个种子对照两种抽样顺序，省略 `--paired 2` 则按当前顺序运行八条，另写 `histograms-current.json`。汇总不能用于逐帧收敛检查。
- [E04](#E04) 与 E03 共用[器件约定](#ringUnits)。`python -m examples.guide.data.points` 写入四点 `points-current.json`。`python -m examples.guide.data.atlas` 写入 `atlas-current.json`，默认 3 × 3 加三条截线。`--size 17` 对应历史坐标的 289 个格点和 51 个补点。这三条 E03、E04 命令默认用 CUDA，均可加 `--backend cpu` 和 `--out` 指定后端和新文件。
- [E05](#E05) 的六个制备点用 `python -m examples.guide.data.scaling` 打印，另给未占用的输出文件名可新建表。`scaling.json` 只含所列条件的核心附近强度与读数。
- [GPU 窗口表](#gpuWindows)的 `windows.json` 保存早期合批耗时中位数，单位为毫秒。`python -m benchmarks.mode_cost --modes 97 --batches 1` 可测当前单次调用。增加次数会逐条运行，耗时不可直接与表中合批比较。

### E06–E12 的来源

[E06](#E06)、[E07](#E07) 和 [E08](#E08) 合用 `darkCases.json`。`python -m examples.guide.data.dark_cases` 用 CPU 计算 21 个预设、五个同窗对照、三个宽度扩展和三个起振对照，另写 `dark-cases-current.json`。只保留实验所需的波形和读数。

实验图使用 [E09](#E09) 的 Yu 和 Bao 末段轨迹、[E10](#E10) 的 64 对选态与一个八脉冲对照、[E11](#E11) 的 22 点频移对照和两张 9 × 9 网格，以及 [E12](#E12) 的三个固定失谐预设。频谱的 0 dB 对应各帧最强的非泵线，−120 dB 仅为绘图下限。环上波形从 4096 点中等距抽取 256 个点。频带、峰位和速度均在抽取前测量。

从源码根目录执行 `python -m tools.guide.dynamics_data measurements.json --small`，可用 CPU 试算三对初场和 3 × 3 网格。省略 `--small` 可按上面的历史密度重算。附带的大表只对 E10 的 64 对使用 CUDA，复算这部分时可加 `--selection-backend cuda`。新配的 SVG 与 CSV 来自[脚本目录](#script-index)所列的精简实验，条件见各图下方。涉及论文曲线时请核对图号、参数、归一化及估读精度。

`dynamics.json` 的教学输入与细化设置分别判断。23 个教学输入中，11 个未达到全程复场要求。另做的 11 个细化输入有各自的步长和窗口结果，不能倒过来替原输入通过检查。

## J.5　独立自测、选答和参考文献

<!-- anchor:reader-check -->

### 独立完成一次小研究

先不看答案。第一次读微腔，先从七模图读出泵模变化，再做第 1、4 题。学过光学，试第 2、3 题。复查论文，试第 5、6 题。离线时用书内已有数据，另做仿真时把新读数单列。

先记下软件版本、设备、预设和改动的字段。每一题都留一张图、一段推导或一个能复核的数字。可请同学读你的记录，看看他能否知道你测到了什么，还有哪一步需要补证。

| 任务 | 交给同学的记录 |
|---|---|
| 运行第一条轨迹 | 用固定功率扫频，指出停扫和结束的时刻。保留一段末态记录，解释单个峰区是否足以确认稳定孤子 |
| 从 CME 得到 LLE | 写出一项四波混频的下标关系，再把损耗、二阶色散、Kerr 和泵浦逐项投影到角域。声明变换方向和近似 |
| 做两次独立估计 | 在 E01 的 $\rho=1.2$ 条件下找最大增益的整数模对。另取 $D_1/2\pi=100$ GHz、$d_2=0.12$ 和 $\alpha=3.1$，估计窄脉冲核心的强度半高宽。两个问题对应不同条件 |
| 解释同谱异场 | 构造两条模态光子数谱相同、复场不同的解。再给出一个不能用整体平移解释的观测变化 |
| 比较两个扫速 | 写清单孤子判据、种子如何配对、停止后何时测量、如何报告未知和失败。估计采样误差，再独立检查离散误差 |
| 选择合适的模型 | 一篇论文把反向扫描时台阶的跳变归因于温度反馈。列出无热模型能做的对照，以及该模型无法识别的机制 |

记录第一次卡住的位置。若靠查阅才完成某题，标出帮助你纠正判断的那条公式或图。最后用[自测核对要点](#reader-key)检查，再换一组参数试一次。

[直接查阅练习选答](#answers)

<!-- solutions -->

<!-- anchor:bibliography -->

### 参考文献

文献按首次引用排序。每个条目后的链接对应一次引用。外部论文链接仅供进一步核对。

<!-- references -->
