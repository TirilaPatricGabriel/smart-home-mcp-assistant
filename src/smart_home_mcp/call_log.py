"""Every tool call is appended to a JSON Lines file, the input of the evaluation."""

import json
from datetime import UTC, datetime
from pathlib import Path


def append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"time": datetime.now(UTC).isoformat(), **record}, default=str)
    with path.open("a", encoding="utf-8") as log:
        log.write(line + "\n")
