"""Binary helper unit tests."""

from __future__ import annotations

from app.binary.entropy import entropy
from app.binary.regions import find_null_runs, looks_like_float32_region, looks_like_int_region
from app.binary.scanner import magic_bytes, most_common_block_sizes, probe_endianness, sha256_bytes
from app.models.analysis import Endianness


def test_sha256_stable() -> None:
    assert sha256_bytes(b"abc") == sha256_bytes(b"abc")
    assert sha256_bytes(b"abc") != sha256_bytes(b"abd")


def test_magic_and_null_runs() -> None:
    data = b"ROS\x00" + b"\x00" * 40 + b"DATA"
    assert magic_bytes(data, n=4) == b"ROS\x00"
    runs = find_null_runs(data, min_length=16)
    assert runs
    assert runs[0][1] >= 40


def test_entropy_bounds() -> None:
    assert entropy(b"\x00" * 100) == 0.0
    assert 0.0 < entropy(bytes(range(256))) <= 8.0


def test_endian_probe_little() -> None:
    # Many LE values that look like in-file offsets
    data = b"".join((i * 4).to_bytes(4, "little") for i in range(1, 200))
    data = data + b"\x00" * 100
    assert probe_endianness(data) in {Endianness.LITTLE, Endianness.UNKNOWN}


def test_numeric_heuristics() -> None:
    import struct

    floats = b"".join(struct.pack("<f", 1.5) for _ in range(32))
    conf, samples = looks_like_float32_region(floats)
    assert conf > 0.5
    assert samples

    ints = b"".join(struct.pack("<I", i) for i in range(32))
    iconf, _ = looks_like_int_region(ints)
    assert iconf > 0.5


def test_block_sizes() -> None:
    data = (b"A" * 64) * 40
    results = most_common_block_sizes(data, candidates=(32, 64), min_repeats=8)
    assert results
    assert results[0][0] in {32, 64}
