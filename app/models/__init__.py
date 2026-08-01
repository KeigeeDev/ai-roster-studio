"""Domain models for roster analysis, reverse engineering, and future editing.

Models are intentionally designed for Phase 5+ editing even though editing
is disabled in Phase 1. Parser code never imports from the GUI layer.
"""

from __future__ import annotations

from app.models.analysis import (
    AnalysisReport,
    DetectedStructure,
    Endianness,
    FileInfo,
    NullRegion,
    NumericRegion,
    PointerCandidate,
    RegionKind,
    StringEntry,
    UnknownRegion,
)
from app.models.annotations import Annotation, Bookmark, FieldGuess, Label, Note
from app.models.diff import ByteDiff, DiffHunk, DiffKind, DiffReport
from app.models.entities import (
    Accessory,
    Animation,
    Arena,
    Badge,
    Coach,
    Contract,
    Cyberface,
    Playbook,
    Player,
    Portrait,
    Potential,
    Ratings,
    RosterSlot,
    Salary,
    Schedule,
    Shoes,
    Team,
    Tendencies,
)
from app.models.roster_file import RosterFile

__all__ = [
    "Accessory",
    "AnalysisReport",
    "Animation",
    "Annotation",
    "Arena",
    "Badge",
    "Bookmark",
    "ByteDiff",
    "Coach",
    "Contract",
    "Cyberface",
    "DetectedStructure",
    "DiffHunk",
    "DiffKind",
    "DiffReport",
    "Endianness",
    "FieldGuess",
    "FileInfo",
    "Label",
    "Note",
    "NullRegion",
    "NumericRegion",
    "Playbook",
    "Player",
    "PointerCandidate",
    "Portrait",
    "Potential",
    "Ratings",
    "RegionKind",
    "RosterFile",
    "RosterSlot",
    "Salary",
    "Schedule",
    "Shoes",
    "StringEntry",
    "Team",
    "Tendencies",
    "UnknownRegion",
]
