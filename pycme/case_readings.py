"""Published observables, predictions and local checks for the dynamics experiments."""
import math

from . import breathers, patterns, radiation, shift
from .analysis import analyze_frame
from .normalized import scales

GROUPS = {
    "E09": "呼吸孤子与谱间能量交换",
    "E10": "图灵图案与非线性选态",
    "E11": "泵模频移与转换效率",
    "E12": "色散波与孤子漂移",
}
PRESETS = {**breathers.PRESETS, **patterns.PRESETS, **shift.PRESETS, **radiation.PRESETS}

# Extra resolution for sensitivity checks. The versioned teaching inputs stay intact.
REFINEMENTS = {
    "E09-lucas90-v1": (1537, math.pi/6400),
    "E09-bao-v1": (513, .000625),
    **{key: (1025, .00125) for key in shift.PRESETS},
    "E12-weak-v1": (2049, .0003125),
    "E12-strong-v1": (513, .0003125),
    "E12-herrplus-v1": (385, .00015625),
    "E12-herrminus-v1": (385, .00015625),
}


def refined_example(preset):
    """Rebuild the physical preparation on a wider grid with a smaller RK4 step."""
    if preset not in REFINEMENTS:
        raise ValueError("no separate refinement is defined for this preset")
    modes, step = REFINEMENTS[preset]
    if preset == "E09-lucas90-v1":
        project = breathers.lucas(9., 14.8, modes=modes, step=step)
    elif preset == "E09-bao-v1":
        project = breathers.bao(modes=modes, step=step)
    elif preset in shift.PRESETS:
        return shift.example(preset, modes=modes, step=step)
    else:
        project = radiation.herr_scan(*radiation.HERR_SCANS[preset], modes=modes, step=step)
    project.preset = preset
    return project


def example(preset):
    if preset in breathers.PRESETS:
        return breathers.example(preset)
    if preset in patterns.PRESETS:
        return patterns.example(preset)
    if preset in shift.PRESETS:
        return shift.example(preset)
    return radiation.example(preset)


def references(preset, *, refinement=True, study=None):
    """Separate a paper's statement from model expectations and our own measurements."""
    from . import messages
    en = messages.language == "en"
    if study == "instability":
        return (
            ("Qi, Fig. 6, path B · Stability of the eight-pulse branch at Δ = 4." if en else
             "Qi 图 6 路径 B · Δ = 4 的八脉冲分支稳定性。"),
            ("Local linearization places the crossing at F ≈ 2.3828." if en else
             "本地定态线性化给出的过零点在 F ≈ 2.3828。"),
            ("A finite ramp can miss weak growth. Check alternating pulses at fixed drive." if en else
             "有限时长的渐变过程可能看不到弱增长。可在恒定驱动下复核相邻脉冲的交替振荡。"))
    if study == "alternating":
        return (
            ("Local test of Qi, Fig. 6, path B · Alternating pulse intensities." if en else
             "Qi 图 6 路径 B 的局部检验 · 相邻脉冲强度交替振荡。"),
            ("Perturb μ = +4 once. Compare even and odd probes with the ring average." if en else
             "只在首段扰动 μ = +4。对照偶组、奇组探针与全环平均。"),
            ("Local F = 2.40 at T = 1900–2000 · Period ≈ 1.537, phase difference ≈ π." if en else
             "本地 F = 2.40、T = 1900–2000 的局部周期约 1.537，相差约 π。"))
    paper, theory, local = _targets(preset, en)
    if refinement and preset in REFINEMENTS:
        local += (" The original grid exceeded the 10⁻⁶ field tolerance. Use the example command with --refined."
                  if en else " 原教学网格的复场细化差超出 10⁻⁶，可用 example 命令加 --refined 创建复核工程。")
    return paper, theory, local


