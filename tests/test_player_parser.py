"""Phase 3 player parser regression corpus (synthetic_v1)."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from app.models.roster_file import RosterFile
from app.parser import construct_defs as defs
from app.parser.layouts.synthetic_v1 import (
    PLAYER_COUNT,
    PLAYER_RECORD_SIZE,
    SYNTHETIC_V1_PROFILE,
    matches_synthetic_v1,
    synthetic_v1_layout,
)
from app.parser.player_parser import PlayerParser, UnknownLayoutError
from app.services.player_service import PlayerService
from app.services.report_service import ReportService
from scripts.generate_fixtures import build_synthetic_roster


@pytest.fixture
def sample_bytes() -> bytes:
    return build_synthetic_roster(seed=14)


def test_layout_matches_fixture_size(sample_bytes: bytes) -> None:
    layout = synthetic_v1_layout()
    assert len(sample_bytes) == layout.total_size
    assert matches_synthetic_v1(sample_bytes)


def test_player_record_sizeof() -> None:
    assert defs.PlayerRecord.sizeof() == PLAYER_RECORD_SIZE
    assert defs.PLACEHOLDER is False


def test_construct_roundtrip_single_record(sample_bytes: bytes) -> None:
    layout = synthetic_v1_layout()
    offset = layout.player_table_offset
    raw = sample_bytes[offset : offset + PLAYER_RECORD_SIZE]
    parsed = defs.PlayerRecord.parse(raw)
    assert parsed.index == 0
    assert parsed.overall == 70
    assert parsed.name.startswith("Player000")
    assert math.isclose(parsed.height_ft, 6.5, rel_tol=1e-5)
    rebuilt = defs.PlayerRecord.build(parsed)
    assert rebuilt == raw


def test_player_parser_full_table(sample_bytes: bytes) -> None:
    result = PlayerParser().parse(sample_bytes)
    assert result.profile == SYNTHETIC_V1_PROFILE
    assert result.record_count == PLAYER_COUNT
    assert result.record_size == PLAYER_RECORD_SIZE
    assert len(result.players) == PLAYER_COUNT

    first = result.players[0]
    assert first.index == 0
    assert first.last_name == "Player000"
    assert first.ratings is not None and first.ratings.overall == 70
    assert first.raw_offset == result.table_offset
    assert first.raw_length == PLAYER_RECORD_SIZE
    assert first.height == int(round(6.5 * 12))

    last = result.players[-1]
    assert last.index == PLAYER_COUNT - 1
    assert last.last_name == f"Player{PLAYER_COUNT - 1:03d}"
    assert last.ratings is not None
    assert last.ratings.overall == 70 + ((PLAYER_COUNT - 1) % 30)


def test_player_parser_rejects_unknown_layout() -> None:
    with pytest.raises(UnknownLayoutError):
        PlayerParser().parse(b"NOT_A_ROSTER" + b"\x00" * 100)


def test_player_service_attaches_to_roster(tmp_path: Path) -> None:
    path = tmp_path / "a.ros"
    path.write_bytes(build_synthetic_roster(seed=14))
    roster = RosterFile.from_path(path)
    result = PlayerService().parse(roster)
    assert roster.player_parse is result
    assert len(roster.players) == PLAYER_COUNT
    assert roster.players[1].last_name == "Player001"


def test_export_players_json(tmp_path: Path, sample_bytes: bytes) -> None:
    result = PlayerParser().parse(sample_bytes)
    out = tmp_path / "players.json"
    ReportService().export_players(result, out)
    text = out.read_text(encoding="utf-8")
    assert '"profile": "synthetic_v1"' in text
    assert "Player000" in text


def test_corpus_seed_variants_parse() -> None:
    """Regression corpus: multiple seeds must share the same layout profile."""
    parser = PlayerParser()
    for seed in (14, 21, 99):
        data = build_synthetic_roster(seed=seed)
        result = parser.parse(data)
        assert result.record_count == PLAYER_COUNT
        assert result.players[0].last_name == "Player000"
        # Seed only affects int/float/trailer entropy — not player names/overall formula.
        assert result.players[5].ratings is not None
        assert result.players[5].ratings.overall == 70 + (5 % 30)
