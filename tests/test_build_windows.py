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
