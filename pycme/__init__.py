"""Single-family coupled-mode simulations of Kerr microresonators."""

from .analysis import analyze
from .case_metrics import measure_point
from .dynamics import kerr_direct, rhs
from .dispersion import Dispersion, configure_modes, dispersion_curve
from .fourier import kerr_fft, reconstruct
from .literature import example as _preset
from .model import CME, Scan
from .observables import spectrum, through_port
from .parameters import load_parameters, save_parameters
from .project import Perturbation, Project
from .pumps import Node, Pump, Program
from .sampling import Sampling
from .solve import Trajectory, solve
from .simulation import Simulation, RunResult
from .version import __version__


def example(preset, **options):
    """Build one editable example on the same sampling grid as the desktop."""
    return _preset(preset, **options).as_path()


def run_project(project, *, backend="cpu", device=None, cancelled=None, progress=None, retain=True, observe=None):
    """Execute the specified method without implicit device or precision fallback."""
    if backend == "cpu":
        if device is not None:
            raise ValueError("device requires the CUDA backend")
        return project.run(cancelled=cancelled, progress=progress, retain=retain, observe=observe)
    if backend == "cuda":
        from . import cuda
        return cuda.run(project, device=0 if device is None else device, cancelled=cancelled,
                        progress=progress, retain=retain, observe=observe)
    raise ValueError(f"Unknown backend: {backend!r}")
