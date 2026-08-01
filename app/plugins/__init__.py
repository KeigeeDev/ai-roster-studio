"""Plugin system — every future feature should be installable."""

from __future__ import annotations

from app.plugins.base import Plugin, PluginContext, PluginManifest
from app.plugins.manager import PluginManager

__all__ = [
    "Plugin",
    "PluginContext",
    "PluginManifest",
    "PluginManager",
]
