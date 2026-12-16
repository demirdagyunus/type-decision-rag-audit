"""Disk cache of raw API responses, keyed by model and request body.

Re-running analysis or re-scoring never spends tokens twice. Repeatability and
consistency experiments bypass it with `enabled=False`.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

from jevbench.settings import Settings, get_settings


class ResponseCache:
    def __init__(self, namespace: str, settings: Settings | None = None, enabled: bool = True) -> None:
        self.settings = settings or get_settings()
        self.dir = self.settings.cache_dir / namespace
        self.enabled = enabled

    def _path(self, model: str, body: dict[str, Any], salt: str = "") -> Path:
        payload = json.dumps({"model": model, "body": body, "salt": salt}, sort_keys=True, ensure_ascii=False)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        return self.dir / model.replace("/", "__") / f"{digest}.json"

    def get(self, model: str, body: dict[str, Any], salt: str = "") -> dict[str, Any] | None:
        """`salt` changes the key without changing the request, so repeated identical
        calls (consistency runs) each hit the API instead of the cache."""
        if not self.enabled:
            return None
        path = self._path(model, body, salt)
        if not path.exists():
            return None
        return json.loads(path.read_text())

    def put(self, model: str, body: dict[str, Any], response: dict[str, Any], salt: str = "") -> None:
        if not self.enabled:
            return
        path = self._path(model, body, salt)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(response, ensure_ascii=False))
