"""Ollama local provider."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.providers.claude_cli import _try_parse_json


class OllamaProvider(AIProvider):
    name = "ollama"
    display_name = "Ollama"

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip(
            "/"
        )

    def is_available(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=1.5) as resp:
                return resp.status == 200
        except Exception:
            return False

    def complete(self, request: AIRequest) -> AIResponse:
        model = os.environ.get("OLLAMA_MODEL", "llama3.2")
        payload = {
            "model": model,
            "stream": False,
            "prompt": (
                f"{self.system_preamble()}\nTASK={request.task}\n{request.prompt}\n"
                f"CONTEXT:\n{json.dumps(request.context)[:12000]}\nJSON only."
            ),
            "format": "json",
        }
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return AIResponse(provider=self.name, success=False, error=str(exc))
        raw = body.get("response", "")
        return AIResponse(
            provider=self.name,
            success=True,
            data=_try_parse_json(raw),
            raw_text=raw,
        )
