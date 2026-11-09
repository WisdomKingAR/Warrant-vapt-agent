"""Load settings from backend/.env or backend/app.env at start up.

The backend used to read only real environment variables, so a key written in a
file was silently ignored unless it was exported in the same shell first.
A variable that is already set in the shell wins over the file.
"""

import os
from pathlib import Path
from typing import Dict, Iterable, Optional

FILE_NAMES = (".env", "app.env")


def parse_env_text(text: str) -> Dict[str, str]:
    """KEY=VALUE lines. Ignores blanks and comments, trims spaces, strips quotes."""
    values: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_env_files(directory: Optional[Path] = None, names: Iterable[str] = FILE_NAMES) -> list:
    """Set variables from the first files found. Returns the files that were read."""
    base = directory or Path(__file__).resolve().parents[2]
    loaded = []
    for name in names:
        path = base / name
        if not path.is_file():
            continue
        for key, value in parse_env_text(path.read_text(encoding="utf-8-sig")).items():
            os.environ.setdefault(key, value)
        loaded.append(str(path))
    return loaded
