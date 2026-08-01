"""Coach editor marketplace bundle (stub)."""

from __future__ import annotations

from app.marketplace.bundles._stub import make_stub_editor
from app.plugins.base import Plugin

_Plugin = make_stub_editor(
    plugin_id="editor.coach",
    name="Coach Editor",
    category="coach_editor",
    description="Stub coach editor — awaiting confirmed coach layout.",
    command_id="plugin.editor.coach.status",
    command_title="Coach Editor: Status",
)


def create_plugin() -> Plugin:
    return _Plugin()
