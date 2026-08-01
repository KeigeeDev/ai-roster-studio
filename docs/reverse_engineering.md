# Reverse engineering notes

## Workflow (recommended)

1. Open a roster in the Inspector
2. Review **Analysis** dock (magic, endian, entropy, nulls, pointers)
3. Sort **Structures** by confidence; jump to offsets in the hex viewer
4. Cross-check with **Strings** (names near tables are strong signals)
5. Diff two related rosters (e.g. before/after a known in-game change)
6. Bookmark + field-guess interesting offsets
7. Export Markdown/JSON findings
8. Only then write a declarative parser (Phase 3)

## Diff-driven discovery

Changing one player attribute in-game (or with a trusted external tool) and
diffing bytes is the highest-signal way to map fields. The Diff tab highlights
changed / added / removed hunks and jumps back to the hex view.

## Annotations

| Kind | Use |
|---|---|
| Bookmark | Jump targets |
| Label | Name a region (`player_table`) |
| Note | Free-form hypothesis |
| Field guess | Typed guess (`u32`, `f32`, …) + confidence |

Export via **Reverse Eng → Export** or command palette.

## Safety

Phase 1 will not write bytes. `RosterFile.write_bytes` raises
`NotImplementedError` until Phase 5.
