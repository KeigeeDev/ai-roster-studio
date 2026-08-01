"""Bookmarks / annotations dock for reverse-engineering mode (hierarchical graph)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from app.models.annotations import Annotation


class BookmarksDock(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Offset", "Kind", "Title", "Detail"])
        self.tree.itemDoubleClicked.connect(self._on_double)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)

    def set_annotations(
        self,
        annotations: list[Annotation],
        *,
        relation_summaries: dict[str, str] | None = None,
    ) -> None:
        self.tree.clear()
        summaries = relation_summaries or {}
        by_id = {a.id: a for a in annotations}
        items: dict[str, QTreeWidgetItem] = {}

        def detail_for(a: Annotation) -> str:
            parts: list[str] = []
            if hasattr(a, "guessed_type"):
                parts.append(
                    f"{getattr(a, 'guessed_type', '')} conf={getattr(a, 'confidence', '')}"
                )
            elif a.body:
                parts.append(a.body)
            rel = summaries.get(a.id, "")
            if rel:
                parts.append(f"links: {rel}")
            return " | ".join(parts)

        def make_item(a: Annotation) -> QTreeWidgetItem:
            item = QTreeWidgetItem(
                [f"0x{a.offset:08X}", a.kind.value, a.title, detail_for(a)]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, a.offset)
            item.setData(0, Qt.ItemDataRole.UserRole + 1, a.id)
            return item

        # Create all items first.
        for a in annotations:
            items[a.id] = make_item(a)

        # Attach to parents when possible; otherwise top-level.
        for a in annotations:
            item = items[a.id]
            parent_id = a.parent_id
            if parent_id and parent_id in items and parent_id in by_id:
                items[parent_id].addChild(item)
            else:
                self.tree.addTopLevelItem(item)

        self.tree.expandAll()

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
