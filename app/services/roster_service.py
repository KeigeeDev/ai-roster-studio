"""Roster file open / close / recent-files management."""

from __future__ import annotations

from pathlib import Path

from app.models.roster_file import RosterFile
from app.utils.recent_files import RecentFilesStore


class RosterService:
    """Load roster binaries. Editing is intentionally unavailable."""

    def __init__(self, *, recent: RecentFilesStore | None = None) -> None:
        self._current: RosterFile | None = None
        self._secondary: RosterFile | None = None  # for diff (roster B)
        self.recent = recent or RecentFilesStore()

    @property
    def current(self) -> RosterFile | None:
        return self._current

    @property
    def secondary(self) -> RosterFile | None:
        return self._secondary

    def open(self, path: str | Path) -> RosterFile:
        roster = RosterFile.from_path(path, read_only=True)
        self._current = roster
        self.recent.add(roster.path)
        return roster

    def open_secondary(self, path: str | Path) -> RosterFile:
        roster = RosterFile.from_path(path, read_only=True)
        self._secondary = roster
        self.recent.add(roster.path)
        return roster

    def close(self) -> None:
        self._current = None

    def close_secondary(self) -> None:
        self._secondary = None
