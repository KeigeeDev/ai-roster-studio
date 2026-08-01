"""Plugin Marketplace dock — browse catalog, install/enable/disable (Phase 7)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.marketplace.models import MarketplaceListing, PluginInstallState

_COL_NAME = 0
_COL_CATEGORY = 1
_COL_VERSION = 2
_COL_STATE = 3


class MarketplaceDock(QWidget):
    """Table of catalog plugins with install/enable actions."""

    installRequested = Signal(str)
    uninstallRequested = Signal(str)
    enableRequested = Signal(str)
    disableRequested = Signal(str)
    statusRequested = Signal(str)
    refreshRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._listings: list[MarketplaceListing] = []
        self._selected_id: str | None = None

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Category", "Version", "State"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._on_selection)

        self.detail = QLabel("Select a plugin from the marketplace catalog.")
        self.detail.setWordWrap(True)
        self.detail.setObjectName("marketplace_detail")

        self.install_btn = QPushButton("Install")
        self.uninstall_btn = QPushButton("Uninstall")
        self.enable_btn = QPushButton("Enable")
        self.disable_btn = QPushButton("Disable")
        self.status_btn = QPushButton("Status")
        self.refresh_btn = QPushButton("Refresh")

        self.install_btn.clicked.connect(self._emit_install)
        self.uninstall_btn.clicked.connect(self._emit_uninstall)
        self.enable_btn.clicked.connect(self._emit_enable)
        self.disable_btn.clicked.connect(self._emit_disable)
        self.status_btn.clicked.connect(self._emit_status)
        self.refresh_btn.clicked.connect(self.refreshRequested.emit)

        buttons = QHBoxLayout()
        for btn in (
            self.install_btn,
            self.uninstall_btn,
            self.enable_btn,
            self.disable_btn,
            self.status_btn,
            self.refresh_btn,
        ):
            buttons.addWidget(btn)
        buttons.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.detail)
        layout.addLayout(buttons)
        self._update_buttons()

    def set_listings(self, listings: list[MarketplaceListing]) -> None:
        self._listings = list(listings)
        selected = self._selected_id
        self.table.setRowCount(0)
        for listing in self._listings:
            row = self.table.rowCount()
            self.table.insertRow(row)
            cells = [
                listing.entry.name,
                listing.entry.category,
                listing.entry.version,
                listing.state.value,
            ]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, listing.entry.id)
                self.table.setItem(row, col, item)
        if selected:
            for row in range(self.table.rowCount()):
                name_item = self.table.item(row, _COL_NAME)
                if name_item is not None and name_item.data(Qt.ItemDataRole.UserRole) == selected:
                    self.table.selectRow(row)
                    break
        self._on_selection()

    def _selected_listing(self) -> MarketplaceListing | None:
        model = self.table.selectionModel()
        rows = model.selectedRows() if model is not None else []
        if not rows:
            return None
        row = rows[0].row()
        item = self.table.item(row, _COL_NAME)
        if item is None:
            return None
        plugin_id = item.data(Qt.ItemDataRole.UserRole)
        for listing in self._listings:
            if listing.entry.id == plugin_id:
                return listing
        return None

    def _on_selection(self) -> None:
        listing = self._selected_listing()
        self._selected_id = listing.entry.id if listing else None
        if listing is None:
            self.detail.setText("Select a plugin from the marketplace catalog.")
        else:
            e = listing.entry
            self.detail.setText(
                f"<b>{e.name}</b> — {e.description.strip()} "
                f"<i>({listing.state.value})</i>"
            )
        self._update_buttons()

    def _update_buttons(self) -> None:
        listing = self._selected_listing()
        if listing is None:
            self.install_btn.setEnabled(False)
            self.uninstall_btn.setEnabled(False)
            self.enable_btn.setEnabled(False)
            self.disable_btn.setEnabled(False)
            self.status_btn.setEnabled(False)
            return
        installed = listing.state != PluginInstallState.AVAILABLE
        enabled = listing.state == PluginInstallState.ENABLED
        self.install_btn.setEnabled(not installed)
        self.uninstall_btn.setEnabled(installed)
        self.enable_btn.setEnabled(installed and not enabled)
        self.disable_btn.setEnabled(enabled)
        self.status_btn.setEnabled(True)

    def _emit_install(self) -> None:
        if self._selected_id:
            self.installRequested.emit(self._selected_id)

    def _emit_uninstall(self) -> None:
        if self._selected_id:
            self.uninstallRequested.emit(self._selected_id)

    def _emit_enable(self) -> None:
        if self._selected_id:
            self.enableRequested.emit(self._selected_id)

    def _emit_disable(self) -> None:
        if self._selected_id:
            self.disableRequested.emit(self._selected_id)

    def _emit_status(self) -> None:
        if self._selected_id:
            self.statusRequested.emit(self._selected_id)
