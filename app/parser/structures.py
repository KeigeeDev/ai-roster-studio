"""Heuristic structure / table detector with confidence scores."""

from __future__ import annotations

from app.binary.scanner import most_common_block_sizes
from app.models.analysis import DetectedStructure


class StructureDetector:
    """Scan for repeated record sizes that may indicate tables/arrays."""

    def __init__(
        self,
        *,
        min_confidence: float = 0.4,
        max_structures: int = 32,
    ) -> None:
        self.min_confidence = min_confidence
        self.max_structures = max_structures

    def detect(self, data: bytes) -> list[DetectedStructure]:
        if not data:
            return []

        structures: list[DetectedStructure] = []
        block_stats = most_common_block_sizes(data)

        for idx, (size, count, confidence) in enumerate(block_stats):
            if confidence < self.min_confidence:
                continue
            # Prefer alignments that look table-like.
            alignment = size if size % 4 == 0 else 1
            length = size * count
            # Cap reported length to file size.
            length = min(length, len(data))
            record_count = length // size
            name = self._suggest_name(size, record_count, idx)
            structures.append(
                DetectedStructure(
                    name=name,
                    offset=0,
                    length=length,
                    record_size=size,
                    record_count=record_count,
                    confidence=confidence,
                    alignment=alignment,
                    notes="Heuristic repeated-block candidate; verify before trusting.",
                    features={
                        "scan_window_bytes": min(len(data), 256 * 1024),
                        "candidate_rank": idx,
                    },
                )
            )
            if len(structures) >= self.max_structures:
                break

        # Also probe interior regions that are less null-heavy for secondary tables.
        structures.extend(self._detect_interior_tables(data))
        structures.sort(key=lambda s: -s.confidence)
        return structures[: self.max_structures]

    def _detect_interior_tables(self, data: bytes) -> list[DetectedStructure]:
        """Look for mid-file windows with strong fixed-stride periodicity."""
        if len(data) < 8192:
            return []
        out: list[DetectedStructure] = []
        # Sample a few windows across the file.
        window = 16 * 1024
        step = max(window, len(data) // 8)
        for start in range(0, len(data) - window, step):
            chunk = data[start : start + window]
            for size, count, confidence in most_common_block_sizes(
                chunk, candidates=(16, 32, 48, 64, 128), min_repeats=16
            )[:3]:
                if confidence < 0.55:
                    continue
                out.append(
                    DetectedStructure(
                        name=f"RegionTable_{start:08X}_{size}",
                        offset=start,
                        length=size * count,
                        record_size=size,
                        record_count=count,
                        confidence=confidence * 0.95,
                        alignment=4 if size % 4 == 0 else 1,
                        notes="Interior window candidate.",
                        features={"window_start": start, "window_size": window},
                    )
                )
        return out

    @staticmethod
    def _suggest_name(record_size: int, count: int, rank: int) -> str:
        # Names are hypotheses only — never treat as confirmed ROS schema.
        if record_size in (32, 64, 128) and count >= 100:
            return f"PossiblePlayerTable_{record_size}x{count}"
        if record_size in (16, 24, 32) and 20 <= count <= 80:
            return f"PossibleTeamTable_{record_size}x{count}"
        return f"RepeatedBlock_{record_size}_r{rank}"
