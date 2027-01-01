"""Built-in literature protocols. Project files contain the actual inputs, not code."""

import numpy as np

from . import case_readings
from .dark import conversion, efficiency, fronts, notches, observe_tail, profile_size
from .messages import EN, tr, translate_error
from .xue import comb_spacing, excitation
from .herr import herr, herr_rk4
from .instability import dominant_pairs, first_sidebands, gain, godey, pair_slope
from .jaramillo import fixed_power, prepare
from .observables import pulse_metrics
from .project import CENTER_NOISE
from .scaling import FIGURE, coen, stationary_shape


SCALING = {f"E05-x{x}d{d}-v1": (x, d) for x, d in FIGURE}
HERR_PRESETS = {"E02-ramp-v1": herr, "E02-rk4-v1": herr_rk4}
PAIR_GAIN = float(gain(8, alpha=1., beta=-.04, rho=1.2))
# Independent runs with the six original presets, also tabulated in the offline guide.
SCALED_CPU = {
    (10, 8): (1.82673852, 1.76768680), (10, 10): (1.69296189, 2.10903529),
    (10, 11): (1.63793768, 2.27660582), (30, 24): (1.91429443, 1.66017506),
    (30, 30): (1.73582278, 2.03937630), (30, 33): (1.66393880, 2.22811816),
}
S11_AXIS = {
    "E06-axis6-v1": (6, "none"), "E06-axis4-v1": (4, "none"), "E06-axis2-v1": (2, "none"),
    "E06-axisdetune-v1": (2, "detune"), "E06-axisdrive-v1": (2, "drive"),
}
FRONTS = {
    "E06-w6-v1": (6, "none"), "E06-w4-v1": (4, "none"), "E06-w2-v1": (2, "none"),
    "E06-detune-v1": (2, "detune"), "E06-drive-v1": (2, "drive"),
    "E06-w4detune-v1": (4, "detune"), "E06-w4drive-v1": (4, "drive"),
    **S11_AXIS,
}
EXCITATION = {"E07-two-v1": (2, "bare"), "E07-one-v1": (1, "bare"),
              "E07-shifted-v1": (1, "shifted")}
CONVERSION = {
    "E08-bright-v1": (True, 257, False), "E08-dark-v1": (False, 257, False),
    "E08-widebright-v1": (True, 513, False), "E08-widedark-v1": (False, 513, False),
    "E08-samplebright-v1": (True, 513, True), "E08-sampledark-v1": (False, 513, True),
}
DARK_PRESETS = FRONTS.keys() | EXCITATION.keys() | CONVERSION.keys()
FRONT_MEASUREMENTS = FRONTS.keys() | EXCITATION.keys()
DARK_GROUPS = {"E06": "暗脉冲的维持与呼吸", "E07": "分段频移辅助激发", "E08": "亮暗脉冲的转换效率"}
DYNAMICS_GROUPS = case_readings.GROUPS
DYNAMICS_PRESETS = case_readings.PRESETS
EXAMPLE_GROUPS = {
    "E01": "增益与起振", "E02": "扫频功率台阶", "E03": "固定功率扫频与选态",
    "E04": "跳变前的制备", "E05": "单脉冲标度", **DARK_GROUPS, **DYNAMICS_GROUPS,
}

