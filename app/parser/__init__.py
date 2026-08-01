"""ROS-oriented parsing primitives.

Never assume a fixed ROS layout. All discovery is heuristic and data-driven.
Confirmed structures belong in docs/known_offsets.md once validated.
"""

from __future__ import annotations

from app.parser.analyzer import RosterAnalyzer
from app.parser.strings import StringExtractor
from app.parser.structures import StructureDetector

__all__ = [
    "RosterAnalyzer",
    "StringExtractor",
    "StructureDetector",
]
