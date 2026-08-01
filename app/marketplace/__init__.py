"""Phase 7 Plugin Marketplace — local catalog discover/install/enable."""

from __future__ import annotations

from app.marketplace.catalog_loader import catalog_path, load_catalog
from app.marketplace.models import (
    CatalogEntry,
    InstallRecord,
    MarketplaceError,
    MarketplaceListing,
    MarketplaceState,
    PluginInstallState,
)
from app.marketplace.service import MarketplaceService, default_state_path

__all__ = [
    "CatalogEntry",
    "InstallRecord",
    "MarketplaceError",
    "MarketplaceListing",
    "MarketplaceService",
    "MarketplaceState",
    "PluginInstallState",
    "catalog_path",
    "default_state_path",
    "load_catalog",
]
