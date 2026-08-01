"""Reverse-engineering annotation store (bookmarks, labels, notes, guesses, relations)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.models.annotations import (
    Annotation,
    AnnotationRelation,
    Bookmark,
    FieldGuess,
    Label,
    Note,
    RelationKind,
)


def _annotation_from_dict(item: dict[str, Any]) -> Annotation:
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


class AnnotationService:
    """In-memory annotation manager with JSON export/import and relation graph."""

    def __init__(self) -> None:
        self._items: dict[str, Annotation] = {}
        self._relations: dict[str, AnnotationRelation] = {}

    def all(self) -> list[Annotation]:
        return sorted(self._items.values(), key=lambda a: a.offset)

    def get(self, annotation_id: str) -> Annotation | None:
        return self._items.get(annotation_id)

    def clear(self) -> None:
        self._items.clear()
        self._relations.clear()

    def add(self, annotation: Annotation) -> Annotation:
        self._items[annotation.id] = annotation
        return annotation

    def remove(self, annotation_id: str) -> None:
        self._items.pop(annotation_id, None)
        dead = [
            rid
            for rid, rel in self._relations.items()
            if rel.from_id == annotation_id or rel.to_id == annotation_id
        ]
        for rid in dead:
            self._relations.pop(rid, None)

    def bookmarks(self) -> list[Bookmark]:
        return [a for a in self.all() if isinstance(a, Bookmark)]

    def add_bookmark(self, offset: int, title: str, *, length: int = 1) -> Bookmark:
        bm = Bookmark(offset=offset, length=length, title=title)
        self.add(bm)
        return bm

    def add_label(self, offset: int, title: str, *, length: int = 1) -> Label:
        label = Label(offset=offset, length=length, title=title)
        self.add(label)
        return label

    def add_note(self, offset: int, body: str, *, title: str = "Note") -> Note:
        note = Note(offset=offset, title=title, body=body)
        self.add(note)
        return note

    def add_field_guess(
        self,
        offset: int,
        guessed_type: str,
        *,
        length: int = 4,
        confidence: float = 0.5,
        title: str = "",
    ) -> FieldGuess:
        guess = FieldGuess(
            offset=offset,
            length=length,
            guessed_type=guessed_type,
            confidence=confidence,
            title=title or f"{guessed_type}@{offset:#x}",
        )
        self.add(guess)
        return guess

    def set_parent(self, annotation_id: str, parent_id: str | None) -> Annotation:
        ann = self._items[annotation_id]
        if parent_id is not None:
            if parent_id not in self._items:
                raise KeyError(f"Unknown parent annotation: {parent_id}")
            if parent_id == annotation_id:
                raise ValueError("Annotation cannot be its own parent")
            # Prevent cycles.
            cursor: str | None = parent_id
            while cursor is not None:
                if cursor == annotation_id:
                    raise ValueError("Setting parent would create a cycle")
                parent = self._items.get(cursor)
                cursor = parent.parent_id if parent else None
        updated = ann.model_copy(update={"parent_id": parent_id})
        self._items[annotation_id] = updated
        return updated

    def children_of(self, parent_id: str | None) -> list[Annotation]:
        return [a for a in self.all() if a.parent_id == parent_id]

    def relations(self) -> list[AnnotationRelation]:
        return list(self._relations.values())

    def add_relation(
        self,
        from_id: str,
        to_id: str,
        kind: RelationKind | str = RelationKind.RELATED_TO,
        *,
        note: str = "",
    ) -> AnnotationRelation:
        if from_id not in self._items or to_id not in self._items:
            raise KeyError("Both endpoints must exist before linking")
        if from_id == to_id:
            raise ValueError("Cannot relate an annotation to itself")
        rel_kind = RelationKind(kind) if isinstance(kind, str) else kind
        rel = AnnotationRelation(from_id=from_id, to_id=to_id, kind=rel_kind, note=note)
        self._relations[rel.id] = rel
        return rel

    def remove_relation(self, relation_id: str) -> None:
        self._relations.pop(relation_id, None)

    def relations_for(self, annotation_id: str) -> list[AnnotationRelation]:
        return [
            r
            for r in self._relations.values()
            if r.from_id == annotation_id or r.to_id == annotation_id
        ]

    def relation_summary(self, annotation_id: str) -> str:
        rels = self.relations_for(annotation_id)
        if not rels:
            return ""
        parts = [f"{r.kind.value}:{r.to_id[:6]}" for r in rels if r.from_id == annotation_id]
        parts += [f"←{r.kind.value}:{r.from_id[:6]}" for r in rels if r.to_id == annotation_id]
        return ", ".join(parts)

    def export_payload(self) -> dict[str, Any]:
        return {
            "schema_version": 2,
            "annotations": [a.model_dump(mode="json") for a in self.all()],
            "relations": [r.model_dump(mode="json") for r in self.relations()],
        }

    def export_json(self, path: str | Path) -> None:
        import json

        Path(path).write_text(json.dumps(self.export_payload(), indent=2), encoding="utf-8")

    def import_payload(self, raw: list[Any] | dict[str, Any]) -> int:
        """Import annotations (+ optional relations). Returns annotation count added."""
        if isinstance(raw, list):
            annotations_raw = raw
            relations_raw: list[dict[str, Any]] = []
        else:
            annotations_raw = list(raw.get("annotations") or [])
            relations_raw = list(raw.get("relations") or [])

        count = 0
        for item in annotations_raw:
            self.add(_annotation_from_dict(item))
            count += 1
        for item in relations_raw:
            rel = AnnotationRelation.model_validate(item)
            if rel.from_id in self._items and rel.to_id in self._items:
                self._relations[rel.id] = rel
        return count

    def import_json(self, path: str | Path) -> int:
        import json

        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return self.import_payload(raw)
