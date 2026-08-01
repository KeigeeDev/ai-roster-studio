"""String extractor dock — clickable offsets."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.analysis import StringEntry


class StringsDock(QWidget):
    jumpRequested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._all: list[StringEntry] = []
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter strings…")
        self.filter_edit.textChanged.connect(self._apply_filter)
        self.sort_mode = QComboBox()
        self.sort_mode.addItems(["Offset", "Length", "ASCII", "Unicode"])
        self.sort_mode.currentTextChanged.connect(self._apply_filter)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Offset", "Len", "Enc", "Value"])
        self.tree.itemDoubleClicked.connect(self._on_double)

        top = QHBoxLayout()
        top.addWidget(self.filter_edit, 1)
        top.addWidget(self.sort_mode)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.tree)

    def set_strings(self, strings: list[StringEntry]) -> None:
        self._all = list(strings)
        self._apply_filter()

    def _apply_filter(self) -> None:
        needle = self.filter_edit.text().lower()
        items = [s for s in self._all if needle in s.value.lower()]
        mode = self.sort_mode.currentText()
        if mode == "Length":
            items.sort(key=lambda s: -s.length)
        elif mode == "ASCII":
            items = [s for s in items if s.encoding == "ascii"]
            items.sort(key=lambda s: s.value.lower())
        elif mode == "Unicode":
            items = [s for s in items if s.encoding.startswith("utf-16")]
            items.sort(key=lambda s: s.value.lower())
        else:
            items.sort(key=lambda s: s.offset)
        self.tree.clear()
        for s in items[:5000]:
            item = QTreeWidgetItem(
                [f"0x{s.offset:08X}", str(s.length), s.encoding, s.value[:120]]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, s.offset)
            self.tree.addTopLevelItem(item)

    def _on_double(self, item: QTreeWidgetItem, _col: int) -> None:
        offset = item.data(0, Qt.ItemDataRole.UserRole)
        if offset is not None:
            self.jumpRequested.emit(int(offset))
