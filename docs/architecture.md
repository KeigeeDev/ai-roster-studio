# Architecture

## Goals

NBA 2K14 Roster Studio is a long-lived reverse-engineering and editing platform.
Phase 4 ships a **Roster Viewer** dock on top of the Phase 3 player parser.
Editing APIs remain stubs and raise until Phase 5.

## Layering

```
┌──────────────────────────────────────────────┐
│ GUI (PySide6)                                │
│  MainWindow, RosterDock, hex, palette        │
└────────────────────┬─────────────────────────┘
                     │ depends on
┌────────────────────▼─────────────────────────┐
│ Services + DI (ServiceContainer)             │
│  Roster / Analysis / Player / Diff / Report  │
│  Annotation / Signature / FindingPack        │
└──────────┬───────────────────────┬───────────┘
           │                       │
┌──────────▼──────────┐   ┌────────▼───────────┐
│ Parser / Binary     │   │ AI Registry        │
│  Analyzer           │   │  Claude/OpenAI/…   │
│  PlayerParser       │   │  (JSON responses)  │
│  construct layouts  │   │                    │
└──────────┬──────────┘   └────────────────────┘
           │
┌──────────▼──────────┐
│ Domain Models       │
│  AnalysisReport,    │
│  PlayerParseResult, │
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
7. **Viewer is read-only** — Teams/Coaches tabs stay empty until parsers exist; no writes until Phase 5.

## Key types

| Model | Purpose |
|---|---|
| `RosterFile` | Loaded bytes + optional analysis / players (read-only until Phase 5) |
| `AnalysisReport` | File info, regions, strings, structures, pointers |
| `DetectedStructure` | Hypothesized table with confidence |
| `PlayerParseResult` | Confirmed table parse → `list[Player]` |
| `DiffReport` | Byte hunks between two files |
| `Annotation` / `Bookmark` / `FieldGuess` | RE findings (optional `parent_id`) |
| `AnnotationRelation` | Directed edges between annotations |
| `BytePattern` / `FieldHint` / `PatternSet` | Hex wildcard signature language |
| `SignatureMatch` | Pattern hit in roster bytes |
| `FindingPack` | Portable annotations + patterns for collaboration |
| `Player`, `Team`, … | Domain entities (`Player` shown in RosterDock) |

## Roster Viewer flow

1. Open / Analyze → `PlayerService.try_parse`
2. `RosterDock.set_result(PlayerParseResult)` fills the Players grid
3. Double-click → `HexViewer.select_range(raw_offset, raw_length)`

## Dependency injection

`ServiceContainer` is the composition root created in `main.py` and passed into
`MainWindow`. Tests construct services directly without the GUI.

## Extensibility

- New scanners → `app/parser` + tests
- New confirmed layouts → `app/parser/layouts/` + `construct_defs.py` + known_offsets
- New byte patterns → YAML/JSON `PatternSet` files or `app/patterns/`
- New export formats → `ReportService` / `FindingPackService`
- New AI backends → implement `AIProvider`, register in `AIProviderRegistry`
- New features → `app/plugins/<name>.py` with `create_plugin()`
