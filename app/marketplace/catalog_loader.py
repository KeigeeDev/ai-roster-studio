"""Load marketplace catalogs (builtin YAML + optional overlays)."""

from __future__ import annotations

from pathlib import Path

import yaml

from app.marketplace.models import CatalogEntry, MarketplaceError

_BUILTIN = Path(__file__).resolve().parent / "catalog" / "builtin.yaml"


def catalog_path() -> Path:
    return _BUILTIN


def load_catalog(path: Path | None = None) -> list[CatalogEntry]:
    """Load catalog entries from YAML. Raises ``MarketplaceError`` on failure."""
    src = path or _BUILTIN
    if not src.exists():
        raise MarketplaceError(f"Catalog not found: {src}")
    try:
        raw = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise MarketplaceError(f"Failed to read catalog: {exc}") from exc
    plugins = raw.get("plugins") if isinstance(raw, dict) else None
    if not isinstance(plugins, list):
        raise MarketplaceError("Catalog must contain a plugins list")
    entries: list[CatalogEntry] = []
    seen: set[str] = set()
    for item in plugins:
        if not isinstance(item, dict):
            continue
        entry = CatalogEntry.model_validate(item)
        if entry.id in seen:
            raise MarketplaceError(f"Duplicate catalog id: {entry.id}")
        seen.add(entry.id)
        entries.append(entry)
    return entries


__all__ = ["catalog_path", "load_catalog"]
