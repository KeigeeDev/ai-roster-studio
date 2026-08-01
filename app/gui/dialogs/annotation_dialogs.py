"""Bookmark / label / note / field-guess / link dialogs."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.models.annotations import Annotation, RelationKind


class BookmarkDialog(QDialog):
    def __init__(self, offset: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Bookmark")
        self.title_edit = QLineEdit(f"Bookmark 0x{offset:X}")
        self.offset_spin = QSpinBox()
        self.offset_spin.setMaximum(2_147_483_647)
        self.offset_spin.setValue(offset)
        self.length_spin = QSpinBox()
        self.length_spin.setMinimum(1)
        self.length_spin.setMaximum(1_000_000)
        self.length_spin.setValue(1)
        form = QFormLayout()
        form.addRow("Title", self.title_edit)
        form.addRow("Offset", self.offset_spin)
        form.addRow("Length", self.length_spin)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> tuple[int, int, str]:
        return self.offset_spin.value(), self.length_spin.value(), self.title_edit.text()


class FieldGuessDialog(QDialog):
    def __init__(self, offset: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Field Guess")
        self.offset_spin = QSpinBox()
        self.offset_spin.setMaximum(2_147_483_647)
        self.offset_spin.setValue(offset)
        self.type_box = QComboBox()
        self.type_box.addItems(
            ["u8", "u16", "u32", "i32", "f32", "string", "pointer", "unknown"]
        )
        self.length_spin = QSpinBox()
        self.length_spin.setMinimum(1)
        self.length_spin.setMaximum(1_000_000)
        self.length_spin.setValue(4)
        self.conf = QDoubleSpinBox()
        self.conf.setRange(0.0, 1.0)
        self.conf.setSingleStep(0.05)
        self.conf.setValue(0.5)
        self.notes = QTextEdit()
        form = QFormLayout()
        form.addRow("Offset", self.offset_spin)
        form.addRow("Type", self.type_box)
        form.addRow("Length", self.length_spin)
        form.addRow("Confidence", self.conf)
        form.addRow("Notes", self.notes)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)


class LinkAnnotationsDialog(QDialog):
    """Create a directed relation between two existing annotations."""

    def __init__(
        self, annotations: list[Annotation], parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Link Annotations")
        self._annotations = annotations

        self.from_box = QComboBox()
        self.to_box = QComboBox()
        for a in annotations:
            label = f"0x{a.offset:08X} [{a.kind.value}] {a.title or a.id[:8]}"
            self.from_box.addItem(label, a.id)
            self.to_box.addItem(label, a.id)

        self.kind_box = QComboBox()
        for kind in RelationKind:
            self.kind_box.addItem(kind.value, kind.value)

        self.note_edit = QLineEdit()

        form = QFormLayout()
        form.addRow("From", self.from_box)
        form.addRow("To", self.to_box)
        form.addRow("Relation", self.kind_box)
        form.addRow("Note", self.note_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, str, str, str]:
        return (
            str(self.from_box.currentData()),
            str(self.to_box.currentData()),
            str(self.kind_box.currentData()),
            self.note_edit.text().strip(),
        )
