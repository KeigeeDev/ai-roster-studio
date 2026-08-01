"""Binary toolkit: hashing, region detection, repeated-block probes."""

from __future__ import annotations

from app.binary.entropy import entropy
from app.binary.regions import find_null_runs, looks_like_float32_region, looks_like_int_region
from app.binary.scanner import (
    hex_preview,
    magic_bytes,
    most_common_block_sizes,
    probe_endianness,
    sha256_bytes,
)

__all__ = [
    "entropy",
    "find_null_runs",
    "hex_preview",
    "looks_like_float32_region",
    "looks_like_int_region",
    "magic_bytes",
    "most_common_block_sizes",
    "probe_endianness",
    "sha256_bytes",
]
