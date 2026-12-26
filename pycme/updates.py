"""Read-only checks for public releases. Importing this module performs no I/O."""

import json
import re

from .version import __version__


API = "https://api.github.com/repos/psiQAQ/pyCME/releases/latest"
LATEST = "https://github.com/psiQAQ/pyCME/releases/latest"
SITE = "https://psiqaq.github.io/pyCME/"


def release_status(status, payload, current=__version__):
    if status == 404:
        return "empty", None
    if status in (403, 429):
        return "limit", None
    if status != 200 or len(payload) > 1024 * 1024:
        raise ValueError("Unexpected release response")
    data = json.loads(payload)
    if (not isinstance(data, dict) or data.get("draft") is not False
            or data.get("prerelease") is not False):
        raise ValueError("Expected a published stable release")
    tag = data.get("tag_name")
    if not isinstance(tag, str) or not re.fullmatch(r"v(?:0|[1-9]\d{0,8})(?:\.(?:0|[1-9]\d{0,8})){2}", tag, re.ASCII):
        raise ValueError("Unexpected version tag")
    new = tuple(map(int, tag[1:].split(".")))
    old = tuple(map(int, current.split(".")))
    state = "new" if new > old else "ahead" if new < old else "current"
    return state, tag[1:]
