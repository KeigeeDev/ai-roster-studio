"""Reverse-engineering annotations: bookmarks, labels, notes, field guesses."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _new_id() -> str:
    return uuid4().hex


class AnnotationKind(StrEnum):
    BOOKMARK = "bookmark"
    LABEL = "label"
    NOTE = "note"
    FIELD_GUESS = "field_guess"


class Annotation(BaseModel):
    """Base annotation attached to an offset range in a roster file."""

    id: str = Field(default_factory=_new_id)
    kind: AnnotationKind
    offset: int
    length: int = 1
    title: str = ""
    body: str = ""
    color: str = "#4FC3F7"
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    tags: list[str] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)


class Bookmark(Annotation):
    """Named jump target."""

    kind: AnnotationKind = AnnotationKind.BOOKMARK


class Label(Annotation):
    """Short structural label for a region (e.g. 'player_table')."""

    kind: AnnotationKind = AnnotationKind.LABEL


class Note(Annotation):
    """Free-form reverse-engineering note."""

    kind: AnnotationKind = AnnotationKind.NOTE


class FieldGuess(Annotation):
    """Hypothesized field type / meaning at an offset."""

    kind: AnnotationKind = AnnotationKind.FIELD_GUESS
    guessed_type: str = "unknown"  # u8, u16, u32, i32, f32, string, pointer, ...
    endianness: str = "little"
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
