"""Generate a synthetic fixed-power scan. No measured device parameters.

Compare frames 241 and 641 in guide/chapters/18.md, section 18.1.
The matching reader bookmark is #run-fixed_power in either offline book.
Running this module writes fixed_power.json in the working directory.
To read the supplied project without writing, follow the chapter example.
"""

import math

import numpy as np
from scipy.constants import hbar

from pycme import CME, Perturbation, Project, Scan
from pycme.project import CENTER_NOISE


def make_project(n=97, normalized_step=.005, seed=42, *, algorithm=CENTER_NOISE):
    """Use T = kappa*t/2, zeta = 2*detuning/kappa to specify the ramp."""
    kappa = math.tau * 200e6
    g0 = math.tau
    omega0 = math.tau * 193.5e12
    # Choose squared normalized drive 3 on resonance at critical coupling.
    # The incident watts stay fixed while the photon energy changes.
    watts = 3 * kappa**2 * hbar * omega0 / (4*g0)
    m = CME(mu=np.arange(n)-n//2, omega0=omega0, d1=math.tau*100e9,
            kappa0=kappa/2, kappa_ex=kappa/2, d2=.12*kappa,
            detuning=-kappa, g0=g0, power=watts)
    noise = Perturbation(seed=seed, rms=.01, mu_min=-32, mu_max=32, algorithm=algorithm)
    ramp = Scan(start_s=0, stop_s=120/kappa, end_rad_s=3.1*kappa/2)
    times = np.arange(641)*.5/kappa
    return Project(m, noise, times, scan=ramp, method="RK4", step=2*normalized_step/kappa).as_path()


if __name__ == "__main__":
    make_project().save("fixed_power.json")
