"""Portraits editor marketplace bundle (stub)."""

from __future__ import annotations

from app.marketplace.bundles._stub import make_stub_editor
from app.plugins.base import Plugin

_Plugin = make_stub_editor(
    plugin_id="editor.portraits",
    name="Portraits Editor",
    category="portrait_editor",
    description="Stub portraits editor — awaiting confirmed offsets.",
    command_id="plugin.editor.portraits.status",
    command_title="Portraits Editor: Status",
)


def create_plugin() -> Plugin:
    return _Plugin()
