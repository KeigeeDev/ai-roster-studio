"""Compile and load hex wildcard byte patterns.

Pattern hex tokens:
- ``AA`` — exact byte
- ``??`` — any byte
- ``?F`` / ``F?`` — nibble wildcards
"""

from __future__ import annotations

import json
from pathlib import Path

from app.models.patterns import BytePattern, PatternSet


class CompiledPattern:
    """Needle + mask ready for scanning (mask bit 1 = must match)."""

    __slots__ = ("pattern", "needle", "mask")

    def __init__(self, pattern: BytePattern, needle: bytes, mask: bytes) -> None:
        self.pattern = pattern
        self.needle = needle
        self.mask = mask

    @property
    def length(self) -> int:
        return len(self.needle)


def compile_hex_pattern(hex_str: str) -> tuple[bytes, bytes]:
    """Parse a space-separated hex pattern into (needle, mask) bytes."""
    tokens = hex_str.replace(",", " ").split()
    if not tokens:
        raise ValueError("Pattern hex is empty")

    needle = bytearray()
    mask = bytearray()
    for tok in tokens:
        t = tok.strip().upper()
        if len(t) != 2:
            raise ValueError(f"Invalid hex token '{tok}' (expected 2 chars)")
        if t == "??":
            needle.append(0)
            mask.append(0)
            continue
        hi, lo = t[0], t[1]
        if hi == "?":
            if lo == "?" or lo not in "0123456789ABCDEF":
                raise ValueError(f"Invalid hex token '{tok}'")
            needle.append(int(lo, 16))
            mask.append(0x0F)
        elif lo == "?":
            if hi not in "0123456789ABCDEF":
                raise ValueError(f"Invalid hex token '{tok}'")
            needle.append(int(hi, 16) << 4)
            mask.append(0xF0)
        else:
            try:
                needle.append(int(t, 16))
            except ValueError as exc:
                raise ValueError(f"Invalid hex token '{tok}'") from exc
            mask.append(0xFF)
    return bytes(needle), bytes(mask)


def compile_pattern(pattern: BytePattern) -> CompiledPattern:
    needle, mask = compile_hex_pattern(pattern.hex)
    return CompiledPattern(pattern, needle, mask)


def load_pattern_set(path: str | Path) -> PatternSet:
    """Load a PatternSet from JSON or YAML."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    suffix = p.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError as exc:
            raise ImportError(
                "PyYAML is required to load .yaml pattern sets. "
                "Install with: uv sync --all-extras"
            ) from exc
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("Pattern set root must be a mapping/object")
    return PatternSet.model_validate(data)


def save_pattern_set(pattern_set: PatternSet, path: str | Path) -> Path:
    """Save a PatternSet as JSON or YAML based on suffix."""
    p = Path(path)
    payload = pattern_set.model_dump(mode="json")
    if p.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml
        except ImportError as exc:
            raise ImportError("PyYAML is required to save .yaml pattern sets") from exc
        p.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    else:
        p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return p


def builtin_patterns_path() -> Path:
    return Path(__file__).resolve().parent.parent / "patterns" / "builtin_ros_hints.yaml"
