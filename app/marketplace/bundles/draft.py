"""Draft class editor marketplace bundle (stub)."""

from __future__ import annotations

from app.marketplace.bundles._stub import make_stub_editor
from app.plugins.base import Plugin

_Plugin = make_stub_editor(
    plugin_id="editor.draft",
    name="Draft Class Editor",
    category="draft_editor",
    description="Stub draft-class editor — awaiting confirmed offsets.",
    command_id="plugin.editor.draft.status",
    command_title="Draft Class Editor: Status",
)


def create_plugin() -> Plugin:
    return _Plugin()
