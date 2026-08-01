"""Analysis report models produced by the binary scanner / structure detector."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Endianness(StrEnum):
    """Detected or assumed byte order."""

    LITTLE = "little"
    BIG = "big"
    UNKNOWN = "unknown"


class RegionKind(StrEnum):
    """Classification of a contiguous binary region."""

    HEADER = "header"
    NULL = "null"
    INTEGER = "integer"
    FLOAT = "float"
    STRING = "string"
    POINTER = "pointer"
    TABLE = "table"
    PADDING = "padding"
    UNKNOWN = "unknown"


class FileInfo(BaseModel):
    """High-level metadata about an opened ROS (or candidate) file."""

    path: str
    size: int
    sha256: str
    magic_bytes: bytes = b""
    magic_hex: str = ""
    possible_version: str | None = None
    endianness: Endianness = Endianness.UNKNOWN
    extension: str = ""
    mime_guess: str = "application/octet-stream"


class NullRegion(BaseModel):
    """Contiguous run of zero bytes."""

    offset: int
    length: int
    kind: RegionKind = RegionKind.NULL


class NumericRegion(BaseModel):
    """Region that statistically looks like packed integers or floats."""

    offset: int
    length: int
    kind: RegionKind
    element_size: int = 4
    confidence: float = Field(ge=0.0, le=1.0)
    sample_values: list[float | int] = Field(default_factory=list)


class PointerCandidate(BaseModel):
    """Value that may be a file-relative or absolute-style pointer."""

    offset: int
    value: int
    target_in_file: bool
    confidence: float = Field(ge=0.0, le=1.0)
    endianness: Endianness = Endianness.LITTLE


class StringEntry(BaseModel):
    """Extracted readable string."""

    offset: int
    length: int
    encoding: str  # "ascii" | "utf-16-le" | "utf-16-be" | ...
    value: str
    printable_ratio: float = Field(ge=0.0, le=1.0)


class DetectedStructure(BaseModel):
    """A candidate repeated-record table / array discovered by scanning."""

    name: str
    offset: int
    length: int
    record_size: int
    record_count: int
    confidence: float = Field(ge=0.0, le=1.0)
    alignment: int = 1
    notes: str = ""
    features: dict[str, Any] = Field(default_factory=dict)


class UnknownRegion(BaseModel):
    """Bytes that could not be classified with useful confidence."""

    offset: int
    length: int
    kind: RegionKind = RegionKind.UNKNOWN


class AnalysisReport(BaseModel):
    """Full analysis of a single roster binary."""

    file_info: FileInfo
    header_preview: bytes = b""
    null_regions: list[NullRegion] = Field(default_factory=list)
    numeric_regions: list[NumericRegion] = Field(default_factory=list)
    strings: list[StringEntry] = Field(default_factory=list)
    pointers: list[PointerCandidate] = Field(default_factory=list)
    structures: list[DetectedStructure] = Field(default_factory=list)
    unknown_regions: list[UnknownRegion] = Field(default_factory=list)
    statistics: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)

    def structure_summary(self) -> list[dict[str, Any]]:
        """Compact table rows for UI / reports."""
        return [
            {
                "name": s.name,
                "offset": s.offset,
                "length": s.length,
                "record_size": s.record_size,
                "record_count": s.record_count,
                "confidence": round(s.confidence * 100),
            }
            for s in sorted(self.structures, key=lambda x: -x.confidence)
        ]
