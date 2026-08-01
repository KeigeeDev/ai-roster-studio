"""Top-level roster binary analyzer — produces AnalysisReport."""

from __future__ import annotations

from pathlib import Path

from app.binary.entropy import entropy
from app.binary.regions import find_null_runs, looks_like_float32_region, looks_like_int_region
from app.binary.scanner import magic_bytes, probe_endianness, sha256_bytes
from app.models.analysis import (
    AnalysisReport,
    Endianness,
    FileInfo,
    NullRegion,
    NumericRegion,
    PointerCandidate,
    RegionKind,
    UnknownRegion,
)
from app.parser.strings import StringExtractor
from app.parser.structures import StructureDetector


class RosterAnalyzer:
    """Orchestrates scanners to build a full analysis report.

    This class has no UI dependencies and is safe to reuse from CLI, tests, AI.
    """

    def __init__(
        self,
        *,
        string_extractor: StringExtractor | None = None,
        structure_detector: StructureDetector | None = None,
    ) -> None:
        self.strings = string_extractor or StringExtractor()
        self.structures = structure_detector or StructureDetector()

    def analyze(self, data: bytes, *, path: str = "<memory>") -> AnalysisReport:
        p = Path(path)
        endian = probe_endianness(data)
        little = endian != Endianness.BIG
        magic = magic_bytes(data)

        file_info = FileInfo(
            path=str(p),
            size=len(data),
            sha256=sha256_bytes(data),
            magic_bytes=magic,
            magic_hex=magic.hex(" "),
            possible_version=self._guess_version(data, magic),
            endianness=endian,
            extension=p.suffix.lower().lstrip(".") or "ros",
        )

        null_regions = [
            NullRegion(offset=offset, length=length)
            for offset, length in find_null_runs(data, min_length=32)
        ]
        numeric_regions = self._scan_numeric(data, little=little)
        pointers = self._scan_pointers(data, little=little)
        strings = self.strings.extract(data)
        structures = self.structures.detect(data)
        unknown = self._unknown_regions(data, null_regions, numeric_regions)

        stats = {
            "entropy": round(entropy(data[: min(len(data), 65536)]), 4),
            "null_region_count": len(null_regions),
            "null_bytes": sum(r.length for r in null_regions),
            "string_count": len(strings),
            "structure_count": len(structures),
            "pointer_candidates": len(pointers),
            "numeric_regions": len(numeric_regions),
            "zero_ratio": round(data.count(0) / len(data), 4) if data else 0.0,
        }

        notes = [
            "All structure names are heuristic hypotheses — not confirmed ROS schema.",
            "Only edit confirmed fields (see docs/known_offsets.md) via EditService.",
        ]
        if endian == Endianness.LITTLE:
            notes.append("Endian probe favors little-endian (typical for PC NBA 2K).")
        elif endian == Endianness.BIG:
            notes.append("Endian probe favors big-endian — unusual for PC; verify.")

        return AnalysisReport(
            file_info=file_info,
            header_preview=data[: min(256, len(data))],
            null_regions=null_regions,
            numeric_regions=numeric_regions,
            strings=strings,
            pointers=pointers,
            structures=structures,
            unknown_regions=unknown,
            statistics=stats,
            notes=notes,
        )

    def _guess_version(self, data: bytes, magic: bytes) -> str | None:
        # Placeholder: real version markers will be documented after RE.
        if not data:
            return None
        # Look for ASCII version-like tokens near the header.
        head = data[:512]
        for token in (b"2K14", b"NBA", b"ROSTER", b"ROS"):
            if token in head:
                return f"token:{token.decode('ascii', errors='ignore')}"
        if magic[:4] == b"\x00\x00\x00\x00":
            return "unknown-null-header"
        return None

    def _scan_numeric(self, data: bytes, *, little: bool) -> list[NumericRegion]:
        regions: list[NumericRegion] = []
        chunk = 4096
        for offset in range(0, len(data), chunk):
            block = data[offset : offset + chunk]
            if len(block) < 64:
                continue
            # Skip mostly-null chunks.
            if block.count(0) / len(block) > 0.9:
                continue
            f_conf, f_samples = looks_like_float32_region(block, little=little)
            i_conf, i_samples = looks_like_int_region(block, width=4, little=little)
            if f_conf >= 0.7 and f_conf >= i_conf:
                regions.append(
                    NumericRegion(
                        offset=offset,
                        length=len(block),
                        kind=RegionKind.FLOAT,
                        element_size=4,
                        confidence=f_conf,
                        sample_values=f_samples,
                    )
                )
            elif i_conf >= 0.65:
                regions.append(
                    NumericRegion(
                        offset=offset,
                        length=len(block),
                        kind=RegionKind.INTEGER,
                        element_size=4,
                        confidence=i_conf,
                        sample_values=i_samples,
                    )
                )
        return regions

    def _scan_pointers(self, data: bytes, *, little: bool) -> list[PointerCandidate]:
        candidates: list[PointerCandidate] = []
        file_size = len(data)
        if file_size < 8:
            return candidates
        endian = Endianness.LITTLE if little else Endianness.BIG
        step = 4
        # Sample rather than exhaust on huge files.
        limit = min(file_size - 3, 512 * 1024)
        for offset in range(0, limit, step):
            value = int.from_bytes(
                data[offset : offset + 4], "little" if little else "big"
            )
            if 0 < value < file_size and value % 4 == 0:
                # Prefer targets that are not deep in null space.
                target_byte = data[value]
                conf = 0.55
                if target_byte != 0:
                    conf += 0.15
                if value > 0x40:
                    conf += 0.1
                candidates.append(
                    PointerCandidate(
                        offset=offset,
                        value=value,
                        target_in_file=True,
                        confidence=min(conf, 0.95),
                        endianness=endian,
                    )
                )
            if len(candidates) >= 2000:
                break
        # Keep higher-confidence subset.
        candidates.sort(key=lambda c: -c.confidence)
        return candidates[:500]

    def _unknown_regions(
        self,
        data: bytes,
        nulls: list[NullRegion],
        numerics: list[NumericRegion],
    ) -> list[UnknownRegion]:
        """Mark gaps not covered by large null or numeric regions (coarse)."""
        covered = [False] * ((len(data) // 4096) + 1)
        for r in nulls:
            for i in range(r.offset // 4096, (r.offset + r.length) // 4096 + 1):
                if 0 <= i < len(covered):
                    covered[i] = True
        for r in numerics:
            for i in range(r.offset // 4096, (r.offset + r.length) // 4096 + 1):
                if 0 <= i < len(covered):
                    covered[i] = True
        unknown: list[UnknownRegion] = []
        i = 0
        while i < len(covered):
            if covered[i]:
                i += 1
                continue
            j = i
            while j < len(covered) and not covered[j]:
                j += 1
            offset = i * 4096
            length = min(len(data) - offset, (j - i) * 4096)
            if length > 0:
                unknown.append(UnknownRegion(offset=offset, length=length))
            i = j
        return unknown
