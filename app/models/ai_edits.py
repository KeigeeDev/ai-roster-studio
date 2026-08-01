"""AI-proposed edit operations (Phase 6).

Proposals are never applied automatically — ``AIEditService.apply`` requires an
explicit ``human_approved=True`` argument from the UI after review.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


class AIEditOpKind(StrEnum):
    SET_PLAYER_FIELD = "set_player_field"
    REPLACE_BYTES = "replace_bytes"


class AIEditProposalStatus(StrEnum):
    PENDING = "pending"
    REJECTED = "rejected"
    APPLIED = "applied"


class AIEditOp(BaseModel):
    """One structured edit op proposed by an AI provider (or offline stub)."""

    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    op: AIEditOpKind
    rationale: str = ""
    # set_player_field
    player_index: int | None = None
    field: str | None = None  # name | overall | height_inches
    value: str | int | float | None = None
    # replace_bytes (equal-length hex)
    offset: int | None = None
    old_hex: str | None = None
    new_hex: str | None = None

    @field_validator("field")
    @classmethod
    def _field_ok(cls, value: str | None) -> str | None:
        if value is None:
            return None
        allowed = {"name", "overall", "height_inches"}
        if value not in allowed:
            raise ValueError(f"field must be one of {sorted(allowed)}")
        return value

    @model_validator(mode="after")
    def _shape_ok(self) -> AIEditOp:
        if self.op == AIEditOpKind.SET_PLAYER_FIELD and (
            self.player_index is None or self.field is None or self.value is None
        ):
            raise ValueError("set_player_field requires player_index, field, and value")
        if self.op == AIEditOpKind.REPLACE_BYTES and (
            self.offset is None or not self.old_hex or not self.new_hex
        ):
            raise ValueError("replace_bytes requires offset, old_hex, and new_hex")
        return self


class AIEditProposal(BaseModel):
    """Validated bundle of AI edit ops awaiting human approval."""

    proposal_id: str = Field(default_factory=lambda: uuid4().hex[:16])
    provider: str
    summary: str = ""
    confidence: float = 0.0
    ops: list[AIEditOp] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    prompt: str = ""
    status: AIEditProposalStatus = AIEditProposalStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    raw_data: dict[str, object] = Field(default_factory=dict)

    @field_validator("confidence")
    @classmethod
    def _conf_ok(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("confidence must be in 0..1")
        return value

    @property
    def empty(self) -> bool:
        return not self.ops


class AIEditError(ValueError):
    """Raised when an AI edit proposal cannot be parsed, validated, or applied."""


__all__ = [
    "AIEditError",
    "AIEditOp",
    "AIEditOpKind",
    "AIEditProposal",
    "AIEditProposalStatus",
]
