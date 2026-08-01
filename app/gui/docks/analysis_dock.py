"""Analysis overview dock."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from app.models.analysis import AnalysisReport


class AnalysisDock(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.header = QLabel("No analysis")
        self.header.setWordWrap(True)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Property", "Value"])
        self.tree.itemDoubleClicked.connect(self._on_double)
        layout = QVBoxLayout(self)
        layout.addWidget(self.header)
        layout.addWidget(self.tree)

    def set_report(self, report: AnalysisReport) -> None:
        fi = report.file_info
        self.header.setText(
            f"{fi.path}\n{fi.size} bytes | SHA {fi.sha256[:16]}… | "
            f"endian={fi.endianness.value} | magic={fi.magic_hex}"
        )
        self.tree.clear()
        stats = QTreeWidgetItem(["Statistics", ""])
        for k, v in report.statistics.items():
            stats.addChild(QTreeWidgetItem([str(k), str(v)]))
        self.tree.addTopLevelItem(stats)

        nulls = QTreeWidgetItem(["Null regions", str(len(report.null_regions))])
        for r in report.null_regions[:100]:
            child = QTreeWidgetItem([f"0x{r.offset:08X}", f"len={r.length}"])
            child.setData(0, Qt.ItemDataRole.UserRole, r.offset)
            nulls.addChild(child)
        self.tree.addTopLevelItem(nulls)

        ptrs = QTreeWidgetItem(["Pointer candidates", str(len(report.pointers))])
        for p in report.pointers[:100]:
            child = QTreeWidgetItem(
                [f"0x{p.offset:08X}", f"→ 0x{p.value:X} ({p.confidence:.0%})"]
            )
            child.setData(0, Qt.ItemDataRole.UserRole, p.offset)
            ptrs.addChild(child)
        self.tree.addTopLevelItem(ptrs)

        notes = QTreeWidgetItem(["Notes", str(len(report.notes))])
        for n in report.notes:
            notes.addChild(QTreeWidgetItem([n, ""]))
        self.tree.addTopLevelItem(notes)
        self.tree.expandToDepth(0)

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
