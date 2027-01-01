"""Single-family coupled-mode simulations of Kerr microresonators."""

from .analysis import analyze
from .case_study import run_case_study
from .dynamics import kerr_direct, rhs
from .dispersion import Dispersion, configure_modes, dispersion_curve
from .fourier import kerr_fft, reconstruct
from .literature import example
from .model import CME, Scan
from .observables import spectrum, through_port
from .parameters import load_parameters, save_parameters
from .project import Perturbation, Project
from .pumps import Node, Pump, Program
from .sampling import Sampling
from .solve import Trajectory, solve

def run_project(project, *, backend="cpu", cancelled=None, progress=None):
    """Execute the specified method without implicit device or precision fallback."""
    if backend == "cpu":
        return project.run(cancelled=cancelled, progress=progress)
    if backend == "cuda":
        from . import cuda
        return cuda.run(project, cancelled=cancelled, progress=progress)
    raise ValueError(f"Unknown backend: {backend!r}")
