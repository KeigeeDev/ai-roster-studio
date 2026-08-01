"""Fallback dark theme when pyqdarktheme is unavailable."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def apply_fallback_dark_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = QPalette()
    bg = QColor(30, 30, 30)
    panel = QColor(37, 37, 38)
    text = QColor(212, 212, 212)
    accent = QColor(14, 99, 156)
    palette.setColor(QPalette.ColorRole.Window, bg)
    palette.setColor(QPalette.ColorRole.WindowText, text)
    palette.setColor(QPalette.ColorRole.Base, QColor(24, 24, 24))
    palette.setColor(QPalette.ColorRole.AlternateBase, panel)
    palette.setColor(QPalette.ColorRole.Text, text)
    palette.setColor(QPalette.ColorRole.Button, panel)
    palette.setColor(QPalette.ColorRole.ButtonText, text)
    palette.setColor(QPalette.ColorRole.Highlight, accent)
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.ToolTipBase, panel)
    palette.setColor(QPalette.ColorRole.ToolTipText, text)
    app.setPalette(palette)
    app.setStyleSheet(
        """
        QMainWindow, QDialog { background-color: #1e1e1e; }
        QMenuBar { background: #252526; color: #d4d4d4; }
        QMenuBar::item:selected { background: #0e639c; }
        QStatusBar { background: #007acc; color: white; }
        QDockWidget::title { background: #2d2d2d; padding: 4px; }
        QToolBar { background: #2d2d30; spacing: 6px; padding: 4px; border: none; }
        QLineEdit, QComboBox, QSpinBox {
            background: #3c3c3c; color: #d4d4d4; border: 1px solid #3f3f46; padding: 3px;
        }
        QTreeWidget, QTableWidget, QListWidget, QPlainTextEdit, QTextEdit {
            background: #1e1e1e; color: #d4d4d4; border: 1px solid #3f3f46;
            selection-background-color: #264f78;
        }
        QHeaderView::section { background: #2d2d2d; color: #d4d4d4; padding: 4px; border: none; }
        QPushButton {
            background: #0e639c; color: white; border: none; padding: 6px 12px; border-radius: 2px;
        }
        QPushButton:hover { background: #1177bb; }
        QTabBar::tab { background: #2d2d2d; color: #cccccc; padding: 6px 12px; }
        QTabBar::tab:selected { background: #1e1e1e; color: #ffffff; }
        """
    )
