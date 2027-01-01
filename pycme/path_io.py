"""Portable pump controls. CSV carries the same controls as a JSON path."""
import csv
from dataclasses import asdict
import json
from pathlib import Path

from .jsonio import MAX_JSON_BYTES, check_keys, load_json
from .pumps import Node, Program, Pump
from .units import scalar


def units(normalized):
    return dict(time="T" if normalized else "s", detuning="alpha" if normalized else "rad/s",
                power="X" if normalized else "W", phase="rad")


def encode(pumps, rate=1.):
    rows = []
    for p in pumps:
        item = asdict(p)
        item["nodes"] = list(item["nodes"])
        for n in item["nodes"]:
            n["time"] *= rate
            if n["detuning"] is not None:
                n["detuning"] /= rate
            if n["shifts_hz"] is None:
                del n["shifts_hz"]
        item["offsets"] = [[t*rate, d/rate] for t, d in p.offsets]
        if not p.offsets:
            del item["offsets"]
        if p.anchor is None:
            del item["anchor"]
        rows.append(item)
    return rows


def decode(data, rate=1.):
    if not isinstance(data, list) or not data:
        raise ValueError("expected a nonempty list of pumps")
    pumps = []
    for i, item in enumerate(data, 1):
        check_keys(item, f"pump {i}", ("nodes",), ("key", "mu", "phase", "phase_mode",
                   "reference", "lock", "anchor", "offsets"))
        if not isinstance(item["nodes"], list):
            raise ValueError(f"pump {i}: nodes must be a list")
        nodes = []
        for k, row in enumerate(item["nodes"], 1):
            check_keys(row, f"pump {i} row {k}", ("time",),
                       ("detuning", "power", "detuning_mode", "power_mode", "shifts_hz"))
            n = dict(row)
            try:
                n["time"] = scalar(n["time"], "time")/rate
                if n.get("detuning") is not None:
                    n["detuning"] = scalar(n["detuning"], "detuning")*rate
                nodes.append(Node(**n))
            except ValueError as e:
                raise ValueError(f"pump {i} row {k}: {e}") from e
        try:
            offsets = [(scalar(t, "time")/rate, scalar(d, "offset")*rate)
                       for t, d in item.get("offsets", ())]
            pumps.append(Pump(**dict(item, nodes=nodes, offsets=offsets)))
        except (TypeError, ValueError) as e:
            raise ValueError(f"pump {i}: {e}") from e
    return tuple(pumps)


_COLUMNS = ("pump", "key", "mu", "phase_rad", "phase_mode", "reference", "lock",
            "anchor_rad_s", "offsets", "time", "time_unit", "detuning", "detuning_unit",
            "detuning_mode", "power", "power_unit", "power_mode", "shifts_hz")


def _csv_pumps(file, expected):
    reader = csv.DictReader(file, strict=True)
    if tuple(reader.fieldnames or ()) != _COLUMNS:
        raise ValueError("unexpected pump CSV columns")
    pumps = {}
    for line, r in enumerate(reader, 2):
        try:
            if None in r or None in r.values() or any(
                    r[k+"_unit"] != expected[k] for k in ("time", "power", "detuning")):
                raise ValueError("incorrect column count or units")
            index = int(r["pump"])
            meta = dict(key=int(r["key"]), mu=int(r["mu"]), phase=float(r["phase_rad"]),
                        phase_mode=r["phase_mode"], reference=r["reference"], lock=r["lock"],
                        anchor=float(r["anchor_rad_s"]) if r["anchor_rad_s"] else None,
                        offsets=json.loads(r["offsets"]) if r["offsets"] else [])
            if index not in pumps:
                pumps[index] = dict(meta, nodes=[])
            if any(v != pumps[index][k] for k, v in meta.items()):
                raise ValueError("inconsistent per-pump controls")
            pumps[index]["nodes"].append(dict(
                time=float(r["time"]), detuning=float(r["detuning"]) if r["detuning"] else None,
                power=float(r["power"]) if r["power"] else None,
                detuning_mode=r["detuning_mode"], power_mode=r["power_mode"],
                shifts_hz=json.loads(r["shifts_hz"]) if r["shifts_hz"] else None))
        except (TypeError, ValueError) as e:
            raise ValueError(f"CSV row {line}: {e}") from e
    if sorted(pumps) != list(range(1, len(pumps)+1)):
        raise ValueError("pump numbering must start at 1 without gaps")
    return [pumps[k] for k in sorted(pumps)]


def save_paths(path, program):
    """Export only explicit nodes, in the user's physical or normalized units."""
    path = Path(path)
    normalized = program.model.fixed_x
    u = units(normalized)
    pumps = encode(program.pumps, program.rate if normalized else 1.)
    if path.suffix.lower() == ".json":
        data = dict(format="pycme-pumps", version=1, units=u, pumps=pumps)
        path.write_text(json.dumps(data, allow_nan=False, ensure_ascii=False, indent=2)+"\n",
                        encoding="utf-8", newline="\n")
    elif path.suffix.lower() == ".csv":
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(_COLUMNS)
            for i, p in enumerate(pumps, 1):
                for n in p["nodes"]:
                    writer.writerow((i, p["key"], p["mu"], p["phase"], p["phase_mode"],
                                     p["reference"], p["lock"], p.get("anchor"),
                                     json.dumps(p.get("offsets", [])), n["time"], u["time"],
                                     n["detuning"], u["detuning"], n["detuning_mode"],
                                     n["power"], u["power"], n["power_mode"],
                                     json.dumps(n["shifts_hz"]) if "shifts_hz" in n else ""))
    else:
        raise ValueError("select a .json or .csv path")


def load_paths(path, model, *, calibrated=False):
    path = Path(path)
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError("pump file exceeds 16 MiB")
    expected = units(model.fixed_x)
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as file:
            try:
                items = _csv_pumps(file, expected)
            except csv.Error as e:
                raise ValueError(str(e)) from e
    elif path.suffix.lower() == ".json":
        data = load_json(path)
        check_keys(data, "pump paths", ("format", "version", "units", "pumps"))
        if (data["format"] != "pycme-pumps" or type(data["version"]) is not int
                or data["version"] != 1 or data["units"] != expected):
            raise ValueError("incompatible pump file version or units")
        items = data["pumps"]
    else:
        raise ValueError("select a .json or .csv path")
    rate = float(model.kappa[model.reference_index])/2 if model.fixed_x else 1.
    pumps = decode(items, rate)
    return Program(model, pumps, calibrated=calibrated).pumps
