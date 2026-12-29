"""Finite, versioned single-family experiments, independent of the execution backend."""
from dataclasses import dataclass
from decimal import Decimal
import math

from . import breathers, patterns, radiation, shift
from .units import scalar

# Captions live next to the protocol names used by the CLI and the study archive.
STUDIES = {
    "yu": ("E09", "Yu · 参数与平稳对照", "Yu · Inputs and steady control"),
    "lucas44": ("E09", "Lucas · f = 4.4", "Lucas · f = 4.4"),
    "lucas-fine": ("E09", "Lucas · f = 4.4 加密", "Lucas · f = 4.4, fine"),
    "lucas90": ("E09", "Lucas · f = 9", "Lucas · f = 9"),
    "bao": ("E09", "Bao · 镜像谱带", "Bao · Mirror bands"),
    "selection": ("E10", "Qi · 配对选态", "Qi · Paired selection"),
    "branch": ("E10", "Qi · 图 5 继承路径", "Qi · Fig. 5 continuation"),
    "instability": ("E10", "Qi · 图 6B 局部失稳", "Qi · Fig. 6B local instability"),
    "alternating": ("E10", "Qi · 相邻脉冲的交替振荡", "Qi · Alternating pulse intensities"),
    "shift": ("E11", "B · 泵模频移与关闭对照", "B · Pump shift and zero control"),
    "map-a": ("E11", "A · 局部效率图", "A · Local efficiency map"),
    "map-b": ("E11", "B · 局部效率图", "B · Local efficiency map"),
    "radiation": ("E12", "Cherenkov · D₃ 换号", "Cherenkov · Reverse D₃"),
    "detuning": ("E12", "Cherenkov · 失谐趋势", "Cherenkov · Detuning trend"),
    "herr": ("E12", "Herr · 色散与扫频", "Herr · Dispersion and scans"),
}


@dataclass(frozen=True)
class Point:
    preset: str
    values: dict
    parent: int | None = None
    path: str = "independent"


def _both_paths(points):
    n = len(points)
    return points+[Point(p.preset, p.values.copy(), n+i-1 if i else None, "continuation")
                   for i, p in enumerate(points)]


