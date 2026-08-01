"""Byte pattern language models for signature scanning (hypotheses, not confirmed schema)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class BytePattern(BaseModel):
    """Hex pattern with optional nibble/byte wildcards (`?` / `??`)."""

    id: str
    name: str = ""
    hex: str
    alignment: int = Field(default=1, ge=1)
    tags: list[str] = Field(default_factory=list)
    description: str = ""
    min_matches: int = Field(default=1, ge=0)
    max_matches: int | None = None


class FieldHint(BaseModel):
    """Typed field guess relative to a signature match start."""

    pattern_id: str
    offset: int = 0
    length: int = 4
    guessed_type: str = "u32"
    name: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    endianness: str = "little"


class PatternSet(BaseModel):
    """Named collection of byte patterns and relative field hints."""

    schema_version: int = 1
    id: str = "unnamed"
    name: str = ""
    description: str = ""
    author: str = ""
    patterns: list[BytePattern] = Field(default_factory=list)
    field_hints: list[FieldHint] = Field(default_factory=list)
