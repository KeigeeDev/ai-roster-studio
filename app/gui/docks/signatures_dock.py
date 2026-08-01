"""Signature scan results dock."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from app.parser.signatures import SignatureMatch


class SignaturesDock(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Offset", "Pattern", "Length", "Confidence", "Tags"])
        self.tree.itemDoubleClicked.connect(self._on_double)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)

    def set_matches(self, matches: list[SignatureMatch]) -> None:
        self.tree.clear()
        for m in matches:
            item = QTreeWidgetItem(
                [
                    f"0x{m.offset:08X}",
                    m.pattern_name or m.pattern_id,
                    str(m.length),
                    f"{round(m.confidence * 100)}%",
                    ", ".join(m.tags),
                ]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, m.offset)
            item.setToolTip(0, m.pattern_id)
            self.tree.addTopLevelItem(item)

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
