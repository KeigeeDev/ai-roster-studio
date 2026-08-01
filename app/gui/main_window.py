"""Main application window — Roster Inspector + RE Toolkit shell."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app import __app_name__, __phase__, __version__
from app.gui.commands.registry import (
    CMD_ANALYZE,
    CMD_APPLY_HINTS,
    CMD_BOOKMARK,
    CMD_COMPARE,
    CMD_ENABLE_EDITING,
    CMD_EXPORT,
    CMD_EXPORT_ANNOTATIONS,
    CMD_EXPORT_PACK,
    CMD_EXPORT_PLAYERS,
    CMD_FOCUS_ROSTER,
    CMD_GENERATE_REPORT,
    CMD_IMPORT_ANNOTATIONS,
    CMD_IMPORT_PACK,
    CMD_LINK_ANNOTATIONS,
    CMD_LOAD_PATTERNS,
    CMD_MARKETPLACE,
    CMD_OPEN,
    CMD_OPEN_SECONDARY,
    CMD_PARSE_PLAYERS,
    CMD_PROPOSE_AI_EDITS,
    CMD_REDO,
    CMD_RUN_AI,
    CMD_SAVE,
    CMD_SAVE_AS,
    CMD_SCAN_SIGNATURES,
    CMD_SEARCH,
    CMD_UNDO,
    default_commands,
)
from app.gui.dialogs.ai_edit_dialog import AIEditApprovalDialog
from app.gui.dialogs.annotation_dialogs import (
    BookmarkDialog,
    FieldGuessDialog,
    LinkAnnotationsDialog,
)
from app.gui.docks.ai_dock import AIDock
from app.gui.docks.analysis_dock import AnalysisDock
from app.gui.docks.bookmarks_dock import BookmarksDock
from app.gui.docks.marketplace_dock import MarketplaceDock
from app.gui.docks.roster_dock import RosterDock
from app.gui.docks.signatures_dock import SignaturesDock
from app.gui.docks.strings_dock import StringsDock
from app.gui.docks.structures_dock import StructuresDock
from app.gui.widgets.command_palette import CommandPalette
from app.gui.widgets.diff_viewer import DiffViewer
from app.gui.widgets.hex_viewer import HexViewer
from app.gui.widgets.search_bar import SearchBar
from app.marketplace.models import MarketplaceError
from app.models.ai_edits import AIEditError
from app.models.edits import EditError, PlayerFieldEdit
from app.plugins.base import PluginContext
from app.services.container import ServiceContainer


class MainWindow(QMainWindow):
    def __init__(self, container: ServiceContainer) -> None:
        super().__init__()
        self.container = container
        self._current_offset = 0
        self.setWindowTitle(f"{__app_name__} — {__phase__} v{__version__}")
        self.resize(1400, 900)

        self._init_central()
        self._init_docks()
        self._init_ribbon()
        self._init_menus()
        self._init_status()
        self._init_shortcuts()
        self._load_plugins()

    # ------------------------------------------------------------------ UI

    def _init_central(self) -> None:
        self.tabs = QTabWidget()
        inspector = QWidget()
        layout = QVBoxLayout(inspector)
        self.search_bar = SearchBar()
        self.hex_viewer = HexViewer()
        layout.addWidget(self.search_bar)
        layout.addWidget(self.hex_viewer, 1)
        self.tabs.addTab(inspector, "Inspector")

        self.diff_viewer = DiffViewer()
        self.tabs.addTab(self.diff_viewer, "Diff")

        self.setCentralWidget(self.tabs)

        self.hex_viewer.offsetActivated.connect(self._on_offset)
        self.hex_viewer.selectionChanged.connect(self._on_selection)
        self.search_bar.jumpRequested.connect(self.hex_viewer.jump_to)
        self.diff_viewer.jumpRequested.connect(self._jump_from_diff)

    def _init_docks(self) -> None:
        self.analysis_dock_w = AnalysisDock()
        self.structures_dock_w = StructuresDock()
        self.strings_dock_w = StringsDock()
        self.bookmarks_dock_w = BookmarksDock()
        self.signatures_dock_w = SignaturesDock()
        self.roster_dock_w = RosterDock()
        self.marketplace_dock_w = MarketplaceDock()
        self.ai_dock_w = AIDock(self.container.ai_registry)

        self._dock_widgets: dict[str, QDockWidget] = {}
        for title, widget, area in (
            ("Analysis", self.analysis_dock_w, Qt.DockWidgetArea.RightDockWidgetArea),
            ("Structures", self.structures_dock_w, Qt.DockWidgetArea.RightDockWidgetArea),
            ("Signatures", self.signatures_dock_w, Qt.DockWidgetArea.RightDockWidgetArea),
            ("Strings", self.strings_dock_w, Qt.DockWidgetArea.BottomDockWidgetArea),
            ("Roster", self.roster_dock_w, Qt.DockWidgetArea.LeftDockWidgetArea),
            ("Bookmarks", self.bookmarks_dock_w, Qt.DockWidgetArea.LeftDockWidgetArea),
            ("Marketplace", self.marketplace_dock_w, Qt.DockWidgetArea.RightDockWidgetArea),
            ("AI Assistant", self.ai_dock_w, Qt.DockWidgetArea.LeftDockWidgetArea),
        ):
            dock = QDockWidget(title, self)
            dock.setObjectName(f"dock_{title.lower().replace(' ', '_')}")
            dock.setWidget(widget)
            dock.setFeatures(
                QDockWidget.DockWidgetFeature.DockWidgetMovable
                | QDockWidget.DockWidgetFeature.DockWidgetFloatable
                | QDockWidget.DockWidgetFeature.DockWidgetClosable
            )
            self.addDockWidget(area, dock)
            self._dock_widgets[title] = dock

        for w in (
            self.analysis_dock_w,
            self.structures_dock_w,
            self.strings_dock_w,
            self.bookmarks_dock_w,
            self.signatures_dock_w,
        ):
            w.jumpRequested.connect(self.hex_viewer.jump_to)
        self.roster_dock_w.jumpRequested.connect(self._jump_roster_record)
        self.roster_dock_w.playerEdited.connect(self._on_player_edited)
        self.ai_dock_w.proposeEditsRequested.connect(self.propose_ai_edits)
        self.marketplace_dock_w.installRequested.connect(self._marketplace_install)
        self.marketplace_dock_w.uninstallRequested.connect(self._marketplace_uninstall)
        self.marketplace_dock_w.enableRequested.connect(self._marketplace_enable)
        self.marketplace_dock_w.disableRequested.connect(self._marketplace_disable)
        self.marketplace_dock_w.statusRequested.connect(self._marketplace_status)
        self.marketplace_dock_w.refreshRequested.connect(self._refresh_marketplace)

    def _init_ribbon(self) -> None:
        """Ribbon-style toolbar groups for primary actions."""
        ribbon = QToolBar("Ribbon")
        ribbon.setMovable(False)
        ribbon.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, ribbon)

        actions = [
            ("Open", self.open_roster, "Ctrl+O"),
            ("Analyze", self.analyze_roster, "Ctrl+Shift+A"),
            ("Players", self.parse_players, "Ctrl+Shift+Y"),
            ("Edit", self.enable_editing, "Ctrl+Shift+E"),
            ("Save", self.save_roster, "Ctrl+S"),
            ("Undo", self.undo_edit, "Ctrl+Z"),
            ("AI Edit", self.propose_ai_edits, "Ctrl+Shift+G"),
            ("Plugins", self.show_marketplace, "Ctrl+Shift+M"),
            ("Compare", self.compare_rosters, "Ctrl+D"),
            ("Bookmark", self.add_bookmark, "Ctrl+B"),
            ("Signatures", self.scan_signatures, None),
            ("Export", self.export_analysis, "Ctrl+E"),
            ("Run AI", self.run_ai, "Ctrl+Shift+I"),
            ("Report", self.export_analysis, None),
            ("Field Guess", self.add_field_guess, None),
        ]
        for title, slot, shortcut in actions:
            act = QAction(title, self)
            if shortcut:
                act.setShortcut(QKeySequence(shortcut))
            act.triggered.connect(slot)
            ribbon.addAction(act)
            if title in {"Save", "Compare", "Export"}:
                ribbon.addSeparator()

    def _init_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        file_menu.addAction("Open Roster…", self.open_roster, QKeySequence.StandardKey.Open)
        file_menu.addAction("Open Roster B (Diff)…", self.open_secondary)
        file_menu.addSeparator()
        self.recent_menu = file_menu.addMenu("Recent Files")
        self._rebuild_recent_menu()
        file_menu.addSeparator()
        file_menu.addAction("Enable Editing", self.enable_editing, "Ctrl+Shift+E")
        file_menu.addAction("Save Roster", self.save_roster, QKeySequence.StandardKey.Save)
        file_menu.addAction("Save Roster As…", self.save_roster_as, "Ctrl+Shift+S")
        file_menu.addSeparator()
        file_menu.addAction("Export Analysis…", self.export_analysis)
        file_menu.addAction("Export Players JSON…", self.export_players)
        file_menu.addAction("Export Annotations…", self.export_annotations)
        file_menu.addAction("Import Annotations…", self.import_annotations)
        file_menu.addAction("Export Finding Pack…", self.export_finding_pack)
        file_menu.addAction("Import Finding Pack…", self.import_finding_pack)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)

        edit_menu = self.menuBar().addMenu("&Edit")
        edit_menu.addAction("Undo", self.undo_edit, QKeySequence.StandardKey.Undo)
        edit_menu.addAction("Redo", self.redo_edit, "Ctrl+Shift+Z")
        edit_menu.addSeparator()
        edit_menu.addAction("Enable Editing", self.enable_editing, "Ctrl+Shift+E")
        edit_menu.addAction("Propose AI Edits…", self.propose_ai_edits, "Ctrl+Shift+G")

        plugins_menu = self.menuBar().addMenu("&Plugins")
        plugins_menu.addAction(
            "Marketplace…", self.show_marketplace, "Ctrl+Shift+M"
        )

        tools = self.menuBar().addMenu("&Tools")
        tools.addAction("Analyze", self.analyze_roster)
        tools.addAction("Parse Players", self.parse_players, "Ctrl+Shift+Y")
        tools.addAction("Show Roster Viewer", self.focus_roster, "Ctrl+Shift+R")
        tools.addAction("Compare", self.compare_rosters)
        tools.addAction("Command Palette…", self.show_command_palette, "Ctrl+Shift+P")
        tools.addAction("Search Everywhere…", self.focus_search, "Ctrl+F")

        re_menu = self.menuBar().addMenu("&Reverse Eng")
        re_menu.addAction("Bookmark…", self.add_bookmark)
        re_menu.addAction("Field Guess…", self.add_field_guess)
        re_menu.addAction("Add Note…", self.add_note)
        re_menu.addAction("Link Annotations…", self.link_annotations)
        re_menu.addSeparator()
        re_menu.addAction("Scan Signatures", self.scan_signatures)
        re_menu.addAction("Load Pattern Set…", self.load_pattern_set)
        re_menu.addAction("Apply Field Hints as Guesses", self.apply_field_hints)
        re_menu.addSeparator()
        re_menu.addAction("Export Finding Pack…", self.export_finding_pack)
        re_menu.addAction("Import Finding Pack…", self.import_finding_pack)

        help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction("About", self.show_about)

    def _init_status(self) -> None:
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.status_file = QLabel("No file")
        self.status_offset = QLabel("Offset: —")
        self.status_phase = QLabel(__phase__)
        sb.addWidget(self.status_file, 1)
        sb.addPermanentWidget(self.status_offset)
        sb.addPermanentWidget(self.status_phase)

    def _init_shortcuts(self) -> None:
        palette = QAction(self)
        palette.setShortcut(QKeySequence("Ctrl+Shift+P"))
        palette.triggered.connect(self.show_command_palette)
        self.addAction(palette)

    def _load_plugins(self) -> None:
        self.container.plugin_manager.discover_builtin()
        ctx = PluginContext(services=self.container)
        self.container.plugin_manager.activate_all(ctx)
        market = self.container.marketplace_service
        market.set_context(ctx)
        market.restore_installed()
        self._refresh_marketplace()

    def show_marketplace(self) -> None:
        dock = self._dock_widgets.get("Marketplace")
        if dock is None:
            return
        dock.show()
        dock.raise_()
        self._refresh_marketplace()

    def _refresh_marketplace(self) -> None:
        self.marketplace_dock_w.set_listings(
            self.container.marketplace_service.listings()
        )

    def _marketplace_install(self, plugin_id: str) -> None:
        try:
            self.container.marketplace_service.install(plugin_id)
        except MarketplaceError as exc:
            QMessageBox.warning(self, "Install failed", str(exc))
            return
        self._refresh_marketplace()
        self.statusBar().showMessage(f"Installed plugin {plugin_id}", 5000)

    def _marketplace_uninstall(self, plugin_id: str) -> None:
        try:
            self.container.marketplace_service.uninstall(plugin_id)
        except MarketplaceError as exc:
            QMessageBox.warning(self, "Uninstall failed", str(exc))
            return
        self._refresh_marketplace()
        self.statusBar().showMessage(f"Uninstalled plugin {plugin_id}", 5000)

    def _marketplace_enable(self, plugin_id: str) -> None:
        try:
            self.container.marketplace_service.enable(plugin_id)
        except MarketplaceError as exc:
            QMessageBox.warning(self, "Enable failed", str(exc))
            return
        self._refresh_marketplace()
        self.statusBar().showMessage(f"Enabled plugin {plugin_id}", 4000)

    def _marketplace_disable(self, plugin_id: str) -> None:
        try:
            self.container.marketplace_service.disable(plugin_id)
        except MarketplaceError as exc:
            QMessageBox.warning(self, "Disable failed", str(exc))
            return
        self._refresh_marketplace()
        self.statusBar().showMessage(f"Disabled plugin {plugin_id}", 4000)

    def _marketplace_status(self, plugin_id: str) -> None:
        try:
            msg = self.container.marketplace_service.status_message(plugin_id)
        except MarketplaceError as exc:
            QMessageBox.warning(self, "Plugin status", str(exc))
            return
        QMessageBox.information(self, "Plugin status", msg)

    # -------------------------------------------------------------- actions

    def _rebuild_recent_menu(self) -> None:
        self.recent_menu.clear()
        for path in self.container.roster_service.recent.list():
            self.recent_menu.addAction(path, lambda p=path: self._open_path(p))

    def open_roster(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open ROS Roster",
            "",
            "Roster Files (*.ros *.ROS);;All Files (*)",
        )
        if path:
            self._open_path(path)

    def open_secondary(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Roster B",
            "",
            "Roster Files (*.ros *.ROS);;All Files (*)",
        )
        if path:
            self.container.roster_service.open_secondary(path)
            self.statusBar().showMessage(f"Loaded roster B: {path}", 5000)
            self._rebuild_recent_menu()

    def _open_path(self, path: str) -> None:
        try:
            roster = self.container.roster_service.open(path)
        except OSError as exc:
            QMessageBox.critical(self, "Open failed", str(exc))
            return
        self.container.edit_service.clear_history()
        self.roster_dock_w.set_editing_enabled(False)
        self.hex_viewer.set_data(roster.data)
        self.search_bar.set_data(roster.data)
        self.status_file.setText(f"{roster.name} ({roster.size} bytes)")
        self.statusBar().showMessage(f"Opened {path}", 4000)
        self._rebuild_recent_menu()
        self.container.annotation_service.clear()
        self._refresh_bookmarks()
        self.signatures_dock_w.set_matches([])
        self.roster_dock_w.clear()
        # Auto-analyze on open for inspector UX.
        self.analyze_roster()

    def enable_editing(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Enable Editing", "Open a roster first.")
            return
        if roster.player_parse is None:
            self.parse_players(silent=True)
        if roster.player_parse is None:
            QMessageBox.warning(
                self,
                "Enable Editing",
                "No confirmed player layout matched this file.\n"
                "Editing confirmed fields requires a parsed synthetic_v1 (or later) layout.",
            )
            return
        self.container.edit_service.enable_editing(roster)
        self.roster_dock_w.set_editing_enabled(True)
        self.status_file.setText(f"{roster.name} ({roster.size} bytes) [editing]")
        self.statusBar().showMessage(
            "Editing enabled — double-click Name / OVR / Height. "
            "Save writes a .bak backup.",
            8000,
        )

    def save_roster(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Save", "Open a roster first.")
            return
        if roster.read_only and not roster.dirty:
            QMessageBox.information(
                self,
                "Save",
                "Roster is read-only with no changes. Enable editing first.",
            )
            return
        try:
            path = self.container.edit_service.save(roster, backup=True)
        except (OSError, EditError) as exc:
            QMessageBox.critical(self, "Save failed", str(exc))
            return
        self.status_file.setText(f"{roster.name} ({roster.size} bytes) [editing]")
        self.statusBar().showMessage(f"Saved {path} (backup created)", 6000)

    def save_roster_as(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Save As", "Open a roster first.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Roster As",
            roster.name,
            "Roster Files (*.ros *.ROS);;All Files (*)",
        )
        if not path:
            return
        try:
            # Saving to a new path: backup only if overwriting an existing file.
            out = self.container.edit_service.save(roster, path, backup=True)
        except (OSError, EditError) as exc:
            QMessageBox.critical(self, "Save As failed", str(exc))
            return
        self.container.roster_service.recent.add(str(out))
        self._rebuild_recent_menu()
        self.status_file.setText(f"{roster.name} ({roster.size} bytes) [editing]")
        self.statusBar().showMessage(f"Saved as {out}", 6000)

    def undo_edit(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            return
        try:
            txn = self.container.edit_service.undo(roster)
        except EditError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self._refresh_after_edit(roster)
        self.statusBar().showMessage(
            f"Undo: {txn.description or len(txn.patches)} patch(es)", 4000
        )

    def redo_edit(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            return
        try:
            txn = self.container.edit_service.redo(roster)
        except EditError as exc:
            self.statusBar().showMessage(str(exc), 4000)
            return
        self._refresh_after_edit(roster)
        self.statusBar().showMessage(
            f"Redo: {txn.description or len(txn.patches)} patch(es)", 4000
        )

    def _on_player_edited(self, player_index: int, field: str, value: object) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            return
        payload: dict[str, object] = {"player_index": player_index, field: value}
        try:
            edit = PlayerFieldEdit.model_validate(payload)
            self.container.edit_service.edit_player(roster, edit)
        except (EditError, ValueError) as exc:
            QMessageBox.warning(self, "Edit rejected", str(exc))
            if roster.player_parse is not None:
                self.roster_dock_w.set_result(roster.player_parse)
            return
        self._refresh_after_edit(roster)
        self.statusBar().showMessage(
            f"Edited player[{player_index}] {field}={value!r}", 5000
        )

    def _refresh_after_edit(self, roster: object) -> None:
        from app.models.roster_file import RosterFile

        assert isinstance(roster, RosterFile)
        self.hex_viewer.set_data(roster.data)
        self.search_bar.set_data(roster.data)
        if roster.player_parse is not None:
            self.roster_dock_w.set_result(roster.player_parse)
        dirty = " *" if roster.dirty else ""
        mode = "editing" if not roster.read_only else "read-only"
        self.status_file.setText(f"{roster.name} ({roster.size} bytes) [{mode}]{dirty}")

    def analyze_roster(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Analyze", "Open a roster first.")
            return
        self.statusBar().showMessage("Analyzing…")
        report = self.container.analysis_service.analyze(roster)
        self.analysis_dock_w.set_report(report)
        self.structures_dock_w.set_structures(report.structures)
        self.strings_dock_w.set_strings(report.strings)
        self.ai_dock_w.set_context(
            {
                "file": report.file_info.model_dump(mode="json"),
                "statistics": report.statistics,
                "structures": report.structure_summary()[:20],
                "string_sample": [s.model_dump() for s in report.strings[:30]],
            }
        )
        # Auto-run signature scan with loaded pattern set.
        matches = self.container.signature_service.scan(roster.data)
        self.signatures_dock_w.set_matches(matches)
        self.statusBar().showMessage(
            f"Analysis complete — {len(report.structures)} structures, "
            f"{len(report.strings)} strings, {len(matches)} signatures",
            6000,
        )
        # Opportunistic player parse when a confirmed layout matches.
        self.parse_players(silent=True)

    def parse_players(self, *_args: object, silent: bool = False) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            self.roster_dock_w.clear()
            if not silent:
                QMessageBox.information(self, "Parse Players", "Open a roster first.")
            return
        result = self.container.player_service.try_parse(roster)
        if result is None:
            self.roster_dock_w.clear()
            if not silent:
                QMessageBox.information(
                    self,
                    "Parse Players",
                    "No confirmed player layout matched this file.\n"
                    "Phase 3 supports synthetic_v1 fixtures; real-game layouts "
                    "require validated offsets in docs/known_offsets.md.",
                )
            return
        self.roster_dock_w.set_result(result)
        sample = ", ".join(
            f"{p.index}:{p.last_name}({p.ratings.overall if p.ratings else '?'})"
            for p in result.players[:5]
        )
        msg = (
            f"Parsed {result.record_count} players "
            f"({result.profile} @ 0x{result.table_offset:X}, "
            f"rec={result.record_size})"
        )
        self.statusBar().showMessage(msg, 8000)
        if not silent:
            QMessageBox.information(
                self,
                "Parse Players",
                f"{msg}\n\nSample: {sample}",
            )

    def focus_roster(self) -> None:
        dock = self._dock_widgets.get("Roster")
        if dock is None:
            return
        dock.show()
        dock.raise_()
        self.roster_dock_w.filter_edit.setFocus()

    def _jump_roster_record(self, offset: int, length: int) -> None:
        self.tabs.setCurrentIndex(0)
        self.hex_viewer.select_range(offset, max(1, length))
        self.status_offset.setText(f"Offset: 0x{offset:08X} len={length}")

    def export_players(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Export Players", "Open a roster first.")
            return
        result = roster.player_parse or self.container.player_service.try_parse(roster)
        if result is None:
            QMessageBox.information(
                self,
                "Export Players",
                "No parsed players available for this roster.",
            )
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Players JSON",
            "players.json",
            "JSON (*.json)",
        )
        if not path:
            return
        out = self.container.report_service.export_players(result, path)
        self.statusBar().showMessage(f"Exported players → {out}", 5000)

    def compare_rosters(self) -> None:
        a = self.container.roster_service.current
        b = self.container.roster_service.secondary
        if a is None:
            self.open_roster()
            a = self.container.roster_service.current
        if b is None:
            self.open_secondary()
            b = self.container.roster_service.secondary
        if a is None or b is None:
            return
        report = self.container.diff_service.compare(a, b)
        self.diff_viewer.set_report(report)
        self.tabs.setCurrentWidget(self.diff_viewer)
        # Highlight changed regions lightly in hex view (first hunks).
        highlights = [
            (h.offset, min(h.length, 64), QColor(194, 122, 0, 80))
            for h in report.hunks[:50]
            if h.kind.value == "changed"
        ]
        self.hex_viewer.set_highlights(highlights)
        self.statusBar().showMessage(
            f"Diff: changed={report.changed_bytes} similarity={report.similarity:.2%}",
            7000,
        )

    def add_bookmark(self) -> None:
        dlg = BookmarkDialog(self._current_offset, self)
        if dlg.exec():
            offset, length, title = dlg.values()
            self.container.annotation_service.add_bookmark(offset, title, length=length)
            self._refresh_bookmarks()

    def add_field_guess(self) -> None:
        dlg = FieldGuessDialog(self._current_offset, self)
        if dlg.exec():
            self.container.annotation_service.add_field_guess(
                dlg.offset_spin.value(),
                dlg.type_box.currentText(),
                length=dlg.length_spin.value(),
                confidence=dlg.conf.value(),
                title=dlg.notes.toPlainText()[:80],
            )
            self._refresh_bookmarks()

    def add_note(self) -> None:
        text, ok = QInputDialog.getMultiLineText(
            self, "Add Note", f"Note at 0x{self._current_offset:X}:"
        )
        if ok and text.strip():
            self.container.annotation_service.add_note(self._current_offset, text.strip())
            self._refresh_bookmarks()

    def link_annotations(self) -> None:
        anns = self.container.annotation_service.all()
        if len(anns) < 2:
            QMessageBox.information(
                self, "Link Annotations", "Need at least two annotations to link."
            )
            return
        dlg = LinkAnnotationsDialog(anns, self)
        if dlg.exec():
            from_id, to_id, kind, note = dlg.values()
            try:
                self.container.annotation_service.add_relation(
                    from_id, to_id, kind, note=note
                )
            except (KeyError, ValueError) as exc:
                QMessageBox.warning(self, "Link failed", str(exc))
                return
            self._refresh_bookmarks()
            self.statusBar().showMessage("Annotation link created", 4000)

    def _refresh_bookmarks(self) -> None:
        svc = self.container.annotation_service
        anns = svc.all()
        summaries = {a.id: svc.relation_summary(a.id) for a in anns}
        self.bookmarks_dock_w.set_annotations(anns, relation_summaries=summaries)
        bm = {a.offset: a.title for a in anns}
        self.hex_viewer.set_bookmarks(bm)

    def scan_signatures(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Signatures", "Open a roster first.")
            return
        matches = self.container.signature_service.scan(roster.data)
        self.signatures_dock_w.set_matches(matches)
        self.statusBar().showMessage(f"Signature scan: {len(matches)} matches", 5000)

    def load_pattern_set(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Pattern Set",
            "",
            "Pattern Sets (*.yaml *.yml *.json);;All Files (*)",
        )
        if not path:
            return
        try:
            ps = self.container.signature_service.load_pattern_set(path)
        except (OSError, ValueError, ImportError) as exc:
            QMessageBox.critical(self, "Load Pattern Set", str(exc))
            return
        self.statusBar().showMessage(
            f"Loaded pattern set '{ps.name or ps.id}' ({len(ps.patterns)} patterns)",
            5000,
        )
        if self.container.roster_service.current is not None:
            self.scan_signatures()

    def apply_field_hints(self) -> None:
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Apply Hints", "Open a roster first.")
            return
        if not self.container.signature_service.last_matches:
            self.container.signature_service.scan(roster.data)
        count = self.container.signature_service.apply_hints_as_guesses(
            self.container.annotation_service
        )
        self._refresh_bookmarks()
        self.signatures_dock_w.set_matches(self.container.signature_service.last_matches)
        self.statusBar().showMessage(f"Applied {count} field hint(s) as guesses", 5000)

    def export_analysis(self) -> None:
        roster = self.container.roster_service.current
        if roster is None or roster.analysis is None:
            QMessageBox.information(self, "Export", "Analyze a roster first.")
            return
        path, selected = QFileDialog.getSaveFileName(
            self,
            "Export Analysis",
            "analysis_report.md",
            "Markdown (*.md);;JSON (*.json);;CSV (*.csv);;HTML (*.html)",
        )
        if not path:
            return
        fmt = "md"
        if selected.startswith("JSON"):
            fmt = "json"
        elif selected.startswith("CSV"):
            fmt = "csv"
        elif selected.startswith("HTML"):
            fmt = "html"
        out = Path(path)
        if out.suffix == "":
            out = out.with_suffix(f".{fmt if fmt != 'md' else 'md'}")
        self.container.report_service.export(
            roster.analysis,
            out,
            annotations=self.container.annotation_service.all(),
            fmt=fmt,
        )
        self.statusBar().showMessage(f"Exported {out}", 5000)

    def export_annotations(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Annotations", "annotations.json", "JSON (*.json)"
        )
        if path:
            self.container.annotation_service.export_json(path)
            self.statusBar().showMessage(f"Annotations saved to {path}", 4000)

    def import_annotations(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Annotations", "", "JSON (*.json);;All Files (*)"
        )
        if not path:
            return
        try:
            count = self.container.annotation_service.import_json(path)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Import Annotations", str(exc))
            return
        self._refresh_bookmarks()
        self.statusBar().showMessage(f"Imported {count} annotation(s)", 4000)

    def export_finding_pack(self) -> None:
        name, ok = QInputDialog.getText(self, "Export Finding Pack", "Pack name:")
        if not ok or not name.strip():
            return
        author, _ = QInputDialog.getText(self, "Export Finding Pack", "Author (optional):")
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Finding Pack",
            "findings.rpack.json",
            "Finding Pack (*.rpack.json *.json);;All Files (*)",
        )
        if not path:
            return
        roster = self.container.roster_service.current
        sha = roster.analysis.file_info.sha256 if roster and roster.analysis else None
        out = self.container.finding_pack_service.export_from_services(
            path,
            self.container.annotation_service,
            self.container.signature_service,
            name=name.strip(),
            author=author.strip(),
            target_sha256=sha,
        )
        self.statusBar().showMessage(f"Finding pack exported to {out}", 5000)

    def import_finding_pack(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Finding Pack",
            "",
            "Finding Pack (*.rpack.json *.json);;All Files (*)",
        )
        if not path:
            return
        try:
            pack = self.container.finding_pack_service.load_pack(path)
            stats = self.container.finding_pack_service.import_pack(
                pack,
                self.container.annotation_service,
                self.container.signature_service,
                merge=True,
            )
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Import Finding Pack", str(exc))
            return
        self._refresh_bookmarks()
        if self.container.roster_service.current is not None:
            self.scan_signatures()
        self.statusBar().showMessage(
            f"Imported pack '{pack.name}': "
            f"{stats['annotations']} anns, {stats['patterns']} patterns",
            6000,
        )

    def run_ai(self) -> None:
        # Focus AI dock and trigger with default prompt if empty.
        if not self.ai_dock_w.prompt.toPlainText().strip():
            self.ai_dock_w.prompt.setPlainText("Analyze this roster. Detect likely tables.")
        self.ai_dock_w._run()

    def propose_ai_edits(self, prompt: object = None) -> None:
        """Ask AI for structured ops, then require human approval before write.

        ``prompt`` may be a ``str`` (from the AI dock) or a ``bool`` (Qt triggered).
        """
        roster = self.container.roster_service.current
        if roster is None:
            QMessageBox.information(self, "Propose AI Edits", "Open a roster first.")
            return
        if roster.player_parse is None:
            self.parse_players(silent=True)
        text = prompt.strip() if isinstance(prompt, str) else ""
        if not text:
            text = self.ai_dock_w.prompt.toPlainText().strip()
        if not text:
            text = (
                "Propose safe player field edits for this roster. "
                "Prefer set_player_field ops for name/overall/height_inches."
            )
        self.statusBar().showMessage("Requesting AI edit proposal…")
        try:
            proposal = self.container.ai_edit_service.propose(roster, text)
        except AIEditError as exc:
            QMessageBox.warning(self, "Propose AI Edits", str(exc))
            return

        self.ai_dock_w.show_proposal_json(
            {
                "proposal_id": proposal.proposal_id,
                "provider": proposal.provider,
                "summary": proposal.summary,
                "confidence": proposal.confidence,
                "ops": [op.model_dump(mode="json") for op in proposal.ops],
                "warnings": proposal.warnings,
            }
        )
        self.ai_dock_w.status.setText(
            f"Proposal {proposal.proposal_id} via {proposal.provider} — awaiting approval"
        )

        if proposal.empty:
            QMessageBox.information(
                self,
                "Propose AI Edits",
                "AI returned no usable ops.\n" + "\n".join(proposal.warnings[:5]),
            )
            return

        dlg = AIEditApprovalDialog(proposal, self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            self.container.ai_edit_service.reject(proposal)
            self.statusBar().showMessage("AI edit proposal rejected", 4000)
            return

        selected = dlg.selected_op_ids()
        if not selected:
            QMessageBox.information(
                self, "Propose AI Edits", "No ops selected — nothing applied."
            )
            return

        try:
            txn = self.container.ai_edit_service.apply(
                roster,
                proposal,
                human_approved=True,
                op_ids=selected,
            )
        except (AIEditError, EditError) as exc:
            QMessageBox.critical(self, "Apply AI Edits failed", str(exc))
            return

        self._refresh_after_edit(roster)
        self.roster_dock_w.set_editing_enabled(not roster.read_only)
        self.statusBar().showMessage(
            f"Applied {len(txn.patches)} AI patch(es) "
            f"from proposal {proposal.proposal_id}",
            7000,
        )

    def focus_search(self) -> None:
        self.tabs.setCurrentIndex(0)
        self.search_bar.query.setFocus()

    def show_command_palette(self) -> None:
        cmds = default_commands()
        for c in self.container.plugin_manager.all_commands():
            from app.gui.widgets.command_palette import Command

            cmds.append(Command(c["id"], c["title"], c.get("shortcut", "")))
        palette = CommandPalette(cmds, self)
        palette.commandChosen.connect(self._dispatch_command)
        # Center over main window
        geo = self.geometry()
        palette.move(geo.center() - palette.rect().center())
        palette.exec()

    def _dispatch_command(self, cmd_id: str) -> None:
        mapping = {
            CMD_OPEN: self.open_roster,
            CMD_OPEN_SECONDARY: self.open_secondary,
            CMD_ANALYZE: self.analyze_roster,
            CMD_PARSE_PLAYERS: self.parse_players,
            CMD_EXPORT_PLAYERS: self.export_players,
            CMD_FOCUS_ROSTER: self.focus_roster,
            CMD_ENABLE_EDITING: self.enable_editing,
            CMD_SAVE: self.save_roster,
            CMD_SAVE_AS: self.save_roster_as,
            CMD_UNDO: self.undo_edit,
            CMD_REDO: self.redo_edit,
            CMD_COMPARE: self.compare_rosters,
            CMD_BOOKMARK: self.add_bookmark,
            CMD_LINK_ANNOTATIONS: self.link_annotations,
            CMD_EXPORT: self.export_analysis,
            CMD_GENERATE_REPORT: self.export_analysis,
            CMD_RUN_AI: self.run_ai,
            CMD_PROPOSE_AI_EDITS: self.propose_ai_edits,
            CMD_MARKETPLACE: self.show_marketplace,
            CMD_SEARCH: self.focus_search,
            CMD_EXPORT_ANNOTATIONS: self.export_annotations,
            CMD_IMPORT_ANNOTATIONS: self.import_annotations,
            CMD_SCAN_SIGNATURES: self.scan_signatures,
            CMD_LOAD_PATTERNS: self.load_pattern_set,
            CMD_APPLY_HINTS: self.apply_field_hints,
            CMD_EXPORT_PACK: self.export_finding_pack,
            CMD_IMPORT_PACK: self.import_finding_pack,
        }
        handler = mapping.get(cmd_id)
        if handler:
            handler()
        elif cmd_id == "plugin.example.hint":
            QMessageBox.information(
                self,
                "Plugin Hint",
                "Look for repeated 32/64-byte strides and cross-check with string tables.\n"
                "Bookmark candidates before trusting any structure name.",
            )
        elif cmd_id.startswith("plugin.editor.") and cmd_id.endswith(".status"):
            # marketplace stub editors: plugin.editor.<name>.status
            parts = cmd_id.split(".")
            if len(parts) >= 4:
                catalog_id = f"editor.{parts[2]}"
                self._marketplace_status(catalog_id)
            else:
                QMessageBox.information(self, "Plugin", f"Unknown plugin command: {cmd_id}")

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "About",
            f"<h3>{__app_name__}</h3>"
            f"<p>{__phase__} v{__version__}</p>"
            "<p>Professional roster inspection, reverse-engineering, and "
            "safe editing toolkit for NBA 2K14 .ROS files.</p>"
            "<p>Phase 7: Plugin Marketplace discovers and installs stub editors "
            "(cyberface, shoes, portraits, draft, jersey, coach) locally.</p>",
        )

    # --------------------------------------------------------------- events

    def _on_offset(self, offset: int) -> None:
        self._current_offset = offset
        self.status_offset.setText(f"Offset: 0x{offset:08X}")

    def _on_selection(self, start: int, length: int) -> None:
        self._current_offset = start
        self.status_offset.setText(f"Offset: 0x{start:08X} len={length}")

    def _jump_from_diff(self, offset: int) -> None:
        self.tabs.setCurrentIndex(0)
        self.hex_viewer.jump_to(offset)
