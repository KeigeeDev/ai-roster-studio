"""Command identifiers and default palette entries."""

from __future__ import annotations

from app.gui.widgets.command_palette import Command

CMD_OPEN = "roster.open"
CMD_OPEN_SECONDARY = "roster.open_secondary"
CMD_ANALYZE = "roster.analyze"
CMD_COMPARE = "roster.compare"
CMD_BOOKMARK = "re.bookmark"
CMD_EXPORT = "report.export"
CMD_RUN_AI = "ai.run"
CMD_GENERATE_REPORT = "report.generate"
CMD_SEARCH = "hex.search"
CMD_COMMAND_PALETTE = "app.command_palette"
CMD_EXPORT_ANNOTATIONS = "re.export_annotations"
CMD_IMPORT_ANNOTATIONS = "re.import_annotations"
CMD_LINK_ANNOTATIONS = "re.link"
CMD_SCAN_SIGNATURES = "re.scan_signatures"
CMD_LOAD_PATTERNS = "re.load_patterns"
CMD_APPLY_HINTS = "re.apply_hints"
CMD_EXPORT_PACK = "re.export_pack"
CMD_IMPORT_PACK = "re.import_pack"
CMD_PARSE_PLAYERS = "roster.parse_players"
CMD_EXPORT_PLAYERS = "roster.export_players"
CMD_FOCUS_ROSTER = "roster.focus_viewer"
CMD_ENABLE_EDITING = "roster.enable_editing"
CMD_SAVE = "roster.save"
CMD_SAVE_AS = "roster.save_as"
CMD_UNDO = "roster.undo"
CMD_REDO = "roster.redo"
CMD_PROPOSE_AI_EDITS = "ai.propose_edits"
CMD_MARKETPLACE = "plugins.marketplace"


def default_commands() -> list[Command]:
    return [
        Command(CMD_OPEN, "Open Roster", "Ctrl+O", "file open ros"),
        Command(CMD_OPEN_SECONDARY, "Open Roster B (Diff)", "", "compare secondary"),
        Command(CMD_ANALYZE, "Analyze", "Ctrl+Shift+A", "scan structure"),
        Command(CMD_PARSE_PLAYERS, "Parse Players", "Ctrl+Shift+Y", "player construct"),
        Command(CMD_FOCUS_ROSTER, "Show Roster Viewer", "Ctrl+Shift+R", "players grid dock"),
        Command(CMD_ENABLE_EDITING, "Enable Editing", "Ctrl+Shift+E", "write unlock editor"),
        Command(CMD_SAVE, "Save Roster", "Ctrl+S", "write backup"),
        Command(CMD_SAVE_AS, "Save Roster As…", "Ctrl+Shift+S", "write backup"),
        Command(CMD_UNDO, "Undo Edit", "Ctrl+Z", "edit undo"),
        Command(CMD_REDO, "Redo Edit", "Ctrl+Shift+Z", "edit redo"),
        Command(CMD_EXPORT_PLAYERS, "Export Players JSON", "", "player parse json"),
        Command(CMD_COMPARE, "Compare", "Ctrl+D", "diff"),
        Command(CMD_BOOKMARK, "Bookmark Current Offset", "Ctrl+B", "annotation"),
        Command(CMD_LINK_ANNOTATIONS, "Link Annotations", "", "relation graph"),
        Command(CMD_EXPORT, "Export Analysis", "Ctrl+E", "markdown json csv html"),
        Command(CMD_GENERATE_REPORT, "Generate Report", "", "export report"),
        Command(CMD_RUN_AI, "Run AI", "Ctrl+Shift+I", "assistant"),
        Command(
            CMD_PROPOSE_AI_EDITS,
            "Propose AI Edits",
            "Ctrl+Shift+G",
            "ai edit approve patch",
        ),
        Command(
            CMD_MARKETPLACE,
            "Plugin Marketplace",
            "Ctrl+Shift+M",
            "plugins install enable marketplace",
        ),
        Command(CMD_SEARCH, "Focus Search", "Ctrl+F", "find hex"),
        Command(CMD_EXPORT_ANNOTATIONS, "Export Annotations JSON", "", "bookmarks notes"),
        Command(CMD_IMPORT_ANNOTATIONS, "Import Annotations JSON", "", "bookmarks notes"),
        Command(CMD_SCAN_SIGNATURES, "Scan Signatures", "", "pattern byte signature"),
        Command(CMD_LOAD_PATTERNS, "Load Pattern Set", "", "yaml json signatures"),
        Command(CMD_APPLY_HINTS, "Apply Field Hints as Guesses", "", "signature annotation"),
        Command(CMD_EXPORT_PACK, "Export Finding Pack", "", "rpack collaborative"),
        Command(CMD_IMPORT_PACK, "Import Finding Pack", "", "rpack collaborative"),
        Command(CMD_COMMAND_PALETTE, "Command Palette", "Ctrl+Shift+P", "commands"),
    ]
