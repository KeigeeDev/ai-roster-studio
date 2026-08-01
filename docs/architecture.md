# Architecture

## Goals

NBA 2K14 Roster Studio is a long-lived reverse-engineering and editing platform.
Phase 2 ships a **Reverse Engineering Toolkit** on top of the Phase 1 Roster
Inspector. Editing APIs remain stubs and raise until Phase 5.

## Layering

```
┌──────────────────────────────────────────────┐
│ GUI (PySide6)                                │
│  MainWindow, docks, hex viewer, palette      │
└────────────────────┬─────────────────────────┘
                     │ depends on
┌────────────────────▼─────────────────────────┐
│ Services + DI (ServiceContainer)             │
│  Roster / Analysis / Diff / Report / Annot.  │
│  Signature / FindingPack                     │
└──────────┬───────────────────────┬───────────┘
           │                       │
┌──────────▼──────────┐   ┌────────▼───────────┐
│ Parser / Binary     │   │ AI Registry        │
│  Analyzer           │   │  Claude/OpenAI/…   │
│  Strings/Structures │   │  (JSON responses)  │
│  Patterns/Signatures│   │                    │
└──────────┬──────────┘   └────────────────────┘
           │
┌──────────▼──────────┐
│ Domain Models       │
│  AnalysisReport,    │
│  Annotation graph,  │
│  PatternSet, Packs, │
│  Player/Team/…stubs │
└─────────────────────┘
```

### Rules

1. **Parser never imports GUI.**
2. **AI never modifies parser modules** — it consumes analysis context and returns JSON suggestions.
3. **Services own orchestration**; widgets stay thin.
4. **Plugins** receive a `PluginContext` with services; they must not monkey-patch core parsers.
5. **No global mutable roster state** outside `ServiceContainer` / explicit services.

## Key types

| Model | Purpose |
|---|---|
| `RosterFile` | Loaded bytes + optional analysis (read-only until Phase 5) |
| `AnalysisReport` | File info, regions, strings, structures, pointers |
| `DetectedStructure` | Hypothesized table with confidence |
| `DiffReport` | Byte hunks between two files |
| `Annotation` / `Bookmark` / `FieldGuess` | RE findings (optional `parent_id`) |
| `AnnotationRelation` | Directed edges between annotations |
| `BytePattern` / `FieldHint` / `PatternSet` | Hex wildcard signature language |
| `SignatureMatch` | Pattern hit in roster bytes |
| `FindingPack` | Portable annotations + patterns for collaboration |
| `Player`, `Team`, … | Future editor entities (schema only) |

## Dependency injection

`ServiceContainer` is the composition root created in `main.py` and passed into
`MainWindow`. Tests construct services directly without the GUI.

## Extensibility

- New scanners → `app/parser` + tests
- New byte patterns → YAML/JSON `PatternSet` files or `app/patterns/`
- New export formats → `ReportService` / `FindingPackService`
- New AI backends → implement `AIProvider`, register in `AIProviderRegistry`
- New features → `app/plugins/<name>.py` with `create_plugin()`
