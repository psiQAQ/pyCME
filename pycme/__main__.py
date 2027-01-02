"""Local project validation and explicit CPU or CUDA simulation."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

from .simulation import Simulation
from .messages import diagnostic_text
from .version import __version__


def main(argv=None):
    probe = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    probe.add_argument("--lang", choices=("en", "zh-CN"))
    options, arguments = probe.parse_known_args(argv)
    language = options.lang or "en"

    def text(en, zh):
        return zh if language == "zh-CN" else en

    class Parser(argparse.ArgumentParser):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, add_help=False, **kwargs)
            self.add_argument("-h", "--help", action="help",
                              help=text("show this help message and exit", "显示帮助并退出"))

        def format_usage(self):
            return super().format_usage().replace("usage: ", text("usage: ", "用法  "))

        def format_help(self):
            help_text = super().format_help()
            if language == "zh-CN":
                return (help_text.replace("usage: ", "用法  ").replace("positional arguments:", "位置参数")
                        .replace("options:", "选项").replace("optional arguments:", "可选参数"))
            return help_text

        def error(self, message):
            if arguments and arguments[0] in ("validate", "run"):
                print(json.dumps(dict(status="error", message=message, error="ArgumentError")))
            self.print_usage(sys.stderr)
            self.exit(2, f"{self.prog} · {text('error', '错误')} · {diagnostic_text(message, language)}\n")

    parser = Parser(prog="python -m pycme")
    parser.add_argument("--lang", choices=("en", "zh-CN"), help=text("display language", "显示语言"))
    parser.add_argument("--version", action="version", version=f"pyCME {__version__}",
                        help=text("show version and exit", "显示版本并退出"))
    sub = parser.add_subparsers(dest="action", required=True)
    preset = sub.add_parser("example", help=text("save a literature preset as a new project",
                                                  "将文献预设另存为新工程"))
    preset.add_argument("preset", help=text("versioned preset ID, e.g. E07-two-v1",
                                            "带版本的预设名称，例如 E07-two-v1"))
    preset.add_argument("project", type=Path, help=text("new JSON file", "新的 JSON 工程文件"))
    preset.add_argument("--refined", action="store_true",
                        help=text("use the preset's wider-window, smaller-step check",
                                  "用原预设的扩窗与步长细化配置新建工程"))
    gui = sub.add_parser("gui", help=text("open the local desktop application", "打开桌面程序"))
    gui.add_argument("project", nargs="?")
    analysis = sub.add_parser("analyze", help=text("measure a stored trajectory", "分析 HDF5 轨迹"))
    analysis.add_argument("result", type=Path, help=text("single-run HDF5", "单次运行 HDF5"))
    for option in ("first", "last", "frame"):
        analysis.add_argument("--"+option, type=int, help=text("zero-based sample", "输出索引，从 0 开始"))
    analysis.add_argument("--bands", nargs=4, type=int, metavar=("A0", "A1", "B0", "B1"),
                          help=text("inclusive mode endpoints", "两组模号范围，含端点"))
    analysis.add_argument("--include-pump", action="store_true", default=None,
                          help=text("keep pumped modes in selected bands", "在选定谱带中保留泵模"))
    analysis.add_argument("--size", type=int, help=text("angular grid size", "快时间采样数"))
    analysis.add_argument("--order", type=int, help=text("test this modal lattice", "检验指定梳距"))
    analysis.add_argument("--threshold-db", type=float, help=text("lattice cutoff in dB", "格点判断门限，dB"))
    analysis.add_argument("--main-radius", type=int, help=text("main lobe radius", "主谱半径"))
    analysis.add_argument("--far-window", type=int, nargs=2, help=text("far |μ| range", "远端 |μ| 窗口"))
    analysis.add_argument("--record", type=Path, help=text("repeat a saved selection", "重算已保存的选区"))
    analysis.add_argument("--output", type=Path, help=text("new analysis JSON", "新分析 JSON"))
    analysis.add_argument("--csv", type=Path, help=text("new readings and curves", "新读数和曲线表"))
    sub.add_parser("validate", help=text("check a project without integrating", "检查工程，不执行积分")).add_argument("project")
    run = sub.add_parser("run", help=text("solve and emit JSON or save HDF5", "运行仿真，输出 JSON 或保存 HDF5"))
    probe = sub.add_parser("cuda-info", help=text("probe the optional CUDA component and device", "检查可选 CUDA 组件和设备"))
    choice = probe.add_mutually_exclusive_group()
    choice.add_argument("--list", action="store_true", help=text("list visible GPUs", "列出可见显卡"))
    device_help = text("zero-based CUDA device index", "CUDA 设备编号，从 0 开始")
    choice.add_argument("--device", type=int, default=0, help=device_help)
    run.add_argument("--device", type=int, help=device_help)
    run.add_argument("project")
    run.add_argument("--backend", choices=("cpu", "cuda"))
    run.add_argument("--output", type=Path, help=text("new HDF5 file", "新的 HDF5 文件"))
    run.add_argument("--csv", type=Path, help=text("new final spectrum CSV", "新的末态频谱 CSV"))
    run.add_argument("--outputs", nargs="+", metavar="QUANTITY",
                     help=text("select curves, final_spectrum, stage_metrics or trajectory",
                               "选择曲线、final_spectrum、stage_metrics 或 trajectory"))
    args = parser.parse_args(arguments)
    try:
        if args.action == "analyze":
            from .analysis import analyze, replay_analysis
            from .archive import load_result
            options = {key: getattr(args, key) for key in
                       ("first", "last", "frame", "bands", "include_pump", "size", "order",
                        "threshold_db", "main_radius", "far_window") if getattr(args, key) is not None}
            if "bands" in options:
                options["bands"] = args.bands[:2], args.bands[2:]
            if args.record and options:
                raise ValueError("choose a saved selection or new analysis options")
            _destinations(args.output, args.csv)
            project, result = load_result(args.result)
            report = (replay_analysis(project, result, args.record) if args.record
                      else analyze(project, result, **options))
            if args.output:
                report.save(args.output)
            if args.csv:
                report.export_csv(args.csv)
            print(json.dumps(report.record(), allow_nan=False))
            return 0
        if args.action == "example":
            from .literature import example
            project = example(args.preset, refined=args.refined).as_path()
            project.save(args.project)
            print(json.dumps(dict(status="saved", preset=project.preset, samples=len(project.time_s))))
            return 0
        if args.action == "cuda-info":
            from . import cuda
            print(json.dumps(cuda.devices() if args.list else cuda.info(args.device)))
            return 0
        if args.action == "gui":
            if not all(importlib.util.find_spec(name) for name in ("PySide6", "pyqtgraph")):
                raise ValueError("desktop dependencies missing. Install the gui extra.")
            from .desktop import launch
            return launch(args.project, language=options.lang)
        simulation = Simulation.load(args.project)
        project = simulation.project()
        if project.cost_notice:
            print(diagnostic_text(project.cost_notice, language), file=sys.stderr)
        if args.action == "validate":
            print(json.dumps(dict(status="valid", modes=project.model.mu.size,
                                  samples=project.time_s.size, estimated_bytes=project.estimated_bytes)))
            return 0
        _destinations(args.output, args.csv)
        result = simulation.run(backend=args.backend, device=args.device, output=args.output,
                                csv=args.csv, outputs=args.outputs)
        print(result.to_json())
        return 0 if result.status == "completed" else 1
    except (OSError, ValueError, ArithmeticError, RuntimeError, MemoryError, TypeError) as error:
        if args.action in ("validate", "run"):
            print(json.dumps(dict(status="error", message=str(error), error=type(error).__name__)))
        print("pycme", text("error", "错误"), diagnostic_text(error, language), sep=": ", file=sys.stderr)
        return 2


def _destinations(*paths):
    destinations = [path for path in paths if path is not None]
    if len({path.resolve() for path in destinations}) != len(destinations):
        raise ValueError("output paths must differ")
    for path in destinations:
        if path.exists() or not path.parent.is_dir():
            raise ValueError(f"choose a new file in an existing folder: {path}")
    return destinations


if __name__ == "__main__":
    raise SystemExit(main())
