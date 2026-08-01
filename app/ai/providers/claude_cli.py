"""Claude CLI provider (optional external binary)."""

from __future__ import annotations

import json
import shutil
import subprocess

from app.ai.base import AIProvider, AIRequest, AIResponse


class ClaudeCLIProvider(AIProvider):
    name = "claude_cli"
    display_name = "Claude CLI"

    def is_available(self) -> bool:
        return shutil.which("claude") is not None

    def complete(self, request: AIRequest) -> AIResponse:
        if not self.is_available():
            return AIResponse(
                provider=self.name,
                success=False,
                error="claude CLI not found on PATH",
            )
        prompt = f"{self.system_preamble()}\n\nTASK={request.task}\n\n{request.prompt}\n"
        if request.context:
            prompt += f"\nCONTEXT_JSON:\n{json.dumps(request.context)[:12000]}\n"
        prompt += "\nRespond with JSON only."
        try:
            proc = subprocess.run(
                ["claude", "-p", prompt],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return AIResponse(provider=self.name, success=False, error=str(exc))
        raw = (proc.stdout or "").strip()
        data = _try_parse_json(raw)
        return AIResponse(
            provider=self.name,
            success=proc.returncode == 0 and bool(data),
            message="claude CLI completed" if proc.returncode == 0 else "claude CLI failed",
            data=data,
            raw_text=raw or proc.stderr,
            error=None if proc.returncode == 0 else (proc.stderr or "non-zero exit"),
        )


def _try_parse_json(text: str) -> dict:
    text = text.strip()
    if not text:
        return {}
    try:
        val = json.loads(text)
        return val if isinstance(val, dict) else {"value": val}
    except json.JSONDecodeError:
        # Attempt to extract fenced JSON.
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                val = json.loads(text[start : end + 1])
                return val if isinstance(val, dict) else {"value": val}
            except json.JSONDecodeError:
                return {"summary": text[:2000], "findings": [], "confidence": 0.0}
        return {"summary": text[:2000], "findings": [], "confidence": 0.0}
