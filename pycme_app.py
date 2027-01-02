"""Interactive source launcher and non-interactive entry for the packaged desktop."""

from multiprocessing import freeze_support
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PROFILE_DIR = ROOT / "build" / "source"


class QuitMenu(Exception):
    """The user chose to leave the launcher."""


def choose(title, options):
    print(f"\n{title}")
    for number, label in enumerate(options.values(), 1):
        print(f"  {number}. {label}")
    keys = list(options)
    while True:
        answer = input("Choice [1], 0 to quit > ").strip() or "1"
        if answer == "0":
            raise QuitMenu
        for number, key in enumerate(keys, 1):
            if answer == str(number):
                return key
        print(f"Choose a number from 1 to {len(keys)}, or 0 to quit.")


def check_cuda(project):
    from pycme import cuda

    cuda.validate(project)
    if "PYCME_CUDA_IMAGE" in os.environ and not Path(os.environ["PYCME_CUDA_IMAGE"]).exists():
        raise ValueError("Check PYCME_CUDA_IMAGE. The selected path does not exist.")
    cards = cuda.devices()
    if not cards:
        raise ValueError("No visible CUDA devices.")
    options = {c["index"]: f"GPU {c['index']} · {c['device']} ({c['compute']})"
               + ("" if c["supported"] else " - unsupported") for c in cards}
    index = choose("NVIDIA device", options)
    info = cuda.info(index)
    print(f"GPU ready: {info['device']} ({info['compute']})")
    return index


def source_menu():
    print("pyCME | Soliton formation and extinction")
    print("Enter a number or press Enter for option 1.")
    language = choose("Desktop language", {"en": "English", "zh-CN": "Simplified Chinese"})
    backends = {"cpu": "CPU", "cuda": "NVIDIA GPU (CUDA)"}
    backend = choose("Compute backend", backends)

    from PySide6.QtCore import QSettings
    from pycme import Project
    from pycme.desktop import DEFAULT_EXAMPLE, launch
    from pycme.preferences import backend_key

    while backend == "cuda":
        project = Project.load(DEFAULT_EXAMPLE)
        try:
            device = check_cuda(project)
            break
        except (RuntimeError, ValueError, OSError, MemoryError) as exc:
            print(f"Cannot use CUDA. {exc}\nSee docs/en/cuda.md or select CPU.")
            backend = choose("Compute backend", backends)

    # Keep source preferences separate from the installed application.
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    profile = PROFILE_DIR / f"{backend}.ini"
    settings = QSettings(str(profile), QSettings.IniFormat)
    settings.setValue(backend_key(), backend)
    if backend == "cuda":
        settings.setValue("cuda/device", device)
    settings.setValue("language", language)
    settings.sync()
    if settings.status() != QSettings.NoError:
        raise OSError(f"Cannot write source preferences to {profile}")
    return launch(language=language, config_path=profile)


def main(args):
    if args and args[0] in ("--self-test", "--self-test-examples", "--self-test-panel", "--self-test-gpu"):
        from pycme.selftest import self_test

        if len(args) < 2:
            return 2
        gpu = args[0] == "--self-test-gpu"
        options = args[2:]
        device = 0
        backend = "cuda" if gpu else None
        if len(options) >= 2 and options[0] == "--device":
            number = options[1]
            if not (number.isascii() and number.isdecimal() and len(number) <= 9):
                return 2
            backend, device = "cuda", int(number)
            options = options[2:]
        archive = None
        if gpu and len(options) == 2 and options[0] == "--archive":
            archive = options[1]
        elif options:
            return 2
        return self_test(args[1], examples=args[0] == "--self-test-examples",
                         panel=args[0] == "--self-test-panel", backend=backend, device=device,
                         gpu_check=gpu, archive=archive)
    if getattr(sys, "frozen", False):
        from pycme.desktop import launch

        return launch()
    if args:
        print("Use python pycme_app.py for the menu or python -m pycme --help for the CLI.")
        return 0 if args in (["-h"], ["--help"]) else 2
    try:
        return source_menu()
    except (QuitMenu, EOFError, KeyboardInterrupt):
        print("\nExiting the launcher.")
        return 0
    except ImportError as exc:
        print(f"Missing desktop dependency. {exc}\nSee the desktop setup in README.md.")
        return 1
    except (OSError, ValueError) as exc:
        print(f"Cannot start pyCME. {exc}")
        return 1


if __name__ == "__main__":
    freeze_support()
    raise SystemExit(main(sys.argv[1:]))
