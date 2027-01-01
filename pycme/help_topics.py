"""Short contextual definitions in Chinese and English. Keys never enter a project."""

# Names shared with the editor refer to the device draft by default.
TOPICS = {
    "pumps": (
        "每束光有独立的失谐 Δ/2π（MHz）、功率（mW）、注入梳齿和初相位。两列只在各自填写的节点间插值。同齿输入先相干相加。",
        "Set detuning Δ/2π (MHz), power (mW), mode and initial phase for each pump. Columns interpolate independently. Fields on the same line add coherently.",
    ),
    "norm.pumps": (
        "失谐 α 和驱动强度 X 分列插值。驱动振幅为 √X。全局参考线宽决定时间和驱动尺度，各泵局部 α 只作读数。",
        "Edit detuning α and drive intensity X independently. The field amplitude is √X. The shared linewidth sets the time and drive scales. Each local α is a readout.",
    ),
    "sample_every": (
        "K 为正整数。用 h 积分，每 K 步存一帧，输出间隔 Kh。初始帧计入总数。末段不足 K 步仍计算到最后一个整步，末态单独保存。",
        "K is a positive integer. Save every K integration steps, at intervals Kh, including the initial frame. Full steps after the last frame still contribute to the separate terminal state.",
    ),
    "output_interval": (
        "DOP853 按容差自动调整步长。这里只设等距输出间隔（μs），含初始帧。",
        "DOP853 chooses integration steps from the tolerances. Set the regular output spacing in μs. The first frame is at t = 0.",
    ),
    "norm.output_interval": (
        "DOP853 按容差调整步长，在归一化慢时间上每隔 ΔT 输出一帧。",
        "DOP853 controls the integration step from its tolerances and reports a frame every ΔT in normalized slow time.",
    ),
    "图中定位": (
        "同一失谐可多次经过。点曲线选就近保存帧，再用左右箭头切换。局部时间图能区分正扫、停扫和反扫。",
        "Click to find the nearest saved frame. The arrows cycle between visits to a detuning. Local time separates forward scans, holds and reversals.",
    ),
    "泵浦齿集合": (
        "默认统计全程有过非零输入的梳齿。动态模式只计当前有输入的梳齿。同齿多束只计一次。",
        "By default include every mode driven during the path. Dynamic selection uses the currently driven modes only. Each mode counts once.",
    ),
    "analysis.time": (
        "拖动色块选择恒驱动区间。峰值和非泵功率须同时支持持续周期，至少三个周期且每周期至少八个采样间隔。",
        "Drag over a fixed-drive interval. Peak and comb signals need at least three sustained cycles and eight intervals per cycle.",
    ),
    "analysis.series": (
        "k = 8 时，可在 θ = jπ/4 处比较四个偶数位置与四个奇数位置的平均强度。取样角度固定，不跟随脉冲漂移。",
        "For k = 8, compare mean intensity at four even and four odd sites at θ = jπ/4. These probes do not track moving peaks.",
    ),
    "analysis.bands": (
        "拖动两个彩色区间选择整数模号。默认剔除泵模。相位差采用共同呼吸频率下的功率振荡相位 B−A。",
        "Drag both bands over integer modes. The pump is excluded by default. Phase B−A uses power at one breathing frequency.",
    ),
    "analysis.space": (
        "核对环上峰距、格点间隔和最强模对。k 决定谐波检验的参照梳距。轨迹斜率分别取自环形矩与直接峰位。",
        "Check peak gaps, mode spacing and the dominant pair. k sets the harmonic reference. Compare moment and peak drift.",
    ),
    "analysis.spectrum": (
        "在左右翼指定的绝对模号范围内搜索局部峰，核对相邻谱线和背景。读数直接使用复场，不受显示门限影响。",
        "Search both wings over the chosen |μ| range. Peaks use raw fields, adjacent lines and background, independently of plot floors.",
    ),
    "analysis.power": (
        "外效率只计出射梳齿，泵模需相干叠加。瞬态还需考虑腔内储能变化。独立归一化工程需指定外耦合占比。",
        "Conversion excludes the coherent pump. Include stored energy during transients. Normalized projects require an external coupling fraction.",
    ),
    "E09": (
        "在恒驱动区间同时检查峰值和非泵功率的周期。功率振荡相位与单条梳齿的光学相位不同。",
        "Check the peak and comb periods on a constant drive. Power oscillation phase differs from optical line phase.",
    ),
    "E10": (
        "比较同种子有无 ±8 预制的图案。环上峰距、谱线格点与最强模对共同支持周期判断。",
        "Pair each seed with and without ±8 preparation. Check the gaps, lattice and strongest mode pair together.",
    ),
    "E11": (
        "只移动泵模，Δp = Δc + s。保持 B 初态不变，再比较开关频移时的外转换效率。",
        "Shift only the pumped resonance, Δp = Δc + s. Use the same B seed as the unshifted control.",
    ),
    "E12": (
        "比较三阶色散换号前后的远端峰和漂移。扩窗会提高边缘模的线性相移，513 模 Herr 三阶组使用步长 0.00015625。",
        "Reverse D₃ and compare far peaks and drift. Edge phase grows with the window. The 513-mode cubic Herr check uses h = 0.00015625.",
    ),
    "强度": (
        "显示左轴模强度。可用线性或三种 dB 参考，至少保留强度和相位中的一项。",
        "Show modal intensity on the left. Choose linear or one of three dB references. Keep at least one layer visible.",
    ),
    "相位": (
        "右轴为相位除以 2π，单位为圈。默认使用原始复场，可减去本帧第一束泵浦所驱动腔模的相位。零振幅无相位，极弱线的相位可能不可靠。",
        "The right axis shows phase in turns. Use raw phase or subtract the phase of the cavity mode driven by pump 1 in this frame. Zero amplitudes have no phase. Very weak lines can have unreliable phases.",
    ),
    "phase.gate": (
        "相对本帧最强线的强度门限，单位 dB。只隐藏低于门限的相位点，不改变参考、复场、导出或判据。",
        "Intensity threshold in dB relative to the strongest line in this frame. It only hides phase markers below the threshold. References, fields, exports and measurements stay unchanged.",
    ),
    "dB · 泵模": (
        "以第一束泵浦所驱动的腔内梳齿为 0 dB 参考。该梳齿振幅为零时不可用。",
        "The cavity mode driven by pump 1 sets 0 dB in each frame. Its amplitude must be nonzero.",
    ),
    "dB · 最强线": (
        "整帧最强线为 0 dB。缩放横轴不会改变参考。",
        "The strongest line in the complete frame sets 0 dB, even when zoomed in.",
    ),
    "dips": (
        "暗谷宽度取两侧前沿经过高、低平台强度中点的间隔，跨周期边界连续计算。谷底与纵轴同单位。宽度不代表长期稳定性。",
        "Measure the circular distance between the two crossings of the midpoint intensity of the plateaus. The minimum uses the vertical axis units. Width alone does not establish stability.",
    ),
    "E06": (
        "高、低连续波平台之间的两个前沿界定暗谷。观察宽度和非泵强度是否持续振荡。",
        "A pair of fronts between high and low CW plateaus bounds a dip. Check its width and the non-pump intensity for persistent oscillations.",
    ),
    "E07": (
        "指定局域共振频移，仍只计算一套模场。用非泵梳线间隔和全环暗谷交叉判断。",
        "Prescribed resonance shifts act on a single mode family. Cross-check sideband spacing against dips around the full ring.",
    ),
    "E08": (
        "腔内占比以腔内总量为分母。波导输出效率以入射泵为分母，直通泵与泄漏场相干相加。",
        "The internal fraction uses the intracavity total. The output efficiency uses the input pump. Combine the bus and leakage fields coherently.",
    ),
    "duplicate": (
        "将本页复制为独立可编辑的标签页。保留两套草稿、已有结果和选定帧，不复制正在运行或排队的任务。",
        "Create an editable tab with both drafts, available results and the selected frame. Running or queued jobs stay in the original tab.",
    ),
    "section": (
        "单击展开或收起这组设置。按住标题上下拖动可调整顺序，输入保持不变。",
        "Click to expand or collapse. Drag the heading up or down to reorder without changing inputs.",
    ),
    "systems": (
        "工程侧固定入射功率。首次切入归一化侧复制一次输入，按起扫频率固定 X。此后分别编辑，切回不会反求或覆盖工程。",
        "The device holds input power constant. First conversion copies the inputs and fixes X at the initial pump frequency. Each draft keeps its own edits and results.",
    ),
    "modes": (
        "CPU 中心窗允许 1～32767 模，偶数加一。色散、损耗和显式初场必须覆盖全部模。扩窗后复查步长和模式收敛。",
        "Centered CPU window of 1–32767 modes. Even counts round up. Check data coverage, step stability and window convergence.",
    ),
    "modes.case": (
        "文献预设绑定模式窗，保证可与原工作点比较。自定义窗口可从普通工程开始。",
        "The preset keeps its published comparison window. Start a regular project for a custom window.",
    ),
    "modes.gpu": (
        "GPU 核按去混叠 FFT 长度和分解因子编译。仅列出数据可覆盖的中心窗，需 RK4 和 fft 或 fft-split。其他窗口请选 CPU。",
        "CUDA kernels are compiled for specific padded FFT sizes and radices. Choices require data coverage, centered modes, RK4 and fft or fft-split. Use CPU for other sizes.",
    ),
    "source.curve": (
        "内置只恢复案例色散，不更改泵浦。手动输入使用 Σ Dⱼ μʲ/j!，保留奇数阶符号。原模式表同时保留逐模损耗。",
        "Preset restores only the case dispersion. The polynomial uses Σ Dⱼ μʲ/j!, with signed odd powers. A mode table retains the modal loss rates.",
    ),
    "curve.device": (
        "JSON · format=pycme-dispersion，version=1，representation=physical，unit=Hz。mu 为含零连续递增整数，dint_hz = D_int/(2π) 逐模给出且零模为 0。active_window 为含零的两端模号。保留整表，不插值。",
        "JSON · pycme-dispersion v1, physical, Hz. Use consecutive increasing mu including 0, one dint_hz = D_int/(2π) per mode with zero at the pump, and two inclusive active_window endpoints. No interpolation.",
    ),
    "curve.normalized": (
        "JSON · format=pycme-dispersion，version=1，representation=dimensionless，unit=1。mu 连续递增且含零，dint_normalized = 2D_int/κᵣ，零模为 0。active_window 为含零的两端模号。不能加载 Hz 表。",
        "JSON · pycme-dispersion v1, dimensionless, unit 1. Increasing consecutive mu including 0, dint_normalized = 2D_int/κᵣ, zero at the pump, and two inclusive active_window endpoints. Hz files require the device draft.",
    ),
    "积分色散": (
        "冷腔频率相对等间距参考网格的偏离。工程侧显示 D_int/(2π)，归一化侧显示 qμ = 2D_int/κᵣ。预览不含泵浦失谐。",
        "Cold resonance offset from an equidistant grid. Device units show D_int/(2π), normalized units show qμ = 2D_int/κᵣ. Pump detuning is excluded.",
    ),
    "detuning": (
        "Δ/2π 的单位是 MHz。正值表示激光低于本束光选择的冷腔或等间隔网格频率。相同失谐可能对应多个时刻。",
        "Δ/2π in MHz. Positive detuning puts the laser below the selected cold resonance or grid frequency. One detuning can occur at several times.",
    ),
    "power": (
        "单束输入光的功率，单位 mW。多束同齿输入会相干干涉。",
        "Power in mW for one input. Multiple pumps on one mode interfere coherently.",
    ),
    "复位": (
        "恢复这一图的自动缩放。保留当前帧和其他图区的视野。",
        "Fit this plot to its data. Keep the selected frame and the zoom in the other panels.",
    ),
    "显示悬停说明": (
        "开关各窗口的双语说明。关闭后仍可查看路径、输入错误和运行状态。",
        "Toggle hover help across windows. File paths, errors and status messages remain available.",
    ),
    "phase": (
        "输入 0 到 1 的小数。泵浦相位为该数乘 2π 弧度，0 和 1 相差整整一圈。",
        "Enter a fraction of one turn from 0 to 1. Multiply by 2π for the pump phase in radians.",
    ),
    "omega0": (
        "中心模 μ = 0 的冷腔频率 ω₀/2π，单位 THz。各泵的激光频率还取决于注入梳齿和失谐参考。",
        "Cold frequency ω₀/2π of mode μ = 0, in THz. Each pump frequency also depends on its mode and detuning reference.",
    ),
    "d1": (
        "自由光谱范围 FSR = D₁/2π，单位 GHz。其倒数是参考往返时间。",
        "Free spectral range FSR = D₁/2π in GHz. Its reciprocal gives the reference round-trip time.",
    ),
    "d2": (
        "输入 D₂/2π，默认 MHz。二阶项为 D₂μ²/2。本约定中 D₂ > 0 对应反常色散。更换单位不改物理量。",
        "Enter D₂/2π, initially in MHz. The quadratic term is D₂μ²/2. Positive D₂ means anomalous dispersion here. Unit changes preserve the physical value.",
    ),
    "d3": ("D₃/2π 默认 Hz。三阶项 D₃μ³/6 在泵浦两侧符号相反。",
           "D₃/2π starts in Hz. The cubic term D₃μ³/6 changes sign across the pump."),
    "d4": ("D₄/2π 默认 Hz。四阶项 D₄μ⁴/24 在两侧同号，宽窗中需检查步长。",
           "D₄/2π starts in Hz. D₄μ⁴/24 is even. Check step stability over wide windows."),
    "d5": ("D₅/2π 默认 Hz。五阶项 D₅μ⁵/120 在两侧反号，远离泵浦时影响增长很快。",
           "D₅/2π starts in Hz. D₅μ⁵/120 is odd and grows rapidly far from the pump."),
    "norm.d3": ("d₃ = D₃/κᵣ。对 qμ 的贡献为 d₃μ³/3。", "d₃ = D₃/κᵣ contributes d₃μ³/3 to qμ."),
    "norm.d4": ("d₄ = D₄/κᵣ。对 qμ 的贡献为 d₄μ⁴/12。", "d₄ = D₄/κᵣ contributes d₄μ⁴/12 to qμ."),
    "norm.d5": ("d₅ = D₅/κᵣ。对 qμ 的贡献为 d₅μ⁵/60。", "d₅ = D₅/κᵣ contributes d₅μ⁵/60 to qμ."),
    "g0": (
        "单光子 Kerr 频移 g₀/2π，单位 Hz/photon。它同时确定物理复场和归一化复场之间的比例。",
        "Single-photon Kerr shift g₀/2π in Hz/photon. It sets the conversion between the physical and normalized fields.",
    ),
    "kappa0": (
        "内禀能量衰减率 κ₀/2π，单位 MHz。与外耦合相加得到加载线宽，场幅的衰减率为总能量衰减率的一半。",
        "Intrinsic energy decay κ₀/2π in MHz. Add external coupling for the loaded linewidth. The field decays at half the energy decay rate.",
    ),
    "kappa_ex": (
        "总线耦合引起的能量衰减率 κₑₓ/2π，单位 MHz。改变它会影响线宽、泵浦注入和输出场。",
        "Energy decay into the bus, κₑₓ/2π in MHz. It affects linewidth, pump injection and the field at the through port.",
    ),
    "seed": (
        "PCG64 根据整数种子生成一次复场微扰。新工程按 0、+1、−1… 分配。比较时还要固定算法、幅度和受扰范围。",
        "PCG64 assigns the initial perturbation in order 0, +1, −1 and outward in new projects. For numerical comparisons, fix the seed, algorithm, amplitude and perturbed range.",
    ),
    "rms": (
        "初始微扰的复振幅均方根，单位 √光子。只施加在初始时刻和指定模式范围内。",
        "RMS complex amplitude in √photons. The perturbation is applied only at initialization in the specified mode range.",
    ),
    "step": (
        "RK4 积分步长，单位 ps。增大模式窗或色散后检查线性稳定性，并用减半步长检验收敛。",
        "RK4 integration step in ps. Recheck linear stability after increasing the mode window or dispersion and test convergence by halving the step.",
    ),
    "rtol": (
        "DOP853 的相对局部误差容限。与绝对容差共同控制自适应步长，不能保证长程轨迹的总误差。",
        "Relative local tolerance for DOP853. Together with the absolute tolerance it controls adaptive steps, without bounding long-time trajectory errors.",
    ),
    "atol": (
        "DOP853 在小振幅处的绝对误差尺度，单位 √光子。弱边带可能对它更敏感。",
        "Absolute tolerance in √photons for DOP853 near zero amplitude. Weak sidebands may be especially sensitive to this setting.",
    ),
    "norm.detuning": (
        "α = 2Δ/κᵣ。全局参考模的加载线宽 κᵣ 对所有输入光相同。局部 α 按该泵的冷腔失谐与本模线宽计算。",
        "α = 2Δ/κᵣ uses the shared reference linewidth. The separate local α uses each pump’s cold detuning and its own mode linewidth.",
    ),
    "norm.power": (
        "X 是单束光的归一化驱动强度，复驱动振幅的模为 √X。",
        "X is the normalized drive intensity of one pump. Its field amplitude is √X.",
    ),
    "norm.d2": (
        "d₂ = D₂/κ。μ 模的二阶归一化积分色散为 d₂μ²，常用 LLE 写法有 β = −2d₂。",
        "d₂ = D₂/κ. The quadratic normalized integrated dispersion is d₂μ². A common LLE convention uses β = −2d₂.",
    ),
    "norm.kappa0": (
        "内损耗占总线宽的比例 κ₀/κ。在泵浦模上，它与外耦合占比之和为 1。",
        "Intrinsic loss fraction κ₀/κ. At the pump it adds to the external coupling fraction to give one.",
    ),
    "norm.kappa_ex": (
        "实际器件的 κₑₓ/κ。改变它会改变器件和驱动的换算。未标定工程另有分析用 η。",
        "Device coupling fraction κₑₓ/κ. Changing it affects the device and drive conversion. Uncalibrated projects have a separate analysis η.",
    ),
    "norm.step": (
        "无量纲 RK4 步长 h = κΔt/2。用 h/2 复算可检验目标观测量对步长的敏感性。",
        "Dimensionless RK4 step h = κΔt/2. Repeat with h/2 to check sensitivity of the observable of interest.",
    ),
    "norm.rms": (
        "归一化微扰均方根 σᵤ = √(2g₀/κ) σₐ。初始微扰只生成一次。",
        "Normalized RMS perturbation σᵤ = √(2g₀/κ) σₐ. Noise is drawn once at initialization.",
    ),
    "norm.atol": (
        "DOP853 的归一化绝对误差尺度，按复振幅的归一化因子换算。",
        "Normalized absolute tolerance for DOP853, scaled by the field normalization factor.",
    ),
    "eta": (
        "η = κₑₓ/κ，范围 0 < η ≤ 1。只用于未标定工程的波导光子流比，调节后无需重算。另存工程或 HDF5 可保留。",
        "η = κₑₓ/κ, with 0 < η ≤ 1. It only interprets through-port photon flux in an uncalibrated project. No integration is needed. Save in JSON or HDF5.",
    ),
    "恢复原窗": (
        "恢复原表的模号范围，包括不对称窗口。其他输入仍需覆盖这个范围。",
        "Restore the original mode range, including an asymmetric window. Check that the other inputs cover the same range.",
    ),
    "DOP853": (
        "CPU 自适应高阶积分。用相对与绝对容差控制局部误差，适合作独立步长对照。",
        "Adaptive high-order CPU solver. Relative and absolute tolerances control local error. Useful for checking fixed-step runs.",
    ),
    "RK4": (
        "四阶 Runge–Kutta 固定步长积分。CPU 和支持该配置的 GPU 均可用，需验证稳定性与收敛。",
        "Fixed-step fourth-order Runge–Kutta on CPU or a supported GPU configuration. Check stability and convergence.",
    ),
    "CPU": (
        "双精度 CPU 路径。支持 DOP853 和 RK4，可作为 GPU 短程对照。",
        "Double-precision CPU path with DOP853 and RK4. Use as a short-time reference for the GPU.",
    ),
    "GPU · CUDA": (
        "CUDA 双精度 RK4 需要支持的居中模式窗与 FFT。直接求和和 DOP853 请选 CPU。",
        "Double-precision CUDA RK4 needs a supported centered mode window and FFT. Choose CPU for direct summation or DOP853.",
    ),
    "腔内频谱": (
        "每根谱线对应一个腔模。μ = 0 是中心模，泵可注入其他模。滚轮缩放，拖动平移。",
        "Each line is a cavity mode. μ = 0 marks the center. Pumps may drive any retained mode. Scroll to zoom and drag to pan.",
    ),
    "快时间波形": (
        "同一慢时间帧内把各模复场相干相加，得到一圈的包络。滚轮缩放，拖动平移。",
        "Coherently sum the modes at one slow-time sample to reconstruct one round trip. Scroll to zoom or drag to pan.",
    ),
    "模号 μ": (
        "μ 从中心模 0 向两侧按相邻模式计数。输入光可以注入任意保留模式。",
        "Count adjacent modes from the central μ = 0. A pump can drive any retained mode.",
    ),
    "冷腔 THz": (
        "冷腔共振频率，单位 THz。包含积分色散，尚未计入泵浦引起的 Kerr 频移。",
        "Cold resonance in THz, including integrated dispersion and excluding the pump-induced Kerr shift.",
    ),
    "参考 THz": (
        "参考频率 νₚ(t) + μ·FSR，单位 THz。随泵浦扫频移动，与实际梳齿频率可能有偏差。",
        "Reference grid νₚ(t) + μ·FSR in THz. It moves with the pump and may differ from actual line frequencies.",
    ),
    "相对 GHz": (
        "相对于泵浦的参考频率 μ·FSR，单位 GHz。零点随泵浦移动。",
        "Reference offset μ·FSR in GHz. The origin moves with the pump.",
    ),
    "光子数": (
        "每模腔内光子数 |aμ|²。对所有保留模式求和得到总光子数。",
        "Intracavity photons per mode |aμ|². Sum over the retained window for the total photon number.",
    ),
    "|uμ|²": (
        "归一化模强度 |uμ|² = (2g₀/κ)|aμ|²。各模之和等于一圈的平均归一化强度。",
        "Normalized modal intensity |uμ|² = (2g₀/κ)|aμ|². Summing over modes gives the round-trip mean normalized intensity.",
    ),
    "dB · 参考 1 光子": (
        "10 log₁₀(|aμ|² / 1 光子)。零光子的模式没有有限的 dB 值，因此不绘制。",
        "10 log₁₀ of photon number relative to one photon. Empty modes have no finite dB reading and are omitted.",
    ),
    "dB · 参考 |uμ|² = 1": (
        "10 log₁₀(|uμ|²)，以 |uμ|² = 1 为 0 dB。各帧共享同一参考。",
        "10 log₁₀(|uμ|²). The 0 dB reference is |uμ|² = 1 for every frame.",
    ),
    "同刻度": (
        "勾选后两侧使用同一纵轴范围。取消勾选后，可在左右刻度处分别滚动缩放。独立刻度时请按轴读数比较，不能直接比较两条曲线的高度。",
        "Check to use one vertical range. Uncheck to zoom each side by scrolling over its ticks. With independent scales, compare readings rather than curve heights.",
    ),
    "fast": (
        "快时间 τ = θ/D₁，单位 ps。零点固定居中，一圈为 2π/D₁ 秒，首尾相接。宽度以 ps 或 fs 显示。",
        "Fast time τ = θ/D₁ in ps, centered at a fixed origin. Each turn spans 2π/D₁ seconds. Widths are in ps or fs.",
    ),
    "angle": (
        "θ/2π 表示一圈中的位置，范围 −0.5 到 0.5。两端相接，零点不跟随脉冲移动。宽度以圈计，E06 文献读数另用论文的快时间尺度。",
        "θ/2π gives the position in turns from −0.5 to 0.5. The ends meet and the origin stays fixed. Widths use turns. The E06 paper comparison uses its own fast-time scale.",
    ),
    "归一化强度 |u|²": (
        "归一化强度 |u|² = (2g₀/κ)|A|²。这里用固定的物理尺度归一化，可直接比较不同帧的峰高。",
        "Normalized intensity |u|² = (2g₀/κ)|A|². The scale stays fixed across frames, so changes in peak height remain visible.",
    ),
    "包络强度 |A|²": (
        "包络强度 |A|² 包含各模的相干干涉。一圈平均值等于腔内总光子数。",
        "Envelope intensity |A|² includes interference between modes. Its mean over a round trip equals the intracavity photon count.",
    ),
    "瞬时循环功率 · W": (
        "瞬时循环功率约为 ℏω₀·FSR·|A|²，单位 W。采用窄带近似，脉冲峰值可远高于一圈平均值。",
        "Instantaneous circulating power ≈ ℏω₀·FSR·|A|² in W, using a narrowband approximation. The peak can far exceed the round-trip mean.",
    ),
    "peaks": (
        "半高峰区是一圈内高于全局峰值一半的连通区，首尾相接，未扣背景。宽度取最强峰。仅凭峰区数不能判定稳定孤子数。",
        "Count connected regions above half the global peak on a periodic ring, including background. Width refers to the strongest peak. This count alone cannot establish stable soliton number.",
    ),
    "slow": (
        "慢时间 t，单位 μs。每个采样点对应一整圈的场，竖线标出下方滑块选中的时刻。",
        "Slow time t in μs. Each sample contains a whole round trip. The vertical line marks the selected frame.",
    ),
    "T": (
        "慢时间 T = κᵣt/2。κᵣ 取全局参考模的总能量衰减率。竖线标出当前样本。",
        "Slow time T = κᵣt/2 uses the total energy decay rate of the shared reference mode. The cursor marks the selected sample.",
    ),
    "腔内循环功率": (
        "一圈平均循环功率 = FSR × 腔内能量，单位 W。各模按自己的冷腔频率加权。",
        "Mean circulating power in W equals FSR times cavity energy. Each mode uses its own cold frequency.",
    ),
    "归一化平均强度": (
        "腔内按所选梳齿求和 Σ|uμ|²，归一化尺度由全局参考模决定。",
        "Sum |uμ|² over the selected cavity modes using the common reference scale.",
    ),
    "波导输出功率": (
        "波导输出用参考梳格换算为 mW。同齿入射光和腔泄漏场先相干干涉，再统计功率。",
        "Through-port power in mW uses the reference grid. Incident light and cavity leakage interfere on each mode before summation.",
    ),
    "相对输出光子流": (
        "归一化输出 X_out 在驱动强度单位下计量同齿干涉。未标定时需给出 η。关泵后仍能读出腔中余场的泄漏。",
        "X_out uses drive-intensity units and includes coherent interference. Uncalibrated output requires η. Residual photon leakage remains visible after switch-off.",
    ),
    "＋ 添加图区": (
        "增加一个独立图区，最多同时显示三个。同一种图可用不同坐标或单位并排比较。",
        "Add an independent plot, up to three. Repeat a plot with different axes or units to compare views.",
    ),
    "移除图区": (
        "只关闭此图区，至少保留一个。轨迹和所有已计算样本仍在。",
        "Remove this panel and keep at least one plot. The trajectory and its samples remain available.",
    ),
    "play.toggle": (
        "播放或暂停已保存的复场。正放到末帧后，再播放会从首帧开始。倒放方向相反。切换页面会暂停。",
        "Play or pause the saved fields. Starting forward at the end restarts from the first frame. Reverse works the other way. Changing pages pauses playback.",
    ),
    "play.home": (
        "暂停并回到第一份留存复场。只保存尾段时，这一帧的仿真时间可能大于零。",
        "Pause at the first retained field. For a stored tail, this may be later than simulation time zero.",
    ),
    "play.loop": (
        "到达边界后，按同一方向从另一端继续。不在首尾两帧之间插值。",
        "Resume from the other end in the same direction. No frames are interpolated between endpoints.",
    ),
    "play.speed": (
        "输入每秒播放的帧数，正整数正放，负整数倒放。每步对应一份留存复场。实际仿真时间间隔可能不均匀。",
        "Enter a nonzero integer in frames per second. Use negative values for reverse. Each frame is a saved field. Simulated time intervals may differ.",
    ),
    "play.strategy": (
        "逐帧模式在绘制较慢时减速。保持速度允许跳过中间帧，可能略过协议切点，原始样本全部保留。",
        "Every frame slows down to show all fields. Keep pace may skip intermediate frames, including switches. It preserves all original samples.",
    ),
    "frame": (
        "切换保存的慢时间样本。频谱和快时间波形随帧更新，功率曲线上的竖线同步移动。",
        "Select a saved slow-time sample. Spectrum, waveform and time cursors follow the same frame.",
    ),
    "hold": (
        "停扫后逐帧统计。峰峰差是最大值减最小值，反映保持区间内的变化幅度。",
        "Frame statistics during the hold. A peak-to-peak span is the maximum minus the minimum over this interval.",
    ),
    "plot": (
        "滚轮缩放，拖动平移。竖线对应选中的慢时间帧，右上角复位可恢复自动范围。",
        "Scroll to zoom, drag to pan. The vertical line follows the selected frame. Reset zoom restores automatic bounds.",
    ),
    "文件": (
        "在这里载入工程和结果，或导出新文件。已有文件受到保护。",
        "Load a project or result, or export a new file. Existing files are protected.",
    ),
    "新建工程": (
        "从模板或默认值新建独立的工程标签页。普通工程和文献案例合计最多 10 页。",
        "Start a separate project tab from a template or defaults. Projects and literature cases share a ten-tab limit.",
    ),
    "打开项目": (
        "JSON 恢复输入。单次 HDF5 同时恢复已保存的复场，可直接浏览各帧。",
        "JSON restores inputs. A single-run HDF5 also restores the field samples for browsing.",
    ),
    "另存项目": (
        "将编辑器中的输入和可选 η 保存为新 JSON，不会保存结果复场。",
        "Save current inputs and optional η to a new JSON file. Use HDF5 to include results.",
    ),
    "导入": (
        "模式表 CSV 用于新建设备。参数和色散 JSON 需要匹配当前参数体系。",
        "Create a device from a mode table CSV. Parameter and dispersion JSON must match the current units.",
    ),
    "tabs.full": (
        "已打开 10 个工程或案例。请先关闭其中一页。",
        "Ten projects or examples are open. Close one tab first.",
    ),
    "project.export": (
        "保存当前输入、色散、上次计算结果或选中时刻的频谱。结果与频谱需要先运行或打开存档。",
        "Save inputs, dispersion, the last result or a spectrum. To export results, first run or open a result.",
    ),
    "导入模式表 CSV…": (
        "用连续模号、积分色散和逐模衰减率创建器件工程。确认前请核对 SI 单位和器件参数。",
        "Create a device from consecutive modes, integrated dispersion and modal decay rates. Check SI units and device scales before confirming.",
    ),
    "导入参数 JSON…": (
        "只替换当前侧的参数和初态。工程和归一化参数文件分开读取，另一侧草稿保留。",
        "Load parameters and an initial field into the matching draft. Device and normalized files are separate. The other draft is unchanged.",
    ),
    "导出参数 JSON…": (
        "将当前侧的输入和初态导出为独立参数文件。工程侧用 SI，归一化侧用无量纲值。另存工程可保留完整编辑信息。",
        "Save inputs and the initial field as an independent parameter file in SI or normalized units. Save the project to retain the full editing state.",
    ),
    "导出色散 JSON…": (
        "写入当前输入的逐模色散。工程侧为 Hz，归一化侧为 qμ。缩窗后可选保留整表或只存计算窗口。",
        "Export current modal dispersion in Hz or as dimensionless qμ. After narrowing the window, choose the full table or only the active modes.",
    ),
    "完整色散表": (
        "写入所有保留的模号及色散值，同时记录当前计算窗口。重读后仍可扩窗。",
        "Keep all available modes and offsets along with the current window. Reopen to expand the window later.",
    ),
    "当前窗口": (
        "写入当前求解使用的模号范围。若以后需要恢复外侧数据，请另存整表。",
        "Write just the modes used for this solve. Save the full table separately if you need the outer modes later.",
    ),
    "关闭标签页": (
        "处理本页未保存的修改和任务后关闭。其他页的输入和排队顺序保持不变。",
        "Close this tab after handling its pending edits and job. Other tabs keep their inputs and relative queue order.",
    ),
    "导出 HDF5": (
        "保存上次运行的输入、已取得的样本和分析用 η。取消或失败时只写有效前缀。",
        "Save the last run’s inputs, available samples and optional η. Cancelled or failed runs retain only the valid prefix.",
    ),
    "导出频谱": (
        "仅导出选中时刻的逐模读数。屏幕上的缩放和 dB 选项不会改变 CSV 数据。",
        "Export the selected sample by mode. Zoom and dB display options do not alter the CSV.",
    ),
    "退出": (
        "关闭主窗口。活动任务会收到停止请求，未保存的输入会提示另存。",
        "Close the main window. Running tasks receive a stop request and you can save unsaved inputs.",
    ),
    "编辑": (
        "编辑当前文本，或恢复载入工程时的计算参数。",
        "Edit the focused text field or restore the loaded simulation inputs.",
    ),
    "撤销": (
        "撤销当前输入框中的上一次编辑。",
        "Undo the last edit in the focused field.",
    ),
    "重做": (
        "重新应用当前输入框中撤销的编辑。",
        "Reapply an edit undone in this field.",
    ),
    "剪切": (
        "把选中的可编辑文本移到剪贴板。",
        "Move selected editable text to the clipboard.",
    ),
    "复制": (
        "复制选中的文本，保留原内容。",
        "Copy the selection without changing the original text.",
    ),
    "粘贴": (
        "把剪贴板文本插入当前输入框，请核对单位。",
        "Insert clipboard text in this field. Check the units before running.",
    ),
    "全选": (
        "选中当前输入框的全部文本。",
        "Select all text in the focused field.",
    ),
    "恢复载入的参数与初态": (
        "恢复本侧载入时的参数、初态和分析用 η，保留图表布局和另一侧草稿。",
        "Restore this draft’s loaded parameters, initial field and analysis η. Keep the plot layout and the other draft.",
    ),
    "视图": (
        "切换独立参数或调整图轴。每套输入分别保留自己的结果。",
        "Switch drafts or adjust plot axes. Each draft keeps its own results.",
    ),
    "继续使用已有参数": (
        "回到上次编辑的归一化草稿，保留已有计算结果。",
        "Return to the normalized draft with its edits and existing result.",
    ),
    "从工程重新转换": (
        "用当前器件、输入光和积分设置重新生成归一化草稿。注意线性插值的列从输入功率变为归一化驱动强度。",
        "Rebuild the normalized draft from the current device, inputs and solver. The interpolated column now represents drive intensity X.",
    ),
    "使用归一化默认值": (
        "用归一化模板或内置默认值替换归一化草稿。工程侧不变。",
        "Replace the normalized draft with its saved template or built-in defaults. The device draft stays unchanged.",
    ),
    "光谱横轴": (
        "改变最近选中的频谱图横轴。同一组模式可按模号或频率标记。",
        "Change the most recently selected spectrum. Label the same modes by index or frequency.",
    ),
    "光谱纵轴": (
        "改变最近选中的频谱图纵轴。dB 使用固定参考值。",
        "Choose linear or fixed-reference dB units for the most recently selected spectrum.",
    ),
    "恢复布局": (
        "恢复当前工程类型的默认三图和面板尺寸。另一种工程类型的图区组合保留。",
        "Restore the default three plots and pane sizes for this project type. The other layout is retained.",
    ),
    "仿真": (
        "选择后端，运行或取消当前工程。从已保存的复场可另起一次停扫续算。",
        "Choose a backend, run or cancel the project. A saved field can start a separate hold.",
    ),
    "运行仿真": (
        "检查并提交当前输入。全程序按提交顺序运行，等待和运行期间可复制本页继续调参。",
        "Validate inputs and join the application queue. Duplicate this tab to edit a copy while the job waits or runs.",
    ),
    "取消": (
        "撤回本页的等待任务，或请求运行中的任务在下一次安全检查时停止。",
        "Withdraw this tab’s queued job or ask a running job to stop at its next safe checkpoint.",
    ),
    "计算后端": (
        "控制下一次求解。关于窗口可核对上次实际使用的设备。",
        "Select the backend for the next run. Check About for the device used for the last result.",
    ),
    "固定失谐续算…": (
        "从选中帧或积分末态的复场和累计相位出发，保持各束光的频率和功率继续计算。",
        "Continue from the selected frame or integrated terminal field. Keep the accumulated phases, frequencies and powers.",
    ),
    "示例": (
        "在新标签页载入单次工程。需要多次对照时，可在离线教材中导出脚本。",
        "Load one project in a new tab. For repeated comparisons, download a script from the offline guide.",
    ),
    "七模短时验证": (
        "七模短程算例可用于检查安装、求解器和导出。",
        "Use the short seven-mode run to check the installation, solver and exports.",
    ),
    "固定功率扫频": (
        "沿线性失谐斜坡保持入射功率，随后停扫观察波形和功率。",
        "Ramp the detuning at fixed incident power. Observe the waveform and power during the subsequent hold.",
    ),
    "E01": (
        "E01 比较小信号解析增益与早期边带增长。请在泵浦明显耗尽前读数。",
        "E01 compares small-signal gain and early sideband growth. Read before appreciable pump depletion.",
    ),
    "E02": (
        "E02 比较功率台阶与脉冲变化。可在同一时刻对照腔内、波导和去泵浦曲线。",
        "E02 links power steps to pulse changes. Compare cavity, through-port and pump-filtered traces at the same time.",
    ),
    "E03": (
        "E03 研究初始微扰与末态峰区分布。单条轨迹仅代表一次抽样。",
        "E03 studies the distribution of final peak regions across initial perturbations. One trajectory is a single draw.",
    ),
    "E04": (
        "E04 从共用制备态进入不同工作点。先读时序和频谱，再独立判断。",
        "E04 starts operating points from a common preparation. Inspect the time series and spectrum before deciding.",
    ),
    "E05": (
        "E05 检验单脉冲的脉宽和频谱标度。比较时同时核对驱动和失谐。",
        "E05 tests single-pulse width and spectral scaling. Compare drive and detuning together.",
    ),
    "设置": (
        "管理界面偏好和两种工程的新建默认值。",
        "Manage interface preferences and separate defaults for the two project types.",
    ),
    "语言": (
        "即时切换中英文，保留输入、已算出的样本与复核选择。",
        "Switch language without losing input, computed samples or review selections.",
    ),
    "跟随系统": (
        "下次启动按系统语言选择英文或简体中文。",
        "Use the system language to choose English or Simplified Chinese on startup.",
    ),
    "全局偏好…": (
        "配置下次启动的后端、语言、窗口和文件夹记忆。",
        "Manage startup backend, language, window geometry and folder preferences.",
    ),
    "将当前参数设为新建工程默认值…": (
        "同类新工程可使用当前器件、初态和积分设置。既有文件、文献预设和分析用 η 不受影响。",
        "Reuse inputs, initial field and solver for new projects of this type. Existing files, literature presets and analysis η are separate.",
    ),
    "恢复默认设置…": (
        "清除界面偏好和两套新建模板。当前计算输入与已有文件保留。",
        "Clear interface preferences and both new-project templates. Keep current inputs and existing files.",
    ),
    "帮助": (
        "查看离线教材、项目链接、版本和运行设备。",
        "Find the offline textbook, project links, version and runtime device.",
    ),
    "离线教程": (
        "在系统浏览器打开当前语言的本地教材。公式和交互数据均已内嵌。",
        "Open the local textbook in your browser in the current language. Equations and interactive data are embedded.",
    ),
    "构建并打开离线教程": (
        "使用已安装的 Node.js 构建工具从本机章节源码重新生成教材。",
        "Rebuild the textbook from local chapter sources with the installed Node.js tools.",
    ),
    "当前案例推导": (
        "打开当前文献案例对应的背景、推导、观察步骤和证据限制。",
        "Open this case’s physics, derivation, observation steps and evidence limits.",
    ),
    "GPU 模式数与 FFT": (
        "查阅 CUDA 支持的物理模式窗，以及去混叠补零长度对性能的影响。",
        "Check CUDA mode-window support and how de-aliasing FFT lengths affect performance.",
    ),
    "项目官网": (
        "在浏览器打开项目网站，需要网络连接。",
        "Open the project website in a browser. Requires a connection.",
    ),
    "GitHub": (
        "在浏览器查看公开源码、版本和问题记录。",
        "View public source, releases and issues in your browser.",
    ),
    "检查更新…": (
        "仅点击时向 GitHub 查询正式版本。下载和安装由你决定。",
        "Query GitHub for a stable release only when clicked. You decide whether to download or install.",
    ),
    "关于 pyCME": (
        "显示源码或发行包的版本及提交。上次运行一栏来自结果记录，可用来核对 CPU 或 GPU 设备。",
        "Check the build and revision. The last result records the CPU or GPU actually used.",
    ),
    "默认计算后端": (
        "只设置下次启动时的首选后端，当前任务不变。",
        "Set the preferred backend at next startup without changing the active task.",
    ),
    "随发行包": (
        "采用当前构建的默认后端，源码启动默认选择 CPU。",
        "Use the build’s default backend. A source launch defaults to CPU.",
    ),
    "按屏幕 DPI 自动缩放": (
        "Qt 按当前屏幕 DPI 缩放界面，图轴单位和原始样本不变。",
        "Qt adapts the interface to the screen DPI. Axis units and raw samples do not change.",
    ),
    "记住窗口尺寸和面板位置": (
        "重启时恢复窗口和分隔条位置。两种工程的图区组合另行记忆。",
        "Restore the window size and divider on restart. Plot choices are stored separately for each project type.",
    ),
    "记住打开和导出目录": (
        "分别记住所选文件夹。关闭后文件对话框使用默认位置。",
        "Remember separate open and export folders. Disable to use the default location.",
    ),
    "选取…": (
        "选择相应文件对话框下次打开时的起始目录。",
        "Choose the starting folder for this file dialog.",
    ),
    "实际器件 · 固定输入功率": (
        "用实际器件尺度建模。扫频保持入射功率，光子流随泵浦频率变化。",
        "Use a physical device. Incident power is fixed during a sweep, so photon flux varies with pump frequency.",
    ),
    "独立归一化 · 固定 X": (
        "扫频时失谐改变，驱动强度 X 固定。切到工程参数时恢复原器件或工程默认值，不能从 X 反推出唯一器件。",
        "Detuning varies while X stays fixed. Switching to Device restores its draft or defaults. X alone does not determine a unique device.",
    ),
    "物理模式数": (
        "保留的物理腔模数量，含泵浦模。FFT 补零只用于去混叠，不会增加物理腔模。",
        "Number of retained physical modes including the pump. FFT padding prevents aliasing without adding physical modes.",
    ),
    "new.protocol": (
        "线性扫频时失谐随时间改变，到达终点后保持。固定工作点从开始就保持失谐不变。",
        "A sweep ramps detuning and then holds it. A fixed operating point keeps detuning constant from the start.",
    ),
    "线性扫频与停扫": (
        "先线性改变泵浦失谐，到终点后保持，观察暂态和稳定性。",
        "Ramp pump detuning linearly, then hold the endpoint to observe transients and stability.",
    ),
    "固定工作点": (
        "失谐在整个求解期间保持不变。适合观察给定初场的演化。",
        "Keep detuning fixed throughout the run and examine evolution from the chosen field.",
    ),
    "使用已保存的默认参数": (
        "从该建模方式的模板读入完整输入，包含模式窗和演化协议。",
        "Load all inputs from the template for this model, including the mode window and evolution protocol.",
    ),
    "生成新种子": (
        "换一组初始随机复振幅。记录整数，便于在同一环境复算。",
        "Draw a new initial random field. Record the integer for replay in the same environment.",
    ),
    "读数对照": (
        "并列查看文献目标、解析预期、本地基准和本次计算的可比观测量。",
        "Compare the published target, analytical prediction, local baseline and current observables.",
    ),
    "恢复文献预设": (
        "恢复本侧预设的全部输入和初态。若只想还原色散并保留泵浦修改，选积分色散中的“内置”。",
        "Restore all preset inputs and the initial field in this draft. To keep the edited pump, choose Preset in the dispersion panel instead.",
    ),
    "文献目标": (
        "原文研究的问题及对照量。请核对论文与本例使用的参数和定义。",
        "The paper’s target and observables. Check how its parameters and definitions compare with this example.",
    ),
    "解析预期": (
        "来自解析推导的预期，适用范围受推导所用近似限制。",
        "The analytical prediction holds within the approximations used in its derivation.",
    ),
    "本地基准": (
        "在已知输入下获得的对照。敏感轨迹应比较物理观测量和统计，而非要求逐帧重合。",
        "Reference obtained for known inputs. Compare observables and statistics for sensitive trajectories.",
    ),
    "本次输出": (
        "来自上次实际运行。若编辑器输入已改动，请重算后再比较。",
        "Read from the last run. Recompute before comparing any edited inputs.",
    ),
    "重新检查并预览": (
        "校验连续模号、零模、损耗与输入设置。表格同时列出原始 SI 值和工程单位。",
        "Validate consecutive indices, the pump mode, losses and inputs. Inspect both raw SI and engineering values.",
    ),
    "确认并新建工程": (
        "保留原始模式表并新建设备工程，不会插值或拟合。",
        "Keep the original mode table and create a device project without interpolation or fitting.",
    ),
    "dint": (
        "积分色散 Dint = ωμ − ω₀ − μD₁，单位 rad/s，中心模取零。",
        "Integrated dispersion Dint = ωμ − ω₀ − μD₁ in rad/s. It vanishes at the center mode.",
    ),
    "dint.mhz": (
        "原始积分色散除以 2π 并换算为 MHz。保留每个模式的原始值。",
        "Divide the raw integrated dispersion by 2π and convert to MHz. Original mode values are preserved.",
    ),
    "intrinsic": (
        "逐模内禀能量衰减率 κ₀，原始单位 s⁻¹。除以 2π 得 Hz。",
        "Intrinsic energy decay rate κ₀ of each mode in s⁻¹. Divide by 2π to obtain Hz.",
    ),
    "external": (
        "逐模外耦合能量衰减率 κₑₓ，原始单位 s⁻¹。除以 2π 得 Hz。",
        "External coupling rate κₑₓ of each mode in s⁻¹. Divide by 2π to obtain Hz.",
    ),
    "导出": (
        "将计算结果保存为 HDF5，或导出当前帧的频谱 CSV。",
        "Save the result as HDF5 or export the current spectrum to CSV.",
    ),
    "关闭窗口": (
        "返回主窗口。保存有用的结果和人工意见后再关闭。",
        "Return to the main window. Save needed results and reviews before closing.",
    ),
    "solver": (
        "选择 RK4 固定步长或 CPU DOP853 自适应积分。改变算法后应重新检查观测量收敛。",
        "Choose fixed-step RK4 or adaptive CPU DOP853. Recheck observable convergence when switching algorithms.",
    ),
    "dismiss": (
        "关闭此对话框，放弃尚未确认的更改。",
        "Dismiss this dialog and discard changes that have not been confirmed.",
    ),
    "accept": (
        "确定并应用这次修改。",
        "Confirm and apply these changes.",
    ),
    "source": (
        "色散预览反映当前有效输入。其他曲线与结果导出使用上一次实际运行的设置和初态。",
        "Dispersion previews current valid inputs. Other plots and result exports use the inputs and initial field of the previous run.",
    ),
    "fit": (
        "输入为按模式排列的原始表格。检查表头中的频率单位与衰减率。",
        "Inspect the mode-resolved input table. Check frequency units and decay rates in its headings.",
    ),
}
