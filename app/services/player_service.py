"""Player parsing orchestration — construct layout → domain Player list."""

from __future__ import annotations

from app.models.entities import Player
from app.models.player_parse import PlayerParseResult
from app.models.roster_file import RosterFile
from app.parser.player_parser import PlayerParser, UnknownLayoutError


def filter_players(players: list[Player], needle: str) -> list[Player]:
    """Filter players by name, index, or overall (case-insensitive substring)."""
    text = needle.strip().lower()
    if not text:
        return list(players)
    out: list[Player] = []
    for player in players:
        name = f"{player.first_name} {player.last_name}".strip().lower()
        index = "" if player.index is None else str(player.index)
        overall = ""
        if player.ratings is not None and player.ratings.overall is not None:
            overall = str(player.ratings.overall)
        haystack = " ".join(part for part in (name, index, overall) if part)
        if text in haystack:
            out.append(player)
    return out


class PlayerService:
    """Parse confirmed player tables for an opened roster (read-only)."""

    def __init__(self, parser: PlayerParser | None = None) -> None:
        self.parser = parser or PlayerParser()
        self._last: PlayerParseResult | None = None

    @property
    def last_result(self) -> PlayerParseResult | None:
        return self._last

    def parse(self, roster: RosterFile, *, profile: str | None = None) -> PlayerParseResult:
        result = self.parser.parse(roster.data, profile=profile)
        roster.players = result.players
        roster.player_parse = result
        self._last = result
        return result

    def try_parse(
        self, roster: RosterFile, *, profile: str | None = None
    ) -> PlayerParseResult | None:
        try:
            return self.parse(roster, profile=profile)
        except UnknownLayoutError:
            roster.players = []
            roster.player_parse = None
            self._last = None
            return None
