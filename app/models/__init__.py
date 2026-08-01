"""Domain models for roster analysis, reverse engineering, and editing.

Parser code never imports from the GUI layer.
"""

from __future__ import annotations

from app.models.ai_edits import (
    AIEditError,
    AIEditOp,
    AIEditOpKind,
    AIEditProposal,
    AIEditProposalStatus,
)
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
from app.models.annotations import (
    Annotation,
    AnnotationRelation,
    Bookmark,
    FieldGuess,
    Label,
    Note,
    RelationKind,
)
from app.models.diff import ByteDiff, DiffHunk, DiffKind, DiffReport
from app.models.edits import (
    BytePatch,
    EditError,
    EditErrorCode,
    EditTransaction,
    PlayerFieldEdit,
)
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
from app.models.finding_pack import FindingPack
from app.models.patterns import BytePattern, FieldHint, PatternSet
from app.models.player_parse import PlayerParseResult
from app.models.roster_file import RosterFile

__all__ = [
    "AIEditError",
    "AIEditOp",
    "AIEditOpKind",
    "AIEditProposal",
    "AIEditProposalStatus",
    "Accessory",
    "AnalysisReport",
    "Animation",
    "Annotation",
    "AnnotationRelation",
    "Arena",
    "Badge",
    "Bookmark",
    "ByteDiff",
    "BytePatch",
    "BytePattern",
    "Coach",
    "Contract",
    "Cyberface",
    "DetectedStructure",
    "DiffHunk",
    "DiffKind",
    "DiffReport",
    "EditError",
    "EditErrorCode",
    "EditTransaction",
    "Endianness",
    "FieldGuess",
    "FieldHint",
    "FileInfo",
    "FindingPack",
    "Label",
    "Note",
    "NullRegion",
    "NumericRegion",
    "PatternSet",
    "Playbook",
    "Player",
    "PlayerFieldEdit",
    "PlayerParseResult",
    "PointerCandidate",
    "Portrait",
    "Potential",
    "Ratings",
    "RegionKind",
    "RelationKind",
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
