"""NBA 2K14 Roster Studio — Phase 1: Roster Inspector."""

from __future__ import annotations

import sys

from app import __version__


def main() -> int:
    """Application entry point."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    # High-DPI must be set before QApplication on some platforms.
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("NBA 2K14 Roster Studio")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("KeigeeDev")
    app.setOrganizationDomain("nba2k14-roster-studio")

    from app.gui.theme import apply_fallback_dark_theme

    apply_fallback_dark_theme(app)

    from app.gui.main_window import MainWindow
    from app.services.container import ServiceContainer

    container = ServiceContainer()
    window = MainWindow(container)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
