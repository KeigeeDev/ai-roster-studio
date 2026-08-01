"""Codex CLI provider (optional external binary)."""

from __future__ import annotations

import json
import shutil
import subprocess

from app.ai.base import AIProvider, AIRequest, AIResponse
from app.ai.providers.claude_cli import _try_parse_json


class CodexCLIProvider(AIProvider):
    name = "codex_cli"
    display_name = "Codex CLI"

    def is_available(self) -> bool:
        return shutil.which("codex") is not None

    def complete(self, request: AIRequest) -> AIResponse:
        if not self.is_available():
            return AIResponse(
                provider=self.name, success=False, error="codex CLI not found on PATH"
            )
        prompt = (
            f"{self.system_preamble()}\nTASK={request.task}\n{request.prompt}\n"
            f"CONTEXT:\n{json.dumps(request.context)[:12000]}\nJSON only."
        )
        try:
            proc = subprocess.run(
                ["codex", "exec", prompt],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return AIResponse(provider=self.name, success=False, error=str(exc))
        raw = (proc.stdout or "").strip()
        return AIResponse(
            provider=self.name,
            success=proc.returncode == 0,
            data=_try_parse_json(raw),
            raw_text=raw or proc.stderr,
            error=None if proc.returncode == 0 else (proc.stderr or "non-zero exit"),
        )
