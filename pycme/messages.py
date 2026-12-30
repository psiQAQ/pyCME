"""Human-readable diagnostics. Stored solver messages and JSON remain unchanged."""

import re

from .english import EN


language = "zh-CN"


def tr(source, *values):
    """Format the selected template. User input is never used as a format string."""
    template = EN.get(source, source) if language == "en" else source
    return template.format(*values) if values else template


def translate_error(error):
    return diagnostic_text(error, language)


ZH_ERRORS = {
    "use 1 to 6 increasing perturbation levels up to 0.1": "请按升序填写 1 至 6 个扰动幅度，最大为 0.1。",
    "relative perturbation must be positive": "相对扰动幅度必须为正。",
    "select a pumped sweep with four interior holds": "请选择带泵浦且包含四段内部驻留的扫频工程。",
    "increase the smallest kick. It vanishes at double precision": "最小扰动在双精度下会舍入为零，请增大扰动幅度。",
    "capture needs a nonzero, seeded initial field": "捕获研究需要种子生成的非零初场。",
    "exclude the source seed from the independent trials": "请让独立种子范围避开来源工程的种子。",
    "choose a frame inside the verified single-soliton window": "请在已检出的单孤子窗口内选择起始帧。",
    "pairing requires identical capture plans": "配对比较需要相同的扫频条件、扰动和种子计划。",
    "paired trials have different initial fields": "配对试验的实际复初场不同。",
    "unsupported sweep study or criteria version": "这份扫频研究的格式或判据版本不受支持。",
    "study archive budget exceeded. Reduce seeds, levels, duration or modes": "预计研究记录过大，请减少种子、扰动级数、驻留时长或模式数。",
    "the unperturbed control did not retain one stable soliton": "未扰动对照未保持稳定单孤子，无法继续判读恢复。",
    "scan knots must increase strictly between start_s and stop_s": "节点时间须严格递增，且位于起扫和停扫时刻之间。",
    "scan knots must be time and detuning pairs": "每个扫频节点需要时间和失谐。",
    "scan detuning exceeds drive range": "扫频失谐超出驱动范围。",
    "no separate refinement is defined for this preset": "该预设没有单独的细化复核配置。",
    "could not prepare a stationary eight-pulse train": "未能制备满足残差要求的八脉冲定态。",
    "open this study in its corresponding example": "请在相应案例页中重开此研究。",
    "study exceeds 1 GiB working budget. Use fewer CPU processes.": "研究工作内存超过 1 GiB。请减少 CPU 进程数。",
    "CUDA study exceeds 1 GiB buffer budget": "CUDA 研究批次的缓冲区超过 1 GiB 限制。",
    "CUDA step schedule exceeds 256 MiB. Use a shorter interval.": "CUDA 积分步表超过 256 MiB。请缩短积分区间。",
    "choose an odd grid side between 3 and 31": "每轴点数须为 3 至 31 的奇数。",
    "choose an empty or new study folder": "请选择一个新的空目录保存研究。",
    "invalid case study manifest": "案例研究清单无效。",
    "invalid study record": "研究记录损坏或与当前清单不符。",
    "another result already occupies this study point": "该点已有不同的计算结果，原文件已保留。请检查目录或新建研究。",
    "full record does not match the study point": "所存完整轨迹与研究点不符。请检查原始记录和计算后端。",
    "missing full study record": "缺少该研究点的完整轨迹文件。",
    "missing study record metrics": "该研究点的统计读数不完整。",
    "missing parent record": "缺少当前工作点所需的前一步记录。",
    "invalid study record state": "研究点的状态标记无效。",
    "invalid study record field": "研究点的末帧复场无效。",
    "invalid study record field size": "研究点的末帧复场与模式数不符。",
    "this point is not complete": "该工作点尚未算完。",
    "recreated input differs from the saved record": "复算初场或计算参数与存档不符。",
    "recalculated field differs from the saved study point": "复算轨迹与研究记录不符。",
    "study environment changed. Start a new study.": "复算环境已改变。请在原环境复算或新建研究。",
    "study options or computing environment do not match": "研究参数或计算环境与存档不符。",
    "analysis refers to different input data or port settings": "分析记录所用的复场或端口设置与当前轨迹不同。",
    "expected pycme-analysis version 1": "需要 pycme-analysis 第 1 版记录。",
    "expected two inclusive mode bands": "请选择两组包含端点的模号区间。",
    "invalid band or mode outside the physical window": "所选频带无效或超出物理模式窗。",
    "expected ordered inclusive sample indices": "请选择按时间先后排列的帧索引。",
    "frame outside the available trajectory": "指定帧超出已有轨迹。",
    "trajectory belongs to a different project": "所选轨迹来自另一工程。",
    "analysis cancelled": "分析已取消。",
    "open this file with Import dispersion, not Open project": "请使用“文件 → 导入 → 色散 JSON”打开这条曲线。",
    "open this file with Import parameters": "请使用“文件 → 导入 → 参数 JSON”打开这组参数。",
    "expected pycme-parameters version 1": "需要 pycme-parameters 第 1 版参数 JSON。",
    "wrong dispersion representation for this project": "色散体系与当前参数不符。Hz 表请在工程侧导入，无量纲表请在归一化侧导入。",
    "wrong parameter representation or units": "参数体系或单位不符。请切换到文件对应的工程或归一化参数页。",
    "expected pycme-dispersion version 1": "需要 pycme-dispersion 第 1 版色散 JSON。",
    "dispersion representation and unit must match": "必须使用 physical 与 Hz，或 dimensionless 与 1 的组合。",
    "dispersion needs one finite real offset per mode and zero at μ=0": "每模需要一个有限的实数色散值，零模处必须严格为 0。",
    "active_window must contain two integer endpoints spanning mode zero": "active_window 的两个整数端点必须包含零模。",
    "{0} covers μ={1}…{2}, need μ={3}…{4} (missing left {5}, right {6})":
        "{0} 覆盖 μ={1}…{2}，当前需 μ={3}…{4}，左缺 {5} 模，右缺 {6} 模。请缩窗或补充数据。",
    "dispersion, d1 and omega0 must give finite, positive, increasing cold-cavity frequencies":
        "请检查参考频率 omega0、自由光谱范围 d1 与色散 d2…d5。冷腔频率必须为有限正值且严格递增。",
    "through power requires positive reference frequencies": "参考频率必须为正，无法换算波导功率。",
    "relative output requires uniform linewidth and coupling": "相对输出要求各模线宽和外耦合占比一致。",
    "relative output requires a nonzero normalized drive": "没有入射泵浦，无法计算相对输出光子流。",
    "analysis eta requires an uncalibrated project": "仅未标定的归一化工程可以假设外耦合占比。",
    "postprocess.eta cannot be null": "分析用的外耦合占比 η 不能为 null，请填写数值或移除 postprocess 字段。",
    "postprocess does not belong in the solver snapshot": "求解快照不能包含分析条件，η 应保存到结果文件的独立属性。",
    "eta must be a finite real number": "外耦合占比 η 必须是有限实数。",
    "eta must be positive": "外耦合占比 η 必须大于 0。",
    "eta must not exceed 1": "外耦合占比 η 不能超过 1。",
    "use --task or --all to compute results for --csv": "导出 CSV 需要 --task 或 --all 进行复算",
    "choose a task between 1 and {0}": "请选择 1 到 {0} 之间的任务编号",
    "CSV already exists or its parent directory is missing": "CSV 已存在或其上级目录不存在",
    "desktop dependencies missing. Install the gui extra.": "缺少桌面依赖，请安装 gui 可选组。",
    "output paths must differ": "两个输出文件的路径不能相同",
    "choose a new file in an existing folder: {0}": "请在已有目录内选择新文件，请检查路径 {0}",
    "use --output for more than 100000 complex amplitudes": "复振幅超过 100000 个，请用 --output 保存",
    "direct evaluates {0} triples per RHS. Use fft for large systems.":
        "直接求和每次计算右端项需要枚举 {0} 个三元组，大规模问题建议使用 fft。",
    "project JSON exceeds 16 MiB": "工程 JSON 超过 16 MiB",
    "unsupported project version": "不支持此工程版本",
    "seed must be a nonnegative integer": "种子必须为非负整数",
    "perturbation range exceeds the retained modes": "微扰范围超出模式窗口",
    "normalization requires positive pump linewidth and g0": "归一化要求泵浦模线宽和 g₀ 大于零",
    "duplicate field: {0}": "字段重复 · {0}",
    "missing {0} fields: {1}": "{0} 缺少字段 · {1}",
    "unknown {0} fields: {1}": "{0} 含未知字段 · {1}",
    "{0} must be positive": "{0} 必须大于零",
    "{0} must be nonnegative": "{0} 不能为负",
    "{0} must be finite": "{0} 必须是有限值",
    "{0} must be a finite real number": "{0} 必须是有限实数",
    "could not convert string to float: {0}": "{0} 无法转换为数字",
    "invalid literal for int() with base 10: {0}": "{0} 不是十进制整数",
    "Project exceeds output budget (256 MiB estimate, up to 262144 samples and 32768 modes). Reduce time_s or mu.":
        "超出输出预算（估算上限 256 MiB、262144 个采样点、32768 模）。请减少采样点或模式数。",
    "CUDA requires RK4 and fft or fft-split. Select CPU for other solvers.":
        "CUDA 需要 RK4 和 fft 或 fft-split。其他求解器请选 CPU。",
    "CUDA requires centered modes, N in {0}": "CUDA 要求泵浦居中，模式数 N 可选 {0}",
    "CUDA component missing. Use the GPU build or set PYCME_CUDA_IMAGE.":
        "缺少 CUDA 组件。请使用 GPU 版或设置 PYCME_CUDA_IMAGE。",
    "Cannot load CuPy and CUDA 12. Check the GPU installation. {0}":
        "无法加载 CuPy 和 CUDA 12。请检查 GPU 环境。{0}",
    "CUDA device 0 is {0}. This build requires sm_89.": "CUDA 设备 0 为 {0}。此版本要求 sm_89。",
    "CUDA device 0: {0}": "CUDA 设备 0 · {0}",
    "CUDA image lacks N={0}. Rebuild the GPU component.": "CUDA 内核缺少 {0} 模入口。请重新构建 GPU 组件。",
    "{0} must be an object": "{0} 必须是对象",
    "the following arguments are required: {0}": "缺少必填参数 · {0}",
    "unrecognized arguments: {0}": "无法识别的参数 · {0}",
    "argument {0}: invalid choice: {1} (choose from {2})": "参数 {0} 的值 {1} 无效，可选值为 {2}",
    "argument {0}: expected one argument": "参数 {0} 需要一个值",
    "argument {0}: not allowed with argument {1}": "不能同时使用参数 {0} 和 {1}",
    "argument {0}: invalid int value: {1}": "参数 {0} 需要整数，当前值为 {1}",
    "mode_table_csv line {0}: {1}": "模式表第 {0} 行 · {1}",
    "mode_table_csv is empty": "模式表为空",
    "expected CSV header {0}": "CSV 需要以下表头 · {0}",
    "expected four columns at row {0}": "第 {0} 行应有四列",
    "mu must be consecutive and increasing, including mode zero": "模号 μ 必须连续递增且包含零模",
    "scan start_s and stop_s must be within time_s": "扫频起止时刻须在输出时间范围内且严格递增",
    "times must be finite and strictly increasing": "时间须为有限值且严格递增",
    "{0} must be finite and nonnegative": "{0} 必须是非负有限值",
    "dint_rad_s must be finite and exactly zero at mu=0": "积分色散须为有限值，零模处必须严格为零",
    "d2, d1 and omega0 must give finite, positive, increasing cold-cavity frequencies":
        "请检查参考频率 omega0、FSR d1 和色散 d2。冷腔频率须为有限正值且严格递增。",
}

