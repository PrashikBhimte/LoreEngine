"""Stage 11 acceptance checks through the editor's public actions."""

from pathlib import Path

import pytest
from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtGui import QFont, QPalette
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialogButtonBox, QMenu, QMessageBox, QPlainTextEdit, QToolBar,
)

from loreengine.editor.appearance import brand_icon
from loreengine.editor.preferences import Preferences, PreferencesDialog
from loreengine.editor.window import EditorWindow


@pytest.fixture
def app():
    application = QApplication.instance() or QApplication([])
    palette, font, icon = application.palette(), application.font(), application.windowIcon()
    yield application
    application.setPalette(palette)
    application.setFont(font)
    application.setWindowIcon(icon)


def menu_action(window, menu_name, text):
    menu = next(menu for menu in window.menuBar().findChildren(QMenu)
                if menu.title().replace("&", "") == menu_name)
    return next(action for action in menu.actions() if action.text() == text)


def open_dialog(app, action, operate):
    observations = []

    def interact():
        dialog = app.activeModalWidget()
        try:
            observations.append(operate(dialog))
        except BaseException as error:
            observations.append(error)
        finally:
            if dialog is not None and dialog.isVisible():
                dialog.reject()

    QTimer.singleShot(0, interact)
    action.trigger()
    assert len(observations) == 1
    if isinstance(observations[0], BaseException):
        raise observations[0]
    return observations[0]


def test_preferences_apply_persist_cancel_and_restore(app, tmp_path):
    path = str(tmp_path / "editor.ini")
    settings = QSettings(path, QSettings.Format.IniFormat)
    settings.setValue("appearance/theme", "unknown")
    settings.setValue("appearance/fontSize", 900)
    window = EditorWindow(settings=settings)
    window.show()
    try:
        assert window.preferences == Preferences()
        opening = menu_action(window, "Edit", "Preferences…")

        def choose_light(dialog):
            assert isinstance(dialog, PreferencesDialog)
            dialog.theme.setCurrentText("LoreEngine Light")
            dialog.family.setCurrentFont(QFont("Courier New"))
            dialog.size.setValue(14)
            dialog.accept()
            return dialog.preferences()

        selected = open_dialog(app, opening, choose_light)
        app.processEvents()
        assert selected.theme == "LoreEngine Light"
        assert selected.font_family
        assert QApplication.font().family() == selected.font_family
        assert QApplication.font().pointSize() == 14
        assert window.console.palette().color(QPalette.ColorRole.Base).name() == "#ffffff"
        open_dialog(app, opening, lambda dialog: dialog.size.setValue(9))
        assert window.preferences == selected
        assert Preferences.load(settings) == selected
    finally:
        window.close()

    reopened = EditorWindow(settings=QSettings(path, QSettings.Format.IniFormat))
    reopened.show()
    try:
        assert reopened.preferences == selected

        def restore_defaults(dialog):
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.RestoreDefaults).click()
            dialog.accept()

        open_dialog(app, menu_action(reopened, "Edit", "Preferences…"), restore_defaults)
        app.processEvents()
        assert reopened.preferences == Preferences()
        assert Preferences.load(reopened.settings) == Preferences()
        assert reopened.console.palette().color(QPalette.ColorRole.Base).name() == "#151515"
        hierarchy_palette = reopened.hierarchy.palette()
        assert hierarchy_palette.color(QPalette.ColorRole.Highlight).name() == "#4b4b4b"
        assert hierarchy_palette.color(QPalette.ColorRole.HighlightedText).name() == "#f1f1f1"
        assert hierarchy_palette.color(QPalette.ColorRole.Link).name() == "#88efd1"
    finally:
        reopened.close()


def test_toolbar_branding_about_and_license_documents(app):
    window = EditorWindow()
    try:
        toolbar = window.findChild(QToolBar)
        assert toolbar.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly
        for action in window.toolbar_glyphs:
            assert not action.icon().pixmap(20, 20).isNull()
            assert toolbar.widgetForAction(action).accessibleName().strip()
        assert menu_action(window, "Play", "Play") is window.play_action
        assert not brand_icon().pixmap(256, 256).isNull()
        assert not window.windowIcon().pixmap(32, 32).isNull()

        def about(dialog):
            assert isinstance(dialog, QMessageBox)
            assert not dialog.iconPixmap().isNull()
            return dialog.text()

        version = (Path(__file__).resolve().parents[2] / "VERSION").read_text().strip()
        assert open_dialog(app, menu_action(window, "Help", "About LoreEngine"), about) == f"LoreEngine Editor {version}"

        def licenses(dialog):
            selector = dialog.findChild(QComboBox)
            content = dialog.findChild(QPlainTextEdit)
            assert content.isReadOnly()
            assert "Panda3D" in content.toPlainText()
            selector.setCurrentText("Bullet-2.84.txt")
            assert "altered source versions" in content.toPlainText().lower()
            selector.setCurrentText("NVIDIA-Cg-3.1.0013.pdf")
            assert "Open File" in content.toPlainText()

        open_dialog(app, menu_action(window, "Help", "Licenses…"), licenses)
    finally:
        window.close()
