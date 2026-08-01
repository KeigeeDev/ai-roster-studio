"""No-op / offline stub provider — always available."""

from __future__ import annotations

from typing import Any

from app.ai.base import AIProvider, AIRequest, AIResponse


class NullAIProvider(AIProvider):
    name = "null"
    display_name = "Offline (Null)"

    def is_available(self) -> bool:
        return True

    def complete(self, request: AIRequest) -> AIResponse:
        if request.task == "propose_edits":
            return self._propose_edits(request)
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
                "Propose AI Edits (Phase 6) then approve before write",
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

    def _propose_edits(self, request: AIRequest) -> AIResponse:
        """Deterministic offline sample proposal for tests / demos (never auto-applied)."""
        context = request.context or {}
        players = context.get("players_preview") or []
        ops: list[dict[str, Any]] = []
        if isinstance(players, list) and players:
            first = players[0] if isinstance(players[0], dict) else {}
            idx = int(first.get("index") or 0)
            current_ovr = first.get("overall")
            target_ovr = 95
            if isinstance(current_ovr, int) and current_ovr == 95:
                target_ovr = 94
            ops.append(
                {
                    "op": "set_player_field",
                    "player_index": idx,
                    "field": "overall",
                    "value": target_ovr,
                    "rationale": (
                        "Offline stub: bump first player overall for demo. "
                        "Human must approve before write."
                    ),
                }
            )
            if len(players) > 1:
                second = players[1] if isinstance(players[1], dict) else {}
                idx2 = int(second.get("index") or 1)
                ops.append(
                    {
                        "op": "set_player_field",
                        "player_index": idx2,
                        "field": "name",
                        "value": "AIProposed",
                        "rationale": "Offline stub: rename second player (approve to apply).",
                    }
                )
        else:
            ops.append(
                {
                    "op": "set_player_field",
                    "player_index": 0,
                    "field": "overall",
                    "value": 90,
                    "rationale": "Offline stub with empty context — may fail validation.",
                }
            )

        data = {
            "summary": (
                "Offline null provider proposed demo edits. "
                "Nothing is written until you approve in the review dialog."
            ),
            "confidence": 0.35,
            "ops": ops,
            "warnings": [
                "Null provider does not call a real model — review carefully.",
                "AI edits never auto-apply (Phase 6 safety rule).",
            ],
        }
        return AIResponse(
            provider=self.name,
            success=True,
            message="Null propose_edits",
            data=data,
            raw_text=str(data),
        )
