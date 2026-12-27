"""Regenerate the three offline labs from full CPU trajectories, without saved fields."""

from dataclasses import replace
import json
import os
from pathlib import Path

import numpy as np

from pycme import example
from pycme.dark import efficiency, fronts, notches, profile_size
from pycme.fourier import reconstruct
from pycme.literature import CONVERSION, EXCITATION, FRONTS, S11_AXIS
from pycme.normalized import scales
from pycme.observables import mean_intensity
from pycme.xue import comb_spacing, no_shifts, with_protocol


def solve(project):
    result = project.run()
    if result.status != "completed" or not np.isfinite(result.amplitudes).all():
        raise RuntimeError(result.message or "Incomplete trajectory")
    return result


def intensity(model, state):
    return abs(reconstruct(model, state, profile_size(model))[1]*scales(model)[1])**2


def circle(profile, count):
    # Always place the same origin at the center. Never recenter an individual pulse.
    return np.fft.fftshift(profile)[::len(profile)//count].round(6).tolist()


def front_lab(project):
    result = solve(project)
    m = project.model
    coefficient = .5 if project.preset in S11_AXIS else 1.
    period = 2*np.pi*np.sqrt(coefficient*m.kappa[m.pump_index]/-m.d2)
    count = 512 if m.mu.size > 129 else 256
    times = result.time * scales(project.model)[0]
    comb = mean_intensity(project.model, result.amplitudes).comb
    wanted = {0, 1, 3, 5, 10, 15, 20, 25, 30, 31, 32, 32.9, 33, 33.1, 34, 35,
              36, 37, 38, 39, 40, 45, 50, 60, 70, 75, 76, 77, 78, 79, 80}
    frames, trace = [], []
    for t, state, power in zip(times, result.amplitudes, comb, strict=True):
        wave = intensity(project.model, state)
        dips = notches(wave)
        width = round(period*sum(dips.widths), 6) if dips.count else None
        time = round(t, 5)
        trace.append([time, round(power, 8), width, round(wave.min(), 6)])
        if time in wanted:
            k = m.pump_index
            magnitude = np.abs(state[k-60:k+61])
            db = 20 * np.log10(np.maximum(magnitude/magnitude[60], 1.e-8))
            frames.append(dict(time=time, wave=circle(wave, count), low=dips.low, high=dips.high,
                               kind=dips.kind, db=db.round(3).tolist(), traceIndex=len(trace)-1))
    if len(frames) != len(wanted):
        raise ValueError("Missing time in E06")
    return dict(trace=trace, frames=frames, period=period, coefficient=coefficient, modes=m.mu.size)


def paths():
    for key in EXCITATION:
        yield key, example(key)
    project = example("E07-one-v1")
    rows = project.protocol.rows
    delayed = rows[:2]+(replace(rows[-1], start_s=120e-9),)
    yield "delayed", with_protocol(project, replace(project.protocol, rows=delayed))
    for hold in ("laser", "detuning"):
        yield hold, no_shifts(project, hold=hold)


def shift_lab(project):
    result = solve(project)
    rows = []
    for row in project.protocol.rows:
        model = project.model_at(row.start_s)
        rows.append(dict(start=round(row.start_s*1e9, 4), delta=round(row.detuning/2e6/np.pi, 6),
                         effective=round(model.detuning/2e6/np.pi, 6),
                         shifts=[[m, int(b/1e6)] for m, b in row.shifts_hz]))
    if len(rows) == 3:
        wanted = [0, 5, 10, 15, 20, 30, 35, 40, 44.8, 45, 55, 65, 75, 85, 95, 104.8,
                  105, 115, 119.8, 120, 135, 150, 165, 180]
    else:
        wanted = [0, 20, 40, 60, 80, 100, 120, 140, 160, 170, 180, 190, 199.8, 200, 210,
                  220, 240, 260, 280, 300]
    frames = []
    times = result.time*1e9
    segment = project.segment_indices(result.time)
    for time in wanted:
        k = int(np.argmin(abs(times-time)))
        if abs(times[k]-time) > 1e-6:
            raise ValueError("Missing time in E07")
        model = project.model_at(result.time[k])
        state = result.amplitudes[k]
        power = abs(state)**2
        spectrum = comb_spacing(model, state)
        # Show suppression of the sidebands even in the controls with zero discernible gain.
        db = 10*np.log10(np.maximum(power/power.max(), 1.e-14))
        wave = intensity(model, state)
        frames.append(dict(time=time, row=int(segment[k]), wave=circle(wave, 256),
                           db=db.round(3).tolist(), fsr=spectrum.fsr, odd=spectrum.odd_fraction,
                           count=notches(wave).count))
    return dict(rows=rows, frames=frames)


def conversion_lab(key):
    project = example(key)
    result = solve(project)
    state = result.amplitudes[-1]
    shares = efficiency(project, state)
    if abs(shares.external + shares.residual - 1) > 1e-4:
        raise ValueError("Check the final energy balance")
    return dict(wave=circle(intensity(project.model, state), 512),
                internal=shares.internal, external=shares.external, residual=shares.residual)


if __name__ == "__main__":
    print(f"PID {os.getpid()}", flush=True)
    data = {key: front_lab(example(key)) for key in FRONTS}
    # Only the fast-time coefficient changes within each matched pair.
    for key, (width, change) in S11_AXIS.items():
        reference = fronts(width, change=change, period=100/3, modes=257, step=.00125)
        data[key.replace("axis", "match")] = front_lab(reference)
    # Continue the initial width series without changing the drive or the fast-time period.
    data.update({f"E06-extra-{width}": front_lab(fronts(width)) for width in (8, 10, 12)})
    data.update({key: shift_lab(p) for key, p in paths()})
    data.update({key: conversion_lab(key) for key in CONVERSION})
    Path(__file__).with_name("darkCases.json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
