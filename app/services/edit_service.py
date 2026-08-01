"""Transactional roster editing — writes, undo/redo, backups, validation."""

from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from app.models.edits import (
    BytePatch,
    EditError,
    EditErrorCode,
    EditTransaction,
    PlayerFieldEdit,
)
from app.models.roster_file import RosterFile
from app.parser.player_encoder import build_player_field_patches
from app.services.player_service import PlayerService


class EditService:
    """Safe editing orchestration above ``RosterFile.write_bytes``.

    - Opens for editing via ``enable_editing``
    - Applies equal-length byte patches with optional multi-patch transactions
    - Maintains undo / redo stacks of committed transactions
    - Saves with timestamped ``.bak`` backups
    - Validates player field edits against confirmed layouts
    """

    def __init__(self, player_service: PlayerService | None = None) -> None:
        self._player_service = player_service or PlayerService()
        self._undo: list[EditTransaction] = []
        self._redo: list[EditTransaction] = []
        self._active: list[BytePatch] | None = None
        self._active_description: str = ""

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    @property
    def undo_depth(self) -> int:
        return len(self._undo)

    @property
    def redo_depth(self) -> int:
        return len(self._redo)

    @property
    def in_transaction(self) -> bool:
        return self._active is not None

    def clear_history(self) -> None:
        self._undo.clear()
        self._redo.clear()
        self._active = None
        self._active_description = ""

    def enable_editing(self, roster: RosterFile) -> None:
        roster.enable_editing()

    def lock_editing(self, roster: RosterFile) -> None:
        roster.lock_editing()

    def begin_transaction(self, description: str = "") -> None:
        if self._active is not None:
            raise EditError(
                EditErrorCode.ACTIVE_TRANSACTION,
                "A transaction is already active; commit or rollback first.",
            )
        self._active = []
        self._active_description = description

    def commit_transaction(self) -> EditTransaction | None:
        if self._active is None:
            raise EditError(
                EditErrorCode.NO_ACTIVE_TRANSACTION,
                "No active transaction to commit.",
            )
        patches = self._active
        description = self._active_description
        self._active = None
        self._active_description = ""
        if not patches:
            return None
        txn = EditTransaction(patches=list(patches), description=description)
        self._undo.append(txn)
        self._redo.clear()
        return txn

    def rollback_transaction(self, roster: RosterFile) -> None:
        if self._active is None:
            raise EditError(
                EditErrorCode.NO_ACTIVE_TRANSACTION,
                "No active transaction to rollback.",
            )
        # Reverse-apply without touching undo/redo stacks.
        for patch in reversed(self._active):
            self._apply_raw(roster, patch.inverse())
        self._active = None
        self._active_description = ""

    def write_bytes(
        self,
        roster: RosterFile,
        offset: int,
        value: bytes,
        *,
        note: str = "",
    ) -> BytePatch:
        """Apply a single patch (auto-commits unless a transaction is open)."""
        if roster.read_only:
            raise EditError(
                EditErrorCode.READ_ONLY,
                "Roster is read-only. Call enable_editing first.",
            )
        previous = roster.write_bytes(offset, value)
        patch = BytePatch(offset=offset, old_bytes=previous, new_bytes=value, note=note)
        if self._active is not None:
            self._active.append(patch)
        else:
            self._undo.append(EditTransaction(patches=[patch], description=note))
            self._redo.clear()
        return patch

    def apply_transaction(
        self,
        roster: RosterFile,
        patches: list[BytePatch],
        *,
        description: str = "",
    ) -> EditTransaction:
        """Apply multiple patches as one undoable transaction."""
        if not patches:
            raise EditError(EditErrorCode.VALIDATION, "Transaction has no patches")
        self.begin_transaction(description)
        try:
            for patch in patches:
                # Verify expected old bytes match current image (optimistic concurrency).
                current = roster.slice(patch.offset, patch.length)
                if current != patch.old_bytes:
                    raise EditError(
                        EditErrorCode.VALIDATION,
                        f"Stale patch at 0x{patch.offset:X}: bytes changed underfoot",
                    )
                self.write_bytes(roster, patch.offset, patch.new_bytes, note=patch.note)
        except Exception:
            self.rollback_transaction(roster)
            raise
        txn = self.commit_transaction()
        assert txn is not None
        return txn

    def edit_player(
        self,
        roster: RosterFile,
        edit: PlayerFieldEdit | dict[str, object],
    ) -> EditTransaction:
        """Patch confirmed player fields and refresh the parse result."""
        if isinstance(edit, dict):
            try:
                edit = PlayerFieldEdit.model_validate(edit)
            except ValidationError as exc:
                raise EditError(EditErrorCode.VALIDATION, str(exc)) from exc

        if roster.player_parse is None:
            result = self._player_service.try_parse(roster)
            if result is None:
                raise EditError(
                    EditErrorCode.NO_LAYOUT,
                    "No confirmed player layout; cannot edit players.",
                )
        assert roster.player_parse is not None
        profile = roster.player_parse.profile
        players = roster.player_parse.players
        if edit.player_index >= len(players):
            raise EditError(
                EditErrorCode.NO_PLAYER,
                f"player_index {edit.player_index} out of range ({len(players)} players)",
            )
        player = players[edit.player_index]
        if player.index is not None and player.index != edit.player_index:
            # Prefer matching by table order; synthetic_v1 uses index == position.
            pass

        try:
            planned = build_player_field_patches(player, edit, profile=profile)
        except EditError:
            raise
        except ValidationError as exc:
            raise EditError(EditErrorCode.VALIDATION, str(exc)) from exc

        self.begin_transaction(
            description=f"edit player[{edit.player_index}]"
        )
        try:
            for offset, new_bytes, note in planned:
                self.write_bytes(roster, offset, new_bytes, note=note)
        except Exception:
            self.rollback_transaction(roster)
            raise
        txn = self.commit_transaction()
        assert txn is not None
        # Refresh domain models from the mutated bytes.
        self._player_service.parse(roster, profile=profile)
        return txn

    def undo(self, roster: RosterFile) -> EditTransaction:
        if self._active is not None:
            raise EditError(
                EditErrorCode.ACTIVE_TRANSACTION,
                "Commit or rollback the active transaction before undo.",
            )
        if not self._undo:
            raise EditError(EditErrorCode.NOTHING_TO_UNDO, "Nothing to undo")
        txn = self._undo.pop()
        inverse = txn.inverse()
        for patch in inverse.patches:
            self._apply_raw(roster, patch)
        self._redo.append(txn)
        if roster.player_parse is not None:
            self._player_service.try_parse(roster, profile=roster.player_parse.profile)
        return inverse

    def redo(self, roster: RosterFile) -> EditTransaction:
        if self._active is not None:
            raise EditError(
                EditErrorCode.ACTIVE_TRANSACTION,
                "Commit or rollback the active transaction before redo.",
            )
        if not self._redo:
            raise EditError(EditErrorCode.NOTHING_TO_REDO, "Nothing to redo")
        txn = self._redo.pop()
        for patch in txn.patches:
            self._apply_raw(roster, patch)
        self._undo.append(txn)
        if roster.player_parse is not None:
            self._player_service.try_parse(roster, profile=roster.player_parse.profile)
        return txn

    def save(
        self,
        roster: RosterFile,
        path: str | Path | None = None,
        *,
        backup: bool = True,
    ) -> Path:
        """Write roster bytes to disk. Creates a timestamped backup by default."""
        if self._active is not None:
            raise EditError(
                EditErrorCode.ACTIVE_TRANSACTION,
                "Commit or rollback before saving.",
            )
        target = Path(path) if path is not None else Path(roster.path)
        if backup and target.exists():
            self.create_backup(target)
        target.write_bytes(roster.data)
        roster.path = str(target.resolve())
        roster.mark_clean()
        return target

    @staticmethod
    def create_backup(path: str | Path) -> Path:
        """Copy ``path`` to ``path.<UTC timestamp>.bak`` and return the backup path."""
        src = Path(path)
        if not src.exists():
            raise FileNotFoundError(f"Cannot backup missing file: {src}")
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        backup = src.with_name(f"{src.name}.{stamp}.bak")
        shutil.copy2(src, backup)
        return backup

    @staticmethod
    def _apply_raw(roster: RosterFile, patch: BytePatch) -> None:
        """Apply a patch without recording undo history (used by undo/redo/rollback)."""
        was_read_only = roster.read_only
        if was_read_only:
            roster.enable_editing()
        try:
            current = roster.slice(patch.offset, patch.length)
            if current != patch.old_bytes:
                raise EditError(
                    EditErrorCode.VALIDATION,
                    f"Cannot apply patch at 0x{patch.offset:X}: unexpected current bytes",
                )
            roster.write_bytes(patch.offset, patch.new_bytes)
        finally:
            if was_read_only:
                roster.lock_editing()
