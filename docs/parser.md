# Parser notes

## Principle

**Never assume the ROS format.** Every field starts as a hypothesis with a
confidence score. Confirmed layouts move into `docs/known_offsets.md`.

## Pipeline

1. Load raw bytes (`RosterFile.from_path`)
2. `RosterAnalyzer.analyze`
   - File info: size, SHA-256, magic, endian probe, version tokens
   - Null runs
   - Numeric (int/float) region heuristics
   - Pointer candidates (u32 values that land in-file)
   - `StringExtractor` (ASCII + UTF-16 LE/BE)
   - `StructureDetector` (repeated block sizes / interior windows)
   - Coarse unknown regions
3. Emit `AnalysisReport`
4. **Phase 3:** `PlayerParser` / `PlayerService` map confirmed tables → `Player`
5. **Phase 5:** `EditService` + `player_encoder` patch confirmed fields and re-parse

## Structure detector

Uses candidate record sizes `(8..256)` over a scan window and scores:

- how many repeats pack into the window
- first-byte diversity (all-identical → padding-like)

Names such as `PossiblePlayerTable_64x120` are **labels for humans**, not truth.
Confirmed player tables are declared in `app/parser/construct_defs.py`.

## String extractor

- ASCII runs of printable length ≥ 4
- UTF-16 LE/BE printable runs ≥ 4 code units

## Construct (Phase 3)

Confirmed profile **`synthetic_v1`**:

- Layout constants: `app/parser/layouts/synthetic_v1.py`
- Structs: `PlayerRecord`, `PlayerTable`, `SyntheticHeader` in `construct_defs.py`
- Mapping: `PlayerParser` → Pydantic `Player` (`index`, `last_name`, `ratings.overall`,
  `height` inches from `height_ft`, `raw_offset` / `raw_length`)

Unknown layouts raise `UnknownLayoutError` — real-game schemas require documented
offsets before new construct defs are added.

## Testing

Synthetic fixtures from `scripts/generate_fixtures.py` embed:

- `ROS\x00` header + `2K14` token
- null region
- int/float blocks
- ASCII / UTF-16 strings
- 120 × 64-byte player records (declaratively parsed)
- pointer-like u32s

Real `.ROS` files from the game must not be committed.
