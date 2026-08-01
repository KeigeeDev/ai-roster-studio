"""Phase 4 roster viewer — filter helper + parse → row shape regression."""

from __future__ import annotations

from pathlib import Path

from app.models.entities import Player, Ratings
from app.models.roster_file import RosterFile
from app.parser.layouts.synthetic_v1 import PLAYER_COUNT, PLAYER_RECORD_SIZE
from app.services.player_service import PlayerService, filter_players
from scripts.generate_fixtures import build_synthetic_roster


def _player(
    *,
    index: int,
    name: str,
    overall: int,
    offset: int = 0,
    length: int = 64,
) -> Player:
    return Player(
        index=index,
        last_name=name,
        ratings=Ratings(overall=overall),
        raw_offset=offset,
        raw_length=length,
    )


def test_filter_players_empty_needle_returns_all() -> None:
    players = [
        _player(index=0, name="Alpha", overall=90),
        _player(index=1, name="Beta", overall=80),
    ]
    assert filter_players(players, "") == players
    assert filter_players(players, "   ") == players


def test_filter_players_by_name_index_overall() -> None:
    players = [
        _player(index=0, name="Player000", overall=70),
        _player(index=5, name="Player005", overall=75),
        _player(index=12, name="Star", overall=99),
    ]
    assert [p.last_name for p in filter_players(players, "star")] == ["Star"]
    assert [p.index for p in filter_players(players, "5")] == [5]
    assert [p.last_name for p in filter_players(players, "99")] == ["Star"]
    assert filter_players(players, "zzz") == []


def test_player_service_row_shape_for_viewer(tmp_path: Path) -> None:
    path = tmp_path / "sample.ros"
    path.write_bytes(build_synthetic_roster(seed=14))
    roster = RosterFile.from_path(path)
    result = PlayerService().parse(roster)

    assert result.record_count == PLAYER_COUNT
    assert len(result.players) == PLAYER_COUNT

    first = result.players[0]
    assert first.raw_offset == result.table_offset
    assert first.raw_length == PLAYER_RECORD_SIZE
    assert first.index == 0
    assert first.last_name == "Player000"
    assert first.ratings is not None and first.ratings.overall == 70

    second = result.players[1]
    assert second.raw_offset == result.table_offset + PLAYER_RECORD_SIZE
    assert second.raw_length == PLAYER_RECORD_SIZE

    # Viewer filter applied to parsed list
    hits = filter_players(result.players, "Player010")
    assert len(hits) == 1
    assert hits[0].index == 10
    assert hits[0].raw_offset == result.table_offset + 10 * PLAYER_RECORD_SIZE
