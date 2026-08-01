"""OpenAI HTTP provider (optional; requires OPENAI_API_KEY)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from app.ai.base import AIProvider, AIRequest, AIResponse


class OpenAIProvider(AIProvider):
    name = "openai"
    display_name = "OpenAI"

    def is_available(self) -> bool:
        return bool(os.environ.get("OPENAI_API_KEY"))

    def complete(self, request: AIRequest) -> AIResponse:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return AIResponse(
                provider=self.name, success=False, error="OPENAI_API_KEY not set"
            )
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": self.system_preamble()},
                {
                    "role": "user",
                    "content": (
                        f"TASK={request.task}\n{request.prompt}\n"
                        f"CONTEXT:\n{json.dumps(request.context)[:12000]}\n"
                        "Respond with JSON only."
                    ),
                },
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": request.max_tokens,
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return AIResponse(provider=self.name, success=False, error=str(exc))
        raw = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        try:
            data = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            data = {"summary": raw, "findings": [], "confidence": 0.0}
        return AIResponse(
            provider=self.name, success=True, message="ok", data=data, raw_text=raw
        )
