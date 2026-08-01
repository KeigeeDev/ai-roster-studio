"""Example stub plugin — demonstrates marketplace-ready shape."""

from __future__ import annotations

from app.plugins.base import Plugin, PluginContext, PluginManifest


class ExampleInspectorPlugin(Plugin):
    manifest = PluginManifest(
        id="example_inspector_hints",
        name="Example Inspector Hints",
        version="0.1.0",
        description="Adds sample RE hints to the command palette (Phase 1 demo).",
        category="reverse_engineering",
    )

    def activate(self, ctx: PluginContext) -> None:
        ctx.data["example_inspector_hints"] = True

    def commands(self) -> list[dict[str, str]]:
        return [
            {
                "id": "plugin.example.hint",
                "title": "Plugin: Show Example RE Hint",
            }
        ]


def create_plugin() -> Plugin:
    return ExampleInspectorPlugin()
