"""Detected structures dock with confidence scores."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from app.models.analysis import DetectedStructure


class StructuresDock(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(
            ["Name", "Offset", "Length", "RecSize", "Count", "Confidence"]
        )
        self.tree.itemDoubleClicked.connect(self._on_double)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)

    def set_structures(self, structures: list[DetectedStructure]) -> None:
        self.tree.clear()
        for s in structures:
            item = QTreeWidgetItem(
                [
                    s.name,
                    f"0x{s.offset:08X}",
                    str(s.length),
                    str(s.record_size),
                    str(s.record_count),
                    f"{round(s.confidence * 100)}%",
                ]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, s.offset)
            item.setToolTip(0, s.notes)
            self.tree.addTopLevelItem(item)

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
