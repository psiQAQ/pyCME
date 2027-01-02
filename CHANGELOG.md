# Changelog · 版本记录

[English](#v110) · [简体中文](#v110-中文版) · [1.0.0](#v100)

## v1.1.0

**Released 2027-01-02.** The [Windows ZIP](https://github.com/psiQAQ/pyCME/releases/tag/v1.1.0) passed [GitHub Actions checks](https://github.com/psiQAQ/pyCME/actions/runs/53274040519). The same file passed on the RTX 2060 under Windows 10 and the RTX 4070 Ti SUPER under Windows 11.

- The Windows build produces one portable application with English and Chinese offline textbooks. It defaults to the central processing unit (CPU). The matching Qt sources are distributed separately.
- Select a graphics processing unit (GPU) by its visible index in the desktop, command-line interface or Python. The NVIDIA Compute Unified Device Architecture (CUDA) backend loads a matching kernel for compute capability 7.5, 8.6, 8.9 or 12.0 through the driver. CuPy is optional for a standalone benchmark.
- Windows source tests passed on the RTX 2060, RTX 4070 Ti SUPER and RTX 5090. The RTX 5090 ran on Windows Server 2022 with driver 610.47. Its results cover source only. The RTX 30 series kernel (`sm_86`) compiled successfully. Hardware testing will follow when a card is available.
- Runtime records include the selected device, driver interface, binding version and kernel identifier. Older results remain readable without a GPU.
- [GPU checks](docs/en/cuda.md) cover 15 mode counts, both Fourier methods, the five-stage sweep and short holds. They check observables across backends and report the first crossing and maximum field difference as a separate trajectory sensitivity diagnostic.

## v1.1.0 中文版

**2027-01-02 正式发布。** [Windows 通用包](https://github.com/psiQAQ/pyCME/releases/tag/v1.1.0)已通过 [GitHub Actions 自动检查](https://github.com/psiQAQ/pyCME/actions/runs/53274040519)。同一份 ZIP 在 Windows 10 的 RTX 2060 和 Windows 11 的 RTX 4070 Ti SUPER 上通过实卡验收。

- Windows 构建生成一份通用便携程序，包含中英文离线教材。首次启动默认使用中央处理器（central processing unit，CPU）。Qt 对应源码另行提供。
- 桌面、命令行和 Python 可按可见编号选择图形处理器（graphics processing unit，GPU）。NVIDIA 统一计算设备架构（Compute Unified Device Architecture，CUDA）后端通过驱动加载计算能力 7.5、8.6、8.9 或 12.0 对应的内核。仅独立性能对照可选用 CuPy。
- Windows 源码实测已在 RTX 2060、RTX 4070 Ti SUPER 和 RTX 5090 上通过。RTX 5090 使用 Windows Server 2022 和驱动 610.47，本版仅验证源码。RTX 30 系内核（`sm_86`）已编译，尚未实卡测试，待有资源后补测。
- 结果记录设备号、驱动接口、绑定版本和内核标识。无显卡的电脑仍能读取旧结果。
- [显卡自检](docs/cuda.md)覆盖 15 种模式数、两种傅里叶算法、五阶段扫频和短时停扫，核对两端的物理观测量。轨迹敏感性另列首次越线和最大复场差及其时刻。

## v1.0.0

First public release. [Windows downloads](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0) · [Getting started](README.md) · [Textbook](https://notes.psiqaq.cn/pyCME/guide/en/)

- Follow one 97-mode sweep from the primary comb through modulation instability, breathing, a stable single soliton and loss of the pulse. Press **F5** to start. The seven-mode benchmark remains under **Examples**.
- Edit detuning and power independently for each pump. Choose its mode, initial phase and interpolation. RK4 records every K steps. The output grid and final integrated field are reported separately.
- Compare power, individual comb lines and pump controls on linked plots. Save pump paths in project JSON v5 and trajectories in HDF5 v4. Keep the input, actual phases, environment and device with each result.
- Run one configuration per call from Python or the CLI. The default response contains a summary and final state. The bilingual offline book covers E01–E12, includes downloadable Python scripts and provides a [machine-readable index](examples/guide/script-index.json) for reproducing studies in a source environment.
- The unsigned Windows x64 ZIPs include the desktop and both books. Choose CPU for general use. CUDA targets device 0 with compute capability 8.9. DOP853 and direct summation require CPU. See [component licenses](tools/windows-components.txt) and [GPU limits](docs/en/cuda.md).

**Numerical scope.** Short-window field agreement and convergence of selected observables do not guarantee identical long trajectories. In the development sweep, the CPU and CUDA fields first exceeded a relative L₂ difference of 10⁻⁶ at T = 51.15, reaching 1.5971. Record the actual backend and time window. Historical book datasets retain the version that produced them.

## v1.0.0 中文版

首次公开发布。[Windows 下载](https://github.com/psiQAQ/pyCME/releases/tag/v1.0.0) · [入门说明](README_zh.md) · [在线教材](https://notes.psiqaq.cn/pyCME/guide/zh/)

- 按 **F5** 启动默认的 97 模连续扫频，沿同一条轨迹观察主梳、调制不稳定、呼吸、稳定单孤子和扫出孤子范围。七模短时验证保留在“示例”菜单。
- 各束泵浦可独立指定梳齿、初相位和插值方式，分别编辑失谐和输入功率。RK4 每隔 K 步采样，分别记录采样序列与实际积分末态。
- 联动查看功率、单根梳齿与泵浦控制量。带泵浦路径的工程使用 JSON v5，轨迹使用 HDF5 v4。复算时保留输入、实际相位、环境及设备信息。
- Python 和命令行每次运行一个工程，默认返回摘要和末态。双语离线教材覆盖 E01–E12，提供可导出的 Python 脚本和[机器可读索引](examples/guide/script-index.json)，可在源码环境自行组织多次计算。
- Windows x64 双包均未签名，内含桌面程序和两种语言的教材。一般用户推荐 CPU 版。CUDA 版面向计算能力 8.9 的第 0 号设备，DOP853 和直接求和需选 CPU。详见[组件许可](tools/windows-components.txt)和 [GPU 限制](docs/cuda.md)。

**数值适用范围**　短时复场一致、部分观测量收敛，仍可能伴随长轨迹分离。开发阶段默认扫频的 CPU 与 CUDA 复场相对 L₂ 差在 T = 51.15 首次超过 10⁻⁶，最大为 1.5971。请记录实际后端与观测窗口。教材历史数据保留产生这些结果时的软件版本。

## 0.1.0 · Internal builds / 内部测试版

Earlier development builds were never published as GitHub Releases. Their feature lists describe those builds only.

以下内容仅记录当时的内部构建，未发布为 GitHub 正式版本。

### English notes

### Desktop and data

- Use the File, Edit, View, Simulation, Examples, Settings and Help menus in English or Simplified Chinese. Change language during a run. Open a project with Ctrl+O, start with F5, stop with Shift+F5 and open the guide with F1.
- Keep device and normalized inputs separate. Convert a device once with X fixed at the initial pump frequency. Import or export dispersion JSON, edit D₂ to D₅ and preview the active mode window. Four-column CSV remains available for measured devices.
- Use up to ten project and example tabs alongside three research tabs. Run jobs one at a time, withdraw a queued job or duplicate locked inputs. Save JSON projects, HDF5 fields, scan reviews and selected spectra.
- New random fields draw from the pump outward. Changing the window preserves common initial values for a fixed noise band. Stored older inputs retain their ascending-order recipe.
- Run a two-dimensional scan, compare forward and reverse paths, then hold selected points at fixed detuning. For E03 and E04, save the replay manifest and export statistics before closing the batch.

### Science and learning

- Use double-precision direct summation or dealiased FFT on the CPU with RK4 or DOP853. The optional Windows GPU backend uses CuPy and precompiled CUDA kernels for selected RK4 windows on the RTX 4070 Ti SUPER. E02 retains its CPU DOP853 reference and adds a 101-mode CPU/GPU RK4 sweep. Open **Help → GPU mode counts and FFT** to compare measured costs.
- Work through [32 chapters, five literature studies and ten appendices](examples/guide/README.md) with equations, interactive data, exercises and A4 printing. The two self-contained editions live in `examples/guide/en/` and `examples/guide/zh/` after building.
- The [fixed-power sweep](docs/en/fixed-power.md) ends with a single pulse for the specified seed 42 run. Thermal effects are outside this model. In a [32-seed E02 RK4 comparison](docs/en/cuda.md#e02), all final peak counts matched. None of the 32 full complex trajectories passed the relative 10⁻⁶ check. E03 trajectories remain sensitive to time step and mode count. E04 retains unresolved points.

### Distribution

- Separate [Windows x64 archives](docs/en/windows.md) contain both languages and both textbooks. Verify the matching `.zip.sha256` before extracting. The application is unsigned. Update checks run only on request. The program never installs updates.
- The [MIT license](LICENSE) covers pyCME. Review the [Windows component terms](tools/windows-components.txt) and the source archives for replaceable Qt libraries. See the [source instructions](README.md#installation-from-source) to build your own environment.

### 中文记录

### 桌面与数据

- 文件、编辑、视图、仿真、示例、设置和帮助七个菜单支持中英文即时切换。Ctrl+O 打开工程，F5 运行，Shift+F5 取消，F1 打开教材。
- 工程与归一化参数独立保存。从工程单向转换时按起始泵频固定 X。可导入导出色散 JSON，编辑 D₂ 至 D₅ 并预览当前计算窗口。实测器件仍可用四列 CSV 新建。
- 支持 10 个工程或案例页和 3 个研究页。任务统一排队，可撤回或复制锁定的输入。支持保存 JSON 工程、HDF5 复场与扫描复核、导出选定帧的频谱。
- 新建工程从泵浦模向外生成微扰，固定微扰范围时，改变模式窗保留公共模式的初值。历史输入保留原有升序抽样规则。
- 二维扫描可比较正反向路径，在选定工作点停扫验证。E03 与 E04 默认保留复算清单。需要保留统计结果时，请在关闭批次前导出。

### 数值研究与学习

- CPU 支持双精度直接求和、去混叠 FFT、RK4 和 DOP853。Windows GPU 版使用 CuPy 和预编译 CUDA 核，覆盖 RTX 4070 Ti SUPER 上的指定 RK4 模式窗口。E02 保留 CPU DOP853 参考，新增 101 模 CPU/GPU RK4 扫频。“帮助 → GPU 模式数与 FFT”提供模式选择和实测对照。
- [32 章、五组文献实验和十份附录](examples/guide/README_zh.md)包含推导、交互数据、练习与 A4 打印。中英文离线教材分别生成到 `examples/guide/zh/` 和 `examples/guide/en/`，可以单独复制使用。
- [固定功率扫频](docs/fixed-power.md)的种子 42 案例在末段出现单脉冲。模型不含热效应。[E02 的 32 个种子 CPU/GPU RK4 对照](docs/cuda.md#e02)中，末态峰数全部相同，逐条全程复场均未通过相对误差 10⁻⁶ 的检查。E03 的逐条结果仍对时间步长和模式窗口敏感。E04 保留未定工作点。

### 分发

- [Windows x64 两个便携包](docs/windows.md)均含双语界面与两本教材。解压前核对同名 `.zip.sha256`。程序未签名，仅在手动点击后检查更新，不会自动安装。
- pyCME 源码采用 [MIT 许可证](LICENSE)。使用便携版前请阅读 [Windows 第三方组件条款](tools/windows-components.txt)，发布附件同时提供可替换 Qt 库的对应源码。自行配置环境请参阅[中文说明](README_zh.md)。

## 0.1.0.dev0 · Unpublished builds / 未公开测试版

The early CPU-only archive from `5cd68e4891fe3663dce81973d20ab76c8f62add6` predates the literature studies. Its SHA-256 was `f0fe5c067d4e79f59a33530ff3d4e42007290b39b2ad5ca42da9f08d87a2f6d7`. This checksum applies only to that archive.

上述早期 CPU 包在 Windows 11 专业版 25H2 x64 离线普通账户中通过七模、取消、重算、导出和移除后数据保留测试。该包尚未包含文献案例，上述校验值只适用于这一次构建。
