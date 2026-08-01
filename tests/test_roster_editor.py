"""Phase 5 — Roster Editor: transactional writes, undo, backup, player fields."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.edits import BytePatch, EditError, EditErrorCode, PlayerFieldEdit
from app.models.roster_file import RosterFile
from app.parser.layouts.synthetic_v1 import REC_OVERALL, synthetic_v1_layout
from app.services.edit_service import EditService
from app.services.player_service import PlayerService
from scripts.generate_fixtures import build_synthetic_roster


@pytest.fixture
def roster(tmp_path: Path) -> RosterFile:
    path = tmp_path / "sample.ros"
    path.write_bytes(build_synthetic_roster(seed=14))
    return RosterFile.from_path(path, read_only=True)


@pytest.fixture
def editable(roster: RosterFile) -> tuple[RosterFile, EditService]:
    svc = EditService(PlayerService())
    PlayerService().parse(roster)
    svc.enable_editing(roster)
    return roster, svc


def test_write_bytes_blocked_when_read_only(roster: RosterFile) -> None:
    with pytest.raises(EditError) as exc:
        roster.write_bytes(0, b"X")
    assert exc.value.code == EditErrorCode.READ_ONLY


def test_write_bytes_and_dirty_flag(editable: tuple[RosterFile, EditService]) -> None:
    roster, svc = editable
    original = roster.data[0:4]
    patch = svc.write_bytes(roster, 0, b"TEST", note="magic")
    assert patch.old_bytes == original
    assert roster.data[0:4] == b"TEST"
    assert roster.dirty
    assert svc.can_undo


def test_write_bytes_out_of_range(editable: tuple[RosterFile, EditService]) -> None:
    roster, svc = editable
    with pytest.raises(EditError) as exc:
        svc.write_bytes(roster, len(roster.data) - 1, b"XY")
    assert exc.value.code == EditErrorCode.OUT_OF_RANGE


def test_transaction_commit_and_rollback(
    editable: tuple[RosterFile, EditService],
) -> None:
    roster, svc = editable
    before = roster.data
    svc.begin_transaction("batch")
    svc.write_bytes(roster, 10, b"AB")
    svc.write_bytes(roster, 20, b"CD")
    assert roster.data != before
    svc.rollback_transaction(roster)
    assert roster.data == before
    assert not svc.can_undo

    svc.begin_transaction("batch2")
    svc.write_bytes(roster, 10, b"AB")
    txn = svc.commit_transaction()
    assert txn is not None
    assert len(txn.patches) == 1
    assert svc.undo_depth == 1


def test_undo_redo_roundtrip(editable: tuple[RosterFile, EditService]) -> None:
    roster, svc = editable
    original = roster.data
    svc.write_bytes(roster, 100, b"\x11\x22")
    mutated = roster.data
    assert mutated != original
    svc.undo(roster)
    assert roster.data == original
    svc.redo(roster)
    assert roster.data == mutated


def test_edit_player_overall_name_height(
    editable: tuple[RosterFile, EditService],
) -> None:
    roster, svc = editable
    assert roster.player_parse is not None
    layout = synthetic_v1_layout()
    first_offset = layout.player_table_offset

    svc.edit_player(
        roster,
        PlayerFieldEdit(player_index=0, name="EditorStar", overall=99, height_inches=84),
    )
    player = roster.players[0]
    assert player.last_name == "EditorStar"
    assert player.ratings is not None and player.ratings.overall == 99
    assert player.height == 84

    # Bytes at known field offsets match the edit.
    ovr_off = first_offset + REC_OVERALL
    ovr = int.from_bytes(roster.data[ovr_off : ovr_off + 2], "little")
    assert ovr == 99

    svc.undo(roster)
    assert roster.players[0].last_name == "Player000"
    assert roster.players[0].ratings is not None
    assert roster.players[0].ratings.overall == 70


def test_edit_player_validation_rejects_bad_overall(
    editable: tuple[RosterFile, EditService],
) -> None:
    roster, svc = editable
    with pytest.raises(EditError) as exc:
        svc.edit_player(roster, {"player_index": 0, "overall": 150})
    assert exc.value.code == EditErrorCode.VALIDATION


def test_save_creates_backup(
    editable: tuple[RosterFile, EditService], tmp_path: Path
) -> None:
    roster, svc = editable
    svc.edit_player(roster, PlayerFieldEdit(player_index=1, overall=88))
    path = Path(roster.path)
    out = svc.save(roster, backup=True)
    assert out == path.resolve()
    assert not roster.dirty
    backups = list(tmp_path.glob("sample.ros.*.bak"))
    assert len(backups) == 1
    # Backup still has original overall for player 1 (70 + 1%30 = 71).
    bak_data = backups[0].read_bytes()
    layout = synthetic_v1_layout()
    off = layout.player_table_offset + layout.player_record_size + REC_OVERALL
    assert int.from_bytes(bak_data[off : off + 2], "little") == 71
    assert int.from_bytes(path.read_bytes()[off : off + 2], "little") == 88


def test_apply_transaction_stale_patch_rolls_back(
    editable: tuple[RosterFile, EditService],
) -> None:
    roster, svc = editable
    before = roster.data
    good = BytePatch(offset=50, old_bytes=roster.data[50:52], new_bytes=b"\xaa\xbb")
    stale = BytePatch(offset=60, old_bytes=b"\x00\x00", new_bytes=b"\xcc\xdd")
    # Ensure stale old_bytes truly differ
    if roster.data[60:62] == b"\x00\x00":
        stale = BytePatch(offset=60, old_bytes=b"\xff\xff", new_bytes=b"\xcc\xdd")
    with pytest.raises(EditError):
        svc.apply_transaction(roster, [good, stale], description="stale")
    assert roster.data == before
    assert not svc.can_undo
    assert not svc.in_transaction
