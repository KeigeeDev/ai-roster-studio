"""Marketplace domain models (Phase 7)."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class PluginInstallState(StrEnum):
    AVAILABLE = "available"
    INSTALLED = "installed"
    ENABLED = "enabled"


class CatalogEntry(BaseModel):
    """One installable plugin listed in the marketplace catalog."""

    id: str
    name: str
    version: str = "0.1.0"
    description: str = ""
    author: str = "NBA 2K14 Roster Studio"
    category: str = "editor"
    tags: list[str] = Field(default_factory=list)
    module: str
    """Import path exposing ``create_plugin()``."""
    permissions: list[str] = Field(default_factory=list)
    requires_confirmed_layout: bool = True
    homepage: str = ""


class InstallRecord(BaseModel):
    """Persisted install/enable state for one catalog plugin."""

    plugin_id: str
    version: str
    enabled: bool = True
    installed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class MarketplaceState(BaseModel):
    """On-disk install ledger."""

    installed: dict[str, InstallRecord] = Field(default_factory=dict)


class MarketplaceListing(BaseModel):
    """Catalog entry joined with local install/active status for the UI."""

    entry: CatalogEntry
    state: PluginInstallState
    active: bool = False


class MarketplaceError(ValueError):
    """Raised when a marketplace operation fails."""


__all__ = [
    "CatalogEntry",
    "InstallRecord",
    "MarketplaceError",
    "MarketplaceListing",
    "MarketplaceState",
    "PluginInstallState",
]
