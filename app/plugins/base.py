"""Plugin contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field


class PluginManifest(BaseModel):
    id: str
    name: str
    version: str = "0.1.0"
    description: str = ""
    author: str = ""
    # Examples: cyberface_editor, shoe_editor, portrait_editor, ...
    category: str = "general"
    enabled_by_default: bool = True
    permissions: list[str] = Field(default_factory=list)


@dataclass
class PluginContext:
    """Services exposed to plugins (read-focused in Phase 1)."""

    services: Any
    data: dict[str, Any] = field(default_factory=dict)


class Plugin(ABC):
    """Base plugin. Marketplace editors are installed via Phase 7 MarketplaceService."""

    manifest: PluginManifest

    @abstractmethod
    def activate(self, ctx: PluginContext) -> None:
        ...

    def deactivate(self, ctx: PluginContext) -> None:
        return None

    def commands(self) -> list[dict[str, str]]:
        """Optional command-palette entries: [{id, title, shortcut?}]."""
        return []
