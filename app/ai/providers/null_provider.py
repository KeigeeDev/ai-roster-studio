"""No-op / offline stub provider — always available."""

from __future__ import annotations

from app.ai.base import AIProvider, AIRequest, AIResponse


class NullAIProvider(AIProvider):
    name = "null"
    display_name = "Offline (Null)"

    def is_available(self) -> bool:
        return True

    def complete(self, request: AIRequest) -> AIResponse:
        data = {
            "summary": (
                "AI provider is offline. Local heuristics already produced an "
                "analysis report — review structures, strings, and diffs manually."
            ),
            "findings": [
                {
                    "type": "info",
                    "message": "Select Claude CLI, OpenAI, Gemini, Codex, Ollama, or LM Studio.",
                },
                {
                    "type": "task",
                    "message": f"Requested task: {request.task}",
                },
            ],
            "confidence": 0.0,
            "suggested_next_steps": [
                "Run Analyze on the open roster",
                "Compare two .ROS files with Diff",
                "Bookmark interesting offsets",
                "Export an analysis report",
            ],
        }
        return AIResponse(
            provider=self.name,
            success=True,
            message="Null provider echo",
            data=data,
            raw_text=str(data),
        )
