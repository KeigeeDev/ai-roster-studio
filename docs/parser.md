# Parser notes

## Principle

**Never assume the ROS format.** Every field start as a hypothesis with a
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

## Structure detector

Uses candidate record sizes `(8..256)` over a scan window and scores:

- how many repeats pack into the window
- first-byte diversity (all-identical → padding-like)

Names such as `PossiblePlayerTable_64x120` are **labels for humans**, not truth.

## String extractor

- ASCII runs of printable length ≥ 4
- UTF-16 LE/BE printable runs ≥ 4 code units

## Construct

`construct` is a declared dependency for Phase 3+ declarative structs once
offsets are confirmed. Phase 1 stays heuristic / imperative.

## Testing

Synthetic fixtures from `scripts/generate_fixtures.py` embed:

- `ROS\x00` header + `2K14` token
- null region
- int/float blocks
- ASCII / UTF-16 strings
- 120 × 64-byte repeated records
- pointer-like u32s

Real `.ROS` files from the game must not be committed.
