"""Built-in literature protocols. Project files contain the actual inputs, not code."""

from .instability import dominant_pairs, first_sidebands, godey, pair_slope


TITLES = {
    "E01-pair-v1": "E01   小信号增益",
    "E01-noise-v1": "E01   小噪声起振",
}


def example(preset):
    if preset in TITLES:
        return godey(noise=preset == "E01-noise-v1")
    raise ValueError("unknown literature preset")


def reading(project, result=None):
    """Keep the published target distinct from the current measurement."""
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
