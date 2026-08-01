"""In-memory representation of an opened roster binary.

Editing APIs are stubbed for Phase 5; Phase 1 is read-only inspection.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from app.models.analysis import AnalysisReport
from app.models.annotations import Annotation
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

    # --- Future editing (Phase 5) — intentionally disabled -----------------

    def write_bytes(self, offset: int, value: bytes) -> None:
        """Reserved for Phase 5. Raises until the Roster Editor ships."""
        raise NotImplementedError(
            "Binary editing is disabled until Phase 5 (Roster Editor). "
            "Reverse engineer and parse first; writing lands in Phase 5."
        )
