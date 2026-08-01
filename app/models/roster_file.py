"""In-memory representation of an opened roster binary.

Phase 5 enables safe byte writes when ``read_only`` is False. Prefer
``EditService`` for transactional patches, undo, backups, and validation.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from app.models.analysis import AnalysisReport
from app.models.annotations import Annotation
from app.models.edits import EditError, EditErrorCode
from app.models.entities import Player
from app.models.player_parse import PlayerParseResult


class RosterFile(BaseModel):
    """Loaded ROS file with raw bytes and optional analysis / annotations."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    path: str
    data: bytes
    analysis: AnalysisReport | None = None
    annotations: list[Annotation] = Field(default_factory=list)
    players: list[Player] = Field(default_factory=list)
    player_parse: PlayerParseResult | None = None
    read_only: bool = True
    _dirty: bool = PrivateAttr(default=False)

    @classmethod
    def from_path(cls, path: str | Path, *, read_only: bool = True) -> RosterFile:
        p = Path(path)
        data = p.read_bytes()
        return cls(path=str(p.resolve()), data=data, read_only=read_only)

    @property
    def size(self) -> int:
        return len(self.data)

    @property
    def name(self) -> str:
        return Path(self.path).name

    @property
    def dirty(self) -> bool:
        return self._dirty

    def mark_clean(self) -> None:
        self._dirty = False

    def enable_editing(self) -> None:
        """Allow ``write_bytes`` on this in-memory image."""
        self.read_only = False

    def lock_editing(self) -> None:
        """Re-enable read-only mode (in-memory edits remain until discarded)."""
        self.read_only = True

    def slice(self, offset: int, length: int) -> bytes:
        if offset < 0 or length < 0 or offset + length > len(self.data):
            raise ValueError(f"slice out of range: offset={offset} length={length}")
        return self.data[offset : offset + length]

    def u8(self, offset: int) -> int:
        return self.data[offset]

    def u16(self, offset: int, *, little: bool = True) -> int:
        return int.from_bytes(self.slice(offset, 2), "little" if little else "big")

    def u32(self, offset: int, *, little: bool = True) -> int:
        return int.from_bytes(self.slice(offset, 4), "little" if little else "big")

    def i32(self, offset: int, *, little: bool = True) -> int:
        return int.from_bytes(
            self.slice(offset, 4), "little" if little else "big", signed=True
        )

    def f32(self, offset: int, *, little: bool = True) -> float:
        import struct

        fmt = "<f" if little else ">f"
        return float(struct.unpack(fmt, self.slice(offset, 4))[0])

    # --- Phase 5 editing ---------------------------------------------------

    def write_bytes(self, offset: int, value: bytes) -> bytes:
        """Replace ``len(value)`` bytes at ``offset``. Returns previous bytes.

        Raises ``EditError`` when the file is read-only or the range is invalid.
        Length of the roster image is preserved (no insert/delete).
        """
        if self.read_only:
            raise EditError(
                EditErrorCode.READ_ONLY,
                "Roster is read-only. Enable editing before writing bytes.",
            )
        if not value:
            raise EditError(EditErrorCode.VALIDATION, "write_bytes requires non-empty value")
        end = offset + len(value)
        if offset < 0 or end > len(self.data):
            raise EditError(
                EditErrorCode.OUT_OF_RANGE,
                f"write out of range: offset={offset} length={len(value)} size={len(self.data)}",
            )
        previous = self.data[offset:end]
        buf = bytearray(self.data)
        buf[offset:end] = value
        self.data = bytes(buf)
        self._dirty = True
        return previous
