"""Build only reviewed source while leaving the developer's bytecode alone."""

import sys

import pytest

from tools.build_windows import check_inputs


def test_untracked_interpreter_caches_are_not_package_inputs():
    cache = f"?? pycme/__pycache__/desktop.{sys.implementation.cache_tag}.pyc\0".encode()
    check_inputs(cache)
    for change in (b"M  pycme/desktop.py", b" M examples/guide/index.html",
                   b"?? pycme/unknown.py", b"?? pycme/__pycache__/other.py",
                   b"?? pycme/injected.pyc", b" M pycme/__pycache__/tracked.pyc"):
        with pytest.raises(SystemExit, match="clean checkout"):
            check_inputs(cache + change + b"\0")

def test_gpu_windows_match_the_compiled_radix_order():
    from pathlib import Path
    import math
    import re
    from pycme.cuda_plan import RADICES
    from tools.build_cuda import check_windows

    text = Path("native/cme.cu").read_text(encoding="utf-8")
    check_windows(text)
    entries = re.findall(r"^WINDOW\((.+)\)$", text, flags=re.M)
    assert len(entries) == len(RADICES)
    for row in entries:
        n, size, threads, *radices = map(int, row.split(","))
        assert threads == (n//64+1)*32
        assert size == math.prod(radices)
        assert tuple(radices) == RADICES[n]
    with pytest.raises(ValueError):
        check_windows(text.replace("1029, 288", "1025, 288"))
