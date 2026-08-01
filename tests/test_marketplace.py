"""Phase 7 — Plugin Marketplace catalog install/enable/disable."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.marketplace.catalog_loader import load_catalog
from app.marketplace.models import MarketplaceError, PluginInstallState
from app.marketplace.service import MarketplaceService
from app.plugins.base import PluginContext
from app.plugins.manager import PluginManager


@pytest.fixture
def market(tmp_path: Path) -> MarketplaceService:
    mgr = PluginManager()
    svc = MarketplaceService(
        mgr,
        state_path=tmp_path / "marketplace_state.json",
    )
    ctx = PluginContext(services={"tmp": True})
    svc.set_context(ctx)
    return svc


def test_builtin_catalog_lists_editor_plugins() -> None:
    entries = load_catalog()
    ids = {e.id for e in entries}
    assert {
        "editor.cyberface",
        "editor.shoes",
        "editor.portraits",
        "editor.draft",
        "editor.jersey",
        "editor.coach",
    } <= ids
    assert all(e.module.startswith("app.marketplace.bundles.") for e in entries)


def test_install_enable_disable_uninstall(market: MarketplaceService) -> None:
    listings = market.listings()
    assert all(x.state == PluginInstallState.AVAILABLE for x in listings)

    plugin = market.install("editor.cyberface")
    assert plugin.manifest.id == "editor.cyberface"
    assert market.is_installed("editor.cyberface")
    assert market.plugins.is_active("editor.cyberface")
    assert any(
        c["id"] == "plugin.editor.cyberface.status" for c in market.plugins.all_commands()
    )

    cyber = next(x for x in market.listings() if x.entry.id == "editor.cyberface")
    assert cyber.state == PluginInstallState.ENABLED

    market.disable("editor.cyberface")
    assert not market.plugins.is_active("editor.cyberface")
    cyber = next(x for x in market.listings() if x.entry.id == "editor.cyberface")
    assert cyber.state == PluginInstallState.INSTALLED

    market.enable("editor.cyberface")
    assert market.plugins.is_active("editor.cyberface")

    market.uninstall("editor.cyberface")
    assert not market.is_installed("editor.cyberface")
    assert "editor.cyberface" not in market.plugins


def test_install_persists_and_restores(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    mgr1 = PluginManager()
    svc1 = MarketplaceService(mgr1, state_path=state)
    svc1.set_context(PluginContext(services=None))
    svc1.install("editor.shoes")
    assert state.exists()

    mgr2 = PluginManager()
    svc2 = MarketplaceService(mgr2, state_path=state)
    svc2.set_context(PluginContext(services=None))
    assert svc2.is_installed("editor.shoes")
    restored = svc2.restore_installed()
    assert restored == 1
    assert mgr2.is_active("editor.shoes")
    assert any(c["id"] == "plugin.editor.shoes.status" for c in mgr2.all_commands())


def test_double_install_rejected(market: MarketplaceService) -> None:
    market.install("editor.jersey")
    with pytest.raises(MarketplaceError, match="Already installed"):
        market.install("editor.jersey")


def test_unknown_plugin_rejected(market: MarketplaceService) -> None:
    with pytest.raises(MarketplaceError, match="Unknown catalog plugin"):
        market.install("editor.does_not_exist")


def test_status_message(market: MarketplaceService) -> None:
    market.install("editor.coach")
    msg = market.status_message("editor.coach")
    assert "Coach Editor" in msg
    assert "known_offsets.md" in msg


def test_discover_builtin_still_finds_example() -> None:
    mgr = PluginManager()
    count = mgr.discover_builtin()
    assert count >= 1
    assert any(m.id == "example_inspector_hints" for m in mgr.list_manifests())
