"""Transactional edit models for Phase 5 Roster Editor."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator, model_validator


class EditErrorCode(StrEnum):
    READ_ONLY = "read_only"
    OUT_OF_RANGE = "out_of_range"
    VALIDATION = "validation"
    NO_LAYOUT = "no_layout"
    NO_PLAYER = "no_player"
    NOTHING_TO_UNDO = "nothing_to_undo"
    NOTHING_TO_REDO = "nothing_to_redo"
    NO_ACTIVE_TRANSACTION = "no_active_transaction"
    ACTIVE_TRANSACTION = "active_transaction"


class EditError(ValueError):
    """Raised when an edit is rejected (validation, bounds, or state)."""

    def __init__(self, code: EditErrorCode, message: str) -> None:
        self.code = code
        super().__init__(message)


class BytePatch(BaseModel):
    """One contiguous byte replacement (old ↔ new must be equal length)."""

    offset: int
    old_bytes: bytes
    new_bytes: bytes
    note: str = ""

    @field_validator("offset")
    @classmethod
    def _offset_non_negative(cls, value: int) -> int:
        if value < 0:
            raise ValueError("offset must be >= 0")
        return value

    @model_validator(mode="after")
    def _same_length(self) -> BytePatch:
        if len(self.old_bytes) != len(self.new_bytes):
            raise ValueError("old_bytes and new_bytes must have equal length")
        return self

    @property
    def length(self) -> int:
        return len(self.new_bytes)

    def inverse(self) -> BytePatch:
        return BytePatch(
            offset=self.offset,
            old_bytes=self.new_bytes,
            new_bytes=self.old_bytes,
            note=f"undo:{self.note}" if self.note else "undo",
        )


class EditTransaction(BaseModel):
    """A committed group of byte patches (one undo step)."""

    patches: list[BytePatch] = Field(default_factory=list)
    description: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def empty(self) -> bool:
        return not self.patches

    def inverse(self) -> EditTransaction:
        return EditTransaction(
            patches=[p.inverse() for p in reversed(self.patches)],
            description=f"undo:{self.description}" if self.description else "undo",
        )


class PlayerFieldEdit(BaseModel):
    """Validated player field mutation for confirmed layouts."""

    player_index: int
    name: str | None = None
    overall: int | None = None
    height_inches: int | None = None

    @field_validator("player_index")
    @classmethod
    def _index_ok(cls, value: int) -> int:
        if value < 0:
            raise ValueError("player_index must be >= 0")
        return value

    @field_validator("overall")
    @classmethod
    def _overall_ok(cls, value: int | None) -> int | None:
        if value is None:
            return None
        if not 0 <= value <= 99:
            raise ValueError("overall must be in 0..99")
        return value

    @field_validator("height_inches")
    @classmethod
    def _height_ok(cls, value: int | None) -> int | None:
        if value is None:
            return None
        if not 48 <= value <= 96:
            raise ValueError("height_inches must be in 48..96 (4'0\"..8'0\")")
        return value

    @field_validator("name")
    @classmethod
    def _name_ok(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        if not text:
            raise ValueError("name must not be empty")
        try:
            encoded = text.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError("name must be ASCII") from exc
        if len(encoded) > 31:
            raise ValueError("name must be at most 31 ASCII bytes")
        return text


__all__ = [
    "BytePatch",
    "EditError",
    "EditErrorCode",
    "EditTransaction",
    "PlayerFieldEdit",
]