EN_ERRORS = {
    "只有未标定的归一化工程需要填写参考尺度": "Only uncalibrated normalized projects need reference scales.",
    "模式表或逐模损耗需要逐模标定，不能用统一线宽替换":
        "Calibrate each mode separately for a mode table or mode-dependent loss.",
    "需要为每个模式提供一个损耗值": "Provide one loss rate per mode.",
    "不能为负值": "A nonnegative value is required.",
    "输出至少需要两个采样点": "Request at least two output samples.",
    "{0} 需要有效数值": "Enter a valid number for {0}.",
    "请将项目和结果保存到程序目录以外，以免清理便携版时丢失。":
        "Save projects and results outside the portable application folder.",
}


def diagnostic_text(error, language):
    """Translate known messages at the display boundary, preserving unknown details."""
    message = str(error)
    if language == "en":
        if message in EN:
            return EN[message]
        for key in ("{0} 缺少换算尺度", "{0} 锁定的归一化量无法换算，请检查线宽、耦合与 g₀"):
            if message.endswith(key[3:]):
                return EN[key].format(message[:-len(key[3:])])
        if message.startswith("复算环境不一致 · "):
            return EN["复算环境不一致 · "] + message.partition(" · ")[2]
    catalog = ZH_ERRORS if language == "zh-CN" else EN_ERRORS
    if message in catalog:
        return catalog[message]
    for source, target in catalog.items():
        if "{0}" not in source:
            continue
        parts = re.split(r"\{\d+\}", source)
        match = re.fullmatch("(.+?)".join(map(re.escape, parts)), message)
        if match:
            values = match.groups()
            if source.startswith("mode_table_csv line "):
                values = (values[0], diagnostic_text(values[1], language))
            return target.format(*values)
    return message
