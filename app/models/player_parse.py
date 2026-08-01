"""Player parse results — construct containers mapped to domain Player models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.entities import Player


class PlayerParseResult(BaseModel):
    """Outcome of a declarative player-table parse."""

    profile: str
    table_offset: int
    record_size: int
    record_count: int
    players: list[Player] = Field(default_factory=list)
    confidence: float = 1.0
    notes: str = ""

    @property
    def ok(self) -> bool:
        return bool(self.players)
