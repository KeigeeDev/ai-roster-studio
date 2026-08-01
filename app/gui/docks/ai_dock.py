"""AI assistant dock — provider switch, analyze, and propose-edits entry points."""

from __future__ import annotations

import contextlib
import json

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ai.base import AIRequest
from app.ai.registry import AIProviderRegistry


class AIDock(QWidget):
    """Analyze via provider; Propose Edits emits a signal for MainWindow approval flow."""

    proposeEditsRequested = Signal(str)  # prompt text

    def __init__(self, registry: AIProviderRegistry, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.registry = registry
        self.provider_box = QComboBox()
        self._reload_providers()
        self.provider_box.currentIndexChanged.connect(self._on_provider)
        self.prompt = QPlainTextEdit()
        self.prompt.setPlaceholderText(
            'Ask: "Analyze this roster." / "Propose raising Player000 OVR to 95."'
        )
        self.prompt.setMaximumHeight(100)
        self.run_btn = QPushButton("Run AI")
        self.propose_btn = QPushButton("Propose Edits")
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.status = QLabel("")

        top = QHBoxLayout()
        top.addWidget(QLabel("Provider"))
        top.addWidget(self.provider_box, 1)
        top.addWidget(self.run_btn)
        top.addWidget(self.propose_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.prompt)
        layout.addWidget(self.output, 1)
        layout.addWidget(self.status)

        self.run_btn.clicked.connect(self._run)
        self.propose_btn.clicked.connect(self._propose)
        self._context: dict[str, object] = {}

    def set_context(self, context: dict[str, object]) -> None:
        self._context = context

    def show_proposal_json(self, data: dict[str, object]) -> None:
        self.output.setPlainText(json.dumps(data, indent=2, default=str))

    def _reload_providers(self) -> None:
        self.provider_box.clear()
        for p in self.registry.list_providers():
            label = p["display_name"]
            if not p["available"]:
                label = f"{label} (unavailable)"
            self.provider_box.addItem(str(label), p["name"])
        idx = self.provider_box.findData(self.registry.active_name)
        if idx >= 0:
            self.provider_box.setCurrentIndex(idx)

    def _on_provider(self) -> None:
        name = self.provider_box.currentData()
        if name:
            with contextlib.suppress(KeyError):
                self.registry.set_active(str(name))

    def _run(self) -> None:
        text = self.prompt.toPlainText().strip() or "Analyze this roster."
        req = AIRequest(prompt=text, task="analyze", context=self._context)
        self.status.setText("Running…")
        resp = self.registry.complete(req)
        if resp.success:
            self.output.setPlainText(json.dumps(resp.data, indent=2))
            self.status.setText(f"OK via {resp.provider}")
        else:
            self.output.setPlainText(resp.error or resp.raw_text or "Failed")
            self.status.setText(f"Error via {resp.provider}")

    def _propose(self) -> None:
        text = self.prompt.toPlainText().strip() or (
            "Propose safe player field edits for this roster."
        )
        self.proposeEditsRequested.emit(text)
