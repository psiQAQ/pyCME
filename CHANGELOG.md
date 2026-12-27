# Changelog · 版本记录

[English](#v010) · [简体中文](#v010-中文版)

## v0.1.0

The first pyCME release series covers a single pumped Kerr mode family. Check [GitHub Releases](https://github.com/psiQAQ/pyCME/releases) for published files. A local build may have the same version number as a public one. Compare `BUILD.json` and the archive checksum when reproducing a run.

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

## v0.1.0 中文版

首版研究单模式族、单泵浦 Kerr 微腔。公开附件以 [GitHub 发布页](https://github.com/psiQAQ/pyCME/releases)为准。同一版本号可能对应多次本地构建。复现实验时请同时核对 `BUILD.json` 和压缩包校验值。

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
