"""Declarative player-table parser (Phase 3).

Maps confirmed construct layouts into Pydantic ``Player`` models. Encoding /
patching of confirmed fields lives in ``player_encoder`` + ``EditService`` (Phase 5).
"""

from __future__ import annotations

from typing import Any

from app.models.entities import Player, Ratings
from app.models.player_parse import PlayerParseResult
from app.parser import construct_defs as defs
from app.parser.layouts.synthetic_v1 import (
    SYNTHETIC_V1_PROFILE,
    matches_synthetic_v1,
    synthetic_v1_layout,
)


class UnknownLayoutError(ValueError):
    """Raised when no confirmed player-table profile matches the bytes."""


class PlayerParser:
    """Parse player records from roster bytes using confirmed layouts."""

    def detect_profile(self, data: bytes) -> str | None:
        if matches_synthetic_v1(data):
            return SYNTHETIC_V1_PROFILE
        return None

    def parse(self, data: bytes, *, profile: str | None = None) -> PlayerParseResult:
        """Parse players using ``profile`` or auto-detection."""
        resolved = profile or self.detect_profile(data)
        if resolved == SYNTHETIC_V1_PROFILE:
            return self._parse_synthetic_v1(data)
        raise UnknownLayoutError(
            "No confirmed player layout matched this roster. "
            "Phase 3 currently supports synthetic_v1 fixtures; "
            "real-game offsets require docs/known_offsets.md evidence."
        )

    def parse_synthetic_v1(self, data: bytes) -> PlayerParseResult:
        return self._parse_synthetic_v1(data)

    def _parse_synthetic_v1(self, data: bytes) -> PlayerParseResult:
        layout = synthetic_v1_layout()
        if not matches_synthetic_v1(data):
            raise UnknownLayoutError("Bytes do not match synthetic_v1 markers/size.")

        header = defs.SyntheticHeader.parse(data[: layout.header_size])
        if header.magic != b"ROS\x00":
            raise UnknownLayoutError("synthetic_v1 magic mismatch")
        if int(header.version) != layout.version_dword:
            raise UnknownLayoutError("synthetic_v1 version mismatch")

        start = layout.player_table_offset
        end = start + layout.player_table_size
        table = defs.PlayerTable.parse(data[start:end])
        players = [
            self._record_to_player(rec, raw_offset=start + i * layout.player_record_size)
            for i, rec in enumerate(table.records)
        ]
        return PlayerParseResult(
            profile=SYNTHETIC_V1_PROFILE,
            table_offset=start,
            record_size=layout.player_record_size,
            record_count=len(players),
            players=players,
            confidence=1.0,
            notes="Confirmed synthetic_v1 regression layout",
        )

    @staticmethod
    def _record_to_player(rec: Any, *, raw_offset: int) -> Player:
        name = str(getattr(rec, "name", "") or "").split("\x00", 1)[0].strip()
        height_ft = float(getattr(rec, "height_ft", 0.0) or 0.0)
        overall = int(getattr(rec, "overall", 0) or 0)
        index = int(getattr(rec, "index", 0) or 0)
        unk_06 = int(getattr(rec, "unk_06", 0) or 0)
        height_inches = int(round(height_ft * 12.0)) if height_ft > 0 else None
        return Player(
            index=index,
            last_name=name,
            ratings=Ratings(overall=overall),
            height=height_inches,
            raw_offset=raw_offset,
            raw_length=defs.PlayerRecord.sizeof(),
            meta={
                "layout": SYNTHETIC_V1_PROFILE,
                "height_ft": height_ft,
                "unk_06": unk_06,
            },
        )
