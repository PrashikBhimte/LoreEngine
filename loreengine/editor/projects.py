"""Project commands and asset browser for the editor."""

from pathlib import Path
import sys
from uuid import UUID

from PySide6.QtCore import QMimeData, QObject, QTimer, Qt
from PySide6.QtGui import QColor, QKeySequence
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDockWidget, QFileDialog, QFormLayout, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from loreengine.assets.project import MANIFEST, Project, Provenance
from loreengine.runtime.components import BoxMesh, MaterialOverride, ModelAsset

from .project_catalog import ProjectCatalog
from .viewport import ASSET_MIME


ASSET_ROLE = Qt.ItemDataRole.UserRole
LAST_PROJECT_KEY = "projects/lastRoot"


class AssetList(QListWidget):
    def __init__(self):
        super().__init__()
        self.setDragEnabled(True)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)

    def mimeTypes(self):
        return [ASSET_MIME]

    def supportedDropActions(self):
        return Qt.DropAction.CopyAction

    def mimeData(self, items):
        data = QMimeData()
        if len(items) == 1 and items[0].data(ASSET_ROLE + 1) in {"model", "prefab"}:
            data.setData(ASSET_MIME, items[0].data(ASSET_ROLE).encode("ascii"))
        return data


def _dialog(parent, title):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    layout = QFormLayout(dialog)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return dialog, layout, buttons


