"""AI layer — provider-agnostic structured analysis assistance.

AI must never mutate parser code. Providers only receive analysis context
and return structured JSON suggestions.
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
