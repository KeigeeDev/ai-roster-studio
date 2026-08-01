"""Phase 6 — AI edit proposals require human approval before write."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.ai.registry import AIProviderRegistry
from app.models.ai_edits import (
    AIEditError,
    AIEditOp,
    AIEditOpKind,
    AIEditProposal,
    AIEditProposalStatus,
)
from app.models.roster_file import RosterFile
from app.parser.layouts.synthetic_v1 import REC_OVERALL, synthetic_v1_layout
from app.services.ai_edit_service import AIEditService, _parse_hex_bytes, parse_proposal_payload
from app.services.edit_service import EditService
from app.services.player_service import PlayerService
from scripts.generate_fixtures import build_synthetic_roster


@pytest.fixture
def stack(tmp_path: Path) -> tuple[RosterFile, AIEditService]:
    path = tmp_path / "sample.ros"
    path.write_bytes(build_synthetic_roster(seed=14))
    roster = RosterFile.from_path(path)
    players = PlayerService()
    players.parse(roster)
    edits = EditService(players)
    reg = AIProviderRegistry()
    reg.register_defaults()
    reg.set_active("null")
    ai_edits = AIEditService(reg, edits, players)
    return roster, ai_edits


def test_parse_hex_bytes_variants() -> None:
    assert _parse_hex_bytes("01 02 ff") == b"\x01\x02\xff"
    assert _parse_hex_bytes("0102FF") == b"\x01\x02\xff"
    with pytest.raises(AIEditError):
        _parse_hex_bytes("gg")


def test_parse_proposal_payload_normalizes_aliases() -> None:
    proposal = parse_proposal_payload(
        {
            "summary": "test",
            "confidence": 0.7,
            "ops": [
                {
                    "type": "set_player_field",
                    "player_index": 0,
                    "field": "overall",
                    "value": 91,
                }
            ],
        },
        provider="unit",
        prompt="x",
    )
    assert len(proposal.ops) == 1
    assert proposal.ops[0].op == AIEditOpKind.SET_PLAYER_FIELD
    assert proposal.confidence == 0.7


def test_null_provider_propose_edits(stack: tuple[RosterFile, AIEditService]) -> None:
    roster, ai_edits = stack
    proposal = ai_edits.propose(roster, "Raise overalls")
    assert proposal.provider == "null"
    assert not proposal.empty
    assert proposal.status == AIEditProposalStatus.PENDING
    assert any(op.op == AIEditOpKind.SET_PLAYER_FIELD for op in proposal.ops)


def test_apply_requires_human_approved(
    stack: tuple[RosterFile, AIEditService],
) -> None:
    roster, ai_edits = stack
    proposal = ai_edits.propose(roster, "demo")
    before = roster.data
    with pytest.raises(AIEditError, match="Human approval required"):
        ai_edits.apply(roster, proposal, human_approved=False)
    assert roster.data == before


def test_apply_after_approval_mutates_and_undoable(
    stack: tuple[RosterFile, AIEditService],
) -> None:
    roster, ai_edits = stack
    proposal = ai_edits.propose(roster, "demo")
    ovr_ops = [op for op in proposal.ops if op.field == "overall"]
    assert ovr_ops
    op = ovr_ops[0]
    assert isinstance(op.value, int)

    txn = ai_edits.apply(
        roster, proposal, human_approved=True, op_ids=[op.id]
    )
    assert len(txn.patches) >= 1
    assert proposal.status == AIEditProposalStatus.APPLIED
    assert roster.players[0].ratings is not None
    assert roster.players[0].ratings.overall == int(op.value)

    layout = synthetic_v1_layout()
    off = layout.player_table_offset + REC_OVERALL
    assert int.from_bytes(roster.data[off : off + 2], "little") == int(op.value)

    # Undo via EditService history
    ai_edits.edits.undo(roster)
    assert roster.players[0].ratings is not None
    assert roster.players[0].ratings.overall == 70


def test_replace_bytes_op_preview_and_apply(
    stack: tuple[RosterFile, AIEditService],
) -> None:
    roster, ai_edits = stack
    layout = synthetic_v1_layout()
    off = layout.player_table_offset + REC_OVERALL
    old = roster.data[off : off + 2]
    new = (88).to_bytes(2, "little")
    proposal = AIEditProposal(
        provider="unit",
        summary="raw",
        confidence=0.5,
        ops=[
            AIEditOp(
                op=AIEditOpKind.REPLACE_BYTES,
                offset=off,
                old_hex=old.hex(" "),
                new_hex=new.hex(" "),
                rationale="unit test",
            )
        ],
    )
    patches = ai_edits.preview_patches(roster, proposal)
    assert len(patches) == 1
    assert patches[0].new_bytes == new

    ai_edits.apply(roster, proposal, human_approved=True)
    assert roster.data[off : off + 2] == new


def test_reject_blocks_apply(stack: tuple[RosterFile, AIEditService]) -> None:
    roster, ai_edits = stack
    proposal = ai_edits.propose(roster, "demo")
    ai_edits.reject(proposal)
    with pytest.raises(AIEditError, match="rejected"):
        ai_edits.apply(roster, proposal, human_approved=True)
