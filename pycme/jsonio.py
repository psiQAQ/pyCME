"""Shared limits and strict parsing for user-supplied JSON files."""

import json
from pathlib import Path


MAX_JSON_BYTES = 16 * 2**20


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate field: {key}")
        obj[key] = value
    return obj


def check_keys(value, name, required, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"missing {name} fields: {sorted(missing)}")
    if unknown:
        raise ValueError(f"unknown {name} fields: {sorted(unknown)}")


def load_json(path):
    path = Path(path)
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError("JSON exceeds 16 MiB")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
