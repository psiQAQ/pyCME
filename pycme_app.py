"""Desktop entry point for launching from source or building a windowed app."""

import sys

from pycme.desktop import launch


if __name__ == "__main__":
    if sys.argv[1:2] == ["--self-test"]:
        from pycme.selftest import self_test

        if len(sys.argv) != 3:
            raise SystemExit(2)
        raise SystemExit(self_test(sys.argv[2]))
    raise SystemExit(launch())
