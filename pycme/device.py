"""Device references for dimensionless CME runs. Values here are in SI."""

from dataclasses import replace

import numpy as np

from .model import CME
from .normalized import scales
from .project import Project
from .units import scalar


def calibrate(project, *, omega0, d1, g0, kappa0, kappa_ex):
    """Supply the dimensional scales without changing the initial u or fixed-X ramp."""
    if project.protocol is not None:
        raise ValueError("save the complete segmented project instead")
    if project.physical:
        raise ValueError("只有未标定的归一化工程需要填写参考尺度")
    old = project.model
    if (old.mode_table_csv or old.dint_rad_s is not None or project.modal_data is not None
            or np.any(old.kappa != old.kappa[old.pump_index])
            or np.any(old.kappa_ex != old.kappa_ex[old.pump_index])):
        raise ValueError("模式表或逐模损耗需要逐模标定，不能用统一线宽替换")
    kappa_ex = scalar(kappa_ex, "kappa_ex", positive=True)
    rate = (scalar(kappa0, "kappa0", nonnegative=True) + kappa_ex)/2
    old_rate, old_amplitude = scales(old)
    ratio = rate/old_rate
    model = CME(mu=old.mu, omega0=omega0, d1=d1, g0=g0, phase=old.phase,
                kappa0=kappa0, kappa_ex=kappa_ex, fixed_x=True, reference_mu=old.reference_mu,
                d2=old.d2*ratio, detuning=old.detuning*ratio,
                **{name: getattr(old, name)*ratio for name in ("d3", "d4", "d5")
                   if getattr(old, name) is not None})
    amplitude = old_amplitude/scales(model)[1]
    model = replace(model, power=model.pump_power(old.drive*ratio*amplitude))
    options = dict(project.solver)
    if "step" in options:
        options["step"] /= ratio
    if "atol" in options:
        options["atol"] *= amplitude
    scan = project.scan
    if scan:
        scan = replace(scan, end_rad_s=scan.end_rad_s*ratio, start_s=scan.start_s/ratio,
                       stop_s=scan.stop_s/ratio,
                       knots=tuple((t/ratio, d*ratio) for t, d in scan.knots))
    # The two individual rates are the newly supplied device inputs.
    locks = [name for name in project.locks if name not in ("kappa0", "kappa_ex")]
    timing = dict(time_s=project.time_s/ratio, scan=scan)
    if project.program is not None:
        pumps = []
        for p in project.pumps:
            nodes = tuple(replace(n, time=n.time/ratio,
                                  detuning=None if n.detuning is None else n.detuning*ratio)
                          for n in p.nodes)
            offsets = tuple((t/ratio,d*ratio) for t,d in p.offsets)
            if p.lock == "grid":
                p = replace(p, lock="laser", anchor=model.omega0 + p.mu*model.d1)
            pumps.append(replace(p, nodes=nodes, offsets=offsets))
        timing = dict(pumps=pumps, realized=project.realized, **project.path_options())
        if "output_interval" in timing:
            timing["output_interval"] /= ratio
    calibrated = Project(model, project.initial*amplitude, normalized=True, calibrated=True,
                         preset=project.preset, locks=locks, **timing, **options)
    if project.pump_background is not None:
        calibrated.pump_background = project.pump_background*amplitude
    if project.initial_mu.size != old.mu.size:
        calibrated.initial_mu = project.initial_mu
        calibrated.initial_full = project.initial_full*amplitude
        if not np.isfinite(calibrated.initial_full).all():
            raise ValueError("scaled initial field exceeds double precision")
        calibrated.initial_full.flags.writeable = False
    noise = project.perturbation
    if noise:
        calibrated.perturbation = replace(noise, rms=noise.rms*amplitude)
        calibrated.scaled_noise = True
    return calibrated
