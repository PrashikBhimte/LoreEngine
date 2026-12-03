"""Project commands and asset browser for the editor."""

from dataclasses import replace
from pathlib import Path
import sys
from uuid import UUID

from PySide6.QtCore import QMimeData, QObject, QRunnable, QThreadPool, QTimer, Qt, Signal
from PySide6.QtGui import QAction, QColor, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDockWidget, QDoubleSpinBox, QFileDialog, QFormLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit,
    QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from loreengine.assets.codec import decode_scene
from loreengine.assets.prefab_package import MANIFEST as PACKAGE_MANIFEST, export_prefab, import_prefab, prefab_dependencies
from loreengine.assets.presentation import Presentation
from loreengine.assets.project import MANIFEST, Project, Provenance, read_json
from loreengine.assets.settings import BINDABLE_KEYS, PlayDefaults, ProjectSettings
from loreengine.runtime.components import BoxBody, BoxMesh, Camera, LodModels, MaterialOverride, ModelAsset, StaticCollision
from loreengine.runtime.scene import Scene, Transform

from .presentation import PresentationDialog
from .asset_assistant import open_asset_assistant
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
    package_finished = Signal(object, object)
    analysis_finished = Signal(object, object, object)
    budget_finished = Signal(object, object)

    def __init__(self, window, settings=None):
        super().__init__(window)
        self.window = window
        self.document = window.document
        self.settings = settings
        self.catalog = ProjectCatalog(settings)
        self.asset_dirty = False
        self.presentation_draft = None
        self.audio_playing = False
        self.package_operation = None
        self.package_finished.connect(self.finish_package)
        self.analysis_finished.connect(self.finish_model_analysis)
        self.budget_finished.connect(self.finish_budget_analysis)
        self.autosave_timer = QTimer(self, interval=15000)
        self.autosave_timer.timeout.connect(self.autosave)
        self.autosave_timer.start()

        menu = window.menuBar().addMenu("Project")
        self.new_action = window._action("New Project…", self.new_dialog, QKeySequence.StandardKey.New)
        self.open_action = window._action("Open Project…", self.open_dialog, QKeySequence.StandardKey.Open)
        self.catalog_action = window._action("Project Catalog…", self.catalog_dialog)
        self.save_action = window._action("Save Project", self.save_dialog, QKeySequence.StandardKey.Save)
        self.settings_action = window._action("Project Settings…", self.settings_dialog)
        self.asset_assistant_action = window._action("Local Asset Assistant…", lambda: open_asset_assistant(window))
        self.presentation_action = window._action("Game Presentation…", self.presentation_dialog)
        self.gameplay_action = window._action("Gameplay Defaults…", self.gameplay_defaults_dialog)
        menu.addActions([self.new_action, self.catalog_action, self.open_action, self.save_action, self.settings_action,
                         self.presentation_action, self.gameplay_action])
        window.view_menu.addAction(self.asset_assistant_action)
        self.scenes_menu = QMenu("Scenes", menu)
        menu.addMenu(self.scenes_menu)
        self.scenes_menu.aboutToShow.connect(self.refresh_scenes)

        panel = QWidget()
        layout = QVBoxLayout(panel)
        buttons = QHBoxLayout()
        self.import_button = QPushButton("Import…")
        self.import_button.setToolTip("Import models, textures, audio, or prefab packages")
        self.import_button.clicked.connect(self.import_dialog)
        self.music_import = QPushButton("Import WAV…")
        self.music_import.clicked.connect(self.import_music_dialog)
        self.prefab_button = QPushButton("Save Prefab")
        self.prefab_button.clicked.connect(self.save_prefab)
        self.place_button = QPushButton("Place")
        self.place_button.clicked.connect(self.activate_selected)
        self.inspect_model_button = QPushButton("Inspect model")
        self.inspect_model_button.clicked.connect(self.inspect_model)
        self.lod_button = QPushButton("Configure LOD…")
        self.lod_button.clicked.connect(self.lod_dialog)
        self.collision_button = QPushButton("Add collision proxy")
        self.collision_button.clicked.connect(self.toggle_collision_proxy)
        self.budget_button = QPushButton("Inspect asset budget")
        self.budget_button.clicked.connect(self.inspect_budget)
        for button in (self.import_button, self.prefab_button, self.place_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        layout.addWidget(self.music_import)
        layout.addWidget(self.inspect_model_button)
        layout.addWidget(self.lod_button)
        layout.addWidget(self.collision_button)
        layout.addWidget(self.budget_button)
        self.package_export = QPushButton("Export Prefab Package…")
        self.package_export.clicked.connect(self.export_package)
        layout.addWidget(self.package_export)
        self.list = AssetList()
        self.edit_origin = QAction("Edit Provenance…", self.list)
        self.edit_origin.triggered.connect(self.edit_provenance)
        self.list.addAction(self.edit_origin)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.list.currentItemChanged.connect(self.asset_selection_changed)
        self.list.itemDoubleClicked.connect(lambda _: self.activate_selected())
        layout.addWidget(self.list)
        self.details = QLabel()
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        self.details.setWordWrap(True)
        layout.addWidget(self.details)
        audio_buttons = QHBoxLayout()
        self.stop_preview = QPushButton("Stop Preview")
        self.stop_preview.clicked.connect(self.stop_audio)
        self.copy_audio_id = QPushButton("Copy Audio ID")
        self.copy_audio_id.clicked.connect(self.copy_audio_reference)
        audio_buttons.addWidget(self.stop_preview)
        audio_buttons.addWidget(self.copy_audio_id)
        layout.addLayout(audio_buttons)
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
        return self.asset_dirty or self.presentation_draft is not None or not self.document.history.isClean()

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
        self.presentation_draft = None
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

    def refresh_scenes(self):
        menu, project = self.scenes_menu, self.project
        menu.clear()
        if project is None:
            return
        create = menu.addAction("New Scene…", self.new_scene)
        create.setEnabled(not self.dirty())
        startup = menu.addAction("Set Current as Startup Scene", self.set_startup_scene)
        startup.setEnabled(self.document.scene_id != project.startup_scene_id)
        menu.addSeparator()
        for item in project.scenes.values():
            name = item.name + (" (Startup)" if item.id == project.startup_scene_id else "")
            action = menu.addAction(name)
            action.triggered.connect(lambda checked, scene_id=item.id: self.switch_scene(scene_id))
            action.setCheckable(True)
            action.setChecked(item.id == self.document.scene_id)

    def switch_scene(self, scene_id):
        if scene_id == self.document.scene_id:
            return True
        if self.dirty():
            self.warn("Save Project before switching scenes.")
            return False
        self.stop_audio()
        self.document.switch_scene(scene_id)
        self.log(f"Editing scene {self.project.scenes[scene_id].name}.")
        for message in self.project.scene_diagnostics(self.document.scene, check_files=False):
            self.warn(message)
        return True

    def new_scene(self):
        name, accepted = QInputDialog.getText(self.window, "New Scene", "Scene name")
        if not accepted or self.dirty():
            return
        scene = Scene()
        camera = scene.create("Player view")
        scene.add_component(camera.id, Camera(74))
        scene.set_transform(camera.id, Transform((0, -3.7, 1.7)))
        try:
            scene_id = self.project.add_scene(name, scene)
        except ValueError as exc:
            self.error("Could not create scene", exc)
            return
        self.switch_scene(scene_id)
        self.asset_dirty = True
        self.window.story.refresh()
        self.window.sync_controls()

    def set_startup_scene(self):
        self.project.startup_scene_id = self.document.scene_id
        self.asset_dirty = True
        self.window.story.refresh()
        self.log(f"Startup scene: {self.project.scenes[self.document.scene_id].name}.")
        self.window.sync_controls()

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
                def create(name, settings):
                    self.set_project(self.create_named(path, name, settings=settings))

                self.settings_dialog(name=suggestion, apply_settings=create)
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
                suggestion = name
            else:
                return name

    def create_named(self, path, name, *, settings=None):
        with self.catalog.edit():
            self.catalog.check(name)
            project = Project.create(path, self.document.scene, name=name, settings=settings)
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

    def update_title(self):
        self.window.setWindowTitle(f"{self.project.name} — LoreEngine Editor")

    def settings_dialog(self, *, name=None, apply_settings=None):
        project = self.project
        creating = apply_settings is not None
        if not creating and project is None:
            return
        dialog, form, buttons = _dialog(self.window, "New Project Settings" if creating else "Project Settings")
        current = ProjectSettings() if creating else project.settings
        project_name = QLineEdit(name if creating else project.name)
        if creating:
            buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Create Project")
        version = QLineEdit(current.version)
        developer = QLineEdit(current.developer)
        publisher = QLineEdit(current.publisher)
        description = QPlainTextEdit(current.description)
        width = QSpinBox(minimum=320, maximum=3840, value=current.width)
        height = QSpinBox(minimum=240, maximum=2160, value=current.height)
        fullscreen = QCheckBox("Start in borderless fullscreen")
        fullscreen.setChecked(current.fullscreen)
        max_width = QSpinBox(minimum=640, maximum=3840, value=current.max_width)
        max_height = QSpinBox(minimum=480, maximum=2160, value=current.max_height)
        walk_speed = QDoubleSpinBox(minimum=0.5, maximum=12, value=current.walk_speed, decimals=2)
        interaction_range = QDoubleSpinBox(minimum=0.5, maximum=10, value=current.interaction_range, decimals=2)
        world_signs = QCheckBox("Show legacy room signs")
        world_signs.setChecked(current.world_signs)
        render_pipeline = QComboBox()
        render_pipeline.addItem("Legacy (V2 look)", "legacy")
        render_pipeline.addItem("Physically based (glTF)", "pbr")
        render_pipeline.setCurrentIndex(render_pipeline.findData(current.render_pipeline))
        exposure = QDoubleSpinBox(minimum=-4, maximum=4, value=current.exposure, decimals=2)
        exposure.setSuffix(" stops")
        shadow_quality = QComboBox()
        for label, value in (("Off", "off"), ("Low (512 px)", "low"), ("High (1024 px)", "high")):
            shadow_quality.addItem(label, value)
        shadow_quality.setCurrentIndex(shadow_quality.findData(current.shadow_quality))
        error = QLabel()
        error.setWordWrap(True)
        for label, control in (
            ("Project name", project_name),
            ("Game version", version), ("Developer", developer), ("Publisher", publisher),
            ("Description", description), ("Windowed width", width), ("Windowed height", height),
            ("Display mode", fullscreen),
            ("Story maximum width", max_width), ("Story maximum height", max_height),
            ("Player walk speed", walk_speed), ("Interaction range", interaction_range),
            ("Legacy signs", world_signs),
            ("3D rendering", render_pipeline), ("Exposure", exposure),
            ("Directional shadows", shadow_quality),
        ):
            form.addRow(label, control)
        form.addRow(error)
        form.addRow(buttons)

        def apply():
            try:
                updated = ProjectSettings(version.text(), developer.text(), publisher.text(),
                                          description.toPlainText(), width.value(), height.value(),
                                          fullscreen.isChecked(), play=current.play,
                                          max_width=max_width.value(), max_height=max_height.value(),
                                          walk_speed=walk_speed.value(), interaction_range=interaction_range.value(),
                                          world_signs=world_signs.isChecked(),
                                          render_pipeline=render_pipeline.currentData(), exposure=exposure.value(),
                                          shadow_quality=shadow_quality.currentData())
                name = project_name.text()
                if creating:
                    apply_settings(name, updated)
                else:
                    if name != project.name:
                        self.rename_project(project, name)
                    if updated != current:
                        project.settings = updated
                        self.asset_dirty = True
            except (OSError, ValueError, KeyError) as exc:
                error.setTextFormat(Qt.TextFormat.PlainText)
                error.setText(str(exc))
                return
            dialog.accept()

        buttons.accepted.disconnect(dialog.accept)
        buttons.accepted.connect(apply)
        dialog.exec()
        if (not creating and project.settings != current
                and (project.settings.render_pipeline, project.settings.exposure, project.settings.shadow_quality)
                != (current.render_pipeline, current.exposure, current.shadow_quality)):
            self.window.viewport.reload()

    def gameplay_defaults_dialog(self):
        project = self.project
        if project is None:
            return
        current = project.settings.play
        dialog, form, buttons = _dialog(self.window, "Gameplay Defaults")
        levels, bindings = {}, {}
        for name in ("master", "music", "effects", "sensitivity"):
            field = QDoubleSpinBox()
            field.setDecimals(3)
            field.setRange(0.025 if name == "sensitivity" else 0, 1)
            field.setSingleStep(0.025 if name == "sensitivity" else 0.05)
            field.setValue(getattr(current, name))
            form.addRow("Look sensitivity" if name == "sensitivity" else f"{name.capitalize()} volume", field)
            levels[name] = field
        for action, key in current.bindings.items():
            field = QComboBox()
            for option in BINDABLE_KEYS:
                field.addItem(option.upper(), option)
            field.setCurrentIndex(field.findData(key))
            form.addRow(action.capitalize(), field)
            bindings[action] = field
        error = QLabel()
        error.setWordWrap(True)
        form.addRow(error)
        form.addRow(buttons)

        def apply():
            try:
                updated = PlayDefaults(**{name: field.value() for name, field in levels.items()},
                                       bindings={action: field.currentData() for action, field in bindings.items()})
            except ValueError as exc:
                error.setText(str(exc))
                return
            if updated != current:
                project.settings = replace(project.settings, play=updated)
                self.asset_dirty = True
                self.window.sync_controls()
            dialog.accept()

        buttons.accepted.disconnect(dialog.accept)
        buttons.accepted.connect(apply)
        dialog.exec()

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

    def catalog_dialog(self):
        dialog = QDialog(self.window)
        dialog.setWindowTitle("Project Catalog")
        dialog.resize(680, 360)
        layout = QVBoxLayout(dialog)
        projects = QListWidget()
        layout.addWidget(projects)
        details = QLabel()
        details.setTextFormat(Qt.TextFormat.PlainText)
        details.setWordWrap(True)
        layout.addWidget(details)
        row = QHBoxLayout()
        layout.addLayout(row)
        open_button = QPushButton("Open Project")
        forget = QPushButton("Remove from Catalog…")
        delete = QPushButton("Move to Recycle Bin…")
        close = QPushButton("Close")
        for button in (open_button, forget, delete, close):
            row.addWidget(button)
        active = str(self.project.project_id) if self.project is not None else None
        browse = []

        def refresh():
            with self.catalog.edit():
                entries = sorted(self.catalog.entries.items(), key=lambda entry: entry[1][0].casefold())
            projects.clear()
            for key, entry in entries:
                name, path = entry
                suffix = " (open)" if key == active else "" if (Path(path) / MANIFEST).is_file() else " (missing)"
                item = QListWidgetItem(name + suffix, projects)
                item.setData(ASSET_ROLE, (key, entry))
            if entries:
                projects.setCurrentRow(0)
            update()

        def update():
            selected = projects.currentItem()
            key, entry = selected.data(ASSET_ROLE) if selected is not None else (None, None)
            exists = entry is not None and (Path(entry[1]) / MANIFEST).is_file()
            open_button.setEnabled(exists)
            forget.setEnabled(entry is not None and key != active)
            delete.setEnabled(exists and key != active)
            details.setText(entry[1] if entry else "Open or create a project to add it to the catalog.")

        def open_selected():
            if open_button.isEnabled():
                browse.append(projects.currentItem().data(ASSET_ROLE))
                dialog.accept()

        def remove(recycle):
            key, entry = projects.currentItem().data(ASSET_ROLE)
            title = "Move Project to Recycle Bin" if recycle else "Remove Project from Catalog"
            message = (f"Move the entire project folder to the Recycle Bin?\n\n{entry[1]}" if recycle
                       else f"Remove {entry[0]} from the catalog and free its name? Its files stay on disk.")
            if QMessageBox.question(dialog, title, message, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                    QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            try:
                with self.catalog.edit():
                    self.catalog.remove(key, entry, recycle=recycle)
                    if self.settings is not None and self.settings.value(LAST_PROJECT_KEY, "", type=str) == entry[1]:
                        self.settings.remove(LAST_PROJECT_KEY)
                        self.settings.sync()
                refresh()
            except (OSError, ValueError) as exc:
                self.error("Could not remove project", exc)

        projects.currentItemChanged.connect(update)
        projects.itemDoubleClicked.connect(open_selected)
        open_button.clicked.connect(open_selected)
        forget.clicked.connect(lambda: remove(False))
        delete.clicked.connect(lambda: remove(True))
        close.clicked.connect(dialog.reject)
        try:
            refresh()
            dialog.exec()
            if browse:
                key, entry = browse[0]
                self._open_path(Path(entry[1]), expected_id=key)
        except (OSError, ValueError) as exc:
            self.error("Could not use Project Catalog", exc)

    def presentation_dialog(self):
        if self.project is None:
            return
        try:
            base, current = self.presentation_draft or (Presentation.read(self.project), None)
        except (OSError, ValueError) as exc:
            self.error("Could not open Game Presentation", exc)
            return
        dialog = PresentationDialog(self.window, self.project, current or base)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.presentation_draft = (base, dialog.value) if dialog.value != base else None
            self.window.sync_controls()

    def _open_path(self, root, *, expected_id=None):
        project = Project.open(root)
        if expected_id is not None and str(project.project_id) != expected_id:
            raise ValueError("The folder no longer contains the registered project.")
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
                if self.presentation_draft is not None:
                    base, updated = self.presentation_draft
                    if Presentation.read(self.project) not in (base, updated):
                        raise ValueError("Game Presentation changed on disk. Reopen the project before editing it.")
                self.project.save(self.document.scene, scene_id=self.document.scene_id)
                self.window.story.save()
                if self.presentation_draft is not None:
                    updated.write(self.project)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.error("Could not save project", exc)
            return False
        self.asset_dirty = False
        self.presentation_draft = None
        self.update_title()
        self.document.history.setClean()
        self.window.story.validate()
        self.window.sync_controls()
        self.log("Saved project.json.")
        return True

    def autosave(self):
        if self.project is None or self.window.viewport.playing:
            return
        try:
            if self.dirty():
                with self.catalog.edit():
                    self.project.save(self.document.scene, recovery=True, scene_id=self.document.scene_id)
                self.update_title()
            else:
                self.project.discard_recovery()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.warn(f"Autosave failed: {exc}")

    def import_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(
            self.window, "Import Asset or Prefab Package", "",
            f"Assets and prefab packages (*.glb *.gltf *.png *.jpg *.jpeg *.wav *.ttf *.otf {PACKAGE_MANIFEST})",
        )
        if filename:
            self.import_selected_path(filename)

    def import_music_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(self.window, "Import PCM WAV", "", "PCM WAV (*.wav)")
        if filename:
            self.import_selected_path(filename)

    def import_selected_path(self, filename):
        if self.project is None or self.package_operation is not None or self.window.viewport.playing:
            return
        name = Path(filename).name
        if name == PACKAGE_MANIFEST:
            self.start_package("import", filename)
            return
        provenance = self.provenance_dialog("Asset provenance", name)
        if provenance is not None:
            if Path(filename).suffix.lower() == ".wav":
                self.start_package("wav", filename, origin=provenance)
                return
            try:
                self.import_path(filename, provenance)
            except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, EOFError) as exc:
                self.error("Could not import asset", exc)

    def provenance_dialog(self, title, source, current=None):
        dialog, form, buttons = _dialog(self.window, title)
        fields = [QLineEdit() for _ in range(4)]
        for label, field in zip(("Author", "Source", "License", "Redistribution rights"), fields):
            form.addRow(label, field)
        initial = (current.author, current.source, current.license, current.rights) if current else ("", source, "", "")
        for field, value in zip(fields, initial):
            field.setText(value)
        reusable = QCheckBox("License permits redistribution as a reusable asset")
        reusable.setChecked(current is not None and current.reusable)
        form.addRow(reusable)
        form.addRow(buttons)
        if dialog.exec():
            try:
                return Provenance(*(field.text() for field in fields), reusable=reusable.isChecked())
            except ValueError as exc:
                self.error(title, exc)
        return None

    def edit_provenance(self):
        record = self.selected_asset()
        if record is None:
            return
        origin = self.provenance_dialog("Edit Asset Provenance", record.provenance.source, record.provenance)
        if origin is not None and origin != record.provenance:
            self.project.assets[record.id] = replace(record, provenance=origin)
            self.asset_dirty = True
            self.asset_selection_changed()

    def export_package(self):
        record = self.selected_asset()
        if record is None or record.kind != "prefab":
            return
        try:
            _, scene = decode_scene(read_json(self.project.path(record.id, "prefab")))
            _, scripts = prefab_dependencies(scene)
            origin = self.provenance_dialog("Prefab script provenance", ", ".join(scripts)) if scripts else None
            if scripts and origin is None:
                return
            path, _ = QFileDialog.getSaveFileName(self.window, "Choose a new prefab package folder")
            if path:
                self.start_package("export", path, record.id, origin)
        except (OSError, ValueError, KeyError, TypeError, SyntaxError, RecursionError) as exc:
            self.error("Could not export prefab package", exc)

    def start_package(self, operation, path, prefab_id=None, origin=None):
        if self.package_operation is not None or self.project is None:
            return
        project = self.project
        snapshot = Project(project.root, project.scene_id, project.scene, project.assets.values(),
                           name=project.name, project_id=project.project_id)
        before = set(snapshot.assets)

        def run():
            try:
                if operation == "export":
                    result = export_prefab(snapshot, prefab_id, path, script_provenance=origin)
                else:
                    if operation == "wav":
                        record, scripts = snapshot.import_asset(path, origin), ()
                    else:
                        record, scripts = import_prefab(snapshot, path)
                    additions = {key: item for key, item in snapshot.assets.items() if key not in before}
                    result = record, scripts, additions
            except Exception as exc:
                self.package_finished.emit(None, exc)
            else:
                self.package_finished.emit(result, None)

        self.package_operation = operation
        self.log("Importing PCM WAV." if operation == "wav" else f"Starting prefab package {operation}.")
        self.sync_controls()
        QThreadPool.globalInstance().start(QRunnable.create(run))

    def finish_package(self, result, error):
        operation, self.package_operation = self.package_operation, None
        self.window.sync_controls()
        if error is not None:
            title = "Could not import WAV" if operation == "wav" else f"Could not {operation} prefab package"
            self.error(title, error)
        elif operation == "export":
            self.log(f"Exported prefab package: {result}")
        else:
            record, scripts, additions = result
            self.project.assets.update(additions)
            self.asset_dirty = True
            self.update_browser(record.id)
            kind = "WAV" if operation == "wav" else "prefab package"
            self.log(f"Imported {kind}: {record.name}.")
            if scripts:
                self.log("Scripts require review before Play or export: " + ", ".join(scripts))

    def import_path(self, filename, provenance):
        record = self.project.import_asset(filename, provenance)
        self.asset_dirty = True
        self.update_browser(record.id)
        self.log(f"Imported {record.kind}: {record.name}.")
        if record.kind == "model":
            self.inspect_model()
        return record

    def inspect_model(self):
        record = self.selected_asset()
        if record is None or record.kind != "model" or self.project is None:
            return
        project = self.project
        self.inspect_model_button.setEnabled(False)
        self.details.setText(self._asset_detail_text(record) +
                             "\n\nInspecting model geometry, materials and texture budgets…")

        def run():
            try:
                report = project.model_report(record.id)
            except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError) as exc:
                self.analysis_finished.emit(record.id, None, str(exc))
            else:
                self.analysis_finished.emit(record.id, report, None)

        QThreadPool.globalInstance().start(QRunnable.create(run))

    def finish_model_analysis(self, asset_id, report, error):
        self.inspect_model_button.setEnabled(self.selected_asset() is not None
                                             and self.selected_asset().kind == "model")
        if self.selected_asset() is None or self.selected_asset().id != asset_id:
            return
        if error is not None:
            self.details.setText(self._asset_detail_text(self.selected_asset()) + f"\nModel inspection failed: {error}")
            return
        dimensions = "unknown" if report.dimensions_m is None else " × ".join(
            f"{axis:g}" for axis in report.dimensions_m) + " m"
        size_mib = (report.source_bytes + report.dependency_bytes) / 1048576
        warnings = "\n".join(f"• {warning}" for warning in report.warnings) or "Within provisional prop budgets"
        self.details.setText(self._asset_detail_text(self.selected_asset()) + "\n\n" +
                             f"{report.triangles:,} triangles · {report.materials} materials · "
                             f"{report.texture_count} textures\nDimensions: {dimensions}\n"
                             f"Source package: {size_mib:.2f} MiB\n{warnings}")

    def inspect_budget(self):
        if self.project is None:
            return
        from loreengine.assets.analysis import analyze_project

        project = self.project
        self.budget_button.setEnabled(False)
        self.log("Inspecting project asset budget.")

        def run():
            try:
                report = analyze_project(project)
            except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError) as exc:
                self.budget_finished.emit(None, str(exc))
            else:
                self.budget_finished.emit(report, None)

        QThreadPool.globalInstance().start(QRunnable.create(run))

    def finish_budget_analysis(self, report, error):
        self.budget_button.setEnabled(self.project is not None)
        if error is not None:
            self.log(f"Asset budget inspection failed: {error}")
            return
        package_size = (f"{report.asset_bytes / 1024:.1f} KiB" if report.asset_bytes < 1048576
                        else f"{report.asset_bytes / 1048576:.1f} MiB")
        self.log(f"Asset budget: {package_size} package, "
                 f"{report.model_triangles:,} triangles, "
                 f"{report.decoded_texture_bytes / 1048576:.1f} MiB estimated decoded textures.")
        for warning in report.warnings:
            self.log(warning)

    def save_prefab(self):
        try:
            record = self.document.save_selection_as_prefab()
            self.asset_dirty = True
            self.update_browser(record.id)
            self.log(f"Saved prefab: {record.name}.")
        except (OSError, ValueError, KeyError, SyntaxError) as exc:
            self.error("Could not save prefab", exc)

    def place(self, asset_id, position=None):
        if self.window.viewport.playing:
            return
        try:
            self.document.place_asset(asset_id, position)
        except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
            self.error("Could not place asset", exc)

    def activate_selected(self):
        record = self.selected_asset()
        if record is None or self.window.viewport.playing:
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

    def copy_audio_reference(self):
        asset = self.selected_asset()
        if asset is not None and asset.kind == "audio":
            QApplication.clipboard().setText(str(asset.id))
            self.log(f"Copied audio asset ID for {asset.name}.")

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

    def lod_dialog(self):
        entity_id = self.document.selection
        if entity_id is None or self.project is None:
            return
        try:
            primary = self.document.scene.component(entity_id, ModelAsset)
        except KeyError:
            return
        current = next((item for item in self.document.scene.components(entity_id)
                        if isinstance(item, LodModels)), None)
        dialog, form, buttons = _dialog(self.window, "Model detail levels")
        choices = [QComboBox(), QComboBox()]
        distances = [QDoubleSpinBox(minimum=1, maximum=10000, value=value, decimals=1)
                     for value in (20, 60)]
        for index, choice in enumerate(choices):
            choice.addItem("None", None)
            for record in self.project.assets.values():
                if record.kind == "model" and record.id != primary.asset_id:
                    choice.addItem(record.name, str(record.id))
            if current is not None and index < len(current.asset_ids):
                choice.setCurrentIndex(max(0, choice.findData(str(current.asset_ids[index]))))
                distances[index].setValue(current.distances[index])
            form.addRow(f"LOD {index + 1} model", choice)
            form.addRow(f"Switch at {index + 1}", distances[index])
        form.addRow(buttons)
        if dialog.exec():
            values = [choice.currentData() for choice in choices]
            if values[1] is not None and values[0] is None:
                self.error("Invalid LOD", "Choose the first lower-detail model before the second.")
                return
            try:
                levels = None if values[0] is None else LodModels(
                    tuple(UUID(value) for value in values if value is not None),
                    tuple(distances[index].value() for index, value in enumerate(values) if value is not None),
                )
                self.document.edit_lod(entity_id, levels)
            except ValueError as exc:
                self.error("Invalid LOD", exc)

    def toggle_collision_proxy(self):
        entity_id = self.document.selection
        if entity_id is None:
            return
        components = self.document.scene.components(entity_id)
        if any(isinstance(item, StaticCollision) for item in components):
            self.document.edit_collision_proxy(entity_id, None)
            return
        if any(isinstance(item, BoxBody) for item in components):
            self.error("Collision proxy", "This entity already has a rigid body.")
            return
        if self.document.scene.component(entity_id, Transform).scale != (1, 1, 1):
            self.error("Collision proxy", "Reset the model's local scale before adding a physics proxy.")
            return
        node = self.window.viewport.preview.runtime.entity_node(entity_id)
        bounds = node.getTightBounds(node)
        if bounds is None:
            self.error("Collision proxy", "This model has no geometry bounds.")
            return
        low, high = bounds
        size = tuple(max(0.02, axis) for axis in high - low)
        center = tuple((high + low) * 0.5)
        self.document.edit_collision_proxy(entity_id, StaticCollision(size, center))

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
            self.details.setText(self._asset_detail_text(asset))
        else:
            self.details.setText("Open or create a project to import assets." if self.project is None else "")
        self.sync_controls()

    @staticmethod
    def _asset_detail_text(asset):
        origin = asset.provenance
        reusable = "\nReusable redistribution allowed" if origin.reusable else ""
        reference = f"\nAudio ID: {asset.id}" if asset.kind == "audio" else ""
        return f"{origin.author} · {origin.license}\n{origin.source}\n{origin.rights}{reusable}{reference}"

    def sync_controls(self):
        enabled = not self.window.viewport.playing
        for action in (self.new_action, self.open_action, self.save_action):
            action.setEnabled(enabled)
        if self.package_operation is not None:
            self.new_action.setEnabled(False)
            self.open_action.setEnabled(False)
        self.catalog_action.setEnabled(self.open_action.isEnabled())
        self.settings_action.setEnabled(enabled and self.project is not None)
        self.asset_assistant_action.setEnabled(enabled and self.project is not None and self.package_operation is None)
        self.presentation_action.setEnabled(enabled and self.project is not None)
        self.gameplay_action.setEnabled(enabled and self.project is not None)
        self.scenes_menu.setEnabled(enabled and self.project is not None and self.package_operation is None)
        self.import_button.setEnabled(enabled and self.project is not None and self.package_operation is None)
        self.music_import.setEnabled(self.import_button.isEnabled())
        selected = self.document.selection
        self.prefab_button.setEnabled(enabled and self.project is not None and selected is not None)
        self.material_button.setEnabled(enabled and selected is not None and any(
            isinstance(component, (BoxMesh, ModelAsset)) for component in self.document.scene.components(selected)
        ))
        asset = self.selected_asset()
        self.edit_origin.setEnabled(enabled and asset is not None)
        package_enabled = enabled and self.package_operation is None
        self.package_export.setEnabled(package_enabled and asset is not None and asset.kind == "prefab")
        self.place_button.setText("Preview WAV" if asset is not None and asset.kind == "audio" else "Place")
        self.place_button.setEnabled(enabled and asset is not None and asset.kind in {"model", "prefab", "audio"})
        self.inspect_model_button.setEnabled(asset is not None and asset.kind == "model")
        self.lod_button.setEnabled(enabled and self.project is not None and selected is not None and any(
            isinstance(component, ModelAsset) for component in self.document.scene.components(selected)))
        self.collision_button.setEnabled(self.lod_button.isEnabled())
        self.collision_button.setText("Remove collision proxy" if selected is not None and any(
            isinstance(component, StaticCollision) for component in self.document.scene.components(selected))
                                      else "Add collision proxy")
        self.budget_button.setEnabled(self.project is not None)
        self.stop_preview.setEnabled(enabled and self.project is not None)
        self.copy_audio_id.setEnabled(enabled and asset is not None and asset.kind == "audio")

    def error(self, title, error):
        self.warn(error)
        QMessageBox.warning(self.window, title, str(error))
