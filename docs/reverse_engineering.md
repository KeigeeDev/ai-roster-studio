# Reverse engineering notes

## Workflow (recommended)

1. Open a roster in the Inspector
2. Review **Analysis** dock (magic, endian, entropy, nulls, pointers)
3. Sort **Structures** by confidence; jump to offsets in the hex viewer
4. Check **Signatures** for builtin / loaded pattern hits
5. Cross-check with **Strings** (names near tables are strong signals)
6. Diff two related rosters (e.g. before/after a known in-game change)
7. Bookmark + field-guess interesting offsets; **link** related findings
8. Export a **Finding Pack** (or Markdown/JSON) to share with collaborators
9. Only then write a declarative parser (Phase 3)

## Diff-driven discovery

Changing one player attribute in-game (or with a trusted external tool) and
diffing bytes is the highest-signal way to map fields. The Diff tab highlights
changed / added / removed hunks and jumps back to the hex view.

## Annotations (graph)

| Kind | Use |
|---|---|
| Bookmark | Jump targets |
| Label | Name a region (`player_table`) |
| Note | Free-form hypothesis |
| Field guess | Typed guess (`u32`, `f32`, …) + confidence |
| Parent / child | Nest guesses under a labeled region |
| Relation | `contains`, `points_to`, `related_to`, `evidences`, `contradicts` |

Export via **Reverse Eng → Export** / Finding Pack, or command palette.
Import annotations JSON or a finding pack to merge collaborative work.

## Pattern language + signatures

Patterns are hex strings with optional wildcards:

- `52 4F 53 00` — exact bytes
- `52 4F 53 00 ?? ?? ?? ??` — magic + four unknown bytes
- `?F` / `F?` — nibble wildcards

Load YAML/JSON pattern sets via **Reverse Eng → Load Pattern Set**. Builtin
hints live in `app/patterns/builtin_ros_hints.yaml` (hypotheses only).
**Apply Field Hints as Guesses** turns relative hints into `FieldGuess`
annotations after a scan.

## Finding packs

A `.rpack.json` bundle carries:

- annotations + relations
- patterns + field hints
- optional `target_sha256` for the roster under study
- author / description / notes

Share packs through git or chat so collaborators can Import Finding Pack and
continue from the same hypotheses. Prefer packs over ad-hoc screenshots.

## Safety

Phase 5 enables length-preserving writes via ``EditService`` / ``RosterFile.write_bytes``
after **Enable Editing**. Saves create a timestamped ``.bak`` beside the roster.
Only confirmed layout fields (synthetic_v1 Name / OVR / Height) are exposed in the
Roster dock; raw hex poking remains available through the service API for RE work.
