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


def targets(release):
    from pycme.cuda_plan import ARCHITECTURES

    if "release 12.8," in release:
        return ARCHITECTURES
    if "release 12.3," in release:
        return tuple(arch for arch in ARCHITECTURES if arch != "sm_120")
    raise SystemExit("Use CUDA 12.8 for all targets or 12.3 for RTX 20 through 40.")


def compile_images(directory, *, architectures=None, log=None, release_build=False):
    from pycme.cuda_plan import image_name

    if sys.platform != "win32" or sys.maxsize < 2**32:
        raise SystemExit("The tested toolchain requires Windows x64")
    if "CUDA_PATH" not in os.environ or not shutil.which("cl.exe"):
        raise SystemExit("Select CUDA_PATH and an x64 Visual Studio developer shell")
    nvcc = Path(os.environ["CUDA_PATH"])/"bin"/"nvcc.exe"
    env = os.environ.copy()
    for name in ("NVCC_PREPEND_FLAGS", "NVCC_APPEND_FLAGS"):
        env.pop(name, None)
    release = subprocess.check_output([nvcc, "--version"], text=True, env=env)
    available = targets(release)
    if release_build and "V12.8.93" not in release:
        raise SystemExit("The Windows distribution requires CUDA Toolkit 12.8.1 (nvcc 12.8.93).")
    requested = tuple(architectures) if architectures is not None else available
    if not requested or not set(requested) <= set(available) or len(set(requested)) != len(requested):
        raise SystemExit(f"Select distinct CUDA targets from {available}. Use 12.8 for sm_120.")
    source = ROOT/"native"/"cme.cu"
    check_windows(source.read_text(encoding="utf-8"))
    directory = directory.resolve()
    directory.mkdir()
    env.update(TEMP=str(directory), TMP=str(directory))
    images = {}
    for arch in requested:
        image = directory / image_name(arch)
        flags = [f"-arch={arch}", "-O3", "-std=c++17", "--fmad=false", "--use-local-env",
                 "--cubin", "-Xptxas=-v"]
        with subprocess.Popen([nvcc, *flags, "-o", image, source], env=env, cwd=directory,
                              stdout=log, stderr=log) as child:
            print(f"{arch}: nvcc PID {child.pid}", flush=True)
            if child.wait() or not image.is_file():
                detail = f", see {log.name}" if log is not None else ""
                raise SystemExit(f"Could not compile {arch}" + detail)
        print(image)
        images[arch] = image
    return images


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    sys.path.insert(0, str(ROOT))
    parser.add_argument("--arch", action="append", help="Select a specific target, e.g. sm_86. Repeatable.")
    args = parser.parse_args()
    compile_images(args.directory, architectures=args.arch)
