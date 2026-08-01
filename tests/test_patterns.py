"""Pattern language compile / load tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.patterns import BytePattern, PatternSet
from app.parser.patterns import (
    builtin_patterns_path,
    compile_hex_pattern,
    compile_pattern,
    load_pattern_set,
    save_pattern_set,
)


def test_compile_exact_hex() -> None:
    needle, mask = compile_hex_pattern("52 4F 53 00")
    assert needle == b"ROS\x00"
    assert mask == b"\xff\xff\xff\xff"


def test_compile_wildcards() -> None:
    needle, mask = compile_hex_pattern("52 4F ?? ?F F?")
    assert len(needle) == 5
    assert mask[0] == 0xFF
    assert mask[2] == 0x00
    assert mask[3] == 0x0F
    assert mask[4] == 0xF0


def test_compile_invalid_token() -> None:
    with pytest.raises(ValueError):
        compile_hex_pattern("ZZ")


def test_compile_pattern_wrapper() -> None:
    compiled = compile_pattern(BytePattern(id="m", hex="52 4F 53 00"))
    assert compiled.length == 4


def test_load_builtin_yaml() -> None:
    path = builtin_patterns_path()
    assert path.exists()
    ps = load_pattern_set(path)
    assert ps.id == "builtin_ros_hints"
    assert any(p.id == "magic_ros" for p in ps.patterns)
    assert any(h.pattern_id == "magic_ros_with_version" for h in ps.field_hints)


def test_json_roundtrip(tmp_path: Path) -> None:
    ps = PatternSet(
        id="t",
        name="Test",
        patterns=[BytePattern(id="a", name="A", hex="00 FF ??")],
    )
    out = tmp_path / "t.json"
    save_pattern_set(ps, out)
    loaded = load_pattern_set(out)
    assert loaded.patterns[0].hex == "00 FF ??"


def test_yaml_roundtrip(tmp_path: Path) -> None:
    ps = PatternSet(
        id="y",
        name="Yaml",
        patterns=[BytePattern(id="b", hex="4E 42 41")],
    )
    out = tmp_path / "t.yaml"
    save_pattern_set(ps, out)
    loaded = load_pattern_set(out)
    assert loaded.patterns[0].id == "b"
