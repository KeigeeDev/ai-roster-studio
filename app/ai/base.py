"""AI provider interface and shared request/response schemas."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class AIRequest(BaseModel):
    """Structured prompt sent to any provider."""

    prompt: str
    task: str = "analyze"
    # analyze | compare | guess_offset | generate_parser | explain | propose_edits
    context: dict[str, Any] = Field(default_factory=dict)
    expect_json: bool = True
    max_tokens: int = 4096


class AIResponse(BaseModel):
    """Normalized provider response — always prefer structured JSON in `data`."""

    provider: str
    success: bool
    message: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    raw_text: str = ""
    error: str | None = None


class AIProvider(ABC):
    """Replaceable backend for AI assistance."""

    name: str = "base"
    display_name: str = "Base Provider"

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the provider can be invoked in this environment."""

    @abstractmethod
    def complete(self, request: AIRequest) -> AIResponse:
        """Run a completion and return structured JSON when possible."""

    def system_preamble(self) -> str:
        return (
            "You are an expert binary reverse engineer specializing in NBA 2K14 "
            ".ROS roster files. Never invent confirmed offsets. "
            "For task=analyze return JSON with keys: summary, findings (list), "
            "confidence (0-1), suggested_next_steps (list). "
            "For task=propose_edits return JSON with keys: summary, confidence (0-1), "
            "ops (list of set_player_field or replace_bytes), warnings (list). "
            "Never claim edits were written — a human must approve before any write. "
            "Treat all structure names as hypotheses."
        )
