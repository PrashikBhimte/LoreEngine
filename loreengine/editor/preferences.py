"""Application-wide editor appearance preferences and information dialogs."""

from dataclasses import dataclass

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFontComboBox,
    QFormLayout, QLabel, QMessageBox, QPlainTextEdit, QSpinBox, QVBoxLayout,
)

from .appearance import REPOSITORY, THEMES, brand_icon, editor_palette


PREFIX = "appearance/"
MIN_FONT_SIZE, MAX_FONT_SIZE = 8, 18


@dataclass(frozen=True)
class Preferences:
    theme: str = "LoreEngine Dark"
    font_family: str = ""
    font_size: int = 10

    @classmethod
    def load(cls, settings):
        defaults = cls()
        if settings is None:
            return defaults
        theme = settings.value(PREFIX + "theme", defaults.theme, type=str)
        family = settings.value(PREFIX + "fontFamily", defaults.font_family, type=str)
        try:
            size = int(settings.value(PREFIX + "fontSize", defaults.font_size))
        except (TypeError, ValueError):
            size = defaults.font_size
        if not MIN_FONT_SIZE <= size <= MAX_FONT_SIZE:
            size = defaults.font_size
        return cls(theme if theme in THEMES else defaults.theme, family, size)

    def save(self, settings):
        if settings is None:
            return
        settings.setValue(PREFIX + "theme", self.theme)
        settings.setValue(PREFIX + "fontFamily", self.font_family)
        settings.setValue(PREFIX + "fontSize", self.font_size)
        settings.sync()

    def apply(self):
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
        if self.font_family:
            font.setFamily(self.font_family)
        font.setPointSize(self.font_size)
        QApplication.setPalette(editor_palette(self.theme))
        QApplication.setFont(font)


class PreferencesDialog(QDialog):
    def __init__(self, parent, preferences):
        super().__init__(parent)
        self.setWindowTitle("Editor Preferences")
        self.theme = QComboBox()
        self.theme.addItems(THEMES)
        self.family = QFontComboBox()
        self.size = QSpinBox()
        self.size.setRange(MIN_FONT_SIZE, MAX_FONT_SIZE)
        self.size.setSuffix(" pt")
        form = QFormLayout(self)
        form.addRow("&Theme", self.theme)
        form.addRow("Interface &font", self.family)
        form.addRow("Font &size", self.size)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.RestoreDefaults
        )
        form.addRow(buttons)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(
            lambda: self.set_preferences(Preferences())
        )
        self.set_preferences(preferences)

    def set_preferences(self, preferences):
        self.theme.setCurrentText(preferences.theme)
        system_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
        self.family.setCurrentFont(QFont(preferences.font_family) if preferences.font_family else system_font)
        self.size.setValue(preferences.font_size)

    def preferences(self):
        family = self.family.currentFont().family()
        system_family = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family()
        return Preferences(self.theme.currentText(), "" if family == system_family else family, self.size.value())


def show_about(parent):
    version = (REPOSITORY / "VERSION").read_text(encoding="utf-8").strip()
    dialog = QMessageBox(parent)
    dialog.setWindowTitle("About LoreEngine")
    dialog.setIconPixmap(brand_icon().pixmap(48, 48))
    dialog.setTextFormat(Qt.TextFormat.PlainText)
    dialog.setText(f"LoreEngine Editor {version}")
    dialog.setInformativeText("A Python-scriptable 3D editor for narrative games, built with Panda3D and Qt.")
    dialog.exec()


def show_licenses(parent):
    dialog = QDialog(parent)
    dialog.setWindowTitle("LoreEngine Licenses")
    dialog.resize(760, 550)
    layout = QVBoxLayout(dialog)
    selector = QComboBox()
    files = [REPOSITORY / "THIRD_PARTY.md", REPOSITORY / "LICENSE_POLICY.md"]
    files.extend(sorted(path for path in (REPOSITORY / "licenses").iterdir() if not path.name.startswith(".")))
    for path in files:
        selector.addItem(path.name)
    layout.addWidget(QLabel("Third-party notices and repository licensing policy"))
    layout.addWidget(selector)
    content = QPlainTextEdit()
    content.setReadOnly(True)
    layout.addWidget(content)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    open_file = buttons.addButton("Open File", QDialogButtonBox.ButtonRole.ActionRole)
    layout.addWidget(buttons)
    buttons.rejected.connect(dialog.reject)

    def select_file(index):
        path = files[index]
        try:
            text = ("Use Open File to view this PDF." if path.suffix.lower() == ".pdf"
                    else path.read_text(encoding="utf-8-sig", errors="replace"))
        except OSError as error:
            text = f"Could not read {path.name}: {error}"
        content.setPlainText(text)

    def open_selected():
        path = files[selector.currentIndex()]
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(dialog, "Open License File", f"Could not open {path.name}.")

    selector.currentIndexChanged.connect(select_file)
    open_file.clicked.connect(open_selected)
    select_file(0)
    dialog.exec()