TITLES = {
    "E01-pair-v1": "E01   小信号增益",
    "E01-noise-v1": "E01   小噪声起振",
    "E02-ramp-v1": "E02   扫频中的功率台阶 · DOP853 (CPU)",
    "E02-rk4-v1": "E02   扫频中的功率台阶 · RK4 (CPU 或 GPU)",
    "E03-ramp-v1": "E03   固定功率扫频 · 单条",
    "E04-prep-v1": "E04   跳变前的制备态",
    **{key: f"E05   单脉冲   X = {x}，Δ = {d}" for key, (x, d) in SCALING.items()},
    "E06-w6-v1": "E06   初宽 6 · 前沿锁定",
    "E06-w4-v1": "E06   初宽 4 · 前沿振荡",
    "E06-w2-v1": "E06   初宽 2 · 无干预",
    "E06-detune-v1": "E06   初宽 2 · 升失谐",
    "E06-drive-v1": "E06   初宽 2 · 降泵幅",
    "E06-w4detune-v1": "E06   教学对照 · 宽 4 升失谐",
    "E06-w4drive-v1": "E06   教学对照 · 宽 4 降泵幅",
    "E06-axis6-v1": "E06   图轴对照 · 初宽 6",
    "E06-axis4-v1": "E06   图轴对照 · 初宽 4",
    "E06-axis2-v1": "E06   图轴对照 · 初宽 2",
    "E06-axisdetune-v1": "E06   图轴对照 · 宽 2 升失谐",
    "E06-axisdrive-v1": "E06   图轴对照 · 宽 2 降泵幅",
    "E07-two-v1": "E07   2 FSR · 泵模未移动",
    "E07-one-v1": "E07   1 FSR · 裸泵模参照",
    "E07-shifted-v1": "E07   1 FSR · 移频泵模参照",
    "E08-bright-v1": "E08   亮脉冲 · 257 模",
    "E08-dark-v1": "E08   暗脉冲 · 257 模",
    "E08-widebright-v1": "E08   亮脉冲 · 513 模对照",
    "E08-widedark-v1": "E08   暗脉冲 · 513 模对照",
    "E08-samplebright-v1": "E08   采样矩形 · 亮 · 513 模",
    "E08-sampledark-v1": "E08   采样矩形 · 暗 · 513 模",
    **{key: f"{key[:3]}   {title}" for key, (title, _) in DYNAMICS_PRESETS.items()},
}


def preset_title(preset, *, english=False):
    if preset in SCALING:
        title = "E05   单脉冲   X = {0}，Δ = {1}"
        return (EN[title] if english else tr(title)).format(*SCALING[preset])
    title = TITLES[preset]
    return EN.get(title, title) if english else tr(title)


def example(preset, *, algorithm=CENTER_NOISE, refined=False):
    """Create a literature project. Refined controls preserve the original preset ID."""
    if type(refined) is not bool:
        raise ValueError("refined must be boolean")
    if refined:
        return case_readings.refined_example(preset)
    if preset in DYNAMICS_PRESETS:
        return case_readings.example(preset)
    if preset in DARK_PRESETS:
        if preset in FRONTS:
            width, change = FRONTS[preset]
            if preset in S11_AXIS:
                project = fronts(width, change=change, period=100/3, dispersion_scale=.5,
                                 modes=257, step=.00125)
            else:
                project = fronts(width, change=change)
        elif preset in EXCITATION:
            spacing, reference = EXCITATION[preset]
            project = excitation(spacing, reference=reference, algorithm=algorithm)
        else:
            bright, modes, sampled = CONVERSION[preset]
            project = conversion(bright, modes=modes, sampled=sampled,
                                 step=.00125 if modes == 513 else .0025)
        project.preset = preset
        return project
    if preset == "E03-ramp-v1":
        return fixed_power(algorithm=algorithm)
    if preset == "E04-prep-v1":
        return prepare(algorithm=algorithm)
    if preset in HERR_PRESETS:
        return HERR_PRESETS[preset](algorithm=algorithm)
    if preset in SCALING:
        return coen(*SCALING[preset])
    if preset in ("E01-pair-v1", "E01-noise-v1"):
        return godey(noise=preset == "E01-noise-v1", algorithm=algorithm)
    raise ValueError("unknown literature preset")


