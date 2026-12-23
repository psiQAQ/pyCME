"""Run provenance for source checkouts and packaged applications."""

import platform

import numpy as np
import scipy


__version__ = "0.1.0.dev0"


def runtime_info(result):
    return {
        "pycme": __version__,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "backend": "cpu",
        "device": platform.machine(),
        "dtype": str(result.amplitudes.dtype),
    }
