"""Discover, load, and manage plugins."""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path
from typing import Any

from app.plugins.base import Plugin, PluginContext, PluginManifest

# Top-level app.plugins modules that are infrastructure, not plugins.
_SKIP_MODULES = frozenset({"base", "manager"})


class PluginManager:
    def __init__(self) -> None:
        self._plugins: dict[str, Plugin] = {}
        self._active: set[str] = set()

    def __contains__(self, plugin_id: str) -> bool:
        return plugin_id in self._plugins

    def register(self, plugin: Plugin) -> None:
        self._plugins[plugin.manifest.id] = plugin

    def unregister(self, plugin_id: str) -> None:
        if plugin_id in self._active:
            raise RuntimeError(f"Cannot unregister active plugin: {plugin_id}")
        self._plugins.pop(plugin_id, None)

    def get(self, plugin_id: str) -> Plugin | None:
        return self._plugins.get(plugin_id)

    def is_active(self, plugin_id: str) -> bool:
        return plugin_id in self._active

    def list_manifests(self) -> list[PluginManifest]:
        return [p.manifest for p in self._plugins.values()]

    def activate(self, plugin_id: str, ctx: PluginContext) -> None:
        plugin = self._plugins[plugin_id]
        plugin.activate(ctx)
        self._active.add(plugin_id)

    def deactivate(self, plugin_id: str, ctx: PluginContext) -> None:
        if plugin_id in self._plugins and plugin_id in self._active:
            self._plugins[plugin_id].deactivate(ctx)
            self._active.discard(plugin_id)

    def activate_all(self, ctx: PluginContext) -> None:
        for pid, plugin in self._plugins.items():
            if plugin.manifest.enabled_by_default and pid not in self._active:
                plugin.activate(ctx)
                self._active.add(pid)

    def discover_builtin(self) -> int:
        """Import built-in plugins under ``app.plugins.*`` (non-recursive)."""
        count = 0
        package = importlib.import_module("app.plugins")
        pkg_path = Path(package.__file__ or "").parent
        for mod in pkgutil.iter_modules([str(pkg_path)]):
            if mod.name in _SKIP_MODULES or mod.name.startswith("_"):
                continue
            module = importlib.import_module(f"app.plugins.{mod.name}")
            factory = getattr(module, "create_plugin", None)
            if callable(factory):
                plugin = factory()
                if isinstance(plugin, Plugin):
                    self.register(plugin)
                    count += 1
        return count

    def all_commands(self) -> list[dict[str, Any]]:
        cmds: list[dict[str, Any]] = []
        for pid in self._active:
            for cmd in self._plugins[pid].commands():
                cmds.append({**cmd, "plugin_id": pid})
        return cmds
