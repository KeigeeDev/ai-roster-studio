"""LM Studio local OpenAI-compatible provider."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.providers.claude_cli import _try_parse_json


class LMStudioProvider(AIProvider):
    name = "lmstudio"
    display_name = "LM Studio"

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (
            base_url or os.environ.get("LMSTUDIO_HOST", "http://127.0.0.1:1234")
        ).rstrip("/")

    def is_available(self) -> bool:
        try:
            with urllib.request.urlopen(
                f"{self.base_url}/v1/models", timeout=1.5
            ) as resp:
                return resp.status == 200
        except Exception:
            return False

    def complete(self, request: AIRequest) -> AIResponse:
        model = os.environ.get("LMSTUDIO_MODEL", "local-model")
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": self.system_preamble()},
                {
                    "role": "user",
                    "content": (
                        f"TASK={request.task}\n{request.prompt}\n"
                        f"CONTEXT:\n{json.dumps(request.context)[:12000]}\nJSON only."
                    ),
                },
            ],
            "temperature": 0.2,
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return AIResponse(provider=self.name, success=False, error=str(exc))
        raw = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        return AIResponse(
            provider=self.name,
            success=True,
            data=_try_parse_json(raw),
            raw_text=raw,
        )
