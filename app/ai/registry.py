"""Registry for switching AI providers without code changes."""

from __future__ import annotations

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.providers.claude_cli import ClaudeCLIProvider
from app.ai.providers.codex_cli import CodexCLIProvider
from app.ai.providers.gemini_cli import GeminiCLIProvider
from app.ai.providers.lmstudio import LMStudioProvider
from app.ai.providers.null_provider import NullAIProvider
from app.ai.providers.ollama import OllamaProvider
from app.ai.providers.openai_provider import OpenAIProvider


class AIProviderRegistry:
    """Named provider registry with an active selection."""

    def __init__(self) -> None:
        self._providers: dict[str, AIProvider] = {}
        self._active: str = "null"

    def register(self, provider: AIProvider) -> None:
        self._providers[provider.name] = provider

    def register_defaults(self) -> None:
        for provider in (
            NullAIProvider(),
            ClaudeCLIProvider(),
            OpenAIProvider(),
            GeminiCLIProvider(),
            CodexCLIProvider(),
            OllamaProvider(),
            LMStudioProvider(),
        ):
            self.register(provider)
        self._active = "null"

    def list_providers(self) -> list[dict[str, str | bool]]:
        return [
            {
                "name": p.name,
                "display_name": p.display_name,
                "available": p.is_available(),
            }
            for p in self._providers.values()
        ]

    @property
    def active_name(self) -> str:
        return self._active

    def set_active(self, name: str) -> None:
        if name not in self._providers:
            raise KeyError(f"Unknown AI provider: {name}")
        self._active = name

    def get(self, name: str | None = None) -> AIProvider:
        key = name or self._active
        return self._providers[key]

    def complete(self, request: AIRequest, *, provider: str | None = None) -> AIResponse:
        return self.get(provider).complete(request)
