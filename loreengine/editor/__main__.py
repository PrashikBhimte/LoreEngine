"""Launch the LoreEngine visual editor."""

import sys

from PySide6.QtWidgets import QApplication

from .window import EditorWindow


def main():
    app = QApplication(sys.argv)
    window = EditorWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
