# Architecture

## Goals

NBA 2K14 Roster Studio is a long-lived reverse-engineering and editing platform.
Phase 6 adds **AI Editing**: providers propose structured ops; humans approve
before `EditService` writes.

## Layering

```
┌──────────────────────────────────────────────┐
│ GUI (PySide6)                                │
│  MainWindow, RosterDock, AI approval dialog  │
└────────────────────┬─────────────────────────┘
                     │ depends on
┌────────────────────▼─────────────────────────┐
│ Services + DI (ServiceContainer)             │
│  Roster / Analysis / Player / Edit / AIEdit  │
│  Diff / Report / Annotation / Signature/Pack │
└──────────┬───────────────────────┬───────────┘
           │                       │
┌──────────▼──────────┐   ┌────────▼───────────┐
│ Parser / Binary     │   │ AI Registry        │
│  Analyzer           │   │  propose_edits →   │
│  PlayerParser       │   │  JSON ops only     │
│  Player encoder     │   │                    │
│  construct layouts  │   │                    │
└──────────┬──────────┘   └────────────────────┘
           │
┌──────────▼──────────┐
│ Domain Models       │
│  AnalysisReport,    │
│  PlayerParseResult, │
│  BytePatch / Txn,   │
│  AIEditProposal,    │
│  Player / Team / …  │
└─────────────────────┘
```

### Rules

1. **Parser never imports GUI.**
2. **AI never modifies parser modules** — it consumes analysis context and returns JSON suggestions.
3. **AI never writes roster bytes** — `AIEditService.apply` requires `human_approved=True`.
4. **Services own orchestration**; widgets stay thin.
5. **Plugins** receive a `PluginContext` with services; they must not monkey-patch core parsers.
6. **No global mutable roster state** outside `ServiceContainer` / explicit services.
7. **Confirmed layouts only** — construct defs require `docs/known_offsets.md` evidence.
8. **Writes go through `EditService`** — equal-length patches, transactions, undo, `.bak` on save.

## Key types

| Model | Purpose |
|---|---|
| `RosterFile` | Loaded bytes + optional analysis / players; writable when unlocked |
| `BytePatch` / `EditTransaction` | Equal-length replacements grouped for undo |
| `PlayerFieldEdit` | Validated Name / OVR / Height mutation |
| `AIEditOp` / `AIEditProposal` | Structured AI ops awaiting human approval |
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

## AI edit flow

1. Open / Analyze → `PlayerService.try_parse`
2. **Propose AI Edits** → `AIEditService.propose` (task=`propose_edits`)
3. Approval dialog → operator selects ops
4. **Approve** → `AIEditService.apply(..., human_approved=True)` → `EditService` transaction
5. Hex / Roster docks refresh; undo via Phase 5 history

## Roster Editor flow (Phase 5)

1. **Enable Editing** → `EditService.enable_editing`
2. Roster dock edit → `EditService.edit_player`
3. **Save** → timestamped `.bak` then overwrite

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
