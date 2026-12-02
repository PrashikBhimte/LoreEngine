"""Editor for the saved presentation used by Project Story."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QPlainTextEdit, QTabWidget,
    QPushButton, QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from loreengine.assets.presentation import Presentation, SCREENS
from loreengine.assets.screen_routes import ROUTES
from loreengine.assets.story_screens import STORY_SCREENS

from .screen_layout import ScreenLayoutEditor


class PresentationDialog(QDialog):
    def __init__(self, parent, project, current):
        super().__init__(parent)
        self.setWindowTitle("Game Presentation")
        self.resize(620, 470)
        self.project = project
        self.value = current
        layout = QVBoxLayout(self)
        self.migrate_button = QPushButton("Create Missing Editable Screens")
        self.migrate_button.setToolTip("Create editable layouts for legacy screens while keeping their saved text and artwork.")
        self.migrate_button.clicked.connect(self.migrate_layouts)
        layout.addWidget(self.migrate_button)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.choices = {}
        self.opening = QCheckBox("Show the opening before the main menu")
        self.opening.setChecked(current.opening_enabled)
        textures = sorted((item for item in project.assets.values() if item.kind == "texture"),
                          key=lambda item: (item.name.casefold(), item.path))
        for screen in SCREENS:
            form = self.tab(screen.capitalize())
            if screen == "opening":
                form.addRow(self.opening)
            title = QLineEdit(getattr(current, f"{screen}_title"))
            title.setMaxLength(80)
            title.setPlaceholderText("Loading scene" if screen == "loading" else project.name)
            copy = QPlainTextEdit(getattr(current, f"{screen}_text"))
            if screen == "loading":
                copy.setPlaceholderText("Up to 160 characters on three lines")
            art = QComboBox()
            art.addItem("No artwork", None)
            for item in textures:
                art.addItem(item.name, str(item.id))
                art.setItemData(art.count() - 1, item.path, Qt.ItemDataRole.ToolTipRole)
            selected = getattr(current, f"{screen}_art")
            index = art.findData(str(selected)) if selected is not None else 0
            if index < 0:
                art.addItem(f"Missing texture ({selected})", str(selected))
                index = art.count() - 1
            art.setCurrentIndex(index)
            form.addRow("Title", title)
            form.addRow("Text", copy)
            form.addRow("Artwork", art)
            self.choices[screen] = title, copy, art
        self.layouts = {}
        for screen in ("opening", "menu"):
            title, copy, _ = self.choices[screen]
            self.layouts[screen] = ScreenLayoutEditor(
                screen, project, getattr(current, f"{screen}_layout"),
                lambda title=title, copy=copy: {"title": title.text() or project.name, "body": copy.toPlainText()},
            )
            self.tabs.addTab(self.layouts[screen], f"{screen.capitalize()} Layout")
        self.details = {}
        for label in ("About", "Credits", "Licenses"):
            form = self.tab(label)
            copy = QPlainTextEdit(getattr(current, label.lower()))
            form.addRow(f"{label} text", copy)
            self.details[label.lower()] = copy
            if label == "Licenses":
                self.notices = QPlainTextEdit("\n".join(current.notices))
                self.notices.setPlaceholderText("One filename per line from the project's notices folder")
                form.addRow("Local notice files", self.notices)
        form = self.tab("Save Slots")
        self.autosave = QComboBox()
        self.autosave.addItem("Off", "off")
        self.autosave.addItem("Chapter entry", "chapter_entry")
        self.autosave.setCurrentIndex(self.autosave.findData(current.autosave))
        form.addRow("Autosave", self.autosave)
        self.manual_slots = QSpinBox(minimum=1, maximum=12, value=current.manual_slot_count)
        form.addRow("Numbered slots", self.manual_slots)
        self.slot_labels = QPlainTextEdit("\n".join(current.manual_slot_labels))
        self.slot_labels.setPlaceholderText("One optional label per slot. Leave a line blank for the default name.")
        form.addRow("Slot labels", self.slot_labels)
        form = self.tab("Settings")
        self.settings_title = QLineEdit(current.settings_title)
        self.settings_title.setMaxLength(80)
        self.settings_text = QPlainTextEdit(current.settings_text)
        form.addRow("Title", self.settings_title)
        form.addRow("Text", self.settings_text)
        form = self.tab("Note")
        self.note_title = QLineEdit(current.note_title)
        self.note_title.setMaxLength(80)
        self.note_text = QPlainTextEdit(current.note_text)
        self.note_text.setPlaceholderText("Leave blank for the original maintenance note")
        form.addRow("Title", self.note_title)
        form.addRow("Text", self.note_text)
        route_page = QWidget()
        route_form = QVBoxLayout(route_page)
        self.route_selector = QComboBox()
        self.route_stack = QStackedWidget()
        self.route_editors = {}
        self.saved_routes = dict(current.route_layouts)
        for route, (title, _, _) in ROUTES.items():
            self.route_selector.addItem(title, route)
        route_form.addWidget(self.route_selector)
        route_form.addWidget(self.route_stack)
        self.tabs.addTab(route_page, "Game Screens")
        self.route_selector.currentIndexChanged.connect(self.show_route)
        self.show_route()
        story_page = QWidget()
        story_form = QVBoxLayout(story_page)
        self.story_selector = QComboBox()
        self.story_stack = QStackedWidget()
        self.story_editors = {}
        self.saved_story = dict(current.story_layouts)
        for key, title in STORY_SCREENS.items():
            self.story_selector.addItem(title, key)
        story_form.addWidget(self.story_selector)
        story_form.addWidget(self.story_stack)
        self.tabs.addTab(story_page, "Story Screens")
        self.story_selector.currentIndexChanged.connect(self.show_story)
        self.show_story()
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.apply)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def tab(self, title):
        page = QWidget()
        self.tabs.addTab(page, title)
        return QFormLayout(page)

    def show_route(self):
        route = self.route_selector.currentData()
        if route not in self.route_editors:
            editor = ScreenLayoutEditor(route, self.project, self.saved_routes.get(route),
                                        lambda: {"title": ROUTES[route][0]})
            self.route_editors[route] = editor
            self.route_stack.addWidget(editor)
        self.route_stack.setCurrentWidget(self.route_editors[route])

    def show_story(self):
        screen = self.story_selector.currentData()
        if screen not in self.story_editors:
            editor = ScreenLayoutEditor(screen, self.project, self.saved_story.get(screen), lambda: {})
            self.story_editors[screen] = editor
            self.story_stack.addWidget(editor)
        self.story_stack.setCurrentWidget(self.story_editors[screen])

    def migrate_layouts(self):
        """Opt in to authored templates; keep existing authored layouts and legacy copy."""
        for editor in self.layouts.values():
            if editor.value() is None:
                editor.enable()
        route_index = self.route_selector.currentIndex()
        for route in ROUTES:
            self.route_selector.setCurrentIndex(self.route_selector.findData(route))
            editor = self.route_editors[route]
            if editor.value() is None:
                editor.enable()
        self.route_selector.setCurrentIndex(route_index)
        story_index = self.story_selector.currentIndex()
        for screen in STORY_SCREENS:
            self.story_selector.setCurrentIndex(self.story_selector.findData(screen))
            editor = self.story_editors[screen]
            if editor.value() is None:
                editor.enable()
        self.story_selector.setCurrentIndex(story_index)
        self.error.setText("Editable layouts created. Review the screens, then choose OK to save them.")

    def apply(self):
        fields = {name: editor.toPlainText() for name, editor in self.details.items()}
        for screen, (title, copy, art) in self.choices.items():
            fields[f"{screen}_title"] = title.text()
            fields[f"{screen}_text"] = copy.toPlainText()
            fields[f"{screen}_art"] = art.currentData()
        try:
            fields.update({f"{screen}_layout": editor.value() for screen, editor in self.layouts.items()})
            layouts = self.saved_routes | {route: editor.value() for route, editor in self.route_editors.items()}
            story_layouts = self.saved_story | {key: editor.value() for key, editor in self.story_editors.items()}
            value = Presentation(opening_enabled=self.opening.isChecked(), autosave=self.autosave.currentData(),
                                 settings_title=self.settings_title.text(), settings_text=self.settings_text.toPlainText(),
                                 note_title=self.note_title.text(), note_text=self.note_text.toPlainText(),
                                 route_layouts=tuple((route, layout) for route, layout in layouts.items() if layout),
                                 story_layouts=tuple((key, layout) for key, layout in story_layouts.items() if layout),
                                 manual_slot_count=self.manual_slots.value(),
                                 manual_slot_labels=tuple(self.slot_labels.toPlainText().splitlines()),
                                 notices=tuple(line.strip() for line in self.notices.toPlainText().splitlines()
                                               if line.strip()), **fields)
            value.resources(self.project, decode_art=False)
        except (OSError, ValueError) as exc:
            self.error.setText(str(exc))
            return
        self.value = value
        self.accept()
