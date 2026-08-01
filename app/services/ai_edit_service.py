"""AI edit proposals — propose / validate / preview / apply with human approval.

Phase 6 rule: AI never writes roster bytes. ``apply`` requires
``human_approved=True`` from the UI after the operator reviews ops.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import ValidationError

from app.ai.base import AIRequest
from app.ai.registry import AIProviderRegistry
from app.models.ai_edits import (
    AIEditError,
    AIEditOp,
    AIEditOpKind,
    AIEditProposal,
    AIEditProposalStatus,
)
from app.models.edits import BytePatch, EditError, EditTransaction, PlayerFieldEdit
from app.models.roster_file import RosterFile
from app.parser.player_encoder import build_player_field_patches
from app.services.edit_service import EditService
from app.services.player_service import PlayerService

_HEX_CHUNK = re.compile(r"^[0-9a-fA-F]{2}$")


def _parse_hex_bytes(text: str) -> bytes:
    cleaned = text.replace("0x", " ").replace(",", " ")
    tokens = [t for t in cleaned.replace("-", " ").split() if t]
    if len(tokens) == 1 and len(tokens[0]) != 2:
        # Contiguous hex without spaces (must be even length).
        compact = "".join(ch for ch in tokens[0] if ch.isalnum())
        if len(compact) % 2 != 0 or not compact:
            raise AIEditError(f"Invalid hex payload: {text!r}")
        tokens = [compact[i : i + 2] for i in range(0, len(compact), 2)]
    elif not tokens:
        compact = "".join(ch for ch in text if ch.isalnum())
        if len(compact) % 2 != 0 or not compact:
            raise AIEditError(f"Invalid hex payload: {text!r}")
        tokens = [compact[i : i + 2] for i in range(0, len(compact), 2)]
    out = bytearray()
    for tok in tokens:
        if not _HEX_CHUNK.match(tok):
            raise AIEditError(f"Invalid hex byte token: {tok!r}")
        out.append(int(tok, 16))
    return bytes(out)


def parse_proposal_payload(
    data: dict[str, Any],
    *,
    provider: str,
    prompt: str,
) -> AIEditProposal:
    """Parse provider JSON into a validated ``AIEditProposal``."""
    raw_ops = data.get("ops") or data.get("edits") or data.get("operations") or []
    if not isinstance(raw_ops, list):
        raise AIEditError("AI response ops must be a list")

    ops: list[AIEditOp] = []
    warnings: list[str] = []
    for i, item in enumerate(raw_ops):
        if not isinstance(item, dict):
            warnings.append(f"Skipping non-object op at index {i}")
            continue
        payload = dict(item)
        # Normalize aliases
        if "op" not in payload and "type" in payload:
            payload["op"] = payload.pop("type")
        if "op" not in payload and "action" in payload:
            payload["op"] = payload.pop("action")
        try:
            ops.append(AIEditOp.model_validate(payload))
        except ValidationError as exc:
            warnings.append(f"Op {i} rejected: {exc.errors()[0]['msg']}")

    conf = data.get("confidence", 0.0)
    try:
        confidence = float(conf)
    except (TypeError, ValueError):
        confidence = 0.0
        warnings.append("Invalid confidence; defaulted to 0.0")
    confidence = max(0.0, min(1.0, confidence))

    extra_warnings = data.get("warnings") or []
    if isinstance(extra_warnings, list):
        warnings.extend(str(w) for w in extra_warnings)

    summary = str(data.get("summary") or data.get("message") or "")
    return AIEditProposal(
        provider=provider,
        summary=summary,
        confidence=confidence,
        ops=ops,
        warnings=warnings,
        prompt=prompt,
        raw_data={k: v for k, v in data.items() if k != "ops"},
    )


class AIEditService:
    """Orchestrate AI edit proposals without ever auto-writing."""

    def __init__(
        self,
        ai_registry: AIProviderRegistry,
        edit_service: EditService,
        player_service: PlayerService | None = None,
    ) -> None:
        self.ai = ai_registry
        self.edits = edit_service
        self.players = player_service or PlayerService()
        self._last: AIEditProposal | None = None

    @property
    def last_proposal(self) -> AIEditProposal | None:
        return self._last

    def build_context(self, roster: RosterFile) -> dict[str, Any]:
        """Compact roster context for the AI prompt (no raw binary dump)."""
        if roster.player_parse is None:
            self.players.try_parse(roster)
        result = roster.player_parse
        players_preview: list[dict[str, Any]] = []
        if result is not None:
            for p in result.players[:40]:
                players_preview.append(
                    {
                        "index": p.index,
                        "name": (p.first_name + " " + p.last_name).strip() or p.last_name,
                        "overall": p.ratings.overall if p.ratings else None,
                        "height_inches": p.height,
                        "raw_offset": p.raw_offset,
                    }
                )
        return {
            "path": roster.path,
            "size": roster.size,
            "profile": result.profile if result else None,
            "player_count": result.record_count if result else 0,
            "players_preview": players_preview,
            "editable_fields": ["name", "overall", "height_inches"],
            "allowed_ops": ["set_player_field", "replace_bytes"],
            "rules": [
                "Propose only confirmed-layout fields unless replace_bytes is necessary.",
                "overall must be 0..99; height_inches 48..96; name ASCII <= 31.",
                "replace_bytes old_hex/new_hex must be equal length.",
                "Never claim a write was applied — human must approve.",
            ],
        }

    def propose(
        self,
        roster: RosterFile,
        prompt: str,
        *,
        provider: str | None = None,
    ) -> AIEditProposal:
        """Ask the active AI provider for structured edit ops (no writes)."""
        context = self.build_context(roster)
        text = prompt.strip() or (
            "Propose safe player field edits for this roster. "
            "Return JSON with summary, confidence, ops[], warnings[]."
        )
        req = AIRequest(
            prompt=text,
            task="propose_edits",
            context=context,
            expect_json=True,
        )
        resp = self.ai.complete(req, provider=provider)
        if not resp.success:
            raise AIEditError(resp.error or "AI provider failed to propose edits")
        proposal = parse_proposal_payload(
            resp.data if isinstance(resp.data, dict) else {},
            provider=resp.provider,
            prompt=text,
        )
        # Soft-validate against current roster so the UI can show issues early.
        proposal = self.validate_against_roster(roster, proposal)
        self._last = proposal
        return proposal

    def validate_against_roster(
        self, roster: RosterFile, proposal: AIEditProposal
    ) -> AIEditProposal:
        """Return a copy with per-op validation warnings appended (non-destructive)."""
        warnings = list(proposal.warnings)
        if roster.player_parse is None:
            self.players.try_parse(roster)
        for op in proposal.ops:
            try:
                self._op_to_patches(roster, op)
            except (AIEditError, EditError, ValidationError, ValueError) as exc:
                warnings.append(f"Op {op.id} ({op.op}): {exc}")
        return proposal.model_copy(update={"warnings": warnings})

    def preview_patches(
        self,
        roster: RosterFile,
        proposal: AIEditProposal,
        *,
        op_ids: list[str] | None = None,
    ) -> list[BytePatch]:
        """Materialize BytePatches for selected ops (dry-run; no writes)."""
        selected = self._selected_ops(proposal, op_ids)
        patches: list[BytePatch] = []
        for op in selected:
            patches.extend(self._op_to_patches(roster, op))
        return patches

    def apply(
        self,
        roster: RosterFile,
        proposal: AIEditProposal,
        *,
        human_approved: bool,
        op_ids: list[str] | None = None,
    ) -> EditTransaction:
        """Apply selected ops only when ``human_approved`` is explicitly True."""
        if not human_approved:
            raise AIEditError(
                "Human approval required before applying AI edits. "
                "Pass human_approved=True only after the operator confirms."
            )
        if proposal.status == AIEditProposalStatus.REJECTED:
            raise AIEditError("Cannot apply a rejected proposal")
        if proposal.empty:
            raise AIEditError("Proposal has no ops to apply")

        selected = self._selected_ops(proposal, op_ids)
        if not selected:
            raise AIEditError("No ops selected for apply")

        # Ensure editing unlocked
        if roster.read_only:
            self.edits.enable_editing(roster)

        self.edits.begin_transaction(
            description=f"ai:{proposal.proposal_id}:{proposal.summary[:60]}"
        )
        try:
            for op in selected:
                for patch in self._op_to_patches(roster, op):
                    self.edits.write_bytes(
                        roster,
                        patch.offset,
                        patch.new_bytes,
                        note=patch.note or f"ai:{op.op}:{op.id}",
                    )
        except Exception:
            self.edits.rollback_transaction(roster)
            raise

        txn = self.edits.commit_transaction()
        if txn is None:
            raise AIEditError("Nothing applied")

        # Refresh player parse after mutations
        if roster.player_parse is not None:
            self.players.try_parse(roster, profile=roster.player_parse.profile)
        else:
            self.players.try_parse(roster)

        proposal.status = AIEditProposalStatus.APPLIED
        self._last = proposal
        return txn

    def reject(self, proposal: AIEditProposal) -> AIEditProposal:
        proposal.status = AIEditProposalStatus.REJECTED
        self._last = proposal
        return proposal

    def _selected_ops(
        self, proposal: AIEditProposal, op_ids: list[str] | None
    ) -> list[AIEditOp]:
        if op_ids is None:
            return list(proposal.ops)
        wanted = set(op_ids)
        return [op for op in proposal.ops if op.id in wanted]

    def _op_to_patches(self, roster: RosterFile, op: AIEditOp) -> list[BytePatch]:
        if op.op == AIEditOpKind.SET_PLAYER_FIELD:
            return self._player_field_patches(roster, op)
        if op.op == AIEditOpKind.REPLACE_BYTES:
            return [self._replace_bytes_patch(roster, op)]
        raise AIEditError(f"Unsupported op: {op.op}")

    def _player_field_patches(
        self, roster: RosterFile, op: AIEditOp
    ) -> list[BytePatch]:
        if roster.player_parse is None:
            result = self.players.try_parse(roster)
            if result is None:
                raise AIEditError("No confirmed player layout for set_player_field")
        assert roster.player_parse is not None
        assert op.player_index is not None and op.field is not None
        players = roster.player_parse.players
        if op.player_index >= len(players):
            raise AIEditError(f"player_index {op.player_index} out of range")
        player = players[op.player_index]
        payload: dict[str, object] = {"player_index": op.player_index, op.field: op.value}
        try:
            edit = PlayerFieldEdit.model_validate(payload)
        except ValidationError as exc:
            raise AIEditError(str(exc)) from exc
        planned = build_player_field_patches(
            player, edit, profile=roster.player_parse.profile
        )
        patches: list[BytePatch] = []
        for offset, new_bytes, note in planned:
            old = roster.slice(offset, len(new_bytes))
            patches.append(
                BytePatch(
                    offset=offset,
                    old_bytes=old,
                    new_bytes=new_bytes,
                    note=note or op.rationale,
                )
            )
        return patches

    def _replace_bytes_patch(self, roster: RosterFile, op: AIEditOp) -> BytePatch:
        assert op.offset is not None and op.old_hex and op.new_hex
        old_bytes = _parse_hex_bytes(op.old_hex)
        new_bytes = _parse_hex_bytes(op.new_hex)
        if len(old_bytes) != len(new_bytes):
            raise AIEditError("replace_bytes old_hex/new_hex length mismatch")
        end = op.offset + len(new_bytes)
        if op.offset < 0 or end > roster.size:
            raise AIEditError(
                f"replace_bytes out of range: offset={op.offset} len={len(new_bytes)}"
            )
        current = roster.slice(op.offset, len(old_bytes))
        if current != old_bytes:
            raise AIEditError(
                f"replace_bytes stale old_hex at 0x{op.offset:X}: "
                f"expected {old_bytes.hex()} found {current.hex()}"
            )
        return BytePatch(
            offset=op.offset,
            old_bytes=old_bytes,
            new_bytes=new_bytes,
            note=op.rationale or "ai:replace_bytes",
        )


__all__ = [
    "AIEditService",
    "parse_proposal_payload",
    "_parse_hex_bytes",
]
