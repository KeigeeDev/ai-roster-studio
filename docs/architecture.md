# Architecture

## Goals

NBA 2K14 Roster Studio is a long-lived reverse-engineering and editing platform.
Phase 7 ships a **Plugin Marketplace**: local catalog discover/install/enable for
domain editor stubs (cyberface, shoes, portraits, draft, jersey, coach).

Standalone packaging (PyInstaller onedir): see `docs/packaging.md`.

## Layering

```
┌──────────────────────────────────────────────┐
│ GUI (PySide6)                                │
│  MainWindow, RosterDock, MarketplaceDock     │
└────────────────────┬─────────────────────────┘
                     │ depends on
┌────────────────────▼─────────────────────────┐
│ Services + DI (ServiceContainer)             │
│  Roster / Edit / AIEdit / Marketplace        │
│  Diff / Report / Annotation / Signature/Pack │
└──────────┬───────────────────────┬───────────┘
           │                       │
┌──────────▼──────────┐   ┌────────▼───────────┐
│ Parser / Binary     │   │ AI + Plugins       │
│  Analyzer           │   │  propose_edits     │
│  PlayerParser       │   │  PluginManager     │
│  construct layouts  │   │  catalog bundles   │
└──────────┬──────────┘   └────────────────────┘
           │
┌──────────▼──────────┐
│ Domain Models       │
│  Analysis / Edits / │
│  AIEditProposal /   │
│  CatalogEntry / …   │
└─────────────────────┘
```

### Rules

1. **Parser never imports GUI.**
2. **AI never modifies parser modules** — it consumes analysis context and returns JSON suggestions.
3. **AI never writes roster bytes** — `AIEditService.apply` requires `human_approved=True`.
4. **Services own orchestration**; widgets stay thin.
5. **Plugins** receive a `PluginContext` with services; they must not monkey-patch core parsers.
6. **Marketplace stubs do not invent offsets** — binary editors stay gated on `docs/known_offsets.md`.
7. **No global mutable roster state** outside `ServiceContainer` / explicit services.
8. **Confirmed layouts only** — construct defs require documented evidence.
9. **Writes go through `EditService`** — equal-length patches, transactions, undo, `.bak` on save.

## Key types

| Model | Purpose |
|---|---|
| `CatalogEntry` / `MarketplaceListing` | Installable plugin metadata + local state |
| `InstallRecord` / `MarketplaceState` | Persisted install/enable ledger |
| `RosterFile` | Loaded bytes + optional analysis / players |
| `BytePatch` / `EditTransaction` | Equal-length replacements grouped for undo |
| `PlayerFieldEdit` | Validated Name / OVR / Height mutation |
| `AIEditOp` / `AIEditProposal` | Structured AI ops awaiting human approval |
| `PluginManifest` | Installed plugin identity |
| `Player`, `Team`, … | Domain entities |

## Marketplace flow

1. Load builtin YAML catalog (`app/marketplace/catalog/builtin.yaml`)
2. **Install** → import bundle `create_plugin()` → `PluginManager.register` → activate
3. Persist state to `marketplace_state.json`
4. On startup: `discover_builtin` + `restore_installed`
5. **Uninstall** deactivates and unregisters

## AI edit flow

1. **Propose AI Edits** → `AIEditService.propose`
2. Approval dialog → `apply(..., human_approved=True)` → `EditService`

## Dependency injection

`ServiceContainer` is the composition root created in `main.py` and passed into
`MainWindow`. Tests construct services directly without the GUI.

## Extensibility

- New catalog plugins → add YAML entry + `app/marketplace/bundles/<name>.py`
- New scanners → `app/parser` + tests
- New confirmed layouts → layouts + construct defs + encoder + known_offsets
- New AI backends → implement `AIProvider`, register in `AIProviderRegistry`
