"""VS Code–style command palette (Ctrl+Shift+P)."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)


@dataclass(frozen=True)
class Command:
    id: str
    title: str
    shortcut: str = ""
    keywords: str = ""


class CommandPalette(QDialog):
    commandChosen = Signal(str)

    def __init__(self, commands: list[Command], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Command Palette")
        self.setModal(True)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.resize(560, 360)
        self._commands = commands

        self.input = QLineEdit()
        self.input.setPlaceholderText("Type a command…")
        self.input.textChanged.connect(self._filter)
        self.list = QListWidget()
        self.list.itemActivated.connect(self._activate)

        layout = QVBoxLayout(self)
        layout.addWidget(self.input)
        layout.addWidget(self.list)
        self._filter("")
        self.input.setFocus()

    def _filter(self, text: str) -> None:
        self.list.clear()
        needle = text.strip().lower()
        for cmd in self._commands:
            hay = f"{cmd.title} {cmd.id} {cmd.keywords} {cmd.shortcut}".lower()
            if needle and needle not in hay:
                continue
            label = cmd.title
            if cmd.shortcut:
                label = f"{cmd.title}    ({cmd.shortcut})"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, cmd.id)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            item = self.list.currentItem()
            if item:
                self._activate(item)
            return
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        if event.key() == Qt.Key.Key_Down:
            row = min(self.list.currentRow() + 1, self.list.count() - 1)
            self.list.setCurrentRow(row)
            return
        if event.key() == Qt.Key.Key_Up:
            row = max(self.list.currentRow() - 1, 0)
            self.list.setCurrentRow(row)
            return
        super().keyPressEvent(event)

    def _activate(self, item: QListWidgetItem) -> None:
        cmd_id = item.data(Qt.ItemDataRole.UserRole)
        self.commandChosen.emit(str(cmd_id))
        self.accept()
