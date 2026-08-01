"""Professional hex viewer widget."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.utils.formatting import format_offset


class HexCanvas(QWidget):
    """Virtualized-ish hex canvas rendering a byte window."""

    offsetActivated = Signal(int)
    selectionChanged = Signal(int, int)  # start, length

    BYTES_PER_ROW = 16
    ROW_HEIGHT = 20

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._data = b""
        self._top_row = 0
        self._visible_rows = 40
        self._selection_start = 0
        self._selection_length = 0
        self._bookmarks: dict[int, str] = {}
        self._highlights: list[tuple[int, int, QColor]] = []
        self.setFont(QFont("Consolas", 11))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(200)

    def set_data(self, data: bytes) -> None:
        self._data = data
        self._top_row = 0
        self._selection_start = 0
        self._selection_length = 0
        self._update_height()
        self.update()

    def data(self) -> bytes:
        return self._data

    def set_bookmarks(self, bookmarks: dict[int, str]) -> None:
        self._bookmarks = bookmarks
        self.update()

    def set_highlights(self, highlights: list[tuple[int, int, QColor]]) -> None:
        self._highlights = highlights
        self.update()

    def jump_to(self, offset: int) -> None:
        if not self._data:
            return
        offset = max(0, min(offset, len(self._data) - 1))
        self._selection_start = offset
        self._selection_length = 1
        self._top_row = max(0, offset // self.BYTES_PER_ROW - self._visible_rows // 3)
        self.selectionChanged.emit(self._selection_start, self._selection_length)
        self.update()

    def select_range(self, start: int, length: int) -> None:
        self._selection_start = max(0, start)
        self._selection_length = max(0, length)
        self.selectionChanged.emit(self._selection_start, self._selection_length)
        self.update()

    def _update_height(self) -> None:
        rows = max(1, (len(self._data) + self.BYTES_PER_ROW - 1) // self.BYTES_PER_ROW)
        self.setMinimumHeight(min(rows, 64) * self.ROW_HEIGHT + 8)

    def wheelEvent(self, event) -> None:  # noqa: N802
        delta = event.angleDelta().y()
        step = -3 if delta > 0 else 3
        max_row = max(0, (len(self._data) + 15) // 16 - 1)
        self._top_row = max(0, min(max_row, self._top_row + step))
        self.update()
        event.accept()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        offset = self._offset_at(event.position().x(), event.position().y())
        if offset is not None:
            self._selection_start = offset
            self._selection_length = 1
            self.selectionChanged.emit(self._selection_start, self._selection_length)
            self.offsetActivated.emit(offset)
            self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._visible_rows = max(8, self.height() // self.ROW_HEIGHT)
        super().resizeEvent(event)

    def _offset_at(self, x: float, y: float) -> int | None:
        if not self._data:
            return None
        row = self._top_row + int(y // self.ROW_HEIGHT)
        # Approximate columns: offset(10) + gap + hex(~48) + gap + ascii
        # Clicking hex area:
        hex_x0 = 90
        col = int((x - hex_x0) // 24)
        if col < 0:
            col = 0
        if col >= self.BYTES_PER_ROW:
            # ASCII panel
            ascii_x0 = 90 + self.BYTES_PER_ROW * 24 + 16
            col = int(x - ascii_x0)
            col = max(0, min(self.BYTES_PER_ROW - 1, col // 10))
        offset = row * self.BYTES_PER_ROW + col
        if 0 <= offset < len(self._data):
            return offset
        return None

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#1e1e1e"))
        painter.setFont(self.font())
        fm = painter.fontMetrics()
        char_w = fm.horizontalAdvance("0")
        y0 = 0
        sel_start = self._selection_start
        sel_end = self._selection_start + max(self._selection_length, 0)

        for row_i in range(self._visible_rows):
            row = self._top_row + row_i
            offset = row * self.BYTES_PER_ROW
            if offset >= len(self._data):
                break
            y = y0 + row_i * self.ROW_HEIGHT + fm.ascent()
            # Offset column
            painter.setPen(QColor("#858585"))
            painter.drawText(8, y, format_offset(offset))

            # Bookmark marker
            if offset in self._bookmarks or any(
                offset <= b < offset + self.BYTES_PER_ROW for b in self._bookmarks
            ):
                painter.fillRect(0, row_i * self.ROW_HEIGHT, 4, self.ROW_HEIGHT, QColor("#cea700"))

            ascii_chars: list[str] = []
            for col in range(self.BYTES_PER_ROW):
                idx = offset + col
                if idx >= len(self._data):
                    break
                byte = self._data[idx]
                hx = f"{byte:02X}"
                x_hex = 90 + col * (char_w * 3)
                # Selection / highlight backgrounds
                if sel_start <= idx < sel_end:
                    painter.fillRect(
                        x_hex - 2,
                        row_i * self.ROW_HEIGHT,
                        char_w * 2 + 4,
                        self.ROW_HEIGHT,
                        QColor("#264f78"),
                    )
                for h_off, h_len, color in self._highlights:
                    if h_off <= idx < h_off + h_len:
                        painter.fillRect(
                            x_hex - 2,
                            row_i * self.ROW_HEIGHT,
                            char_w * 2 + 4,
                            self.ROW_HEIGHT,
                            color,
                        )
                        break
                painter.setPen(QColor("#dcdcaa") if 32 <= byte < 127 else QColor("#b5cea8"))
                painter.drawText(x_hex, y, hx)
                ascii_chars.append(chr(byte) if 32 <= byte < 127 else ".")

            ascii_x = 90 + self.BYTES_PER_ROW * (char_w * 3) + 20
            painter.setPen(QPen(QColor("#3f3f46")))
            painter.drawLine(
                ascii_x - 10,
                row_i * self.ROW_HEIGHT,
                ascii_x - 10,
                (row_i + 1) * self.ROW_HEIGHT,
            )
            painter.setPen(QColor("#ce9178"))
            painter.drawText(ascii_x, y, "".join(ascii_chars))


class HexViewer(QWidget):
    """Hex viewer with jump / status chrome."""

    offsetActivated = Signal(int)
    selectionChanged = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.canvas = HexCanvas()
        self.jump_edit = QLineEdit()
        self.jump_edit.setPlaceholderText("Jump to offset (hex, e.g. 0x100)")
        self.jump_edit.returnPressed.connect(self._on_jump)
        self.info = QLabel("No file loaded")
        self.info.setStyleSheet("color: #9cdcfe;")

        top = QHBoxLayout()
        top.addWidget(QLabel("Offset"))
        top.addWidget(self.jump_edit, 1)
        top.addWidget(self.info, 2)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.canvas)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(top)
        layout.addWidget(scroll, 1)

        self.canvas.offsetActivated.connect(self.offsetActivated.emit)
        self.canvas.selectionChanged.connect(self._on_selection)

    def set_data(self, data: bytes) -> None:
        self.canvas.set_data(data)
        self.info.setText(f"{len(data)} bytes")

    def jump_to(self, offset: int) -> None:
        self.canvas.jump_to(offset)
        self.jump_edit.setText(f"0x{offset:X}")

    def select_range(self, start: int, length: int) -> None:
        self.canvas.select_range(start, length)
        self.canvas.jump_to(start)

    def set_bookmarks(self, bookmarks: dict[int, str]) -> None:
        self.canvas.set_bookmarks(bookmarks)

    def set_highlights(self, highlights: list[tuple[int, int, QColor]]) -> None:
        self.canvas.set_highlights(highlights)

    def _on_jump(self) -> None:
        text = self.jump_edit.text().strip()
        try:
            offset = int(text, 16) if text.lower().startswith("0x") or any(
                c in "abcdefABCDEF" for c in text
            ) else int(text, 0)
        except ValueError:
            try:
                offset = int(text, 16)
            except ValueError:
                return
        self.jump_to(offset)

    def _on_selection(self, start: int, length: int) -> None:
        data = self.canvas.data()
        if not data or start >= len(data):
            return
        end = min(len(data), start + max(length, 1))
        chunk = data[start:end]
        preview = chunk[:16].hex(" ")
        u16 = (
            int.from_bytes(data[start : start + 2], "little")
            if start + 2 <= len(data)
            else "-"
        )
        u32 = (
            int.from_bytes(data[start : start + 4], "little")
            if start + 4 <= len(data)
            else "-"
        )
        self.info.setText(
            f"sel 0x{start:X} len={length} | {preview} | "
            f"u8={data[start]} u16le={u16} u32le={u32}"
        )
        self.selectionChanged.emit(start, length)
