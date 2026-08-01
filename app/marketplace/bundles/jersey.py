"""Jersey editor marketplace bundle (stub)."""

from __future__ import annotations

from app.marketplace.bundles._stub import make_stub_editor
from app.plugins.base import Plugin

_Plugin = make_stub_editor(
    plugin_id="editor.jersey",
    name="Jersey Editor",
    category="jersey_editor",
    description="Stub jersey editor — awaiting confirmed offsets.",
    command_id="plugin.editor.jersey.status",
    command_title="Jersey Editor: Status",
)


def create_plugin() -> Plugin:
    return _Plugin()
