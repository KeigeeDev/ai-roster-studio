# NBA 2K14 Roster Studio

Professional open-source desktop toolkit for inspecting, reverse-engineering, and
(eventually) editing NBA 2K14 `.ROS` roster files.

**Phase 4 — Roster Viewer** is shipping now. Editing remains intentionally disabled.

## Philosophy

Treat this like Wireshark + HxD + Cheat Engine + Visual Studio for roster binaries:

- Reverse engineer first; never assume the ROS layout
- Parser logic is UI-free and reusable
- AI providers are swappable behind an interface
- Features grow as plugins
- Every scanner has tests

## Features (Phase 4)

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
| **Roster Viewer dock (filterable players + jump-to-hex)** | **Done** |
| Teams / Coaches viewer tabs | Placeholder (await confirmed parsers) |
| Binary editing | Phase 5 — blocked on purpose |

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

# Launch the Inspector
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
| `app/parser` | Analyzer, strings, structures, patterns, signatures, player parser |
| `app/parser/layouts` | Confirmed layout profiles (`synthetic_v1`) |
| `app/patterns` | Builtin hypothesis pattern sets (YAML) |
| `app/models` | Pydantic domain models (analysis + RE + Player) |
| `app/services` | Orchestration + DI container |
| `app/ai` | Provider registry / CLI+HTTP backends |
| `app/plugins` | Installable feature modules |
| `app/gui` | PySide6 shell: docks (incl. **Roster**), hex viewer, palette |

See `docs/architecture.md` for details.

## Command palette

`Ctrl+Shift+P` — Open Roster, Analyze, Parse Players, **Show Roster Viewer**, Compare,
Bookmark, Link Annotations, Scan Signatures, Export/Import Finding Pack, Run AI, …

## AI

Providers are selected at runtime. The null/offline provider always works.
Configure optional backends via PATH / env (`OPENAI_API_KEY`, `OLLAMA_HOST`, `LMSTUDIO_HOST`, …).
AI responses are structured JSON and never write parser code.

## Roadmap

1. Roster Inspector
2. Reverse Engineering Toolkit
3. Player Parser
4. Roster Viewer ← **you are here**
5. Roster Editor
6. AI Editing
7. Plugin Marketplace

## License

MIT — see `LICENSE`.
