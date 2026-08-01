"""Bookmarks / annotations dock for reverse-engineering mode."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from app.models.annotations import Annotation


class BookmarksDock(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Offset", "Kind", "Title", "Detail"])
        self.tree.itemDoubleClicked.connect(self._on_double)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)

    def set_annotations(self, annotations: list[Annotation]) -> None:
        self.tree.clear()
        for a in annotations:
            detail = a.body
            if hasattr(a, "guessed_type"):
                detail = f"{getattr(a, 'guessed_type', '')} conf={getattr(a, 'confidence', '')}"
            item = QTreeWidgetItem(
                [f"0x{a.offset:08X}", a.kind.value, a.title, detail]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, a.offset)
            self.tree.addTopLevelItem(item)

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
