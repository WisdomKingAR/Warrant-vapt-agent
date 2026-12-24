"""Your own apps, read from targets/<name>/target.json.

Only addresses on this machine are listed, so the screen can never offer a
deployed site. Warrant does not start these apps; their start.ps1 does.
"""

import json
from pathlib import Path

from app.shared.targets import parse_target

TARGETS_DIR = Path(__file__).resolve().parents[4] / "targets"
_LOCAL = {"localhost", "127.0.0.1", "::1"}


def load_targets(folder: Path = TARGETS_DIR) -> list:
    found = []
    for file in sorted(folder.glob("*/target.json")):
        try:
            item = json.loads(file.read_text(encoding="utf-8"))
            if all(parse_target(t).host in _LOCAL for t in item["targets"]):
                found.append({"id": file.parent.name, **{key: item[key]
                              for key in ("name", "targets", "tools", "start")}})
        except (OSError, ValueError, KeyError):
            continue  # a broken or half written file must not break the screen
    return found
