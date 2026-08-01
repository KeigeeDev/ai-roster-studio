"""Shared stub factory for marketplace editor plugins."""

from __future__ import annotations

from app.plugins.base import Plugin, PluginContext, PluginManifest


def make_stub_editor(
    *,
    plugin_id: str,
    name: str,
    category: str,
    description: str,
    command_id: str,
    command_title: str,
    version: str = "0.1.0",
) -> type[Plugin]:
    """Build a Plugin subclass that registers a status command only.

    Stub editors intentionally do not write bytes — confirmed layouts must land
    in docs/known_offsets.md before binary editing is enabled for these domains.
    """

    class StubEditorPlugin(Plugin):
        manifest = PluginManifest(
            id=plugin_id,
            name=name,
            version=version,
            description=description,
            category=category,
            enabled_by_default=True,
            permissions=["read_roster"],
        )

        def activate(self, ctx: PluginContext) -> None:
            ctx.data[plugin_id] = {
                "installed": True,
                "status": "awaiting_confirmed_layout",
                "category": category,
            }

        def deactivate(self, ctx: PluginContext) -> None:
            ctx.data.pop(plugin_id, None)

        def commands(self) -> list[dict[str, str]]:
            return [{"id": command_id, "title": command_title}]

    StubEditorPlugin.__name__ = f"{category.title().replace('_', '')}Plugin"
    StubEditorPlugin.__qualname__ = StubEditorPlugin.__name__
    return StubEditorPlugin


__all__ = ["make_stub_editor"]
