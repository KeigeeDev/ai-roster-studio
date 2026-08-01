"""Recent files persistence (JSON in user config dir)."""

from __future__ import annotations

import json
from pathlib import Path


class RecentFilesStore:
    def __init__(self, path: Path | None = None, *, limit: int = 20) -> None:
        self.limit = limit
        if path is None:
            root = Path.home() / ".config" / "nba2k14-roster-studio"
            root.mkdir(parents=True, exist_ok=True)
            path = root / "recent_files.json"
        self.path = path
        self._items: list[str] = []
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self._items = [str(x) for x in data][: self.limit]
            except (OSError, json.JSONDecodeError):
                self._items = []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._items, indent=2), encoding="utf-8")

    def add(self, path: str) -> None:
        path = str(Path(path).resolve())
        self._items = [path] + [p for p in self._items if p != path]
        self._items = self._items[: self.limit]
        self._save()

    def list(self) -> list[str]:
        return list(self._items)