class ProjectControls(QObject):
    def __init__(self, window, settings=None):
        super().__init__(window)
        self.window = window
        self.document = window.document
        self.settings = settings
        self.catalog = ProjectCatalog(settings)
        self.asset_dirty = False
        self.audio_playing = False
        self.autosave_timer = QTimer(self, interval=15000)
        self.autosave_timer.timeout.connect(self.autosave)
        self.autosave_timer.start()

        menu = window.menuBar().addMenu("Project")
        self.new_action = window._action("New Project…", self.new_dialog, QKeySequence.StandardKey.New)
        self.open_action = window._action("Open Project…", self.open_dialog, QKeySequence.StandardKey.Open)
        self.save_action = window._action("Save Project", self.save_dialog, QKeySequence.StandardKey.Save)
        self.rename_action = window._action("Rename Project…", self.rename_dialog)
        menu.addActions([self.new_action, self.open_action, self.save_action, self.rename_action])

        panel = QWidget()
        layout = QVBoxLayout(panel)
        buttons = QHBoxLayout()
        self.import_button = QPushButton("Import…")
        self.import_button.clicked.connect(self.import_dialog)
        self.prefab_button = QPushButton("Save Prefab")
        self.prefab_button.clicked.connect(self.save_prefab)
        self.place_button = QPushButton("Place")
        self.place_button.clicked.connect(self.activate_selected)
        for button in (self.import_button, self.prefab_button, self.place_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.list = AssetList()
        self.list.currentItemChanged.connect(self.asset_selection_changed)
        self.list.itemDoubleClicked.connect(lambda _: self.activate_selected())
        layout.addWidget(self.list)
        self.details = QLabel()
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        self.details.setWordWrap(True)
        layout.addWidget(self.details)
        dock = window._dock("Assets", panel, Qt.DockWidgetArea.BottomDockWidgetArea)
        console = window.findChild(QDockWidget, "Console")
        window.splitDockWidget(console, dock, Qt.Orientation.Horizontal)
        window.view_menu.addAction(dock.toggleViewAction())
        self.material_button = QPushButton("Edit Material…")
        self.material_button.clicked.connect(self.material_dialog)
        window.inspector.layout().addRow(self.material_button)
        window.viewport.asset_dropped.connect(self.place)
        window.viewport.warning.connect(self.warn)
        self.update_browser()

    @property
    def project(self):
        return self.document.project

    def log(self, message):
        self.window.console.appendPlainText(message)

    def warn(self, message):
        self.log(f"Warning: {message}")

    def dirty(self):
        return self.asset_dirty or not self.document.history.isClean()

    def confirm_leave(self):
        if self.project is None or not self.dirty():
            return True
        answer = QMessageBox.question(
            self.window, "Unsaved project", "Save your edits before leaving the project?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if answer == QMessageBox.StandardButton.Save:
            return self.save_current()
        if answer == QMessageBox.StandardButton.Discard:
            try:
                self.project.discard_recovery()
            except OSError as exc:
                self.warn(exc)
                return False
            return True
        return False

    def set_project(self, project, *, recovered=False):
        self.stop_audio()
        self.document.open_project(project)
        self.update_title()
        self.window.story.open(project)
        self.asset_dirty = recovered
        self.update_browser()
        self.window.sync_controls()
        self.log(f"{'Recovered' if recovered else 'Opened'} project: {project.root}")
        for message in project.diagnostics(self.document.scene):
            self.warn(message)
        if self.settings is not None:
            self.settings.setValue(LAST_PROJECT_KEY, str(project.root))
            self.settings.sync()

    def reopen_last_project(self):
        if self.settings is None or self.project is not None:
            return
        root = self.settings.value(LAST_PROJECT_KEY, "", type=str)
        if not root:
            return
        try:
            self._open_path(Path(root))
        except (OSError, ValueError) as exc:
            self.warn(f"Could not reopen last project at {root}: {exc}")
            self.settings.remove(LAST_PROJECT_KEY)
            self.settings.sync()

    def new_dialog(self):
        path = QFileDialog.getExistingDirectory(self.window, "Choose an empty folder for the new project")
        if path and self.confirm_leave():
            try:
                with self.catalog.edit():
                    suggestion = self.catalog.untitled()
                name = self.choose_name("New Project", suggestion)
                if name is not None:
                    self.set_project(self.create_named(path, name))
            except (OSError, ValueError, KeyError) as exc:
                self.error("Could not create project", exc)

    def choose_name(self, title, suggestion, project_id=None):
        while True:
            name, accepted = QInputDialog.getText(self.window, title, "Project name", text=suggestion)
            if not accepted:
                return None
            try:
                with self.catalog.edit():
                    self.catalog.check(name, project_id)
            except ValueError as exc:
                self.error(title, exc)
                if title == "New Project":
                    with self.catalog.edit():
                        suggestion = self.catalog.untitled()
                else:
                    suggestion = name
            else:
                return name

    def create_named(self, path, name):
        with self.catalog.edit():
            self.catalog.check(name)
            project = Project.create(path, self.document.scene, name=name)
            self.catalog.register(project)
        return project

    def rename_project(self, project, name):
        with self.catalog.edit():
            self.catalog.check_location(project)
            self.catalog.check(name, project.project_id)
            project.rename(name)
            self.catalog.register(project)
        if project is self.project:
            self.update_title()

    def rename_dialog(self):
        try:
            name = self.choose_name("Rename Project", self.project.name, self.project.project_id)
            if name is not None:
                self.rename_project(self.project, name)
        except (OSError, ValueError) as exc:
            self.error("Could not rename project", exc)

    def update_title(self):
        self.window.setWindowTitle(f"{self.project.name} — LoreEngine Editor")

    def open_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(self.window, "Open project", "", "LoreEngine (project.json)")
        if not filename:
            return
        try:
            path = Path(filename)
            if path.name != MANIFEST:
                raise ValueError("choose project.json")
            self._open_path(path.parent)
        except (OSError, ValueError) as exc:
            self.error("Could not open project", exc)

    def _open_path(self, root):
        project = Project.open(root)
        if not self.confirm_leave():
            return
        # A save prompted by reopening the current project can replace the
        # manifest that was read while validating the requested folder.
        if self.project is not None and self.project.root == project.root:
            project = Project.open(root)
        recovered = False
        discard_recovery = False
        if project.recovery_available():
            answer = QMessageBox.question(
                self.window, "Recovery available",
                "Open the autosaved edits? Choosing No discards the recovery file.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Yes:
                project = Project.open(root, recover=True)
                recovered = True
            else:
                discard_recovery = True
        if project.legacy:
            name = self.choose_name("Name Existing Project", project.name, project.project_id)
            if name is None:
                return
            self.rename_project(project, name)
        else:
            with self.catalog.edit():
                project.refresh_identity()
                self.catalog.check_location(project)
                self.catalog.check(project.name, project.project_id)
                self.catalog.register(project)
        if discard_recovery:
            project.discard_recovery()
        self.set_project(project, recovered=recovered)

    def save_dialog(self):
        if self.project is None:
            self.new_dialog()
        else:
            self.save_current()

    def save_current(self):
        try:
            with self.catalog.edit():
                self.project.save(self.document.scene)
                self.window.story.save()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.error("Could not save project", exc)
            return False
        self.asset_dirty = False
        self.update_title()
        self.document.history.setClean()
        self.log("Saved project.json.")
        return True

    def autosave(self):
        if self.project is None or self.window.viewport.playing:
            return
        try:
            if self.dirty():
                with self.catalog.edit():
                    self.project.save(self.document.scene, recovery=True)
                self.update_title()
            else:
                self.project.discard_recovery()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.warn(f"Autosave failed: {exc}")

    def import_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(
            self.window, "Import asset", "", "Supported assets (*.glb *.gltf *.png *.jpg *.jpeg *.wav)",
        )
        if not filename:
            return
        dialog, form, buttons = _dialog(self.window, "Asset provenance")
        fields = [QLineEdit() for _ in range(4)]
        for label, field in zip(("Author", "Source", "License", "Redistribution rights"), fields):
            form.addRow(label, field)
        fields[1].setText(Path(filename).name)
        form.addRow(buttons)
        if dialog.exec():
            try:
                self.import_path(filename, Provenance(*(field.text() for field in fields)))
            except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, EOFError) as exc:
                self.error("Could not import asset", exc)

    def import_path(self, filename, provenance):
        record = self.project.import_asset(filename, provenance)
        self.asset_dirty = True
        self.update_browser(record.id)
        self.log(f"Imported {record.kind}: {record.name}.")
        return record

    def save_prefab(self):
        try:
            record = self.document.save_selection_as_prefab()
            self.asset_dirty = True
            self.update_browser(record.id)
            self.log(f"Saved prefab: {record.name}.")
        except (OSError, ValueError, KeyError) as exc:
            self.error("Could not save prefab", exc)

    def place(self, asset_id, position=None):
        if self.window.viewport.playing:
            return
        try:
            self.document.place_asset(asset_id, position)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.error("Could not place asset", exc)

    def activate_selected(self):
        record = self.selected_asset()
        if record is None:
            return
        if record.kind in {"model", "prefab"}:
            self.place(record.id)
        elif record.kind == "audio":
            try:
                self.preview_audio(record)
            except (OSError, RuntimeError, ValueError) as exc:
                self.error("Could not play audio", exc)

    def preview_audio(self, record):
        if sys.platform != "win32":
            raise RuntimeError("WAV preview is available on Windows")
        import winsound

        path = self.project.path(record.id, "audio")
        winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        self.audio_playing = True
        self.log(f"Previewing {record.name}.")

    def stop_audio(self):
        if self.audio_playing:
            import winsound

            winsound.PlaySound(None, winsound.SND_ASYNC)
            self.audio_playing = False

    def material_dialog(self):
        entity_id = self.document.selection
        try:
            current = self.document.scene.component(entity_id, MaterialOverride)
        except KeyError:
            current = MaterialOverride()
        dialog, form, buttons = _dialog(self.window, "Material override")
        tint = QLineEdit()
        tint.setPlaceholderText("#RRGGBB or blank for original")
        if current.tint is not None:
            tint.setText(QColor.fromRgbF(*current.tint).name())
        textures = QComboBox()
        textures.addItem("Original", None)
        if self.project is not None:
            for record in self.project.assets.values():
                if record.kind == "texture":
                    textures.addItem(record.name, str(record.id))
        textures.setCurrentIndex(max(0, textures.findData(str(current.texture_id))))
        form.addRow("Tint", tint)
        form.addRow("Texture", textures)
        form.addRow(buttons)
        if dialog.exec():
            color = QColor(tint.text()) if tint.text() else None
            if color is not None and not color.isValid():
                self.error("Invalid tint", "Enter a hex color such as #4C9FFF.")
                return
            texture_id = UUID(textures.currentData()) if textures.currentData() else None
            self.document.edit_material(entity_id, MaterialOverride(color.getRgbF() if color else None, texture_id))

    def selected_asset(self):
        item = self.list.currentItem()
        if item is None or self.project is None:
            return None
        return self.project.assets.get(UUID(item.data(ASSET_ROLE)))

    def update_browser(self, selected=None):
        self.list.clear()
        if self.project is not None:
            for record in self.project.assets.values():
                item = QListWidgetItem(f"{record.name} ({record.kind})")
                item.setData(ASSET_ROLE, str(record.id))
                item.setData(ASSET_ROLE + 1, record.kind)
                self.list.addItem(item)
                if record.id == selected:
                    self.list.setCurrentItem(item)
        self.asset_selection_changed()

    def asset_selection_changed(self, *_):
        asset = self.selected_asset()
        if asset:
            origin = asset.provenance
            self.details.setText(f"{origin.author} · {origin.license}\n{origin.source}\n{origin.rights}")
        else:
            self.details.setText("Open or create a project to import assets." if self.project is None else "")
        self.sync_controls()

    def sync_controls(self):
        enabled = not self.window.viewport.playing
        for action in (self.new_action, self.open_action, self.save_action):
            action.setEnabled(enabled)
        self.rename_action.setEnabled(enabled and self.project is not None)
        self.import_button.setEnabled(enabled and self.project is not None)
        selected = self.document.selection
        self.prefab_button.setEnabled(enabled and self.project is not None and selected is not None)
        self.material_button.setEnabled(enabled and selected is not None and any(
            isinstance(component, (BoxMesh, ModelAsset)) for component in self.document.scene.components(selected)
        ))
        asset = self.selected_asset()
        self.place_button.setText("Preview WAV" if asset is not None and asset.kind == "audio" else "Place")
        self.place_button.setEnabled(enabled and asset is not None and asset.kind in {"model", "prefab", "audio"})

    def error(self, title, error):
        self.warn(error)
        QMessageBox.warning(self.window, title, str(error))