def references(preset):
    """Published target, analytic expectation and checks on the unmodified preset."""
    if preset in DYNAMICS_PRESETS:
        return case_readings.references(preset)
    if preset in FRONTS:
        if preset in S11_AXIS:
            return (tr("图轴对照 · 图 S11 原式的色散项系数为 1。此处另查横轴的可能尺度，作者程序未核实。"),
                    tr("图轴周期 100/3，色散项系数 1/2，257 模。同一数字宽度对应原式快时间的 √2 倍。"),
                    tr("初宽 6、4 维持两种宽度。初宽 2 呼吸，升失谐或降泵幅后转稳。仅为图轴假设下的对照。"))
        if FRONTS[preset][0] == 4 and FRONTS[preset][1] != "none":
            return (tr("教学对照 · 图 S11 在初宽 2 干预。这里对本机出现呼吸的初宽 4 做相同干预。"),
                    tr("T = 33 前保持同一复场，分别升失谐至 5.5 或降泵幅至 2.45。"),
                    tr("比较宽 4 的无干预和两条干预轨迹，检查末段振荡是否消失。"))
        return (tr("Xue 等，图 S11。原文初宽 6 和 4 锁定，初宽 2 呼吸并可转稳。"),
                tr("α = 5，S = 2.55。连续波强度 0.27925、4.27919、5.44156。初场保留两支的相位差。"),
                tr("差异对照 · W = 32，129 模。宽 6 平稳，宽 4 呼吸，宽 2 回到连续波。"))
    if preset in EXCITATION:
        spacing, reference = EXCITATION[preset]
        predicted = .22546427 if spacing == 2 else (1.11600334 if reference == "bare" else 1.72440892)
        return (tr("Xue 等，图 5。局域移频辅助激发 {0} FSR 暗脉冲梳。", spacing),
                tr("首段 μ = ±{0} 的场幅增长率约 {1:.5f} / T。初始增益不能判定末态。", spacing, predicted),
                tr("种子 42，129 模。末段主间距 {0} FSR，每圈 {0} 个暗谷。核对整圈与奇数模占比。", spacing))
    if preset in CONVERSION:
        _, modes, sampled = CONVERSION[preset]
        if sampled:
            measured = tr("513 模采样矩形，亮、暗组外效率约 2.50% 和 50.30%。")
        elif modes == 513:
            measured = tr("513 模连续投影，亮组回到连续波，暗组外效率约 50.30%。")
        else:
            measured = tr("257 模连续投影，亮、暗组外效率约 2.53% 和 50.31%。")
        return (tr("Xue 等，图 2。亮、暗组腔内非泵占比 69.2%、51.7%。外效率 2.5%、48.9%。"),
                tr("η = 1 且达到稳态时，外效率与残余泵之和为 1。泵模振幅须相干相加。"),
                measured)
    if preset == "E01-pair-v1":
        return (tr("Godey 等，式 (32)\n核对连续波两侧弱边带的场幅增长率。"),
                tr("Γ = −1 + Re √[ρ² − (α−2ρ−βμ²/2)²]\n代入 μ = ±8，Γ = {0:.12f}。", PAIR_GAIN),
                tr("T = 0…4，按合成场幅取对数拟合。\n斜率 0.193984924524。"))
    if preset == "E01-noise-v1":
        return (tr("Godey 等，图 8(d)\n主梳线间距 8 FSR。"),
                tr("μ² ≈ 2(α−2ρ)/β = 70。比较整数模，±8 模增益最大。末态形态另测。"),
                tr("种子 42 从中心向外抽样，T = 49 首次越线。旧顺序为 T = 51。末帧最强三对镜像模均为 8、16、24。"))
    if preset in HERR_PRESETS:
        benchmark = (tr("RK4，种子 42，第 913 至 961 帧\nCPU 半高峰区 2 → 1，GPU 2 → 2。第 1001 帧均为 1。")
                     if preset == "E02-rk4-v1" else
                     tr("DOP853，种子 42，第 721 至 769 帧\n平均强度 3.016 → 1.908，半高峰区 7 → 4。"))
        return (tr("Herr 等，图 3(a–c) 蓝线\n定性核对功率台阶与同帧脉冲变化。"),
                tr("归一化平均强度 = (2g₀/κ) Σ|aμ|²。台阶高度还受背景和脉冲形状影响。"),
                benchmark)
    if preset == "E03-ramp-v1":
        return (tr("Jaramillo-Villegas 等，图 1(b)\n估读 1000 次，众数 5，单峰约 1.2%。"),
                tr("180 mW 扫至 Δ = 12.42。没有逐条峰数解析预测，单条轨迹不能给出成功率。"),
                tr("种子 42，513 模，2 µs 计数。步长从 2.5 ps 减半，CPU 峰区 3 → 4，GPU 5 → 4。逐条未收敛。"))
    if preset == "E04-prep-v1":
        return (tr("Jaramillo-Villegas 等，图 2(c)\n核对跳变前的 13 峰制备态。"),
                tr("Δ = 0 时 ρ(1+ρ²) = 6.3。ρ ≈ 1.667。13 与 14 模线性增益接近，需看末帧。"),
                tr("种子 42，制备 200 ns。三组步长和模式窗组合均有 13 个峰区，最强边带为 ±13。"))
    if preset in SCALING:
        x, delta = SCALING[preset]
        width, peak = FIGURE[x, delta]
        cpu_width, cpu_peak = SCALED_CPU[x, delta]
        estimate = 2*np.arccosh(np.sqrt(2))*np.sqrt(x/delta)
        return (tr("Coen 与 Erkintalo，图 2(a) 估读\n缩放宽 {0:.3f}，缩放峰值 {1:.3f}。", width, peak),
                tr("大失谐近似\n缩放宽 2 arcosh(√2) √(X/Δ) ≈ {0:.3f}\n缩放峰值 2Δ/X = {1:.3f}", estimate, 2 * delta / x),
                tr("预设缩放宽 {0:.3f}，缩放峰值 {1:.3f}。\n仅适用尾窗持续平稳的单脉冲。", cpu_width, cpu_peak))
    raise ValueError("unknown literature preset")


