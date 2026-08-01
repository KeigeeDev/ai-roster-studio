"""Load pattern sets and scan roster bytes for signature matches."""

from __future__ import annotations

from pathlib import Path

from app.models.patterns import BytePattern, FieldHint, PatternSet
from app.parser.patterns import builtin_patterns_path, load_pattern_set
from app.parser.signatures import SignatureMatch, SignatureScanner
from app.services.annotation_service import AnnotationService


class SignatureService:
    """Orchestrates pattern loading, scanning, and optional field-hint application."""

    def __init__(self, scanner: SignatureScanner | None = None) -> None:
        self.scanner = scanner or SignatureScanner()
        self._pattern_set: PatternSet = PatternSet(id="empty", name="Empty")
        self._last_matches: list[SignatureMatch] = []
        self.load_builtin()

    @property
    def pattern_set(self) -> PatternSet:
        return self._pattern_set

    @property
    def patterns(self) -> list[BytePattern]:
        return list(self._pattern_set.patterns)

    @property
    def field_hints(self) -> list[FieldHint]:
        return list(self._pattern_set.field_hints)

    @property
    def last_matches(self) -> list[SignatureMatch]:
        return list(self._last_matches)

    def load_builtin(self) -> PatternSet:
        path = builtin_patterns_path()
        if path.exists():
            self._pattern_set = load_pattern_set(path)
        else:
            self._pattern_set = PatternSet(id="builtin_missing", name="Builtin (missing)")
        return self._pattern_set

    def load_pattern_set(self, path: str | Path) -> PatternSet:
        self._pattern_set = load_pattern_set(path)
        return self._pattern_set

    def set_pattern_set(self, pattern_set: PatternSet) -> None:
        self._pattern_set = pattern_set

    def merge_patterns(
        self,
        patterns: list[BytePattern],
        field_hints: list[FieldHint] | None = None,
    ) -> None:
        """Merge patterns/hints into the current set (by id, last wins)."""
        by_id = {p.id: p for p in self._pattern_set.patterns}
        for p in patterns:
            by_id[p.id] = p
        hints = list(self._pattern_set.field_hints)
        if field_hints:

            def hint_key(h: FieldHint) -> tuple[str, int, str]:
                return (h.pattern_id, h.offset, h.name)

            existing = {hint_key(h): h for h in hints}
            for h in field_hints:
                existing[hint_key(h)] = h
            hints = list(existing.values())
        self._pattern_set = self._pattern_set.model_copy(
            update={"patterns": list(by_id.values()), "field_hints": hints}
        )

    def scan(self, data: bytes) -> list[SignatureMatch]:
        self._last_matches = self.scanner.scan(data, self.patterns)
        return self.last_matches

    def apply_hints_as_guesses(
        self,
        annotation_service: AnnotationService,
        matches: list[SignatureMatch] | None = None,
    ) -> int:
        """Create FieldGuess annotations from field hints relative to matches."""
        matches = matches if matches is not None else self._last_matches
        if not matches or not self.field_hints:
            return 0

        hints_by_pattern: dict[str, list[FieldHint]] = {}
        for hint in self.field_hints:
            hints_by_pattern.setdefault(hint.pattern_id, []).append(hint)

        created = 0
        for match in matches:
            for hint in hints_by_pattern.get(match.pattern_id, []):
                offset = match.offset + hint.offset
                annotation_service.add_field_guess(
                    offset,
                    hint.guessed_type,
                    length=hint.length,
                    confidence=hint.confidence * match.confidence,
                    title=hint.name or f"{hint.guessed_type}@{offset:#x}",
                )
                created += 1
        return created
