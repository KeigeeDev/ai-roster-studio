"""AI layer — provider-agnostic structured analysis and edit proposals.

AI must never mutate parser code or roster bytes. Providers only receive analysis
context and return JSON. Phase 6 writes require human approval via AIEditService.
"""

from __future__ import annotations

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.registry import AIProviderRegistry

__all__ = [
    "AIProvider",
    "AIProviderRegistry",
    "AIRequest",
    "AIResponse",
]
