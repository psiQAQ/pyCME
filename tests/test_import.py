import subprocess
import sys


def test_core_imports_without_loading_gui_or_cuda():
    program = """
import sys
import pycme
from numpy import complex128, dtype
from scipy.integrate import solve_ivp

assert dtype(complex128).itemsize == 16
assert not {'PySide6', 'pyqtgraph', 'cupy', 'cuda.bindings', 'cuda.pathfinder'}.intersection(sys.modules)
"""
    subprocess.run([sys.executable, "-B", "-c", program], check=True)
