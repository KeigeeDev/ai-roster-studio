"""Reverse-engineering annotation store (bookmarks, labels, notes, guesses)."""

from __future__ import annotations

from pathlib import Path

from app.models.annotations import Annotation, Bookmark, FieldGuess, Label, Note


class AnnotationService:
    """In-memory annotation manager with JSON export/import."""

    def __init__(self) -> None:
        self._items: dict[str, Annotation] = {}

    def all(self) -> list[Annotation]:
        return sorted(self._items.values(), key=lambda a: a.offset)

    def clear(self) -> None:
        self._items.clear()

    def add(self, annotation: Annotation) -> Annotation:
        self._items[annotation.id] = annotation
        return annotation

    def remove(self, annotation_id: str) -> None:
        self._items.pop(annotation_id, None)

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

    def export_json(self, path: str | Path) -> None:
        import json

        payload = [a.model_dump(mode="json") for a in self.all()]
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def import_json(self, path: str | Path) -> int:
        import json

        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        count = 0
        for item in raw:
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
            self.add(cls.model_validate(item))
            count += 1
        return count
