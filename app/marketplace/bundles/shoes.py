"""Shoes editor marketplace bundle (stub)."""

from __future__ import annotations

from app.marketplace.bundles._stub import make_stub_editor
from app.plugins.base import Plugin

_Plugin = make_stub_editor(
    plugin_id="editor.shoes",
    name="Shoes Editor",
    category="shoe_editor",
    description="Stub shoes editor — awaiting confirmed offsets.",
    command_id="plugin.editor.shoes.status",
    command_title="Shoes Editor: Status",
)


def create_plugin() -> Plugin:
    return _Plugin()
