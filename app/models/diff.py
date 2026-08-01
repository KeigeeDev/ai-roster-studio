"""Byte-level diff models for comparing two roster files."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class DiffKind(StrEnum):
    EQUAL = "equal"
    CHANGED = "changed"
    ADDED = "added"
    REMOVED = "removed"


class ByteDiff(BaseModel):
    """Single-byte (or aligned) difference at an offset."""

    offset: int
    kind: DiffKind
    a_value: int | None = None
    b_value: int | None = None


class DiffHunk(BaseModel):
    """Contiguous run of differences."""

    offset: int
    length: int
    kind: DiffKind
    a_bytes: bytes = b""
    b_bytes: bytes = b""


class DiffReport(BaseModel):
    """Result of comparing roster A vs roster B."""

    path_a: str
    path_b: str
    size_a: int
    size_b: int
    identical: bool = False
    changed_bytes: int = 0
    added_bytes: int = 0
    removed_bytes: int = 0
    hunks: list[DiffHunk] = Field(default_factory=list)
    sample_diffs: list[ByteDiff] = Field(default_factory=list)
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
