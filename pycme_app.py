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


def starting_project():
    key = choose("Starting project", {
        "seven_modes": "Seven-mode check",
        "fixed_power": "Fixed-power sweep",
        "example": "Literature preset (E01-E12)",
        "file": "Open a project JSON file",
    })
    if key == "file":
        path = input("Project path (0 to quit) > ").strip().strip('"')
        if path == "0":
            raise QuitMenu
        if not path:
            raise ValueError("Enter the path to a project JSON file.")
        return Path(path).expanduser().resolve()
    if key != "example":
        return ROOT / "examples" / (key + ".json")

    # Use the same families, names and versioned inputs as the desktop Examples menu.
    from pycme import messages
    from pycme.literature import EXAMPLE_GROUPS, TITLES, example, preset_title

    messages.language = "en"
    group = choose("Experiment", {code: messages.tr(f"{code} · {name}")
                                  for code, name in EXAMPLE_GROUPS.items()})
    preset = choose("Preset", {key: f"{preset_title(key)}  [{key}]" for key in TITLES
                               if key.startswith(group + "-")})
    return example(preset)


def check_cuda(project):
    from pycme import cuda

    cuda.validate(project)
    # An explicit image always wins, even if its path needs correcting.
    if "PYCME_CUDA_IMAGE" not in os.environ:
        for folder in (ROOT / ".venv/cme-device", ROOT / "build/gpu/dynamics-sm89"):
            image = folder / "pycme_sm89.cubin"
            if image.is_file():
                os.environ["PYCME_CUDA_IMAGE"] = str(image)
                break
    toolkit = os.environ.get("CUDA_PATH_V12_3")
    if toolkit:
        os.environ["CUDA_PATH"] = toolkit
        os.environ["PATH"] = str(Path(toolkit) / "bin") + os.pathsep + os.environ.get("PATH", "")
    info = cuda.info()
    print(f"GPU ready: {info['device']} ({info['compute']})")


def source_menu():
    print("pyCME | Run from source")
    print("Enter a number, press Enter for the first option, or enter 0 to quit.")
    languages = {"en": "English", "zh-CN": "Simplified Chinese"}
    backends = {"cpu": "CPU", "cuda": "NVIDIA GPU (CUDA)"}
    while True:
        language = choose("Desktop language", languages)
        backend = choose("Compute backend", backends)
        try:
            source = starting_project()
            from pycme import Project

            project = Project.load(source) if isinstance(source, Path) else source
        except (OSError, ValueError, ArithmeticError, RecursionError) as exc:
            print(f"Cannot open the project. {exc}")
            continue

        label = source if isinstance(source, Path) else source.preset
        print(f"\n{languages[language]} | {backends[backend]} | {project.model.mu.size} modes")
        action = choose(str(label), {"open": "Open the desktop", "check": "Check setup and exit",
                                     "change": "Change selections"})
        if action == "change":
            continue

        from PySide6.QtCore import QSettings
        from pycme.desktop import launch
        from pycme.preferences import backend_key

        if backend == "cuda":
            try:
                check_cuda(project)
            except (RuntimeError, ValueError, OSError, MemoryError) as exc:
                print(f"Cannot use CUDA. {exc}\nSee docs/en/cuda.md or select CPU.")
                continue
        if action == "check":
            print("Setup check passed. No window opened and no simulation ran.")
            return 0

        # Keep source preferences separate from the installed application.
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        profile = PROFILE_DIR / f"{backend}.ini"
        settings = QSettings(str(profile), QSettings.IniFormat)
        settings.setValue(backend_key(), backend)
        settings.setValue("language", language)
        settings.sync()
        if settings.status() != QSettings.NoError:
            raise OSError(f"Cannot write source preferences to {profile}")
        return launch(source, language=language, config_path=profile)


def main(args):
    if args and args[0] in ("--self-test", "--self-test-examples", "--self-test-panel"):
        if len(args) != 2:
            return 2
        from pycme.selftest import self_test

        return self_test(args[1], examples=args[0] == "--self-test-examples",
                         panel=args[0] == "--self-test-panel")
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
    except OSError as exc:
        print(f"Cannot start pyCME. {exc}")
        return 1


if __name__ == "__main__":
    freeze_support()
    raise SystemExit(main(sys.argv[1:]))
