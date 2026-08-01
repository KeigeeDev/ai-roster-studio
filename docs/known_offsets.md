# Known offsets

> Status: **synthetic_v1 confirmed** (Phase 3 regression corpus).
> Real NBA 2K14 `.ROS` offsets remain unconfirmed — do not treat this table as
> proprietary game truth.

## Profile: `synthetic_v1`

Source of truth: [`app/parser/layouts/synthetic_v1.py`](../app/parser/layouts/synthetic_v1.py)
built by [`scripts/generate_fixtures.py`](../scripts/generate_fixtures.py).

Evidence: deterministic fixture round-trip (construct parse ↔ Pydantic `Player`),
header/magic markers, `PLAYER_TABLE` string, 120 × 64-byte records.

| Offset | Length | Type | Meaning | Evidence | Confidence |
|---|---|---|---|---|---|
| `0x00` | 4 | bytes | Magic `ROS\x00` | fixture + header parse | 100% |
| `0x04` | 4 | u32 LE | Version dword `0x00020014` | fixture | 100% |
| `0x10` | 4 | bytes | Marker `2K14` | fixture | 100% |
| `0x20` | 16 | ASCII | Marker `NBA2K14_ROSTER` | fixture | 100% |
| `0x100` | 128 | null | Padding run | fixture | 100% |
| `0x180` | 1024 | u32×256 | Integer attribute block | fixture | 100% |
| `0x580` | 512 | f32×128 | Float attribute block | fixture | 100% |
| `0x790` | 224 | ASCII×7 | Name / table labels (`PLAYER_TABLE`, …) | fixture | 100% |
| `0x870` | 20 | UTF-16-LE | `Cyberface` + NUL | fixture | 100% |
| `0x884` | 7680 | PlayerRecord×120 | Player table | construct + tests | 100% |
| `0x884+i×64` | 4 | u32 LE | Player index | PlayerRecord | 100% |
| `+0x04` | 2 | u16 LE | Overall rating | PlayerRecord | 100% |
| `+0x06` | 2 | u16 LE | Unknown / pad (`unk_06`) | PlayerRecord | 100% |
| `+0x08` | 32 | ASCII | Player name (padded) | PlayerRecord | 100% |
| `+0x28` | 4 | f32 LE | Height (feet) | PlayerRecord | 100% |
| `+0x2C` | 20 | bytes | Trailing pad | PlayerRecord | 100% |

Absolute player-table base (`0x884` = 2180) is also exposed as
`SyntheticV1Layout.player_table_offset`.

Related: `docs/unknown_offsets.md` for real-game hypotheses.
