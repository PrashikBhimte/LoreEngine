"""Launch the LoreEngine visual editor."""

import sys

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication

from .window import EditorWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationDisplayName("LoreEngine Editor")
    app.setStyle("Fusion")
    window = EditorWindow(settings=QSettings("LoreEngine", "Editor"))
    window.show()
    QTimer.singleShot(0, window.projects.reopen_last_project)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
