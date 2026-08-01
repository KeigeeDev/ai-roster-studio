# NBA 2K14 Roster Studio

Professional open-source desktop toolkit for inspecting, reverse-engineering, and
editing NBA 2K14 `.ROS` roster files.

**Phase 7 — Plugin Marketplace** is shipping now. Discover and install local
editor plugins (cyberface, shoes, portraits, draft, jersey, coach).

## Philosophy

Treat this like Wireshark + HxD + Cheat Engine + Visual Studio for roster binaries:

- Reverse engineer first; never assume the ROS layout
- Parser logic is UI-free and reusable
- AI providers are swappable behind an interface
- Features grow as plugins
- Every scanner has tests

## Features (Phase 7)

| Feature | Status |
|---|---|
| Open ROS / detect file info | Done |
| Hex viewer (offset / hex / ASCII) | Done |
| Binary scanner + analysis report | Done |
| Structure detector with confidence | Done |
| String extractor (ASCII + UTF-16) | Done |
| Diff viewer (A vs B) | Done |
| Bookmarks / labels / notes / field guesses | Done |
| Annotation graph (parent/child + relations) | Done |
| Hex wildcard pattern language | Done |
| Signature scanner + Signatures dock | Done |
| Collaborative finding packs (`.rpack.json`) | Done |
| Export Markdown / JSON / CSV / HTML | Done |
| Command palette (`Ctrl+Shift+P`) | Done |
| AI provider interface (Claude, OpenAI, Gemini, Codex, Ollama, LM Studio) | Done |
| `construct` PlayerRecord + Pydantic `Player` mapping | Done (synthetic_v1) |
| Player parse / export JSON | Done |
| Roster Viewer dock (filterable players + jump-to-hex) | Done |
| Enable Editing / Save with `.bak` backup | Done |
| Transactional byte patches + undo / redo | Done |
| Edit player Name / OVR / Height (confirmed fields) | Done |
| AI propose edits + human approval | Done |
| **Plugin Marketplace dock (install / enable / disable)** | **Done** |
| **Stub editors: cyberface, shoes, portraits, draft, jersey, coach** | **Done** |
| Teams / Coaches viewer tabs | Placeholder (await confirmed parsers) |

## Tech stack

Python 3.13+, PySide6, Pydantic, construct, numpy, pandas, msgspec, PyYAML, Rich, pytest, ruff, mypy, uv. Built-in dark Fusion theme.

## Quick start

```bash
# Install uv if needed: https://docs.astral.sh/uv/
uv sync --all-extras

# Generate synthetic sample rosters (no game files required)
uv run python scripts/generate_fixtures.py

# Run tests
uv run pytest

# Launch the Inspector / Editor
uv run python main.py
# or, after sync: uv run nba2k14-roster-studio
```

## Standalone app

Build a redistributeable onedir bundle with PyInstaller (no Python install required on the target machine):

```bash
uv sync --all-extras
uv run python scripts/build_standalone.py --clean
```

Output:

| Platform | Binary |
|---|---|
| Linux / macOS | `dist/NBA2K14-Roster-Studio/NBA2K14-Roster-Studio` |
| Windows | `dist/NBA2K14-Roster-Studio/NBA2K14-Roster-Studio.exe` |

Zip the entire `dist/NBA2K14-Roster-Studio/` folder to share. The build must be run on the same OS family you distribute for (cross-OS binaries are not produced). Spec: `NBA2K14-Roster-Studio.spec`.

## Architecture

```
Parser Layer  →  Domain Models  →  Services  →  UI
                     ↑
              AI providers (never mutate parser)
                     ↑
                 Plugins ← Marketplace catalog
```

| Package | Role |
|---|---|
| `app/binary` | Low-level hashing, entropy, region heuristics |
| `app/parser` | Analyzer, strings, structures, patterns, signatures, player parser / encoder |
| `app/parser/layouts` | Confirmed layout profiles (`synthetic_v1`) |
| `app/patterns` | Builtin hypothesis pattern sets (YAML) |
| `app/models` | Pydantic domain models |
| `app/services` | Orchestration + DI |
| `app/marketplace` | Catalog, install state, stub editor bundles |
| `app/ai` | Provider registry / CLI+HTTP backends |
| `app/plugins` | Plugin manager + builtin example plugin |
| `app/gui` | PySide6 shell: docks (incl. **Marketplace**), hex, palette |

See `docs/architecture.md` for details.

## Command palette

`Ctrl+Shift+P` — Open Roster, Analyze, Enable Editing, Propose AI Edits,
**Plugin Marketplace**, Undo / Redo, …

## Plugin Marketplace (Phase 7)

1. Open **Marketplace** dock (`Ctrl+Shift+M`)
2. Select a catalog plugin (cyberface / shoes / portraits / draft / jersey / coach)
3. **Install** → registers + enables; commands appear in the palette
4. **Disable / Enable / Uninstall** manage lifecycle
5. State persists under `~/.config/nba2k14-roster-studio/marketplace_state.json`

Stub editors **do not write bytes** until confirmed offsets land in
`docs/known_offsets.md`.

## AI Editing (Phase 6)

Propose AI Edits → approval dialog → `human_approved=True` → `EditService` transaction.

## Roadmap

1. Roster Inspector
2. Reverse Engineering Toolkit
3. Player Parser
4. Roster Viewer
5. Roster Editor
6. AI Editing
7. Plugin Marketplace ← **you are here**

## License

MIT — see `LICENSE`.