def _dark_frame(project, result, index):
    frame = index % len(result.time) + 1
    a = result.amplitudes[index]
    if project.preset in CONVERSION:
        values = efficiency(project, a)
        text = tr("第 {0} 帧 · 腔内非泵 {1:.3%}", frame, values.internal)
        if values.external is None:
            return text + tr(" · 需填写 η 才能解释输出")
        text += tr(" · 外效率 {0:.3%} · 残余泵 {1:.3%}", values.external, values.residual)
        if values.pump_db is not None:
            text += f" ({values.pump_db:.2f} dB)"
        if project.postprocess_eta != 1.:
            return text + tr(" · η 已改变，零内损耗判据不适用")
        return text + tr(" · 仅瞬时值，需另查稳态")
    m = project.model_at(result.time[index])
    profile = notches(pulse_metrics(m, a, profile_size(m)).intensity)
    if profile.count:
        description = tr("暗谷 {0} · 总占空比 {1:.2%}", profile.count, sum(profile.widths))
    else:
        description = {"cw": tr("连续波"), "low_background": tr("低背景"),
                       "unresolved": tr("未分辨")}[profile.kind]
    text = tr("第 {0} 帧 · {1}", frame, description)
    if project.preset in FRONTS and profile.count == 1 and m.d2 is not None and m.d2 < 0:
        period = 2*np.pi*np.sqrt(m.kappa[m.pump_index]/-m.d2)
        width = period * profile.widths[0]
        if project.preset in S11_AXIS:
            text += tr(" · 图轴宽度 Δy = {0:.3f}", width/np.sqrt(2))
        else:
            text += tr(" · 快时间宽度 w = {0:.3f}", width)
    if project.preset in EXCITATION:
        lines = comb_spacing(m, a)
        text += " · " + (f"{lines.fsr} FSR" if lines.fsr else tr("未确认间距"))
        if lines.odd_fraction is not None:
            text += " · " + tr("奇数模占非泵 {0:.3%}", lines.odd_fraction)
    return text


def tail_description(tail):
    if tail.kind == "breathing":
        return tr("呼吸候选 · 周期 {0:.3g} T", tail.period)
    return {"steady": tr("末段平稳候选"), "cw": tr("末段连续波"),
            "undetermined": tr("末段未定")}[tail.kind]


