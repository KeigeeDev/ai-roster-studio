"""Byte diff viewer widget."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.diff import DiffKind, DiffReport
from app.utils.formatting import format_offset


class DiffViewer(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.summary = QLabel("Load two rosters to compare.")
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Offset", "Kind", "Length", "A", "B"])
        self.tree.itemDoubleClicked.connect(self._on_double)

        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(self.tree)

    def set_report(self, report: DiffReport) -> None:
        self.tree.clear()
        self.summary.setText(
            f"A={report.size_a} B={report.size_b} | "
            f"changed={report.changed_bytes} added={report.added_bytes} "
            f"removed={report.removed_bytes} | similarity={report.similarity:.2%} "
            f"| identical={report.identical}"
        )
        colors = {
            DiffKind.CHANGED: QColor("#c27a00"),
            DiffKind.ADDED: QColor("#2ea043"),
            DiffKind.REMOVED: QColor("#f14c4c"),
            DiffKind.EQUAL: QColor("#888888"),
        }
        for hunk in report.hunks[:2000]:
            item = QTreeWidgetItem(
                [
                    f"0x{format_offset(hunk.offset)}",
                    hunk.kind.value,
                    str(hunk.length),
                    hunk.a_bytes[:8].hex(" "),
                    hunk.b_bytes[:8].hex(" "),
                ]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, hunk.offset)
            color = colors.get(hunk.kind, QColor("#ffffff"))
            item.setForeground(1, color)
            self.tree.addTopLevelItem(item)

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
