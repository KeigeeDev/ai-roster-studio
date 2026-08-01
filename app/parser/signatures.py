"""Signature scanner — find byte-pattern matches in roster binaries."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.patterns import BytePattern
from app.parser.patterns import CompiledPattern, compile_pattern


class SignatureMatch(BaseModel):
    pattern_id: str
    pattern_name: str = ""
    offset: int
    length: int
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list)


class SignatureScanner:
    """Scan binary data for compiled byte patterns with optional alignment."""

    def scan(
        self,
        data: bytes,
        patterns: list[BytePattern],
        *,
        max_matches_per_pattern: int = 256,
    ) -> list[SignatureMatch]:
        if not data or not patterns:
            return []

        matches: list[SignatureMatch] = []
        for pattern in patterns:
            compiled = compile_pattern(pattern)
            found = self._find_all(
                data,
                compiled,
                max_matches=pattern.max_matches or max_matches_per_pattern,
            )
            if len(found) < pattern.min_matches:
                continue
            # Slightly down-rank very frequent hits.
            conf = 1.0 if len(found) <= 4 else max(0.55, 1.0 - 0.05 * (len(found) - 4))
            for offset in found:
                matches.append(
                    SignatureMatch(
                        pattern_id=pattern.id,
                        pattern_name=pattern.name or pattern.id,
                        offset=offset,
                        length=compiled.length,
                        confidence=conf,
                        tags=list(pattern.tags),
                    )
                )
        matches.sort(key=lambda m: (m.offset, -m.confidence))
        return matches

    @staticmethod
    def _find_all(
        data: bytes,
        compiled: CompiledPattern,
        *,
        max_matches: int,
    ) -> list[int]:
        needle = compiled.needle
        mask = compiled.mask
        length = len(needle)
        if length == 0 or length > len(data):
            return []

        alignment = max(1, compiled.pattern.alignment)
        hits: list[int] = []
        # Fast path: no wildcards → use bytes.find
        if all(b == 0xFF for b in mask):
            start = 0
            while start <= len(data) - length and len(hits) < max_matches:
                idx = data.find(needle, start)
                if idx < 0:
                    break
                if idx % alignment == 0:
                    hits.append(idx)
                start = idx + alignment
            return hits

        for offset in range(0, len(data) - length + 1, alignment):
            window = data[offset : offset + length]
            if all((window[i] & mask[i]) == (needle[i] & mask[i]) for i in range(length)):
                hits.append(offset)
                if len(hits) >= max_matches:
                    break
        return hits
