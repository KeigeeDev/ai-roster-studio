"""ROS-oriented parsing primitives.

Never assume a fixed ROS layout. All discovery is heuristic and data-driven.
Confirmed structures belong in docs/known_offsets.md once validated.
"""

from __future__ import annotations

from app.parser.analyzer import RosterAnalyzer
from app.parser.patterns import compile_hex_pattern, compile_pattern, load_pattern_set
from app.parser.player_parser import PlayerParser, UnknownLayoutError
from app.parser.signatures import SignatureMatch, SignatureScanner
from app.parser.strings import StringExtractor
from app.parser.structures import StructureDetector

__all__ = [
    "PlayerParser",
    "RosterAnalyzer",
    "SignatureMatch",
    "SignatureScanner",
    "StringExtractor",
    "StructureDetector",
    "UnknownLayoutError",
    "compile_hex_pattern",
    "compile_pattern",
    "load_pattern_set",
]
