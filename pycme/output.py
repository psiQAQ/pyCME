"""Publish a complete file without clobbering another writer's output."""

from contextlib import contextmanager
import os
from pathlib import Path
from uuid import uuid4


@contextmanager
def new_file(path):
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"choose a new file, already exists: {path}")
    temp = path.with_name(f".pycme-{uuid4().hex}.tmp")
    temp.touch(exist_ok=False)
    try:
        yield temp
        if os.name == "nt":
            temp.rename(path)  # Windows refuses an existing destination.
        else:
            os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)
