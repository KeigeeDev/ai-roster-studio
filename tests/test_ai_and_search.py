"""AI registry and search utility tests."""

from __future__ import annotations

from app.ai.base import AIRequest
from app.ai.registry import AIProviderRegistry
from app.utils.search import BinarySearcher, BinarySearchQuery, SearchMode


def test_ai_registry_null_provider() -> None:
    reg = AIProviderRegistry()
    reg.register_defaults()
    names = {p["name"] for p in reg.list_providers()}
    assert {
        "null",
        "claude_cli",
        "openai",
        "gemini_cli",
        "codex_cli",
        "ollama",
        "lmstudio",
    } <= names
    resp = reg.complete(AIRequest(prompt="Analyze this roster."))
    assert resp.success
    assert "summary" in resp.data


def test_binary_search_modes() -> None:
    data = b"\x00\x01\x02\x03HELLO\x00" + (100).to_bytes(4, "little")
    s = BinarySearcher()
    assert s.find_all(data, BinarySearchQuery(SearchMode.STRING, "HELLO")) == [4]
    assert s.find_all(data, BinarySearchQuery(SearchMode.HEX, "01 02 03")) == [1]
    hits = s.find_all(
        data, BinarySearchQuery(SearchMode.INTEGER, "100", little_endian=True, width=4)
    )
    assert hits == [10]
