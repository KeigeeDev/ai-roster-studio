# Architecture

## Goals

NBA 2K14 Roster Studio is a long-lived reverse-engineering and editing platform.
Phase 1 ships a **Roster Inspector** only. Editing APIs exist as stubs and raise
until Phase 5.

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
└──────────┬───────────────────────┬───────────┘
           │                       │
┌──────────▼──────────┐   ┌────────▼───────────┐
│ Parser / Binary     │   │ AI Registry        │
│  Analyzer           │   │  Claude/OpenAI/…   │
│  Strings/Structures │   │  (JSON responses)  │
└──────────┬──────────┘   └────────────────────┘
           │
┌──────────▼──────────┐
│ Domain Models       │
│  AnalysisReport,    │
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
| `RosterFile` | Loaded bytes + optional analysis (read-only in Phase 1) |
| `AnalysisReport` | File info, regions, strings, structures, pointers |
| `DetectedStructure` | Hypothesized table with confidence |
| `DiffReport` | Byte hunks between two files |
| `Annotation` / `Bookmark` / `FieldGuess` | RE findings |
| `Player`, `Team`, … | Future editor entities (schema only) |

## Dependency injection

`ServiceContainer` is the composition root created in `main.py` and passed into
`MainWindow`. Tests construct services directly without the GUI.

## Extensibility

- New scanners → `app/parser` + tests
- New export formats → `ReportService`
- New AI backends → implement `AIProvider`, register in `AIProviderRegistry`
- New features → `app/plugins/<name>.py` with `create_plugin()`
