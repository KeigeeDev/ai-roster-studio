"""Player record encoding helpers for confirmed layouts (Phase 5).

Mirrors ``PlayerParser`` field mapping so edits round-trip through construct.
"""

from __future__ import annotations

import struct

from app.models.edits import EditError, EditErrorCode, PlayerFieldEdit
from app.models.entities import Player
from app.parser import construct_defs as defs
from app.parser.layouts.synthetic_v1 import (
    REC_HEIGHT_FT,
    REC_NAME,
    REC_NAME_SIZE,
    REC_OVERALL,
    SYNTHETIC_V1_PROFILE,
)


def encode_name_field(name: str) -> bytes:
    """Pad/truncate an ASCII name into a synthetic_v1 name slot."""
    try:
        raw = name.encode("ascii")
    except UnicodeEncodeError as exc:
        raise EditError(EditErrorCode.VALIDATION, "name must be ASCII") from exc
    if len(raw) > REC_NAME_SIZE - 1:
        raise EditError(
            EditErrorCode.VALIDATION,
            f"name must be at most {REC_NAME_SIZE - 1} ASCII bytes",
        )
    return raw.ljust(REC_NAME_SIZE, b"\x00")


def build_player_field_patches(
    player: Player,
    edit: PlayerFieldEdit,
    *,
    profile: str,
) -> list[tuple[int, bytes, str]]:
    """Return ``(absolute_offset, new_bytes, note)`` patches for a player edit.

    Does not read the roster — callers supply the current ``Player`` with
    ``raw_offset`` / ``raw_length`` from a confirmed parse.
    """
    if profile != SYNTHETIC_V1_PROFILE:
        raise EditError(
            EditErrorCode.NO_LAYOUT,
            f"Editing profile {profile!r} is not supported yet",
        )
    if player.raw_offset is None or player.raw_length is None:
        raise EditError(EditErrorCode.NO_PLAYER, "Player is missing raw_offset/raw_length")
    if player.raw_length != defs.PlayerRecord.sizeof():
        raise EditError(
            EditErrorCode.VALIDATION,
            f"Unexpected record length {player.raw_length}",
        )

    base = player.raw_offset
    patches: list[tuple[int, bytes, str]] = []

    if edit.name is not None:
        patches.append((base + REC_NAME, encode_name_field(edit.name), "player.name"))

    if edit.overall is not None:
        patches.append(
            (base + REC_OVERALL, struct.pack("<H", edit.overall), "player.overall")
        )

    if edit.height_inches is not None:
        height_ft = float(edit.height_inches) / 12.0
        patches.append(
            (base + REC_HEIGHT_FT, struct.pack("<f", height_ft), "player.height_ft")
        )

    if not patches:
        raise EditError(EditErrorCode.VALIDATION, "No player fields to edit")
    return patches


__all__ = [
    "build_player_field_patches",
    "encode_name_field",
]
