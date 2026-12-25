"""Build the optional device image in a fresh directory from an x64 VS developer shell."""

import argparse
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
IMAGE_NAME = "pycme_sm89.cubin"


def check_windows(source):
    """The hardware entry points, radix order and CPU padding must agree."""
    from pycme.cuda_plan import RADICES
    from pycme.fourier import fft_length

    actual = re.findall(r"^WINDOW\((.+)\)$", source, flags=re.M)
    expected = []
    for n, radices in RADICES.items():
        size = fft_length(None, 2*n-1)
        if math.prod(radices) != size:
            raise ValueError(f"Inconsistent FFT length for N={n}")
        expected.append((n, size, (n//64+1)*32, *radices))
    if [tuple(map(int, row.split(","))) for row in actual] != expected:
        raise ValueError("CUDA window definitions do not agree with the host")


def compile_image(directory, *, log=None):
    if sys.platform != "win32" or sys.maxsize < 2**32:
        raise SystemExit("The tested toolchain requires Windows x64")
    if "CUDA_PATH" not in os.environ or not shutil.which("cl.exe"):
        raise SystemExit("Select CUDA_PATH and an x64 Visual Studio developer shell")
    nvcc = Path(os.environ["CUDA_PATH"])/"bin"/"nvcc.exe"
    env = os.environ.copy()
    for name in ("NVCC_PREPEND_FLAGS", "NVCC_APPEND_FLAGS"):
        env.pop(name, None)
    release = subprocess.check_output([nvcc, "--version"], text=True, env=env)
    if "release 12.3," not in release:
        raise SystemExit("Select the verified CUDA 12.3 toolkit")
    source = ROOT/"native"/"cme.cu"
    check_windows(source.read_text(encoding="utf-8"))
    directory = directory.resolve()
    directory.mkdir()
    image = directory/IMAGE_NAME
    flags = ["-arch=sm_89", "-O3", "-std=c++17", "--fmad=false", "--use-local-env",
             "--cubin", "-Xptxas=-v"]
    env.update(TEMP=str(directory), TMP=str(directory))
    with subprocess.Popen([nvcc, *flags, "-o", image, source], env=env, cwd=directory,
                          stdout=log, stderr=log) as child:
        print(f"nvcc PID {child.pid}", flush=True)
        if child.wait() or not image.is_file():
            detail = f", see {log.name}" if log is not None else ""
            raise SystemExit("Could not compile CUDA device image" + detail)
    print(image)
    return image


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    sys.path.insert(0, str(ROOT))
    compile_image(parser.parse_args().directory)