def _targets(preset, en):
    if preset.startswith("E09-yu"):
        return (
            ("Yu, Fig. 1a,b · Period 1.34 at Δ = 4.5." if en else
             "Yu 图 1a,b · Δ = 4.5 时呼吸周期 1.34。"),
            ("Require persistent oscillations of both peak and sideband power." if en else
             "峰值强度和非泵模功率应同时持续振荡。"),
            ("Printed inputs 1.338616, device conversion 1.333008. No resolved breathing at Δ = 8." if en else
             "印刷参数 1.338616，器件换算 1.333008。Δ = 8 未分辨到持续呼吸。"))
    if preset.startswith("E09-lucas"):
        return (
            ("Lucas, Fig. 6 · Breathing frequency vs detuning." if en else
             "Lucas 图 6 · 呼吸频率随失谐的变化。"),
            ("f is the field drive. Compare independent preparation and continuation." if en else
             "f 为驱动振幅。对照独立制备与相邻点继承路径。"),
            ("Reference periods at (f, Δ) = (4.4, 6.4) and (9, 14.8) are 1.23753 and 0.51219." if en else
             "在 (f, Δ) = (4.4, 6.4) 和 (9, 14.8)，参考周期分别为 1.23753 和 0.51219。"))
    if preset == "E09-bao-v1":
        return (
            ("Bao, Fig. 4d · No-Raman control." if en else "Bao 图 4d · 无拉曼对照。"),
            ("Mirror bands breathe in phase. Compare power oscillations, independently of optical phase." if en else
             "镜像谱带同相呼吸。测量功率振荡相位，另行区分光场相位。"),
            ("T = 45…60 · Period ≈ 0.7254. Bands −5…−1 and −15…−6 differ by ≈ 3.04 rad." if en else
             "T = 45…60 · 周期约 0.7254。−5…−1 与 −15…−6 两带相差约 3.04 rad。"))
    if preset in patterns.PRESETS:
        return (
            ("Qi, Figs. 5–7 · Selection and stability of periodic patterns." if en else
             "Qi 图 5–7 · 周期图案的选态与稳定性。"),
            ("At Δ = 1, F = 1.15, the ±10 pair grows fastest. The initial seed matters." if en else
             "Δ = 1、F = 1.15 时 ±10 模增长最快。预制初场会影响选态。"),
            ("Eight rolls and eight pulses give P₁₆/P₈ ≈ 0.05158 and 0.32401. Include unresolved pairs." if en else
             "八周期图灵卷与八脉冲列的 P₁₆/P₈ 约 0.05158 和 0.32401。保留未定配对。"))
    if preset in shift.PRESETS:
        return (
            ("Helgason, Fig. 2 · Increased conversion with a shifted pump mode." if en else
             "Helgason 图 2 · 移动受泵共振可提高转换效率。"),
            ("Δp = Δc + s. For an ideal steady bus, ηext + Tpump = 1." if en else
             "Δp = Δc + s。理想无内损耗稳态下 ηext + Tpump = 1。"),
            ("513-mode mean field · A 8.25%, B 80.69%, same B seed without shift ≈ 0%." if en else
             "513 模平均场 · A 约 8.25%，B 约 80.69%，同一 B 初态去掉频移后接近 0%。"))
    if preset in ("E12-plus-v1", "E12-minus-v1", "E12-zero-v1"):
        return (
            ("Cherenkov, Figs. 1, 3 · Drift and dispersive-wave location. Read v_z ≈ 0.1965 ± 0.0032 at r > 0." if en else
             "Cherenkov 图 1、3 · 漂移与色散波。正 r 代表点读图 v_z ≈ 0.1965 ± 0.0032。"),
            ("r = 0.0075 · Cold root −400, predicted wave −404.916, vθ ≈ 0.025." if en else
             "r = 0.0075 · 冷腔根 −400，预测色散波 −404.916，vθ ≈ 0.025。"),
            ("Positive r gives μ = −405 and vθ ≈ 0.027794. Reverse both signs for negative r." if en else
             "正 r 的 μ = −405，vθ ≈ 0.027794。负 r 时两者换号。"))
    return (
        ("Herr, Fig. 4a–c · Pulse width and spectral asymmetry during a scan." if en else
         "Herr 图 4a–c · 扫频过程中的脉宽和频谱不对称。"),
        ("Stronger D₂ broadens the pulse. Changing the sign of D₃ mirrors the tail." if en else
         "增大 D₂ 使脉冲变宽。D₃ 换号后拖尾镜像翻转。"),
        ("Local X = 30. For positive D₃ the peak-to-mean maximum is at T = 48.1, dominant sideband −71. Fig. 4b shows −65." if en else
         "本地 X = 30。正 D₃ 组峰均比最大在 T = 48.1，最强边带 −71。图 4b 为 −65。"))


def observation(project, result, index):
    """Current frame only. Whole-trajectory diagnostics run in the analysis panel."""
    from . import messages
    state, t = result.amplitudes[index], result.time[index]
    en = messages.language == "en"
    if project.preset in breathers.PRESETS:
        rate, factor = scales(project.model)
        comb = float((abs(state[project.model.mu != 0]*factor)**2).sum())
        return f"T = {t*rate:.4f}   B = {comb:.6g}   " + (
            "Select Analysis for periods and band phase." if en else "在分析菜单查看周期和分带相位。")
    m = analyze_frame(project, state, t).metrics
    if project.preset in shift.PRESETS:
        def percent(value):
            return "—" if value is None else f"{value:.3%}"
        return f"ηint = {percent(m['internal'])}   ηext = {percent(m['external'])}   Tpump = {percent(m['residual_pump'])}"
    if project.preset in patterns.PRESETS:
        k = m["pattern_order"] or ("unresolved" if en else "未定")
        pair = m["pattern"]["strongest_pair"] or "—"
        return (f"Periodicity {k} · strongest pair ±{pair}" if en else f"环上周期数 {k} · 最强模对 ±{pair}")
    if project.preset in radiation.PRESETS:
        spectrum = m["spectrum"]
        left, right = spectrum["left"]["mu"], spectrum["right"]["mu"]
        ratio = m["peak_to_mean"]
        value = "—" if ratio is None else f"{ratio:.4f}"
        return (f"Far peaks {left or '—'}, {right or '—'} · peak/mean {value}" if en else
                f"远端峰 {left or '—'}、{right or '—'} · 峰均比 {value}")
    raise ValueError("unknown dynamics preset")
