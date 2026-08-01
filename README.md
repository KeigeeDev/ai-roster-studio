# NBA 2K14 Roster Studio

Professional open-source desktop toolkit for inspecting, reverse-engineering, and
editing NBA 2K14 `.ROS` roster files.

**Phase 6 — AI Editing** is shipping now. AI proposes structured edit ops;
**human approval is required** before any write.

## Philosophy

Treat this like Wireshark + HxD + Cheat Engine + Visual Studio for roster binaries:

- Reverse engineer first; never assume the ROS layout
- Parser logic is UI-free and reusable
- AI providers are swappable behind an interface
- Features grow as plugins
- Every scanner has tests

## Features (Phase 6)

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
| Plugin system | Done (stub marketplace shape) |
| `construct` PlayerRecord + Pydantic `Player` mapping | Done (synthetic_v1) |
| Player parse / export JSON | Done |
| Roster Viewer dock (filterable players + jump-to-hex) | Done |
| Enable Editing / Save with `.bak` backup | Done |
| Transactional byte patches + undo / redo | Done |
| Edit player Name / OVR / Height (confirmed fields) | Done |
| **AI propose edits (`set_player_field` / `replace_bytes`)** | **Done** |
| **Human approval dialog before apply** | **Done** |
| Teams / Coaches viewer tabs | Placeholder (await confirmed parsers) |
| Plugin marketplace | Phase 7 |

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
```

## Architecture

```
Parser Layer  →  Domain Models  →  Services  →  UI
                     ↑
              AI providers (never mutate parser)
                     ↑
                 Plugins
```

| Package | Role |
|---|---|
| `app/binary` | Low-level hashing, entropy, region heuristics |
| `app/parser` | Analyzer, strings, structures, patterns, signatures, player parser / encoder |
| `app/parser/layouts` | Confirmed layout profiles (`synthetic_v1`) |
| `app/patterns` | Builtin hypothesis pattern sets (YAML) |
| `app/models` | Pydantic domain models (analysis + RE + Player + edits + AI proposals) |
| `app/services` | Orchestration + DI (`EditService`, `AIEditService`) |
| `app/ai` | Provider registry / CLI+HTTP backends |
| `app/plugins` | Installable feature modules |
| `app/gui` | PySide6 shell: docks, approval dialog, hex viewer, palette |

See `docs/architecture.md` for details.

## Command palette

`Ctrl+Shift+P` — Open Roster, Analyze, Parse Players, Enable Editing, Save,
Undo / Redo, **Propose AI Edits**, Compare, Bookmark, …

## Editing (Phase 5)

1. Open a roster and Parse Players (auto on analyze for `synthetic_v1`)
2. **Enable Editing** (`Ctrl+Shift+E`)
3. Double-click **Name / OVR / Height** in the Roster dock
4. **Save** (`Ctrl+S`) writes the file and creates a timestamped `.bak`
5. **Undo / Redo** walk the transaction stack

## AI Editing (Phase 6)

1. Open / analyze a roster (players parsed)
2. **Propose AI Edits** (`Ctrl+Shift+G`) or AI dock → Propose Edits
3. Review ops in the approval dialog (check/uncheck individually)
4. **Approve Selected** → `AIEditService.apply(..., human_approved=True)`
5. Reject discards the proposal with **no writes**

Safety invariant: `apply` raises unless `human_approved=True` is passed explicitly
from the UI. AI JSON cannot set that flag.

Offline **null** provider returns deterministic demo ops for tests and dry runs.

## AI

Providers are selected at runtime. The null/offline provider always works.
Configure optional backends via PATH / env (`OPENAI_API_KEY`, `OLLAMA_HOST`, `LMSTUDIO_HOST`, …).
AI responses are structured JSON and never write parser code or roster bytes directly.

## Roadmap

1. Roster Inspector
2. Reverse Engineering Toolkit
3. Player Parser
4. Roster Viewer
5. Roster Editor
6. AI Editing ← **you are here**
7. Plugin Marketplace

## License

MIT — see `LICENSE`.
