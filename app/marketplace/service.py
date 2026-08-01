"""Plugin marketplace — discover, install, enable catalog plugins (Phase 7)."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from app.marketplace.catalog_loader import load_catalog
from app.marketplace.models import (
    CatalogEntry,
    InstallRecord,
    MarketplaceError,
    MarketplaceListing,
    MarketplaceState,
    PluginInstallState,
)
from app.plugins.base import Plugin, PluginContext
from app.plugins.manager import PluginManager


def default_state_path() -> Path:
    root = Path.home() / ".config" / "nba2k14-roster-studio"
    root.mkdir(parents=True, exist_ok=True)
    return root / "marketplace_state.json"


class MarketplaceService:
    """Local catalog marketplace (no remote network required).

    Install imports a catalog module's ``create_plugin()`` and registers it with
    ``PluginManager``. Enable/disable toggles activation. State persists to JSON.
    """

    def __init__(
        self,
        plugin_manager: PluginManager,
        *,
        state_path: Path | None = None,
        catalog_path: Path | None = None,
    ) -> None:
        self.plugins = plugin_manager
        self.state_path = state_path or default_state_path()
        self._catalog_path = catalog_path
        self._catalog: dict[str, CatalogEntry] = {}
        self._state = MarketplaceState()
        self._ctx: PluginContext | None = None
        self.reload_catalog()
        self._load_state()

    def set_context(self, ctx: PluginContext) -> None:
        self._ctx = ctx

    def reload_catalog(self) -> list[CatalogEntry]:
        entries = load_catalog(self._catalog_path)
        self._catalog = {e.id: e for e in entries}
        return entries

    def catalog(self) -> list[CatalogEntry]:
        return list(self._catalog.values())

    def get_entry(self, plugin_id: str) -> CatalogEntry:
        if plugin_id not in self._catalog:
            raise MarketplaceError(f"Unknown catalog plugin: {plugin_id}")
        return self._catalog[plugin_id]

    def listings(self) -> list[MarketplaceListing]:
        out: list[MarketplaceListing] = []
        for entry in self._catalog.values():
            record = self._state.installed.get(entry.id)
            active = self.plugins.is_active(entry.id)
            if record is None:
                state = PluginInstallState.AVAILABLE
            elif record.enabled and active:
                state = PluginInstallState.ENABLED
            else:
                state = PluginInstallState.INSTALLED
            out.append(MarketplaceListing(entry=entry, state=state, active=active))
        return out

    def is_installed(self, plugin_id: str) -> bool:
        return plugin_id in self._state.installed

    def install(self, plugin_id: str, *, enable: bool = True) -> Plugin:
        entry = self.get_entry(plugin_id)
        if self.is_installed(plugin_id):
            raise MarketplaceError(f"Already installed: {plugin_id}")
        plugin = self._load_plugin(entry)
        if plugin.manifest.id != entry.id:
            raise MarketplaceError(
                f"Plugin id mismatch: catalog={entry.id} manifest={plugin.manifest.id}"
            )
        self.plugins.register(plugin)
        self._state.installed[plugin_id] = InstallRecord(
            plugin_id=plugin_id,
            version=entry.version,
            enabled=enable,
        )
        self._save_state()
        if enable:
            self.enable(plugin_id)
        return plugin

    def uninstall(self, plugin_id: str) -> None:
        if not self.is_installed(plugin_id):
            raise MarketplaceError(f"Not installed: {plugin_id}")
        if self.plugins.is_active(plugin_id):
            self.disable(plugin_id)
        self.plugins.unregister(plugin_id)
        del self._state.installed[plugin_id]
        self._save_state()

    def enable(self, plugin_id: str) -> None:
        record = self._require_installed(plugin_id)
        ctx = self._require_ctx()
        if plugin_id not in self.plugins:
            # Re-hydrate after restart
            plugin = self._load_plugin(self.get_entry(plugin_id))
            self.plugins.register(plugin)
        self.plugins.activate(plugin_id, ctx)
        record.enabled = True
        self._state.installed[plugin_id] = record
        self._save_state()

    def disable(self, plugin_id: str) -> None:
        record = self._require_installed(plugin_id)
        ctx = self._require_ctx()
        self.plugins.deactivate(plugin_id, ctx)
        record.enabled = False
        self._state.installed[plugin_id] = record
        self._save_state()

    def restore_installed(self) -> int:
        """Re-register and activate plugins from persisted state. Returns count."""
        ctx = self._require_ctx()
        count = 0
        for plugin_id, record in list(self._state.installed.items()):
            if plugin_id not in self._catalog:
                continue
            if plugin_id not in self.plugins:
                plugin = self._load_plugin(self.get_entry(plugin_id))
                self.plugins.register(plugin)
            if record.enabled:
                self.plugins.activate(plugin_id, ctx)
            count += 1
        return count

    def status_message(self, plugin_id: str) -> str:
        entry = self.get_entry(plugin_id)
        listing = next(x for x in self.listings() if x.entry.id == plugin_id)
        layout_note = (
            "Requires confirmed offsets in docs/known_offsets.md before binary writes."
            if entry.requires_confirmed_layout
            else "Layout gating not required."
        )
        return (
            f"{entry.name} v{entry.version}\n"
            f"State: {listing.state.value} (active={listing.active})\n"
            f"Category: {entry.category}\n"
            f"{entry.description.strip()}\n"
            f"{layout_note}"
        )

    def _require_installed(self, plugin_id: str) -> InstallRecord:
        record = self._state.installed.get(plugin_id)
        if record is None:
            raise MarketplaceError(f"Not installed: {plugin_id}")
        return record

    def _require_ctx(self) -> PluginContext:
        if self._ctx is None:
            raise MarketplaceError("Marketplace context not set")
        return self._ctx

    def _load_plugin(self, entry: CatalogEntry) -> Plugin:
        try:
            module = importlib.import_module(entry.module)
        except ImportError as exc:
            raise MarketplaceError(f"Cannot import {entry.module}: {exc}") from exc
        factory = getattr(module, "create_plugin", None)
        if not callable(factory):
            raise MarketplaceError(f"{entry.module} has no create_plugin()")
        plugin = factory()
        if not isinstance(plugin, Plugin):
            raise MarketplaceError(f"{entry.module}.create_plugin() did not return Plugin")
        return plugin

    def _load_state(self) -> None:
        if not self.state_path.exists():
            self._state = MarketplaceState()
            return
        try:
            raw: Any = json.loads(self.state_path.read_text(encoding="utf-8"))
            self._state = MarketplaceState.model_validate(raw)
        except (OSError, json.JSONDecodeError, ValueError):
            self._state = MarketplaceState()

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            self._state.model_dump_json(indent=2),
            encoding="utf-8",
        )


__all__ = ["MarketplaceService", "default_state_path"]
