"""Finding pack — portable collaborative RE findings bundle."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from app.models.annotations import (
    Annotation,
    AnnotationRelation,
    Bookmark,
    FieldGuess,
    Label,
    Note,
)
from app.models.patterns import BytePattern, FieldHint


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _new_id() -> str:
    return uuid4().hex


def _coerce_annotation(item: Annotation | dict[str, Any]) -> Annotation:
    if isinstance(item, Annotation):
        return item
    kind = item.get("kind")
    cls: type[Annotation]
    if kind == "bookmark":
        cls = Bookmark
    elif kind == "label":
        cls = Label
    elif kind == "note":
        cls = Note
    elif kind == "field_guess":
        cls = FieldGuess
    else:
        cls = Annotation
    return cls.model_validate(item)


class FindingPack(BaseModel):
    """Shareable pack of annotations, relations, and signature patterns."""

    schema_version: int = 1
    id: str = Field(default_factory=_new_id)
    name: str = "Untitled Finding Pack"
    author: str = ""
    description: str = ""
    created_at: datetime = Field(default_factory=_utcnow)
    target_sha256: str | None = None
    annotations: list[Annotation] = Field(default_factory=list)
    relations: list[AnnotationRelation] = Field(default_factory=list)
    patterns: list[BytePattern] = Field(default_factory=list)
    field_hints: list[FieldHint] = Field(default_factory=list)
    notes: str = ""

    @field_validator("annotations", mode="before")
    @classmethod
    def _validate_annotations(cls, value: Any) -> list[Annotation]:
        if not isinstance(value, list):
            raise TypeError("annotations must be a list")
        return [_coerce_annotation(item) for item in value]
