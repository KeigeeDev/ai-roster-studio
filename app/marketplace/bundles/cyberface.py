"""Cyberface editor marketplace bundle (stub)."""

from __future__ import annotations

from app.marketplace.bundles._stub import make_stub_editor
from app.plugins.base import Plugin

_Plugin = make_stub_editor(
    plugin_id="editor.cyberface",
    name="Cyberface Editor",
    category="cyberface_editor",
    description="Stub cyberface editor — awaiting confirmed offsets.",
    command_id="plugin.editor.cyberface.status",
    command_title="Cyberface Editor: Status",
)


def create_plugin() -> Plugin:
    return _Plugin()
