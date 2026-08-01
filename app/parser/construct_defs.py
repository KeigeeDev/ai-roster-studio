"""Construct-based struct definitions for confirmed layouts (Phase 3+).

Synthetic ROS v1 is the first confirmed profile (fixture / regression corpus).
Real NBA 2K14 layouts replace or extend these only after docs/known_offsets.md
lists validated evidence.
"""

from __future__ import annotations

import construct as c

from app.parser.layouts.synthetic_v1 import (
    PLAYER_COUNT,
    PLAYER_RECORD_SIZE,
    REC_NAME_SIZE,
    REC_TAIL_SIZE,
)

# --- Synthetic v1 -----------------------------------------------------------

PlayerRecord = c.Struct(
    "index" / c.Int32ul,
    "overall" / c.Int16ul,
    "unk_06" / c.Int16ul,
    "name" / c.PaddedString(REC_NAME_SIZE, "ascii"),
    "height_ft" / c.Float32l,
    "tail" / c.Bytes(REC_TAIL_SIZE),
)

assert PlayerRecord.sizeof() == PLAYER_RECORD_SIZE

PlayerTable = c.Struct(
    "records" / c.Array(PLAYER_COUNT, PlayerRecord),
)

SyntheticHeader = c.Struct(
    "magic" / c.Bytes(4),
    "version" / c.Int32ul,
    "pad_08" / c.Bytes(8),
    "marker_2k14" / c.Bytes(4),
    "pad_14" / c.Bytes(12),
    "marker_roster" / c.PaddedString(16, "ascii"),
    "rest" / c.Bytes(208),
)

assert SyntheticHeader.sizeof() == 256

PLACEHOLDER = False

__all__ = [
    "PLACEHOLDER",
    "PlayerRecord",
    "PlayerTable",
    "SyntheticHeader",
]
