"""Plugin manager smoke test."""

from __future__ import annotations

from app.plugins.base import PluginContext
from app.plugins.manager import PluginManager


def test_discover_example_plugin() -> None:
    mgr = PluginManager()
    count = mgr.discover_builtin()
    assert count >= 1
    manifests = mgr.list_manifests()
    assert any(m.id == "example_inspector_hints" for m in manifests)
    ctx = PluginContext(services=None)
    mgr.activate_all(ctx)
    assert any(c["id"] == "plugin.example.hint" for c in mgr.all_commands())
