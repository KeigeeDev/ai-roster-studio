# Packaging

Standalone desktop builds use **PyInstaller** (dev extra).

## Build

```bash
uv sync --all-extras
uv run python scripts/build_standalone.py --clean
```

Artifacts land in `dist/NBA2K14-Roster-Studio/` (gitignored). Ship that whole folder.

## Layout

| File | Role |
|---|---|
| `NBA2K14-Roster-Studio.spec` | PyInstaller Analysis / EXE / COLLECT |
| `scripts/build_standalone.py` | Clean + invoke PyInstaller |
| `main.py` | Frozen entry point |

## Notes

- Bundle is **onedir** (more reliable for Qt than onefile). Typical size is a few
  hundred MB because Qt libraries ship with the app.
- YAML data under `app/patterns` and `app/marketplace/catalog` is collected via
  `collect_data_files("app")`.
- Marketplace plugin modules are pulled in through `collect_submodules("app")` so
  dynamic `importlib` installs work offline.
- Build on the OS you intend to distribute for; do not expect a Linux build to run
  on Windows.
- Linux desktops need normal Qt runtime libs (EGL/GL/X11 or Wayland). Headless
  smoke checks can use `QT_QPA_PLATFORM=offscreen`.
