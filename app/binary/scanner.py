"""File-level scanning: magic, endian, repeated block sizes."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator

from app.models.analysis import Endianness


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hex_preview(data: bytes, *, limit: int = 64) -> str:
    chunk = data[:limit]
    return chunk.hex(" ")


def magic_bytes(data: bytes, *, n: int = 16) -> bytes:
    return data[: min(n, len(data))]


def probe_endianness(data: bytes) -> Endianness:
    """Heuristic endian guess based on plausible u32 pointer-like values.

    NBA 2K on PC is typically little-endian; we still probe rather than assume.
    """
    if len(data) < 64:
        return Endianness.UNKNOWN

    file_size = len(data)
    le_hits = 0
    be_hits = 0
    sample = data[: min(4096, file_size)]
    for i in range(0, len(sample) - 3, 4):
        le = int.from_bytes(sample[i : i + 4], "little")
        be = int.from_bytes(sample[i : i + 4], "big")
        if 0 < le < file_size:
            le_hits += 1
        if 0 < be < file_size:
            be_hits += 1

    if le_hits == be_hits == 0:
        return Endianness.UNKNOWN
    if le_hits > be_hits * 1.2:
        return Endianness.LITTLE
    if be_hits > le_hits * 1.2:
        return Endianness.BIG
    return Endianness.LITTLE


def iter_aligned(data: bytes, size: int, *, start: int = 0) -> Iterator[tuple[int, bytes]]:
    for offset in range(start, len(data) - size + 1, size):
        yield offset, data[offset : offset + size]


def most_common_block_sizes(
    data: bytes,
    *,
    candidates: tuple[int, ...] = (8, 12, 16, 20, 24, 32, 36, 40, 48, 64, 128, 256),
    min_repeats: int = 8,
) -> list[tuple[int, int, float]]:
    """Return [(block_size, repeat_count, confidence), ...] for repeated layouts."""
    results: list[tuple[int, int, float]] = []
    window = data[: min(len(data), 256 * 1024)]
    for size in candidates:
        if size > len(window) // min_repeats:
            continue
        count = len(window) // size
        if count < min_repeats:
            continue
        first_bytes = [window[i * size] for i in range(count)]
        unique = len(set(first_bytes))
        diversity = unique / max(count, 1)
        confidence = min(
            1.0,
            0.35 + 0.4 * min(count / 64, 1.0) + 0.25 * min(diversity * 4, 1.0),
        )
        results.append((size, count, confidence))
    results.sort(key=lambda t: (-t[2], -t[1]))
    return results