def experiments(name, *, mode="teaching", seed_start=42, pairs=None, extended=False,
                grid_size=None, delta_span=.2, power_span=.1):
    """Ordered point recipes. Parents are zero-based indices into this same list."""
    if name not in STUDIES or mode not in ("teaching", "research"):
        raise ValueError("unknown case study or study mode")
    research = mode == "research"
    if type(extended) is not bool:
        raise ValueError("extended must be boolean")
    if type(seed_start) is not int or seed_start < 0:
        raise ValueError("seed_start must be a nonnegative integer")
    if name != "selection" and (pairs is not None or seed_start != 42):
        raise ValueError("seed ranges apply only to paired selection")
    if not name.startswith("map-") and (grid_size is not None or delta_span != .2 or power_span != .1):
        raise ValueError("grid options apply only to E11 maps")
    longer = 2 if extended else 1
    if name == "yu":
        return [Point(key, dict(alpha=8. if "stable" in key else 4.5,
                                source="si" if "yusi" in key else "printed",
                                modes=321 if "fine" in key else 257,
                                step=.000625 if "fine" in key else .00125,
                                finish=40.*longer, samples=4000*longer+1))
                for key in breathers.PRESETS if key.startswith("E09-yu") and (research or "fine" not in key)]
    if name.startswith("lucas"):
        f = 9. if name == "lucas90" else 4.4
        grid = breathers.lucas_grid(f, fine=name == "lucas-fine")
        if not research:
            center = grid.index(14.8 if f == 9. else 6.4)
            grid = grid[center-1:center+2]
        key = "E09-lucas90-v1" if f == 9. else "E09-lucas44-v1"
        return _both_paths([Point(key, dict(alpha=d, f=f, finish=15*math.pi*longer,
                                             samples=1500*longer+1)) for d in grid])
    if name == "bao":
        return [Point("E09-bao-v1", dict(modes=n, step=.00125 if n == 385 else .000625,
                                          finish=30.+30.*longer, samples=4501 if extended else 6001))
                for n in ((385, 513) if research else (385,))]
    if name == "selection":
        if pairs is None:
            pairs = 64 if research else 3
        if type(pairs) is not int or not 1 <= pairs <= 512:
            raise ValueError("choose between 1 and 512 seed pairs")
        return [Point(f"E10-{case}-v1", dict(case=case, seed=i, end=160.*longer))
                for i in range(seed_start, seed_start+pairs) for case in ("free", "roll")]
    if name == "branch":
        count = 17 if research else 4
        points = []
        for i in range(count+1):
            alpha = 1.+3.4*i/count
            f = 1.15+1.15*i/count
            end = 80. if i == 0 else (60. if i == count else 8.)
            points.append(Point("E10-roll-v1", dict(case="roll", alpha=alpha, f=f,
                                                    end=end*longer, sample=.05)))
        return _both_paths(points)
    if name == "instability":
        # Isolate the finite-time protocol from the separate steady-branch calculation.
        grid = range(23700, 24001, 25 if extended else 50) if research else (23800, 23900, 24000)
        stages = [(4.4, 2.3, 80.), (4., 2.3, 30.)]+[(4., i/10000, 40.*longer) for i in grid]
        return [Point("E10-train-v1", dict(case="train", alpha=d, f=f, end=end, sample=.05),
                      i-1 if i else None, "continuation") for i, (d, f, end) in enumerate(stages)]
    if name == "alternating":
        # One kick at T=0. Each arm inherits fields only from its own prior segment.
        arms = [(2.40, 1.e-6, 6)]
        if research:
            arms = [(2.40, 1.e-6, 10), (2.38, 1.e-6, 10), (2.40, 0., 10), (2.39, 1.e-6, 20)]
        points = []
        for f, kick, count in arms:
            for i in range(count*longer):
                values = dict(case="alternating", alpha=4., f=f, kick=kick, end=200.,
                              sample=.05, modes=385, step=.0025, elapsed=200.*(i+1))
                parent = len(points)-1 if i else None
                points.append(Point("E10-train-v1", values, parent,
                                    "continuation" if i else "independent"))
        return points
    if name == "shift" or name.startswith("map-"):
        ref = "A" if name == "map-a" else "B"
        d, power, s = shift.POINTS[ref]
        time = dict(finish=60.*longer, samples=600*longer+1)
        if name == "shift":
            grid = list(range(-550, -449, 5)) if research else [-510, -500, -490]
            return [Point("E11-b-v1", dict(reference=ref, delta=d, x=power, s=k/100, **time))
                    for k in [*grid, 0]]
        if grid_size is None:
            grid_size = 9 if research else 3
        if type(grid_size) is not int or grid_size % 2 == 0 or not 3 <= grid_size <= 31:
            raise ValueError("choose an odd grid side between 3 and 31")
        delta_span = scalar(delta_span, "Δc span", positive=True)
        power_span = scalar(power_span, "relative power span", positive=True)
        if power_span >= 1:
            raise ValueError("relative power span must be less than one")
        # Form decimal axis labels first. A one-ulp input change can matter on
        # a transient cell, even when both controls display the same decimal.
        radius = grid_size//2
        grid = [Decimal(i)/radius for i in range(-radius, radius+1)]
        delta0, x0 = Decimal(str(d)), Decimal(str(power))
        dd, dx = Decimal(str(delta_span)), Decimal(str(power_span))
        return [Point(f"E11-{ref.lower()}-v1", dict(reference=ref, delta=float(delta0+i*dd),
                                                   x=float(x0*(1+j*dx)), s=s, **time))
                for j in grid for i in grid]
    if name in ("radiation", "detuning"):
        time = dict(finish=20.*longer, samples=200*longer+1)
        if name == "radiation":
            grid = [i/1e5 for i in range(700, 801, 25)] if research else [.0075]
            axes = [(r, 10.) for r in [-v for v in reversed(grid)]+[0., *grid]]
        else:
            axes = [(.0075, float(d)) for d in range(10, 21, 2 if research else 4)]
            # The fixed-α step failed refinement at α = 16–20. Use the
            # smaller step throughout this sweep, including its anchor.
            time["step"] = .00015625
        return [Point("E12-"+("plus" if r > 0 else "minus" if r < 0 else "zero")+"-v1",
                      dict(r=r, alpha=d, **time)) for r, d in axes]
    scans = [("weak", .004, 0.), ("strong", .07, 0.), ("herrplus", .04, .0024),
             ("herrminus", .04, -.0024)]
    return [Point(f"E12-{key}-v1", dict(b=b, d3=d3, duration=100.*longer,
                                         samples=301+1000*longer)) for key, b, d3 in scans]


def prepare_point(point, previous=None):
    """Rebuild one input. Inheritance transfers a full solver field without rephasing."""
    if (point.parent is None) != (previous is None):
        raise ValueError("missing or unexpected continuation field")
    key, values = point.preset, point.values
    if key.startswith("E09-yu"):
        p = breathers.yu(**values)
    elif key.startswith("E09-lucas"):
        p = breathers.lucas(initial=previous, **values)
    elif key == "E09-bao-v1":
        p = breathers.bao(**values)
    elif key in patterns.PRESETS:
        params = values.copy()
        params.pop("elapsed", None)
        if previous is not None:
            params.pop("kick", None)
        p = patterns.qi(initial=previous, **params)
    elif key in shift.PRESETS:
        p = shift.helgason(**values)
    elif key in radiation.PRESETS and "b" in values:
        p = radiation.herr_scan(**values)
    elif key in radiation.PRESETS:
        p = radiation.cherenkov(**values)
    else:
        raise ValueError("unknown dynamics experiment")
    p.preset = key
    return p
