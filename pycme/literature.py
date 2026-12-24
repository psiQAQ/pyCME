"""Built-in literature protocols. Project files contain the actual inputs, not code."""

import numpy as np

from .herr import herr
from .instability import dominant_pairs, first_sidebands, godey, pair_slope
from .jaramillo import fixed_power, prepare
from .observables import pulse_metrics
from .scaling import FIGURE, coen, stationary_shape


SCALING = {f"E05-x{x}d{d}-v1": (x, d) for x, d in FIGURE}
TITLES = {
    "E01-pair-v1": "E01   小信号增益",
    "E01-noise-v1": "E01   小噪声起振",
    "E02-ramp-v1": "E02   扫频中的功率台阶",
    "E03-ramp-v1": "E03   固定功率扫频 · 单条",
    "E04-prep-v1": "E04   跳变前的制备态",
    **{key: f"E05   单脉冲   X = {x}，Δ = {d}" for key, (x, d) in SCALING.items()},
}


def example(preset):
    if preset == "E03-ramp-v1":
        return fixed_power()
    if preset == "E04-prep-v1":
        return prepare()
    if preset == "E02-ramp-v1":
        return herr()
    if preset in SCALING:
        return coen(*SCALING[preset])
    if preset in ("E01-pair-v1", "E01-noise-v1"):
        return godey(noise=preset == "E01-noise-v1")
    raise ValueError("unknown literature preset")


def reading(project, result=None, index=-1):
    """Keep the published target distinct from the current measurement."""
    if project.preset in ("E03-ramp-v1", "E04-prep-v1"):
        text = ("图 1 · 180 mW，约数分钟。单次不代表概率。"
                if project.preset == "E03-ramp-v1" else "图 2 · 目标 13 峰，最强边带 ±13")
        if result is not None:
            state = result.amplitudes[-1]
            count = pulse_metrics(project.model, state).count
            text += f"\n末帧半高峰区 {count}"
            if project.preset == "E04-prep-v1":
                power = abs(state)**2
                power[project.model.pump_index] = 0.
                if power.max() > 0:
                    text += f" · 最强边带 μ = {project.model.mu[power.argmax()]}"
        return text
    if project.preset == "E02-ramp-v1":
        if result is None:
            return "图 3 蓝线 · 定性对照。运行后拖动时间轴查看台阶。"
        m = project.model
        kappa = m.kappa[m.pump_index]
        state = result.amplitudes[index]
        if kappa <= 0 or m.g0 <= 0:
            raise ValueError("需要正线宽和正 Kerr 系数")
        mean = np.vdot(state, state).real*2*m.g0/kappa
        delta = 2*project.detuning_at(result.time[index])/kappa
        return f"图 3 定性对照  ·  ζ₀ = {delta:.2f}\n本帧归一化平均强度 {mean:.5g}"
    if project.preset in SCALING:
        x, delta = SCALING[project.preset]
        width, peak = FIGURE[x, delta]
        target = f"图 2 估读  ·  缩放宽 {width:.3f}，峰值 {peak:.3f}"
        if result is None:
            return target
        try:
            shape, scaled = stationary_shape(project, result)
        except ValueError as error:
            return target + f"\n不适用 · {error}"
        return (target + f"\n实测缩放宽 {scaled[0]:.3f}，峰值 {scaled[1]:.3f}"
                f"\nΔτ = {shape.width:.5g}，Y = {shape.peak:.5g}")
    if project.preset == "E01-pair-v1":
        text = "预设理论 ±8  ·  增益 0.193985"
        if result is not None:
            text += f"\n±8 场幅斜率  ·  实测 {pair_slope(project, result, 8):.6f}"
        return text
    if project.preset == "E01-noise-v1":
        if result is None:
            return "图 8(d) 对照目标 8 FSR  ·  运行后查看最强镜像谱线"
        crossing = first_sidebands(project, result)
        first = f"T={crossing[0]:g}，μ={crossing[1]}" if crossing else "未越线"
        pairs = dominant_pairs(project.model, result.amplitudes[-1])
        spacing = f"{pairs[0]} FSR" if len(pairs) > 1 and pairs[1] == 2*pairs[0] else "未确认"
        return (f"图 8(d) 8 FSR  ·  本次主间距 {spacing}\n首次越线 {first}"
                f"\n末态镜像模 {pairs or '不成对'}")
    raise ValueError("unknown literature preset")
