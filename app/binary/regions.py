"""Null / numeric region heuristics."""

from __future__ import annotations

import math
import struct


def find_null_runs(data: bytes, *, min_length: int = 16) -> list[tuple[int, int]]:
    """Return (offset, length) for zero runs of at least min_length."""
    runs: list[tuple[int, int]] = []
    i = 0
    n = len(data)
    while i < n:
        if data[i] == 0:
            j = i + 1
            while j < n and data[j] == 0:
                j += 1
            length = j - i
            if length >= min_length:
                runs.append((i, length))
            i = j
        else:
            i += 1
    return runs


def looks_like_float32_region(data: bytes, *, little: bool = True) -> tuple[float, list[float]]:
    """Score how float-like a region is; return (confidence, samples)."""
    if len(data) < 16 or len(data) % 4 != 0:
        return 0.0, []
    count = len(data) // 4
    fmt = ("<" if little else ">") + "f" * count
    try:
        values = list(struct.unpack(fmt, data))
    except struct.error:
        return 0.0, []

    finite = [v for v in values if math.isfinite(v)]
    if not finite:
        return 0.0, []
    sane = [v for v in finite if abs(v) < 1e6]
    ratio = len(sane) / len(values)
    if all(v == 0.0 for v in sane):
        return 0.1 * ratio, sane[:8]
    return min(1.0, ratio * 0.9 + 0.05), sane[:8]


def looks_like_int_region(
    data: bytes, *, width: int = 4, little: bool = True
) -> tuple[float, list[int]]:
    """Score packed-integer likelihood."""
    if len(data) < width * 4 or len(data) % width != 0:
        return 0.0, []
    samples: list[int] = []
    endian = "little" if little else "big"
    for i in range(0, len(data), width):
        samples.append(int.from_bytes(data[i : i + width], endian, signed=False))
    small = sum(1 for v in samples if v < 10_000)
    ratio = small / len(samples)
    return min(1.0, ratio * 0.85), samples[:8]
