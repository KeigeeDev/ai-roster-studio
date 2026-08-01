"""Dialog to review AI-proposed edits before any write (Phase 6)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.models.ai_edits import AIEditOp, AIEditOpKind, AIEditProposal


class AIEditApprovalDialog(QDialog):
    """Checklist of AI ops — Approve Selected writes only after acceptance."""

    def __init__(self, proposal: AIEditProposal, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Review AI Edit Proposal")
        self.resize(640, 480)
        self._proposal = proposal

        layout = QVBoxLayout(self)

        header = QLabel(
            f"<b>{proposal.summary or 'AI edit proposal'}</b><br/>"
            f"Provider: {proposal.provider} · confidence: {proposal.confidence:.2f} · "
            f"id: {proposal.proposal_id}"
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        self.list = QListWidget()
        for op in proposal.ops:
            item = QListWidgetItem(self._label_for(op))
            item.setFlags(
                item.flags()
                | Qt.ItemFlag.ItemIsUserCheckable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
            )
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, op.id)
            self.list.addItem(item)
        layout.addWidget(self.list, 1)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        warn = "\n".join(f"• {w}" for w in proposal.warnings) or "(none)"
        self.details.setPlainText(
            "Warnings:\n"
            f"{warn}\n\n"
            "Nothing is written until you click Approve Selected.\n"
            "Reject discards the proposal without mutating the roster."
        )
        self.details.setMaximumHeight(120)
        layout.addWidget(self.details)

        buttons = QDialogButtonBox()
        self.approve_btn = buttons.addButton(
            "Approve Selected", QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.reject_btn = buttons.addButton(
            "Reject All", QDialogButtonBox.ButtonRole.RejectRole
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        row = QHBoxLayout()
        row.addWidget(buttons)
        layout.addLayout(row)

    @staticmethod
    def _label_for(op: AIEditOp) -> str:
        if op.op == AIEditOpKind.SET_PLAYER_FIELD:
            return (
                f"[{op.id}] set_player_field player[{op.player_index}].{op.field} "
                f"= {op.value!r} — {op.rationale or 'no rationale'}"
            )
        return (
            f"[{op.id}] replace_bytes @ 0x{op.offset:X} "
            f"{op.old_hex} → {op.new_hex} — {op.rationale or 'no rationale'}"
        )

    def selected_op_ids(self) -> list[str]:
        ids: list[str] = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item is None:
                continue
            if item.checkState() == Qt.CheckState.Checked:
                op_id = item.data(Qt.ItemDataRole.UserRole)
                if op_id:
                    ids.append(str(op_id))
        return ids
