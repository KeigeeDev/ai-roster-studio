#!/usr/bin/env python3
"""Build a standalone NBA 2K14 Roster Studio application with PyInstaller.

Usage:
    uv sync --all-extras
    uv run python scripts/build_standalone.py

Output:
    dist/NBA2K14-Roster-Studio/NBA2K14-Roster-Studio[.exe]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "NBA2K14-Roster-Studio.spec"
DIST = ROOT / "dist" / "NBA2K14-Roster-Studio"


def _binary_path() -> Path:
    name = "NBA2K14-Roster-Studio.exe" if sys.platform == "win32" else "NBA2K14-Roster-Studio"
    return DIST / name


def build(*, clean: bool, noconfirm: bool) -> Path:
    if not SPEC.is_file():
        raise SystemExit(f"Missing PyInstaller spec: {SPEC}")

    if clean:
        for path in (ROOT / "build", ROOT / "dist"):
            if path.exists():
                shutil.rmtree(path)
                print(f"Removed {path}")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(SPEC),
        "--distpath",
        str(ROOT / "dist"),
        "--workpath",
        str(ROOT / "build"),
    ]
    if noconfirm:
        cmd.append("--noconfirm")

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)

    binary = _binary_path()
    if not binary.is_file():
        raise SystemExit(f"Build finished but binary not found: {binary}")

    print()
    print("Standalone app ready:")
    print(f"  {binary}")
    print()
    print("Run it directly, or zip the folder for distribution:")
    print(f"  {DIST}")
    return binary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove build/ and dist/ before packaging",
    )
    parser.add_argument(
        "--noconfirm",
        action="store_true",
        default=True,
        help="Overwrite existing dist output without prompting (default: on)",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Ask before overwriting an existing dist output",
    )
    args = parser.parse_args(argv)
    noconfirm = not args.confirm
    build(clean=args.clean, noconfirm=noconfirm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
