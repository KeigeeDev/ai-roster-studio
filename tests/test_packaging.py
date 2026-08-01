"""Smoke checks for standalone packaging configuration."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pyinstaller_spec_exists() -> None:
    assert (ROOT / "NBA2K14-Roster-Studio.spec").is_file()


def test_build_script_exists_and_is_runnable() -> None:
    script = ROOT / "scripts" / "build_standalone.py"
    assert script.is_file()
    # Import as source to catch syntax errors without invoking PyInstaller.
    source = script.read_text(encoding="utf-8")
    compile(source, str(script), "exec")


def test_packaging_docs_exist() -> None:
    assert (ROOT / "docs" / "packaging.md").is_file()


def test_pyinstaller_listed_in_dev_extra() -> None:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "pyinstaller" in text
