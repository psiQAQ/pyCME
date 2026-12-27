"""Built-in literature protocols. Project files contain the actual inputs, not code."""

import numpy as np

from .messages import tr, translate_error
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
TITLES = {
    "E01-pair-v1": "E01   小信号增益",
    "E01-noise-v1": "E01   小噪声起振",
    "E02-ramp-v1": "E02   扫频中的功率台阶 · DOP853 (CPU)",
    "E02-rk4-v1": "E02   扫频中的功率台阶 · RK4 (CPU 或 GPU)",
    "E03-ramp-v1": "E03   固定功率扫频 · 单条",
    "E04-prep-v1": "E04   跳变前的制备态",
    **{key: f"E05   单脉冲   X = {x}，Δ = {d}" for key, (x, d) in SCALING.items()},
}


def preset_title(preset):
    if preset in SCALING:
        return tr("E05   单脉冲   X = {0}，Δ = {1}", *SCALING[preset])
    return tr(TITLES[preset])


def example(preset, *, algorithm=CENTER_NOISE):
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
                     tr("DOP853，种子 42，第 769 至 817 帧\n平均强度 2.795 → 2.496，半高峰区 6 → 5。"))
        return (tr("Herr 等，图 3(a–c) 蓝线\n定性核对功率台阶与同帧脉冲变化。"),
                tr("归一化平均强度 = (2g₀/κ) Σ|aμ|²。台阶高度还受背景和脉冲形状影响。"),
                benchmark)
    if preset == "E03-ramp-v1":
        return (tr("Jaramillo-Villegas 等，图 1(b)\n估读 1000 次，众数 5，单峰约 1.2%。"),
                tr("180 mW 扫至 Δ = 12.42。没有逐条峰数解析预测，单条轨迹不能给出成功率。"),
                tr("种子 42，513 模，2 µs 计数。步长从 2.5 ps 减半，CPU 峰区 4 → 5，GPU 6 → 7。逐条未收敛。"))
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


def observation(project, result, index=-1):
    """Measure the actual run without attaching a preset's published claim."""
    if result.status != "completed":
        raise ValueError(tr("轨迹未完成"))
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
