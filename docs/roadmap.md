# Roadmap

## Phase 1 — Roster Inspector

Open, analyze, hex view, structure detect, strings, diff, RE annotations, export, AI interface, plugins.

## Phase 2 — Reverse Engineering Toolkit

Richer annotation graph, signature scanner, pattern language, collaborative finding packs.

## Phase 3 — Player Parser

Confirmed `synthetic_v1` player record layout via `construct` + Pydantic `Player`
mapping; regression corpus against fixture builder. Real-game layouts land when
`docs/known_offsets.md` gains validated proprietary evidence.

## Phase 4 — Roster Viewer

Read-only Roster dock: filterable players grid with jump-to-hex (`select_range`).
Teams / Coaches tabs are empty-state placeholders until confirmed parsers exist.

## Phase 5 — Roster Editor

Safe transactional writes, timestamped `.bak` backups, field validation, undo/redo;
`RosterFile.write_bytes` enabled when editing is unlocked. Confirmed player fields
(Name / OVR / Height) are editable in the Roster dock via `EditService`.

## Phase 6 — AI Editing

AI proposes structured edit ops (`set_player_field`, `replace_bytes`);
**human approval is required** before `AIEditService.apply` writes via `EditService`.

## Phase 7 — Plugin Marketplace (current)

Local catalog discover/install/enable for editor plugins: cyberface, shoes,
portraits, draft, jersey, coach. Stubs reserve command-palette slots and do not
invent proprietary offsets until `docs/known_offsets.md` is updated.