def observation(project, result, index=-1, *, include_tail=True):
    """Measure the actual run without attaching a preset's published claim."""
    if result.status != "completed":
        raise ValueError(tr("轨迹未完成"))
    if project.preset in DYNAMICS_PRESETS:
        if result.project_json != project.to_json():
            raise ValueError(tr("参考轨迹与当前工程不匹配"))
        return case_readings.observation(project, result, index)
    if project.preset in DARK_PRESETS:
        if result.project_json != project.to_json():
            raise ValueError(tr("参考轨迹与当前工程不匹配"))
        text = _dark_frame(project, result, index)
        if project.preset in CONVERSION or not include_tail:
            return text
        return text + "\n" + tail_description(observe_tail(project, result))
    if project.preset in ("E03-ramp-v1", "E04-prep-v1"):
        state = result.amplitudes[-1]
        count = pulse_metrics(project.model, state).count
        text = tr("末帧半高峰区 {0}", count)
        if project.preset == "E04-prep-v1":
            power = abs(state)**2
            power[project.model.pump_index] = 0.
            if power.max() > 0:
                text += tr(" · 最强边带 μ = {0}", project.model.mu[power.argmax()])
        return text
    if project.preset in HERR_PRESETS:
        m = project.model
        kappa = m.kappa[m.pump_index]
        state = result.amplitudes[index]
        if kappa <= 0 or m.g0 <= 0:
            raise ValueError(tr("需要正线宽和正 Kerr 系数"))
        mean = np.vdot(state, state).real*2*m.g0/kappa
        delta = 2*project.detuning_at(result.time[index])/kappa
        count = pulse_metrics(m, state).count
        frame = index if index >= 0 else len(result.time) + index
        values = tr("ζ₀ = {0:.2f}\n本帧归一化平均强度 {1:.5g}", delta, mean)
        return tr("第 {0} 帧 · 半高峰区 {1}\n{2}", frame + 1, count, values)
    if project.preset in SCALING:
        try:
            shape, scaled = stationary_shape(project, result)
        except ValueError as error:
            return tr("不适用 · {0}", translate_error(error))
        return (tr(
            "实测缩放宽 {0:.3f}，峰值 {1:.3f}\nΔτ = {2:.5g}，Y = {3:.5g}",
            scaled[0], scaled[1], shape.width, shape.peak))
    if project.preset == "E01-pair-v1":
        return tr("±8 场幅斜率  ·  实测 {0:.6f}", pair_slope(project, result, 8))
    if project.preset == "E01-noise-v1":
        crossing = first_sidebands(project, result)
        first = f"T={crossing[0]:g}，μ={crossing[1]}" if crossing else tr("未越线")
        pairs = dominant_pairs(project.model, result.amplitudes[-1])
        spacing = f"{pairs[0]} FSR" if len(pairs) > 1 and pairs[1] == 2*pairs[0] else tr("未确认")
        return tr("本次主间距 {0}\n首次越线 {1}\n末态镜像模 {2}", spacing, first, pairs or tr('不成对'))
    raise ValueError("unknown literature preset")


def reading(project, result=None, index=-1):
    """Compact guidance next to the parameter editor."""
    preset = project.preset
    if preset in DYNAMICS_PRESETS:
        return references(preset)[0] if result is None else observation(project, result, index)
    if preset in DARK_PRESETS:
        if result is not None:
            return observation(project, result, index, include_tail=False)
        if preset in S11_AXIS:
            return tr("图轴对照 · 色散项系数 1/2，图示宽度 y = τ/√2。原式预设另列。")
        if preset in FRONTS:
            return tr("图 S11 · 对照初宽 6、4、2，干预从 T = 33 开始。")
        if preset in EXCITATION:
            return tr("图 5 · 看首对边带、主间距和全环凹口。频移逐段给定。")
        return tr("图 2 · 腔内非泵占比和波导输出效率的分母不同。")
    if preset == "E03-ramp-v1":
        target = tr("图 1 · 180 mW，约数分钟。单次不代表概率。")
    elif preset == "E04-prep-v1":
        target = tr("图 2 · 目标 13 峰，最强边带 ±13")
    elif preset in HERR_PRESETS:
        if result is None:
            if preset == "E02-rk4-v1":
                return tr("图 3 蓝线 · RK4 可选 CPU 或 GPU。先看第 913、961 帧，再找本次台阶前后的强度和峰数。")
            return tr("图 3 蓝线 · 预设采用 DOP853，请选 CPU。运行后拖动时间轴查看台阶。")
        return tr("图 3 定性对照  ·  ") + observation(project, result, index)
    elif preset in SCALING:
        width, peak = FIGURE[SCALING[preset]]
        target = tr("图 2 估读  ·  缩放宽 {0:.3f}，峰值 {1:.3f}", width, peak)
    elif preset == "E01-pair-v1":
        target = tr("预设理论 ±8  ·  增益 {0:.6f}", PAIR_GAIN)
    elif preset == "E01-noise-v1":
        if result is None:
            return tr("图 8(d) 对照目标 8 FSR  ·  运行后查看最强镜像谱线")
        return tr("图 8(d) 8 FSR  ·  ") + observation(project, result, index)
    else:
        raise ValueError("unknown literature preset")
    return target if result is None else target + "\n" + observation(project, result, index)
