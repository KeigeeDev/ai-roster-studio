"""Hex / integer / float / string / sequence search bar."""

from __future__ import annotations

import struct

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)

from app.utils.search import BinarySearcher, BinarySearchQuery, SearchMode


class SearchBar(QWidget):
    hitsFound = Signal(list)  # list[int]
    jumpRequested = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._searcher = BinarySearcher()
        self._data = b""
        self._hits: list[int] = []
        self._hit_index = -1

        self.mode = QComboBox()
        for m in SearchMode:
            self.mode.addItem(m.value, m)
        self.query = QLineEdit()
        self.query.setPlaceholderText("Search hex / int / float / string / sequence")
        self.query.returnPressed.connect(self.search)
        self.le = QCheckBox("LE")
        self.le.setChecked(True)
        self.width = QComboBox()
        for w in (1, 2, 4, 8):
            self.width.addItem(f"u{w*8}", w)
        self.width.setCurrentIndex(2)
        self.btn = QPushButton("Find")
        self.btn.clicked.connect(self.search)
        self.next_btn = QPushButton("Next")
        self.next_btn.clicked.connect(self.next_hit)
        self.status = QLabel("")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.mode)
        layout.addWidget(self.query, 1)
        layout.addWidget(self.le)
        layout.addWidget(self.width)
        layout.addWidget(self.btn)
        layout.addWidget(self.next_btn)
        layout.addWidget(self.status)

    def set_data(self, data: bytes) -> None:
        self._data = data
        self._hits = []
        self._hit_index = -1
        self.status.setText("")

    def search(self) -> None:
        mode: SearchMode = self.mode.currentData()
        try:
            q = BinarySearchQuery(
                mode=mode,
                query=self.query.text(),
                little_endian=self.le.isChecked(),
                width=int(self.width.currentData()),
            )
            self._hits = self._searcher.find_all(self._data, q)
        except (ValueError, OverflowError, struct.error) as exc:
            self.status.setText(f"Invalid query: {exc}")
            self._hits = []
            return
        self._hit_index = 0 if self._hits else -1
        self.status.setText(f"{len(self._hits)} hit(s)")
        self.hitsFound.emit(self._hits)
        if self._hits:
            self.jumpRequested.emit(self._hits[0])

    def next_hit(self) -> None:
        if not self._hits:
            self.search()
            return
        self._hit_index = (self._hit_index + 1) % len(self._hits)
        self.jumpRequested.emit(self._hits[self._hit_index])
        self.status.setText(f"{self._hit_index + 1}/{len(self._hits)}")
