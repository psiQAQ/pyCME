"""Run provenance for source checkouts and packaged applications."""

import os
import platform
import sys

import numpy as np
import scipy


__version__ = "0.1.0"


def machine():
    # On CPython 3.12 even platform.machine() can start a native WMI thread.
    # Solver workers only need the architecture the OS supplied at launch.
    if sys.platform == "win32":
        return os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE", "")
    return platform.machine()


def host_info():
    """Return the OS, processor and architecture without asynchronous Windows queries."""
    if sys.platform != "win32":
        return platform.platform(), platform.processor(), machine()
    v = sys.getwindowsversion()
    release = "Server" if v.product_type != 1 else str(v.major)
    if v.product_type == 1 and v.major == 10 and v.build >= 22000:
        release = "11"
    service = f"SP{v.service_pack_major}"
    if v.service_pack_minor:
        service += f".{v.service_pack_minor}"
    system = f"Windows-{release}-{v.major}.{v.minor}.{v.build}-{service}"
    return system, os.environ.get("PROCESSOR_IDENTIFIER", ""), machine()


def runtime_info(result):
    return {
        "pycme": __version__,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "backend": "cpu",
        "device": machine(),
        "dtype": str(result.amplitudes.dtype),
    }
