"""Generate synthetic .ROS-like fixtures for regression tests.

Real NBA 2K14 roster bytes are proprietary; tests use crafted binaries that
exercise scanners without redistributing game assets.
"""

from __future__ import annotations

import struct
from pathlib import Path


def build_synthetic_roster(*, seed: int = 14) -> bytes:
    """Build a deterministic fake roster with header, strings, and tables."""
    parts: list[bytes] = []

    # Header-ish preamble with magic-ish tokens
    header = bytearray(256)
    header[0:4] = b"ROS\x00"
    header[4:8] = struct.pack("<I", 0x00020014)  # fake version marker
    header[16:20] = b"2K14"
    header[32:48] = b"NBA2K14_ROSTER\x00"
    parts.append(bytes(header))

    # Null padding region
    parts.append(b"\x00" * 128)

    # Integer-like attribute block
    ints = b"".join(struct.pack("<I", (i * 7 + seed) % 100) for i in range(256))
    parts.append(ints)

    # Float-like region (pad to keep following ASCII names cleanly separated)
    floats = b"".join(struct.pack("<f", (i % 50) * 0.25) for i in range(128))
    parts.append(floats)
    parts.append(b"\x00" * 16)

    # ASCII name table
    names = [
        b"LeBron James\x00",
        b"Stephen Curry\x00",
        b"Kevin Durant\x00",
        b"Lakers\x00",
        b"Warriors\x00",
        b"PLAYER_TABLE\x00",
        b"TEAM_TABLE\x00",
    ]
    name_blob = b"".join(n.ljust(32, b"\x00") for n in names)
    parts.append(name_blob)

    # UTF-16-LE string
    parts.append("Cyberface".encode("utf-16-le") + b"\x00\x00")

    # Repeated 64-byte "player" records
    records = bytearray()
    for i in range(120):
        rec = bytearray(64)
        struct.pack_into("<I", rec, 0, i)
        struct.pack_into("<H", rec, 4, 70 + (i % 30))  # overall-ish
        name = f"Player{i:03d}".encode("ascii")
        rec[8 : 8 + len(name)] = name
        struct.pack_into("<f", rec, 40, 6.5 + (i % 10) * 0.1)
        records.extend(rec)
    parts.append(bytes(records))

    # Pointer-like values referencing earlier offsets
    parts.append(struct.pack("<IIII", 16, 256, 400, 512))

    # Trailing unknown entropy-ish data
    trail = bytes((i * seed) % 256 for i in range(512))
    parts.append(trail)

    return b"".join(parts)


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
