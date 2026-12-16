"""Append-only JSONL writer for call logs."""

import json

from jevbench.logging.schema import CallLog
from jevbench.settings import Settings, get_settings


class JsonlLogger:
    def __init__(self, run_id: str, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.dir = self.settings.runs_dir / run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "calls.jsonl"

    def write(self, row: CallLog) -> None:
        with self.path.open("a") as fh:
            fh.write(row.model_dump_json() + "\n")

    def read(self) -> list[CallLog]:
        if not self.path.exists():
            return []
        rows = []
        with self.path.open() as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rows.append(CallLog.model_validate(json.loads(line)))
        return rows
