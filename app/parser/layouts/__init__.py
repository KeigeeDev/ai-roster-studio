"""Confirmed roster layout profiles (Phase 3+).

Synthetic fixtures ship a validated v1 schema so the player parser and
regression corpus can evolve without redistributing proprietary .ROS bytes.
Real-game layouts land here only after docs/known_offsets.md is updated.
"""

from __future__ import annotations

from app.parser.layouts.synthetic_v1 import (
    SYNTHETIC_V1_PROFILE,
    SyntheticV1Layout,
    synthetic_v1_layout,
)

__all__ = [
    "SYNTHETIC_V1_PROFILE",
    "SyntheticV1Layout",
    "synthetic_v1_layout",
]
