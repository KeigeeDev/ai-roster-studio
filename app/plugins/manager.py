"""Discover, load, and manage plugins."""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path
from typing import Any

from app.plugins.base import Plugin, PluginContext, PluginManifest


class PluginManager:
    def __init__(self) -> None:
        self._plugins: dict[str, Plugin] = {}
        self._active: set[str] = set()

    def register(self, plugin: Plugin) -> None:
        self._plugins[plugin.manifest.id] = plugin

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
            if plugin.manifest.enabled_by_default:
                plugin.activate(ctx)
                self._active.add(pid)

    def discover_builtin(self) -> int:
        """Import built-in example plugins under app.plugins.* packages."""
        count = 0
        package = importlib.import_module("app.plugins")
        pkg_path = Path(package.__file__ or "").parent
        for mod in pkgutil.iter_modules([str(pkg_path)]):
            if mod.name in {"base", "manager"} or mod.name.startswith("_"):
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
