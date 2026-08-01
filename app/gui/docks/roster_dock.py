"""Roster viewer / editor dock (Phase 4 viewer + Phase 5 field edits).

Players grid is populated from ``PlayerParseResult``. When editing is enabled,
Name / OVR / Height cells become editable and emit ``playerEdited``.
Teams / Coaches tabs stay empty until confirmed layouts land in docs/known_offsets.md.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.models.entities import Player
from app.models.player_parse import PlayerParseResult
from app.services.player_service import filter_players

_EMPTY_LAYOUT_MSG = (
    "No confirmed layout yet.\n"
    "See docs/known_offsets.md — Teams/Coaches parsers land after RE validation."
)

_COL_INDEX = 0
_COL_NAME = 1
_COL_OVR = 2
_COL_HEIGHT = 3
_COL_OFFSET = 4
_COL_LENGTH = 5

_EDITABLE_COLS = {_COL_NAME, _COL_OVR, _COL_HEIGHT}
_ROLE_RANGE = Qt.ItemDataRole.UserRole
_ROLE_PLAYER_INDEX = Qt.ItemDataRole.UserRole + 1
_ROLE_FIELD = Qt.ItemDataRole.UserRole + 2


class RosterDock(QWidget):
    """Filterable players grid with jump-to-hex and optional field editing."""

    jumpRequested = Signal(int, int)  # offset, length
    playerEdited = Signal(int, str, object)  # player_index, field, value

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._result: PlayerParseResult | None = None
        self._players: list[Player] = []
        self._editing = False
        self._suppress_item_changed = False

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_players_tab(), "Players")
        self.tabs.addTab(self._empty_tab("Teams"), "Teams")
        self.tabs.addTab(self._empty_tab("Coaches"), "Coaches")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.tabs)

        self._status = QLabel("No players parsed")
        layout.addWidget(self._status)

    def _build_players_tab(self) -> QWidget:
        panel = QWidget()
        v = QVBoxLayout(panel)
        v.setContentsMargins(0, 0, 0, 0)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter by name, index, or overall…")
        self.filter_edit.textChanged.connect(self._apply_filter)
        v.addWidget(self.filter_edit)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Index", "Name", "OVR", "Height", "Offset", "Length"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        header.setSectionResizeMode(_COL_NAME, QHeaderView.ResizeMode.Stretch)
        self.table.cellDoubleClicked.connect(self._on_double_click)
        self.table.itemChanged.connect(self._on_item_changed)
        v.addWidget(self.table, 1)
        return panel

    @staticmethod
    def _empty_tab(kind: str) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        label = QLabel(_EMPTY_LAYOUT_MSG)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        label.setObjectName(f"roster_empty_{kind.lower()}")
        layout.addWidget(label)
        layout.addStretch(1)
        return panel

    def set_editing_enabled(self, enabled: bool) -> None:
        self._editing = enabled
        if enabled:
            self.table.setEditTriggers(
                QAbstractItemView.EditTrigger.DoubleClicked
                | QAbstractItemView.EditTrigger.EditKeyPressed
            )
        else:
            self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._refresh_status_suffix()

    def set_result(self, result: PlayerParseResult | None) -> None:
        self._result = result
        self._players = list(result.players) if result is not None else []
        self._refresh_status_suffix()
        self.filter_edit.blockSignals(True)
        self.filter_edit.clear()
        self.filter_edit.blockSignals(False)
        self._apply_filter()

    def clear(self) -> None:
        self.set_result(None)

    def _refresh_status_suffix(self) -> None:
        if self._result is None:
            self._status.setText("No players parsed")
            return
        mode = "editing" if self._editing else "read-only"
        self._status.setText(
            f"{self._result.record_count} players · {self._result.profile} · "
            f"table @ 0x{self._result.table_offset:X} · {mode}"
        )

    def _apply_filter(self) -> None:
        needle = self.filter_edit.text()
        rows = filter_players(self._players, needle)
        sorting = self.table.isSortingEnabled()
        self._suppress_item_changed = True
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        for player in rows:
            self._append_row(player)
        self.table.setSortingEnabled(sorting)
        self._suppress_item_changed = False

    def _append_row(self, player: Player) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)

        index = player.index if player.index is not None else -1
        name = (player.first_name + " " + player.last_name).strip() or player.last_name
        if player.ratings and player.ratings.overall is not None:
            overall: int | str = player.ratings.overall
        else:
            overall = ""
        height = player.height if player.height is not None else ""
        offset = player.raw_offset if player.raw_offset is not None else 0
        length = player.raw_length if player.raw_length is not None else 1

        cells = [
            (_COL_INDEX, str(index), index, None),
            (_COL_NAME, name, name.lower(), "name"),
            (_COL_OVR, str(overall), int(overall) if overall != "" else -1, "overall"),
            (
                _COL_HEIGHT,
                str(height),
                int(height) if height != "" else -1,
                "height_inches",
            ),
            (_COL_OFFSET, f"0x{offset:08X}", offset, None),
            (_COL_LENGTH, str(length), length, None),
        ]
        for col, text, sort_key, field in cells:
            item = QTableWidgetItem(text)
            item.setData(_ROLE_RANGE, (offset, length))
            item.setData(Qt.ItemDataRole.EditRole, sort_key)
            item.setData(_ROLE_PLAYER_INDEX, index)
            item.setData(_ROLE_FIELD, field)
            flags = (
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
            )
            if self._editing and col in _EDITABLE_COLS:
                flags |= Qt.ItemFlag.ItemIsEditable
            item.setFlags(flags)
            if col in {_COL_INDEX, _COL_OVR, _COL_HEIGHT, _COL_LENGTH}:
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
            self.table.setItem(row, col, item)

    def _on_double_click(self, row: int, col: int) -> None:
        if self._editing and col in _EDITABLE_COLS:
            return  # let the table begin an in-place edit
        item = self.table.item(row, _COL_OFFSET)
        if item is None:
            return
        data = item.data(_ROLE_RANGE)
        if not data:
            return
        offset, length = data
        self.jumpRequested.emit(int(offset), max(1, int(length)))

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._suppress_item_changed or not self._editing:
            return
        field = item.data(_ROLE_FIELD)
        player_index = item.data(_ROLE_PLAYER_INDEX)
        if field is None or player_index is None:
            return
        text = item.text().strip()
        if field == "name":
            self.playerEdited.emit(int(player_index), "name", text)
            return
        if field == "overall":
            try:
                value: object = int(text)
            except ValueError:
                self._reload_row_text(item)
                return
            self.playerEdited.emit(int(player_index), "overall", value)
            return
        if field == "height_inches":
            try:
                value = int(text)
            except ValueError:
                self._reload_row_text(item)
                return
            self.playerEdited.emit(int(player_index), "height_inches", value)

    def _reload_row_text(self, item: QTableWidgetItem) -> None:
        """Revert a bad cell edit by re-applying the current filter/data."""
        self._apply_filter()
