# 从光学微腔到耗散孤子

《耦合模方程理论与 pyCME 数值实验》的章节、插图和离线实验都在这里维护。**阅读便携版**时，在 pyCME 的“示例”菜单点“共用基础与离线教程”，或直接用浏览器打开解压目录中的 `_internal\examples\guide\index.html`。教材是单个文件，可以单独复制。打开它不需要联网、Node.js、TeX、Python 或本地服务器。主动打开论文链接才需要网络。

按 `/` 查找中文术语、作者或 LaTeX 片段，例如 `\kappa`。点击式号可定位公式，鼠标移入公式或用 Tab 聚焦后可复制源码。文献表的“引用位置”可返回正文。按 Esc 清空搜索。选择“展开全书”连续阅读。“打印整书”按 A4 输出，自动展开推导和书末选答，交互图打印当前选择及读数。纸版定位使用章节、图表和公式号。

## 从哪一章开始

- 第一次做微腔仿真，先读[第 1 章](chapters/01.md)和[第 2 章](chapters/02.md)。在桌面程序运行七模验证和固定功率扫频，回到教材核对停扫点、末帧和脉冲计数。
- 要推导方程，从[开放腔](chapters/06.md)走到[耦合模方程](chapters/09.md)，再从[环形腔逐圈传播](chapters/10.md)推到 [LLE 与模态投影](chapters/11.md)。[附录 I](appendices/I.md)对照常用约定。
- 要验证文献，先读[物理边界](chapters/26.md)和[可预测性](chapters/28.md)，再按[研究设计](chapters/31.md)写出可测量量、判据和数值对照。用[已有实验](chapters/32.md)练习区分复场和强度谱。
- [练习选答](appendices/answers.md)、[参考文献和教学数据](appendices/J.md)与[公开书目](references/bibliography.json)可以独立阅读。目录和顺序由 [book.json](book.json) 指定。

| 文献案例 | 物理背景与推导 | 操作和现有证据 |
|---|---|---|
| E01 | [第一对边带的位置](chapters/cases/E01.md) | [增益与起振先后](chapters/cases/E01-lab.md) |
| E02 | [扫频台阶与多脉冲](chapters/cases/E02.md) | [同一帧的能量、波形与模谱](chapters/cases/E02-lab.md) |
| E03 | [单孤子获取的随机性](chapters/cases/E03.md) | [固定功率的频数与差异研究](chapters/cases/E03-lab.md) |
| E04 | [工作点、制备路径与多稳态](chapters/cases/E04.md) | [盲评、网格和截线](chapters/cases/E04-lab.md) |
| E05 | [失谐与孤子宽度](chapters/cases/E05.md) | [六个工作点的定量对照](chapters/cases/E05-lab.md) |

Markdown 适合查阅原始文字和公式。插图、交叉引用、实验读数、折叠解答和案例操作会在生成 HTML 时合入正文。教材里的滑块只改变教学图。运行 CME 或保存复算记录需回到 pyCME。

## 从源码构建

在仓库根目录用 PowerShell 操作。已验证 Node.js 24.19.0。构建只读本地模块。已有对应工具时直接生成，模块可以放在 `tools/guide/node_modules` 或通过当前终端的 `NODE_PATH` 提供。

没有这些模块时，可以在允许访问 npm 的环境显式执行以下命令，只安装到项目的构建工具目录。该操作会下载依赖，不由 GUI、测试或打包命令自动执行。

```powershell
$modules = @(
    'unified@11.0.5', 'remark-parse@11.0.0', 'remark-gfm@4.0.1',
    'remark-rehype@11.1.2', 'rehype-stringify@10.0.1',
    'katex@0.16.22', 'parse5@8.0.1'
)
npm install --prefix tools/guide --ignore-scripts --no-save --no-package-lock --no-audit --no-fund --cache build/npm-cache @modules
```

生成预览并检查完整性。第一条命令只在通过校验后替换 `examples/guide/index.html`。第二条可独立检查已经生成或从 ZIP 解出的同名文件。第三条在 `build/` 中使用独立目录做构建测试。

```powershell
node tools/guide/build.mjs
node tools/guide/validate.mjs examples/guide/index.html
node --test tools/guide/test.mjs
```

源码桌面版可选择“示例 → 构建并打开离线教程”。打开普通教程和案例时遇到文件缺失或发现源文件比预览新，会先提示。切换源码版本、删除文件或更换排版工具后请主动重建。若出现模块缺失提示，确认 `node --version` 和当前环境的模块位置，按上面的方法准备。若提示具体章节、公式或链接，修正后重试。构建失败不会打开旧文件冒充本次结果。

指定 `--out build/guide/index.html` 可以单独生成到构建目录。Windows 打包走相同入口，每次从受版本控制的源文件生成，保留当次 `guide.log`。便携版只携带校验过的 HTML。依赖故障或内容不一致会中止打包。

## 写作约定

- 在 `chapters/` 或 `appendices/` 写 UTF-8 Markdown。每章以一个一级标题开始，目录使用清单里的稳定 ID。用相对 Markdown 链接引用另一章。旧链接使用 `<!-- anchor:名称 -->` 标记下一段或下一组折叠内容。
- 行内公式用 `$...$`。独立公式前后各写一行 `$$`。在公式前单独写 `<!-- eq:键 -->`，正文以 `[[eq:键]]` 引用。公式编号按章节顺序生成，使用 KaTeX 支持的 LaTeX 语法。反引号和代码围栏内的公式保留原样。
- 图片和实验分别用 `<!-- figure:名称 -->`、`<!-- lab:名称 -->` 引用本地 SVG 或模板，图注在清单的 `captions` 中定义。正文可以写 `[[fig:名称]]`、`[[table:章节ID-序号]]`、`[[ex:章节ID-序号]]`。例题标题以“例题”和一个全角空格开头。
- 用 `<!-- open:标题 -->` 和 `<!-- close -->` 包围可选推导和长操作。`<!-- experiment:E01 -->` 会插入同目录下的 `E01-lab.md`。附录 J 的 `<!-- references -->` 和 `<!-- solutions -->` 分别插入按首次引用编号的书目和选答。
- 文献使用 `[@条目标识]`。把版次、图号、公式号、来源页和适用条件写在对应论述附近。公开资料不含个人文献库标识、附件路径或未获授权的原图。
- [边带谱重算程序](data/sidebands.py)生成 E01 的六帧归一化光子数谱。[同帧图的重算程序](data/staircase.py)会替换相邻的教学数据。[第 32 章的对照程序](data/controlled.py)只打印结果。[E04 网格重算程序](data/atlas.py)另需 GPU 环境，重算 340 个坐标后只替换相邻的标量教学数据。日常生成 HTML 无需重跑。
- 复算时从仓库根目录运行 `python -m examples.guide.data.sidebands`、`python -m examples.guide.data.staircase`、`python -m examples.guide.data.controlled` 或 `python -m examples.guide.data.atlas`，使用已准备好的 pyCME 环境。重算可能得到不同的末态，先对照正文中的输入、频数和未定点再决定是否采用新数据。不要把新结果写回原论文的读数栏。
- 生成器会内嵌 KaTeX 的 CSS、数学字体和许可文本。页面底部“数学排版与字体许可”保留再分发说明。
