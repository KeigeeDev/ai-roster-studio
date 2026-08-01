"""AI assistant dock — provider switch + structured JSON results."""

from __future__ import annotations

import contextlib
import json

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
    def __init__(self, registry: AIProviderRegistry, parent=None) -> None:
        super().__init__(parent)
        self.registry = registry
        self.provider_box = QComboBox()
        self._reload_providers()
        self.provider_box.currentIndexChanged.connect(self._on_provider)
        self.prompt = QPlainTextEdit()
        self.prompt.setPlaceholderText(
            'Ask: "Analyze this roster." / "Find player structures." / '
            '"Guess what this offset stores."'
        )
        self.prompt.setMaximumHeight(100)
        self.run_btn = QPushButton("Run AI")
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.status = QLabel("")

        top = QHBoxLayout()
        top.addWidget(QLabel("Provider"))
        top.addWidget(self.provider_box, 1)
        top.addWidget(self.run_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.prompt)
        layout.addWidget(self.output, 1)
        layout.addWidget(self.status)

        self.run_btn.clicked.connect(self._run)
        self._context: dict = {}

    def set_context(self, context: dict) -> None:
        self._context = context

    def _reload_providers(self) -> None:
        self.provider_box.clear()
        for p in self.registry.list_providers():
            label = p["display_name"]
            if not p["available"]:
                label = f"{label} (unavailable)"
            self.provider_box.addItem(str(label), p["name"])
        # Select active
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
