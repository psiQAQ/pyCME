"""Local project validation and explicit CPU or CUDA simulation."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

from .project import Project
from .messages import diagnostic_text
from .version import __version__
from . import run_project


def replay_batch(args):
    from .replay import environment
    from .cuda_replay import CudaBatch, GROUP_SIZE, cuda_environment, export_tasks, open_seed_batch

    batch = open_seed_batch(args.folder)
    gpu = isinstance(batch, CudaBatch)
    study = batch.study
    info = dict(tasks=study.tasks, study="E04" if study.targets else "E03",
                modes=2*batch.radius+1, step_s=batch.step, workers=study.workers,
                differences=batch.differences(), backend="cuda" if gpu else "cpu")
    if gpu:
        info["group_size"] = GROUP_SIZE
    if not args.all and args.task is None:
        if args.csv:
            raise ValueError("use --task or --all to compute results for --csv")
        if info["differences"]:
            current = cuda_environment() if gpu else environment()
            info["current_values"] = {key: current[key] for key in info["differences"]}
        print(json.dumps(dict(info, status="inputs_only", seed=study.seed)))
        return 0
    if args.task is not None and not 1 <= args.task <= study.tasks:
        raise ValueError(f"choose a task between 1 and {study.tasks}")
    if args.csv and (args.csv.exists() or not args.csv.parent.is_dir()):
        raise ValueError("CSV already exists or its parent directory is missing")
    index = None if args.all else args.task-1
    batch.run(index)
    report = batch.report()
    if args.csv:
        export_tasks(args.csv, report, batch)
    info["completed"] = sum(r.status == "completed" for r in report.rows)
    info["failed"] = [r.index+1 for r in report.rows if r.status == "failed"]
    info["status"] = batch.last_status
    if index is not None:
        row = report.rows[index]
        record = batch.record(index)
        diagnosis = row.diagnosis
        info.update(seed=row.seed, status=row.status, message=row.message,
                    samples=row.samples, end_s=row.end_s,
                    steps=record.steps if record is not None else None,
                    peaks=diagnosis.peaks if diagnosis else None)
        if report.spatial:
            info.update(delta=row.delta, x=row.x)
        else:
            info.update(scan_end_delta=row.delta, initial_x=row.x)
        if diagnosis:
            info.update(energy_j=diagnosis.energy_j, bandwidth_hz=diagnosis.bandwidth_hz,
                        peak_w=diagnosis.peak_w, width_s=diagnosis.width_s)
    elif report.distribution:
        distribution = report.distribution
        info.update(peak_counts=distribution.counts.tolist(), peak_cdf=distribution.cdf.tolist(),
                    peak_mode=distribution.mode, single_ci_95=distribution.interval,
                    figure_cdf_distance=distribution.distance)
    print(json.dumps(info, allow_nan=False))
    return 0 if info["completed"] == (study.tasks if args.all else 1) else 2


def case_command(args):
    from .case_study import load_case_study, run_case_study

    _destinations(args.csv, args.output)
    if args.output and args.task is None:
        raise ValueError("use --task to export a single study result")
    if args.task is not None or args.inspect:
        if any(getattr(args, key) is not None for key in (
                "mode", "seed_start", "pairs", "grid_size", "delta_span", "power_span",
                "workers", "backend")) or args.full or args.extended:
            raise ValueError("saved studies use their recorded options")
        study = load_case_study(args.folder)
        if study.name != args.name:
            raise ValueError("study name does not match the selected folder")
    else:
        options = {name: getattr(args, name) for name in (
            "mode", "seed_start", "pairs", "grid_size", "delta_span", "power_span",
            "workers", "backend") if getattr(args, name) is not None}
        study = run_case_study(args.name, folder=args.folder, resume=args.resume,
                               full=args.full, extended=args.extended, **options)
    report = dict(status=study.status, name=study.name, tasks=len(study.rows),
                  backend=study.backend, statistics=study.statistics)
    if args.task is not None:
        from .archive import save_result
        from .case_study import measure_point
        p, r = study.replay(args.task-1)
        if args.output:
            save_result(args.output, p, r)
        report.update(task=args.task, status=r.status)
        if r.status == "completed":
            report["metrics"], report["state"] = measure_point(study.name, p, r)
    if args.csv:
        study.export_csv(args.csv)
    print(json.dumps(report, allow_nan=False))
    return 0 if args.inspect or report["status"] == "completed" else 1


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
                          help=text("keep μ=0 in selected bands", "在选定谱带中保留泵模"))
    analysis.add_argument("--size", type=int, help=text("angular grid size", "快时间采样数"))
    analysis.add_argument("--order", type=int, help=text("test this modal lattice", "检验指定梳距"))
    analysis.add_argument("--threshold-db", type=float, help=text("lattice cutoff in dB", "格点判断门限，dB"))
    analysis.add_argument("--main-radius", type=int, help=text("main lobe radius", "主谱半径"))
    analysis.add_argument("--far-window", type=int, nargs=2, help=text("far |μ| range", "远端 |μ| 窗口"))
    analysis.add_argument("--record", type=Path, help=text("repeat a saved selection", "重算已保存的选区"))
    analysis.add_argument("--output", type=Path, help=text("new analysis JSON", "新分析 JSON"))
    analysis.add_argument("--csv", type=Path, help=text("new readings and curves", "新读数和曲线表"))
    from .case_protocols import STUDIES
    cases = sub.add_parser("case-study", help=text("local E09–E12 comparisons", "E09–E12 局部对照研究"))
    cases.add_argument("name", choices=tuple(STUDIES))
    cases.add_argument("folder", type=Path, help=text("study directory", "研究目录"))
    cases.add_argument("--mode", choices=("teaching", "research"))
    cases.add_argument("--backend", choices=("cpu", "cuda"))
    cases.add_argument("--workers", type=int, choices=(1, 2, 4))
    cases.add_argument("--seed-start", type=int, help=text("first paired seed", "配对起始种子"))
    cases.add_argument("--pairs", type=int, help=text("number of pairs", "种子对数"))
    cases.add_argument("--grid-size", type=int, help=text("odd side of efficiency map", "效率图每边奇数点数"))
    cases.add_argument("--delta-span", type=float, help=text("Δc half-span", "Δc 半宽"))
    cases.add_argument("--power-span", type=float, help=text("relative X half-span", "X 相对半宽"))
    cases.add_argument("--extended", action="store_true", help=text("longer protocol", "延长协议"))
    cases.add_argument("--full", action="store_true", help=text("also save full HDF5", "另存完整 HDF5"))
    cases.add_argument("--csv", type=Path, help=text("new study table", "新研究结果表"))
    cases.add_argument("--output", type=Path, help=text("save selected replay to HDF5", "另存单点复算 HDF5"))
    action = cases.add_mutually_exclusive_group()
    action.add_argument("--resume", action="store_true", help=text("resume matching inputs", "按相同参数恢复"))
    action.add_argument("--inspect", action="store_true", help=text("read without solving", "仅读取已存统计"))
    action.add_argument("--task", type=int, help=text("replay one task, numbered from 1", "复算一项，编号从 1 起"))
    sub.add_parser("validate", help=text("check a project without integrating", "检查工程，不执行积分")).add_argument("project")
    run = sub.add_parser("run", help=text("solve and emit JSON or save HDF5", "运行仿真，输出 JSON 或保存 HDF5"))
    sub.add_parser("cuda-info", help=text("probe the optional CUDA component and device", "检查可选 CUDA 组件和设备"))
    run.add_argument("project")
    run.add_argument("--backend", choices=("cpu", "cuda"), default="cpu")
    run.add_argument("--output", type=Path, help=text("new HDF5 file", "新的 HDF5 文件"))
    run.add_argument("--csv", type=Path, help=text("new final spectrum CSV", "新的末态频谱 CSV"))
    replay = sub.add_parser("replay", help=text("inspect or recompute a seed-only E03/E04 batch", "查看或复算按种子保存的 E03/E04 批次"))
    replay.add_argument("folder", type=Path, help=text("directory containing seeds.json", "含 seeds.json 的目录"))
    mode = replay.add_mutually_exclusive_group()
    mode.add_argument("--task", type=int, help=text("compute one task, numbered from 1", "复算某项任务，编号从 1 开始"))
    mode.add_argument("--all", action="store_true", help=text("compute the entire batch", "复算整批任务"))
    replay.add_argument("--csv", type=Path, help=text("explicitly save a new table of task results", "将统计结果另存为新表"))
    args = parser.parse_args(arguments)
    try:
        if args.action == "case-study":
            return case_command(args)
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
            project = example(args.preset, refined=args.refined)
            project.save(args.project)
            print(json.dumps(dict(status="saved", preset=project.preset, samples=len(project.time_s))))
            return 0
        if args.action == "cuda-info":
            from . import cuda
            print(json.dumps(cuda.info()))
            return 0
        if args.action == "replay":
            return replay_batch(args)
        if args.action == "gui":
            if not all(importlib.util.find_spec(name) for name in ("PySide6", "pyqtgraph")):
                raise ValueError("desktop dependencies missing. Install the gui extra.")
            from .desktop import launch
            return launch(args.project, language=options.lang)
        project = Project.load(args.project)
        if project.cost_notice:
            print(diagnostic_text(project.cost_notice, language), file=sys.stderr)
        if args.action == "validate":
            print(json.dumps(dict(status="valid", modes=project.model.mu.size,
                                  samples=project.time_s.size, estimated_bytes=project.estimated_bytes)))
            return 0
        destinations = _destinations(args.output, args.csv)
        if not destinations and project.model.mu.size * project.time_s.size > 100000:
            raise ValueError("use --output for more than 100000 complex amplitudes")
        result = run_project(project, backend=args.backend)
        if destinations:
            from .archive import export_spectrum, save_result

            if args.output:
                save_result(args.output, project, result)
            if args.csv:
                export_spectrum(args.csv, project, result)
            print(json.dumps(dict(status=result.status, samples=len(result.time),
                                  message=result.message, runtime=dict(result.runtime))))
            return 0 if result.status == "completed" else 1
        output = dict(status=result.status, message=result.message,
                      runtime=dict(result.runtime), mu=project.model.mu.tolist())
        if project.physical:
            output.update(time_s=result.time.tolist(), real=result.amplitudes.real.tolist(),
                          imag=result.amplitudes.imag.tolist())
        else:
            from .normalized import scales

            rate, factor = scales(project.model)
            u = result.amplitudes*factor
            output.update(T=(result.time*rate).tolist(), real_u=u.real.tolist(), imag_u=u.imag.tolist())
        print(json.dumps(output, allow_nan=False))
        return 0 if result.status == "completed" else 1
    except (OSError, ValueError, ArithmeticError, RuntimeError, MemoryError) as error:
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
