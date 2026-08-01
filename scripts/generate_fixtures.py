"""Generate synthetic .ROS-like fixtures for regression tests.

Real NBA 2K14 roster bytes are proprietary; tests use crafted binaries that
exercise scanners and the Phase 3 player parser without redistributing game
assets. Layout constants live in ``app.parser.layouts.synthetic_v1`` so the
fixture builder and declarative parser cannot drift.
"""

from __future__ import annotations

import struct
from pathlib import Path

from app.parser.layouts.synthetic_v1 import (
    FLOAT_COUNT,
    HEADER_SIZE,
    INT_COUNT,
    MAGIC,
    MARKER_2K14,
    MARKER_ROSTER,
    NAME_ENTRIES,
    NAME_SLOT_SIZE,
    NULL_PAD_SIZE,
    PLAYER_COUNT,
    PLAYER_RECORD_SIZE,
    POINTER_VALUES,
    REC_HEIGHT_FT,
    REC_INDEX,
    REC_NAME,
    REC_OVERALL,
    TRAILER_SIZE,
    UTF16_MARKER,
    VERSION_DWORD,
    synthetic_v1_layout,
)


def build_synthetic_roster(*, seed: int = 14) -> bytes:
    """Build a deterministic fake roster with header, strings, and tables."""
    layout = synthetic_v1_layout()
    parts: list[bytes] = []

    header = bytearray(HEADER_SIZE)
    header[0:4] = MAGIC
    header[4:8] = struct.pack("<I", VERSION_DWORD)
    header[16:20] = MARKER_2K14
    header[32 : 32 + len(MARKER_ROSTER)] = MARKER_ROSTER
    parts.append(bytes(header))

    parts.append(b"\x00" * NULL_PAD_SIZE)

    ints = b"".join(struct.pack("<I", (i * 7 + seed) % 100) for i in range(INT_COUNT))
    parts.append(ints)

    floats = b"".join(struct.pack("<f", (i % 50) * 0.25) for i in range(FLOAT_COUNT))
    parts.append(floats)
    parts.append(b"\x00" * layout.float_pad_size)

    name_blob = b"".join(n.ljust(NAME_SLOT_SIZE, b"\x00") for n in NAME_ENTRIES)
    parts.append(name_blob)

    parts.append(UTF16_MARKER.encode("utf-16-le") + b"\x00\x00")

    records = bytearray()
    for i in range(PLAYER_COUNT):
        rec = bytearray(PLAYER_RECORD_SIZE)
        struct.pack_into("<I", rec, REC_INDEX, i)
        struct.pack_into("<H", rec, REC_OVERALL, 70 + (i % 30))
        name = f"Player{i:03d}".encode("ascii")
        rec[REC_NAME : REC_NAME + len(name)] = name
        struct.pack_into("<f", rec, REC_HEIGHT_FT, 6.5 + (i % 10) * 0.1)
        records.extend(rec)
    parts.append(bytes(records))

    parts.append(struct.pack("<IIII", *POINTER_VALUES))

    trail = bytes((i * seed) % 256 for i in range(TRAILER_SIZE))
    parts.append(trail)

    data = b"".join(parts)
    assert len(data) == layout.total_size, f"{len(data)} != {layout.total_size}"
    assert layout.player_table_offset == sum(len(p) for p in parts[:-3])
    return data


def write_samples(directory: Path) -> tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    a = directory / "sample_a.ros"
    b = directory / "sample_b.ros"
    data_a = build_synthetic_roster(seed=14)
    data_b = bytearray(build_synthetic_roster(seed=14))
    # Introduce diffs for compare tests
    data_b[300] = (data_b[300] + 1) % 256
    data_b[301] = (data_b[301] + 2) % 256
    data_b.extend(b"\xAB\xCD")  # added bytes
    a.write_bytes(data_a)
    b.write_bytes(bytes(data_b))
    return a, b


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    write_samples(root / "samples")
    write_samples(root / "tests" / "fixtures")
    print("Wrote synthetic ROS fixtures.")
