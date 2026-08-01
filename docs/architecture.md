# Architecture

## Goals

NBA 2K14 Roster Studio is a long-lived reverse-engineering and editing platform.
Phase 5 ships a **Roster Editor** on top of the Phase 4 viewer and Phase 3 parser:
transactional byte writes, backups, validation, and undo for confirmed layouts.

## Layering

```
┌──────────────────────────────────────────────┐
│ GUI (PySide6)                                │
│  MainWindow, RosterDock, hex, palette        │
└────────────────────┬─────────────────────────┘
                     │ depends on
┌────────────────────▼─────────────────────────┐
│ Services + DI (ServiceContainer)             │
│  Roster / Analysis / Player / Edit / Diff    │
│  Report / Annotation / Signature / Pack      │
└──────────┬───────────────────────┬───────────┘
           │                       │
┌──────────▼──────────┐   ┌────────▼───────────┐
│ Parser / Binary     │   │ AI Registry        │
│  Analyzer           │   │  Claude/OpenAI/…   │
│  PlayerParser       │   │  (JSON responses)  │
│  Player encoder     │   │                    │
│  construct layouts  │   │                    │
└──────────┬──────────┘   └────────────────────┘
           │
┌──────────▼──────────┐
│ Domain Models       │
│  AnalysisReport,    │
│  PlayerParseResult, │
│  BytePatch / Txn,   │
│  Annotation graph,  │
│  PatternSet, Packs, │
│  Player / Team / …  │
└─────────────────────┘
```

### Rules

1. **Parser never imports GUI.**
2. **AI never modifies parser modules** — it consumes analysis context and returns JSON suggestions.
3. **Services own orchestration**; widgets stay thin.
4. **Plugins** receive a `PluginContext` with services; they must not monkey-patch core parsers.
5. **No global mutable roster state** outside `ServiceContainer` / explicit services.
6. **Confirmed layouts only** — construct defs require `docs/known_offsets.md` evidence.
7. **Writes go through `EditService`** — equal-length patches, optional transactions, undo stacks, and `.bak` on save. Teams/Coaches stay empty until parsers exist.

## Key types

| Model | Purpose |
|---|---|
| `RosterFile` | Loaded bytes + optional analysis / players; writable when unlocked |
| `BytePatch` / `EditTransaction` | Equal-length replacements grouped for undo |
| `PlayerFieldEdit` | Validated Name / OVR / Height mutation |
| `AnalysisReport` | File info, regions, strings, structures, pointers |
| `DetectedStructure` | Hypothesized table with confidence |
| `PlayerParseResult` | Confirmed table parse → `list[Player]` |
| `DiffReport` | Byte hunks between two files |
| `Annotation` / `Bookmark` / `FieldGuess` | RE findings (optional `parent_id`) |
| `AnnotationRelation` | Directed edges between annotations |
| `BytePattern` / `FieldHint` / `PatternSet` | Hex wildcard signature language |
| `SignatureMatch` | Pattern hit in roster bytes |
| `FindingPack` | Portable annotations + patterns for collaboration |
| `Player`, `Team`, … | Domain entities (`Player` shown/edited in RosterDock) |

## Roster Editor flow

1. Open / Analyze → `PlayerService.try_parse`
2. **Enable Editing** → `EditService.enable_editing` (clears read-only)
3. Roster dock edit → `EditService.edit_player` → construct field patches
4. Hex view refreshes from mutated bytes; undo/redo walk the transaction stack
5. **Save** → timestamped `.bak` then atomic-ish overwrite of the `.ros`

## Dependency injection

`ServiceContainer` is the composition root created in `main.py` and passed into
`MainWindow`. Tests construct services directly without the GUI.

## Extensibility

- New scanners → `app/parser` + tests
- New confirmed layouts → `app/parser/layouts/` + `construct_defs.py` + encoder + known_offsets
- New byte patterns → YAML/JSON `PatternSet` files or `app/patterns/`
- New export formats → `ReportService` / `FindingPackService`
- New AI backends → implement `AIProvider`, register in `AIProviderRegistry`
- New features → `app/plugins/<name>.py` with `create_plugin()`
