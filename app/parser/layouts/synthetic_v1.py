"""Synthetic ROS v1 layout — confirmed against scripts/generate_fixtures.py.

This is the Phase 3 regression schema. Absolute offsets are derived from the
fixture builder so tests and the declarative parser cannot drift apart.
"""

from __future__ import annotations

from dataclasses import dataclass

SYNTHETIC_V1_PROFILE = "synthetic_v1"

HEADER_SIZE = 256
NULL_PAD_SIZE = 128
INT_COUNT = 256
FLOAT_COUNT = 128
FLOAT_PAD_SIZE = 16
NAME_SLOT_SIZE = 32
NAME_ENTRIES = (
    b"LeBron James\x00",
    b"Stephen Curry\x00",
    b"Kevin Durant\x00",
    b"Lakers\x00",
    b"Warriors\x00",
    b"PLAYER_TABLE\x00",
    b"TEAM_TABLE\x00",
)
UTF16_MARKER = "Cyberface"
PLAYER_RECORD_SIZE = 64
PLAYER_COUNT = 120
VERSION_DWORD = 0x00020014
MAGIC = b"ROS\x00"
MARKER_2K14 = b"2K14"
MARKER_ROSTER = b"NBA2K14_ROSTER\x00"
POINTER_VALUES = (16, 256, 400, 512)
TRAILER_SIZE = 512

# PlayerRecord field offsets (relative to record start)
REC_INDEX = 0
REC_OVERALL = 4
REC_UNK_06 = 6
REC_NAME = 8
REC_NAME_SIZE = 32
REC_HEIGHT_FT = 40
REC_TAIL = 44
REC_TAIL_SIZE = 20


@dataclass(frozen=True, slots=True)
class SyntheticV1Layout:
    """Absolute offsets for one synthetic_v1 roster image."""

    profile: str = SYNTHETIC_V1_PROFILE
    magic_offset: int = 0
    version_offset: int = 4
    marker_2k14_offset: int = 16
    marker_roster_offset: int = 32
    header_size: int = HEADER_SIZE
    null_offset: int = HEADER_SIZE
    null_size: int = NULL_PAD_SIZE
    ints_offset: int = HEADER_SIZE + NULL_PAD_SIZE
    ints_size: int = INT_COUNT * 4
    floats_offset: int = HEADER_SIZE + NULL_PAD_SIZE + INT_COUNT * 4
    floats_size: int = FLOAT_COUNT * 4
    float_pad_offset: int = HEADER_SIZE + NULL_PAD_SIZE + INT_COUNT * 4 + FLOAT_COUNT * 4
    float_pad_size: int = FLOAT_PAD_SIZE
    names_offset: int = (
        HEADER_SIZE
        + NULL_PAD_SIZE
        + INT_COUNT * 4
        + FLOAT_COUNT * 4
        + FLOAT_PAD_SIZE
    )
    names_size: int = len(NAME_ENTRIES) * NAME_SLOT_SIZE
    utf16_offset: int = (
        HEADER_SIZE
        + NULL_PAD_SIZE
        + INT_COUNT * 4
        + FLOAT_COUNT * 4
        + FLOAT_PAD_SIZE
        + len(NAME_ENTRIES) * NAME_SLOT_SIZE
    )
    utf16_size: int = len(UTF16_MARKER.encode("utf-16-le")) + 2
    player_table_offset: int = (
        HEADER_SIZE
        + NULL_PAD_SIZE
        + INT_COUNT * 4
        + FLOAT_COUNT * 4
        + FLOAT_PAD_SIZE
        + len(NAME_ENTRIES) * NAME_SLOT_SIZE
        + len(UTF16_MARKER.encode("utf-16-le"))
        + 2
    )
    player_record_size: int = PLAYER_RECORD_SIZE
    player_count: int = PLAYER_COUNT
    player_table_size: int = PLAYER_RECORD_SIZE * PLAYER_COUNT
    pointers_offset: int = 0  # filled in __post_init__ via factory
    trailer_offset: int = 0
    trailer_size: int = TRAILER_SIZE
    version_dword: int = VERSION_DWORD
    total_size: int = 0


def synthetic_v1_layout() -> SyntheticV1Layout:
    """Return the canonical synthetic_v1 layout with derived absolute offsets."""
    base = SyntheticV1Layout()
    pointers = base.player_table_offset + base.player_table_size
    trailer = pointers + 16
    total = trailer + TRAILER_SIZE
    return SyntheticV1Layout(
        pointers_offset=pointers,
        trailer_offset=trailer,
        total_size=total,
    )


def matches_synthetic_v1(data: bytes) -> bool:
    """True when bytes look like a synthetic_v1 fixture roster."""
    layout = synthetic_v1_layout()
    if len(data) < layout.total_size:
        return False
    if data[0:4] != MAGIC:
        return False
    if int.from_bytes(data[4:8], "little") != VERSION_DWORD:
        return False
    roster_slice = data[layout.marker_roster_offset : layout.marker_roster_offset + 16]
    if not roster_slice.startswith(b"NBA2K14_ROSTER"):
        return False
    names = data[layout.names_offset : layout.names_offset + layout.names_size]
    return b"PLAYER_TABLE" in names
