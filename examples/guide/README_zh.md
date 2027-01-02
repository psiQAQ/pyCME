# 从光学微腔到耗散孤子

[English](README.md) · [在线阅读中文版](https://notes.psiqaq.cn/pyCME/guide/zh/)

《耦合模方程理论与 pyCME 数值实验》的章节、插图和离线实验都在这里维护。**阅读便携版**时，在 pyCME 的“帮助”菜单点“离线教程”，或直接用浏览器打开解压目录中的 `_internal\examples\guide\zh\index.html`。中文与英文教材分别是单个文件，可独立复制。保留相邻的 zh 和 en 两个目录时，可以在同一章节或公式之间切换。打开它不需要联网、Node.js、TeX、Python 或本地服务器。主动打开论文链接才需要网络。

在线版和重新构建的离线教材在全书首次使用缩写时给出全称。鼠标悬停在带点线的词上、用键盘聚焦或轻触即可查看释义，按 Esc 关闭。v1.0.0 原始压缩包里的教材尚无这项功能。

按 `/` 查找中文术语、作者或 LaTeX 片段，例如 `\kappa`。点击式号可定位公式，鼠标移入公式或用 Tab 聚焦后可复制源码。文献表的“引用位置”可返回正文。按 Esc 清空搜索。选择“展开全书”连续阅读。“打印整书”按 A4 输出，自动展开推导和书末选答，交互图打印当前选择及读数。纸版定位使用章节、图表和公式号。

## 从哪一章开始

**看同一个场怎样扫出孤子。** 打开 [18.6 节](chapters/18.md)的 `soliton_sweep`，对比第 3941 帧的单孤子和第 4761 帧的连续波。[20.5 节](chapters/20.md)的 `sweep-stability` 检查已形成的脉冲受扰后能否恢复。[25.6 节](chapters/25.md)的 `sweep-capture` 检查换一份噪声再扫时能否捕获单孤子。书中可对照中央处理器（central processing unit，CPU）与图形处理器（graphics processing unit，GPU）的实算记录。后者使用 NVIDIA 统一计算设备架构（Compute Unified Device Architecture，CUDA）。程序只加载工程输入，等待手动运行。

从[卷首](chapters/preface.md)进入。全书按物理问题分为八篇，32 章中穿插 12 个实验，最后是附录 A–J。卷首详目给出先修、学完能判断什么、下一站，也可以从台阶、漂移、暗脉冲或效率反查。实验沿用程序编号，下面的查找表按编号排列。

- **先看懂图。** 从[测量光路](chapters/01.md)到[拍频](chapters/02.md)，再用[七个模式](chapters/03.md)拼出一圈波形。想看一次完整扫描，按[第 18 章](chapters/18.md)比较第 241 帧停扫和第 641 帧末态。
- **跟着推导。** 从[开放腔](chapters/04.md)和[端口](chapters/05.md)出发，补齐色散与 Kerr 效应，再读[耦合模方程](chapters/08.md)、[逐圈传播](chapters/09.md)、[平均场与模态投影](chapters/10.md)和[单位换算](chapters/11.md)。[附录 C](appendices/C.md)检查平均场近似，[附录 I](appendices/I.md)对照各家记号。
- **复查论文。** 在[附录 J](appendices/J.md)按作者或观测量选实验，核对原文条件、本地制备和读数。再查[模型边界](chapters/30.md)与[收敛判据](chapters/31.md)，按[两种扫速的配对实验](chapters/32.md)写一份有反例和限制的研究记录。[六项自测和章末选答](appendices/answers.md)提供判读依据。

## 在书和程序之间往返

1. 在本版超文本标记语言（HyperText Markup Language，HTML）文件中搜 `E05.3` 到小节，搜 `式（E05.3）` 到方程。找到 `E05-x10d10-v1`，复制编号或记下名称。
2. 在对应源码版 pyCME 选择“示例 → 查找教材示例…”。按编号或任一语言的名称打开工程。先确认输入，再按 F5。查找本身不会启动积分。
3. 用 **F1** 或“离线教程”回到原来的示例行。对改过的工程，区分书中原条件、当前输入和已计算结果。普通工程从卷首开始。

## 导出 Python 和复算图

打开本地 `zh/index.html` 或 `en/index.html`，在附录 J.2 选一个脚本，或按 `/` 搜索 `E09-study-yu`。点 **导出 .py** 后将文件存到仓库根目录，展开 **运行环境与命令**。查看和下载均不会执行代码。每幅复算图旁的 **数据 CSV** 以逗号分隔值（comma-separated values，CSV）格式提供本机原始读数。E04 另有 513 模复场表。

使用同版 pyCME 和项目的 Python 环境。仅阅读不需要 Python，计算不需要 Qt 或额外绘图库。已有源码时直接在根目录的 PowerShell 运行下面的 CPU 案例。首次配置见[项目安装说明](../../README_zh.md#从源码安装和启动)。

```powershell
.\.venv\Scripts\python.exe examples/guide/scripts/dynamics.py --case yu --out results/yu
```

若用刚下载的文件，将脚本路径改成 `.\dynamics.py`。macOS 或 Linux 使用 `./.venv/bin/python`。成功时标准输出采用 JavaScript 对象表示法（JavaScript Object Notation，JSON），`status` 为 `completed`。打开 `results/yu/dyn-yu.svg` 和 `dyn-yu.csv`，对照 [E09](chapters/cases/E09-lab.md) 中非泵模功率的振荡。加 `--full` 可复核 321 模，换一个输出目录保留上次结果。标有 `--backend cuda` 的示例需要对应内核，可改为 `--backend cpu`。

**Agent 入口**　读取 [script-index.json](script-index.json)，路径相对仓库根目录。`chapters` 中用 `files["zh-CN"]` 或 `files["en"]` 读章节和实验。`examples` 含 60 个单次输入。`scripts` 列出 3 条单次调用、2 组续算与采样对照和 28 组实算图的 `path`、`args`、`figure`、`table`、`fields`、`trace` 等可用字段。`snippets` 另含 16 段正文示例的源码，可在对应代码块上方直接导出。先核对参数，再单独启动脚本，保存返回码、标准错误和读数。比较历史大表前先核对协议。

**比较 CPU 与 GPU 的完整轨迹。** 打开 [18.8 节](chapters/18.md)的 `sweep-sensitivity`。[试验表](data/reproduction/trajectory-trials.csv)给出每次扫频的阶段与读数，[逐帧表](data/reproduction/trajectory.csv)记录 4,761 个原始差值。只在两个后端均检出单孤子的稳定窗口提供固定平移后的差值。两张表分别对应索引中的 `table` 和 `trace`。

用[复算脚本](scripts/trajectory.py)和[已配置的 CUDA 环境](../../docs/cuda.md)在源码根目录运行。用 `--device 1` 选择另一张可用显卡。只用 CPU 时省去 `--backend cuda`，可单独复算微扰和增长率。省去 `--full` 跳过半步长和八组额外初场。每次为 `--out` 指定新目录。

```powershell
.\.venv\Scripts\python.exe examples/guide/scripts/trajectory.py --backend cuda --full --out results/trajectory
```

教材公开供学习和研究使用。附录 J 的图目与各图注标明作者、来源、原图号、许可和改动。[论文原图](references/papers.json)沿用[知识共享署名 4.0（Creative Commons Attribution 4.0，CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/)，程序采用的麻省理工学院许可（Massachusetts Institute of Technology License，MIT 许可）不适用于这些原图。其余比较采用独立推导、计算、示意或有出处的读数，具体条件见各实验。

| 文献案例 | 物理背景与推导 | 操作和现有证据 |
|---|---|---|
| E01 | [第一对边带的位置](chapters/cases/E01.md) | [增益与起振先后](chapters/cases/E01-lab.md) |
| E02 | [扫频台阶与多脉冲](chapters/cases/E02.md) | [同一帧的能量、波形与模谱](chapters/cases/E02-lab.md) |
| E03 | [单孤子获取的随机性](chapters/cases/E03.md) | [固定功率的频数与差异研究](chapters/cases/E03-lab.md) |
| E04 | [工作点、制备路径与多稳态](chapters/cases/E04.md) | [盲评、网格和截线](chapters/cases/E04-lab.md) |
| E05 | [失谐与孤子宽度](chapters/cases/E05.md) | [六个工作点的定量对照](chapters/cases/E05-lab.md) |
| E06 | [前沿锁定](chapters/cases/E06.md) | [改变初宽](chapters/cases/E06-lab.md) |
| E07 | [暗脉冲启动](chapters/cases/E07.md) | [逐段改变共振](chapters/cases/E07-lab.md) |
| E08 | [功率转换](chapters/cases/E08.md) | [核对分母](chapters/cases/E08-lab.md) |
| E09 | [孤子呼吸](chapters/cases/E09.md) | [周期、失谐与分带相位](chapters/cases/E09-lab.md) |
| E10 | [图灵图案](chapters/cases/E10.md) | [配对选态与路径](chapters/cases/E10-lab.md) |
| E11 | [泵模频移](chapters/cases/E11.md) | [效率图与储能](chapters/cases/E11-lab.md) |
| E12 | [谱反冲](chapters/cases/E12.md) | [漂移与远端峰](chapters/cases/E12-lab.md) |

Markdown 适合查阅原始文字和公式。插图、交叉引用、实验读数、折叠解答和案例操作会在生成 HTML 时合入正文。教材里的滑块只改变教学图。求解耦合模方程（coupled-mode equations，CME）或保存复算记录需回到 pyCME。

## 从源码构建

在仓库根目录用 PowerShell 操作。已验证 Node.js 24.19.0 和 npm 11.17.0。教材构建依赖见 [package.json](../../tools/guide/package.json)，直接和间接依赖的具体版本由 [package-lock.json](../../tools/guide/package-lock.json) 锁定。

首次构建或锁文件更新后，先执行下列命令。`npm ci` 会清空并重建 `tools/guide/node_modules`，缺少缓存时需要联网。图形用户界面（graphical user interface，GUI）、测试和打包命令不会自动下载依赖。安装完成后可离线构建，无需设置 `NODE_PATH`。

```powershell
$env:npm_config_cache = Join-Path $PWD 'build/npm-cache'
npm.cmd --prefix tools/guide ci --include=dev --ignore-scripts --no-audit --no-fund
```

依次生成预览、独立校验预览并运行构建测试。构建命令会先校验两本书，再写入 `examples/guide/zh/index.html`、`examples/guide/en/index.html` 和供程序读取的 `examples/guide/script-index.json`。测试在 `build/` 中使用独立目录。

```powershell
npm.cmd --prefix tools/guide run build
npm.cmd --prefix tools/guide run validate
npm.cmd --prefix tools/guide test
```

也可直接运行 `node tools/guide/build.mjs`。要检查从 ZIP 解出的教材，运行 `node tools/guide/validate.mjs "解压目录/pyCME/_internal/examples/guide"`，将解压目录替换为实际路径。

源码桌面版可选择“帮助 → 构建并打开离线教程”。打开普通教程和案例时遇到文件缺失或发现源文件比预览新，会先提示。切换源码版本、删除文件或更换排版工具后请主动重建。若出现模块缺失提示，确认 `node --version` 和当前环境的模块位置，按上面的方法准备。若提示具体章节、公式或链接，修正后重试。构建失败不会打开旧文件冒充本次结果。

指定 `--out build/guide` 可以单独生成到构建目录。Windows 打包走相同入口，每次从受版本控制的源文件生成，保留当次 `guide.log`。便携版只携带校验过的 HTML。依赖故障或内容不一致会中止打包。

## 复算完整扫频和两项研究

阅读和构建直接使用 [soliton.json](data/soliton.json)。在项目环境中用 `python -m examples.soliton_sweep --run` 检查主例。用 `python -m tools.guide.soliton_data measured.json --compute` 复算整组，须具备 CPU 和 CUDA。每端记录 4761 帧、18 条恢复、18 条初场扰动和 8 个独立种子，另有原扫频作对照。

复用实算 CSV 时，分别把两个后端的 `sweep-stability.csv`、`sweep-initial.csv`、`sweep-capture.csv` 放在 `records/cpu` 和 `records/cuda`。前两项加 `--full`，后一项用默认八次。执行 `python -m tools.guide.soliton_data measured.json --records records`，两个后端各重算主例。结果文件须为新文件。

## 暗脉冲复算

执行 `python -m examples.guide.data.dark_cases`，在当前目录新建 `dark-cases-current.json`。CPU 重算 21 个预设、五个同窗对照、三个宽度扩展、三个起振对照。阅读时使用 [darkCases.json](data/darkCases.json)。E08 的 1024 个点用于初始矩形，与四阶龙格–库塔法（fourth-order Runge–Kutta method，RK4）中去混叠快速傅里叶变换（fast Fourier transform，FFT）的长度分开设置。

## 动力学案例的数据

[dynamics.py](scripts/dynamics.py) 的 15 个案例均生成 CSV 表格和可缩放矢量图（Scalable Vector Graphics，SVG）。若要核对较早的交互图 [dynamics.json](data/dynamics.json)，先执行 `python -m tools.guide.dynamics_data new-dynamics.json --small`。省略 `--small` 会扩至 128 条选态轨迹、184 个效率工作点及必要的延长对照。配对使用 GPU 时加 `--selection-backend cuda`。

## 写作约定

中英文共用章节编号、文献、数值数据、样式和实验脚本。英文正文、模板、图和图注在 [en/](en/)，请同步更新两种语言中的标题层次、公式、引用和交叉链接。校验器逐项对比两份教材的标识符、链接目标、数学表达式、实验脚本和数据。公式内的文字说明另行校读。

- 在 `chapters/` 或 `appendices/` 用 8 位 Unicode 转换格式（8-bit Unicode Transformation Format，UTF-8）编写 Markdown。每章以一个一级标题开始，目录使用清单里的稳定标识符（identifier，ID）。用相对 Markdown 链接引用另一章。旧链接使用 `<!-- anchor:名称 -->` 标记下一段或下一组折叠内容。
- 行内公式用 `$...$`。独立公式前后各写一行 `$$`。在公式前单独写 `<!-- eq:键 -->`，正文以 `[[eq:键]]` 引用。公式编号按章节顺序生成，使用 KaTeX 支持的 LaTeX 语法。反引号和代码围栏内的公式保留原样。
- 图片和实验分别用 `<!-- figure:名称 -->`、`<!-- lab:名称 -->` 引用本地 SVG 或模板，图注在清单的 `captions` 中定义。正文可以写 `[[fig:名称]]`、`[[table:章节ID-序号]]`、`[[ex:章节ID-序号]]`。例题标题以“例题”和一个全角空格开头。
- 用 `<!-- open:标题 -->` 和 `<!-- close -->` 包围可选推导和长操作。`<!-- experiment:E01 -->` 会插入同目录下的 `E01-lab.md`。附录 J 的 `<!-- references -->` 和 `<!-- solutions -->` 分别插入按首次引用编号的书目和选答。
- 用 `<!-- routes:E05.3 -->` 插入[示例清单](lessons.json)里的对应行。`<!-- paper:名称 -->` 插入经核对的原图和图注。附录 J 的 `<!-- directory -->` 和 `<!-- illustrations -->` 汇总示例和图目。盲判解答用 `<!-- blind:标题 -->` 与 `<!-- close -->` 折叠，避免搜索摘要泄露答案。
- 文献使用 `[@条目标识]`。把版次、图号、公式号、来源页和适用条件写在对应论述附近。公开资料不含个人文献库标识、附件路径或未获授权的原图。
- 在 [catalog.json](scripts/catalog.json) 中定义脚本与图表，按小节编号放入已有 `routes`。构建器收录中英正文中相同的 Python 代码块，校验两个版本的下载内容并同步生成 `script-index.json`。普通构建不会执行仿真。数据更新方式详见[附录 J.4](appendices/J.md)。
- [边带谱](data/sidebands.py)和[功率台阶](data/staircase.py)生成 E01、E02 的同帧读数。[第 31 章的对照程序](data/controlled.py)默认打印 CPU 比较结果。`--legacy` 选旧升序抽样，`--write-traces` 用当前抽样替换 `controlled.json`，两者互斥。
- [第 32 章](data/scanrate.py)用两对种子做数值对照，另取八对作教学比较。`python -m examples.guide.data.scanrate` 完成 28 次 CPU 积分后替换 `scanrate.json`。其余生成方式和数据边界见[附录 J.4](appendices/J.md)。
- [E03](data/histograms.py) 默认八次。`python -m examples.guide.data.histograms --paired 2` 对照两种微扰顺序。结果写入新文件 `histograms-current.json`。历史 1000 条统计需单独解释。
- [E04 四点](data/points.py)与[网格](data/atlas.py)默认另写 `points-current.json` 和 `atlas-current.json`。网格取 3 × 3 加三列，可用 `--size 17` 加密。两者与 E03 均支持 `--backend cpu`。
- 生成器会内嵌 KaTeX 的层叠样式表（Cascading Style Sheets，CSS）、数学字体和许可文本。页面底部“数学排版与字体许可”保留再分发说明。

E07 的[图 S10 敏感性复核](data/s10.py)用的是另一只微环。执行 `python -m examples.guide.data.s10 --seed 42`，仅在 CPU 上比较同一后端的初场微扰。已有可用 GPU 环境时加 `--compare-cuda` 核查教材的两列差异。加 `--branches` 从同一份 60 ns 复场分别保留或撤去频移、保留或增加失谐，再与全程未移频比较。用 `--modes 257 --step-ps 0.5` 做细化。脚本只打印读数，长时结果对浮点环境敏感。
