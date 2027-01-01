"""Whole-sweep views. Measurements always use the original complex trajectory."""

import csv
from dataclasses import dataclass

import numpy as np

from .analysis import _intensity_blocks
from .normalized import scales
from .output import new_file
from .sweep import CRITERIA, SweepReport, classify_sweep


@dataclass(frozen=True)
class Evolution:
    report: SweepReport
    time: np.ndarray
    alpha: np.ndarray
    mu: np.ndarray
    intensity: np.ndarray
    spectrum: np.ndarray
    backend: str
    seed: int | None
    scaled: bool = True

    def nearest(self, time):
        i = int(self.time.searchsorted(time))
        if i == len(self.time) or (i and time-self.time[i-1] <= self.time[i]-time):
            return i-1
        return i

    @property
    def preferred(self):
        if self.report.captured:
            return self.report.stages[3].frame
        return len(self.time)-1


def evolution(project, result, *, cancelled=None):
    """Map T to nearest retained frames and reduce only the displayed arrays."""
    report = classify_sweep(project, result, cancelled=cancelled)
    if result.status != "completed" or not np.array_equal(project.time_s, result.time):
        raise ValueError("a complete trajectory is required for the evolution map")
    scaled = project.model.g0 > 0 and project.model.kappa[project.model.reference_index] > 0
    rate, scale = scales(project.model) if scaled else (1e6, 1.)
    t = rate*result.time
    alpha = np.asarray([project.detuning_at(s)/rate for s in result.time])
    mu = project.model.mu
    # Limit both the display arrays and the number of modes read for a preview.
    columns = min(len(t), 6144, 4194304//len(mu))
    grid = np.linspace(t[0], t[-1], columns)
    indices = np.clip(t.searchsorted(grid), 1, len(t)-1)
    indices -= (grid-t[indices-1] <= t[indices]-grid)
    field = result.amplitudes[indices] if len(t)>1 else result.amplitudes
    size = max(512, 1 << (2*len(mu)-1).bit_length())
    intensity = np.empty((512, columns), dtype=np.float32)
    for i, block in _intensity_blocks(mu, field, size, cancelled):
        centered = np.fft.fftshift(block, axes=1)
        values = centered.reshape(len(block), 512, -1).max(axis=2)
        intensity[:, i:i+len(block)] = (values*scale**2).T
    # One reference over the whole map. The dB floor applies to display only.
    magnitude = abs(field)
    largest = float(magnitude.max())
    if largest:
        magnitude /= largest
    if len(mu) > 1024:
        bins = np.arange(1024)*len(mu)//1024
        magnitude = np.maximum.reduceat(magnitude, bins, axis=1)
    spectrum = (20*np.log10(np.maximum(magnitude.T, 1e-4))).astype(np.float32)
    return Evolution(report, t, alpha, mu, intensity, spectrum,
                     (result.runtime or {}).get("backend", ""), getattr(project.perturbation, "seed", None), scaled)


def export_stages(path, data):
    """Export inclusive, one-based sample numbers as shown by the desktop."""
    keys = sorted({key for stage in data.report.stages for key in stage.metrics})
    with new_file(path) as temp, temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["criteria", "backend", "seed", "stage", "status", "reason", "first", "last",
                         "frame", "T_start", "T_end", "T", "alpha", *keys])
        for stage in data.report.stages:
            first, last, i = stage.first, stage.last, stage.frame
            window = [first+1, last+1, i+1, data.time[first], data.time[last], data.time[i], data.alpha[i]]
            if stage.reason in ("holds", "incomplete") or first == last:
                window = [""]*len(window)
            writer.writerow([CRITERIA, data.backend, data.seed, stage.name, stage.status, stage.reason,
                             *window, *(stage.metrics.get(key) for key in keys)])
