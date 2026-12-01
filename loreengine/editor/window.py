"""Dockable Stage 02 scene editor."""

import json
import sys
from uuid import UUID

from panda3d.core import Quat
from PySide6.QtCore import QElapsedTimer, QMimeData, QProcess, QSignalBlocker, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QDrag, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QDockWidget, QDoubleSpinBox, QFormLayout, QHBoxLayout, QInputDialog, QLabel, QMainWindow,
    QPlainTextEdit, QTreeWidget, QTreeWidgetItem, QWidget,
)

from loreengine.gameplay.room import is_room_scene
from loreengine.gameplay.scenes import playback_scenes
from loreengine.runtime.demo import make_demo_scene
from loreengine.runtime.scene import Transform

from .appearance import brand_icon, toolbar_icon
from .assistant import Assistant
from .document import EditorDocument
from .export_panel import ExportControls
from .preferences import Preferences, PreferencesDialog, show_about, show_licenses
from .projects import ProjectControls
from .script_panel import ScriptControls
from .scene_tools import SceneTools
from .story_tools import StoryTools
from .viewport import FRAME_INTERVAL_MS, Viewport


class Hierarchy(QTreeWidget):
    mime_type = "application/x-loreengine-entity"

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setDragEnabled(True)
        self.setAcceptDrops(True)

    def startDrag(self, _):
        item = self.currentItem()
        if item is not None:
            drag = QDrag(self)
            mime = QMimeData()
            mime.setData(self.mime_type, item.data(0, Qt.ItemDataRole.UserRole).encode("ascii"))
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.MoveAction)

    def dragEnterEvent(self, event):
        if event.source() is self and event.mimeData().hasFormat(self.mime_type):
            event.acceptProposedAction()

    dragMoveEvent = dragEnterEvent

    def dropEvent(self, event):
        if event.source() is not self or not event.mimeData().hasFormat(self.mime_type):
            return
        item = self.itemAt(event.position().toPoint())
        parent = UUID(item.data(0, Qt.ItemDataRole.UserRole)) if item is not None else None
        entity = UUID(bytes(event.mimeData().data(self.mime_type)).decode("ascii"))
        try:
            self.editor.document.reparent(entity, parent)
        except (KeyError, ValueError) as exc:
            self.editor.projects.warn(exc)
            return
        event.acceptProposedAction()


class Inspector(QWidget):
    def __init__(self, document):
        super().__init__()
        self.document = document
        self.name = QLabel()
        form = QFormLayout(self)
        form.addRow("Entity", self.name)
        self.fields = []
        for row, labels in enumerate(("XYZ", "HPR", "XYZ")):
            group = QHBoxLayout()
            for label in labels:
                field = QDoubleSpinBox()
                field.setPrefix(label + " ")
                field.setDecimals(3)
                field.setRange(0.05 if row == 2 else -1000, 1000)
                field.setSingleStep(5 if row == 1 else 0.1)
                field.setKeyboardTracking(False)
                field.editingFinished.connect(self.commit)
                group.addWidget(field)
                self.fields.append(field)
            form.addRow(("Position (m)", "Rotation (°)", "Scale")[row], group)
        document.selection_changed.connect(self.refresh)
        document.transform_changed.connect(self.refresh_transform)
        self.refresh(None)

    def refresh_transform(self, entity_id):
        if entity_id == self.document.selection:
            self.refresh(entity_id)

    def refresh(self, entity_id):
        self.name.setText("No selection" if entity_id is None else self.document.scene.get(entity_id).name)
        for field in self.fields:
            field.setEnabled(entity_id is not None)
        if entity_id is not None:
            pose = self.document.scene.component(entity_id, Transform)
            x, y, z, w = pose.rotation
            values = (*pose.position, *Quat(w, x, y, z).getHpr(), *pose.scale)
            for field, value in zip(self.fields, values):
                with QSignalBlocker(field):
                    field.setValue(value)

    def commit(self):
        entity_id = self.document.selection
        if entity_id is None or not self.isEnabled():
            return
        pose = self.document.scene.component(entity_id, Transform)
        field = self.sender()
        index = self.fields.index(field)
        group, axis = divmod(index, 3)
        if group == 1:
            x, y, z, w = pose.rotation
            hpr = list(Quat(w, x, y, z).getHpr())
            if abs(hpr[axis] - field.value()) < 0.00051:
                return
            hpr[axis] = field.value()
            rotation = Quat()
            rotation.setHpr(tuple(hpr))
            updated = Transform(pose.position, (rotation.getI(), rotation.getJ(), rotation.getK(), rotation.getR()), pose.scale)
        else:
            values = list(pose.position if group == 0 else pose.scale)
            if abs(values[axis] - field.value()) < 0.00051:
                return
            values[axis] = field.value()
            updated = (Transform(tuple(values), pose.rotation, pose.scale) if group == 0
                       else Transform(pose.position, pose.rotation, tuple(values)))
        self.document.edit_transform(entity_id, updated)


class EditorWindow(QMainWindow):
    def __init__(self, *, settings=None, assistant_provider=None):
        super().__init__()
        self.setWindowTitle("LoreEngine Editor")
        self.settings = settings
        self.preferences = Preferences.load(settings)
        self.preferences.apply()
        icon = brand_icon()
        QApplication.setWindowIcon(icon)
        self.setWindowIcon(icon)
        self.resize(1240, 800)
        self.document = EditorDocument(make_demo_scene())
        self.viewport = Viewport(self.document)
        self.setCentralWidget(self.viewport)
        self.hierarchy = Hierarchy(self)
        self.hierarchy.setHeaderHidden(True)
        self.items = {}
        self.inspector = Inspector(self.document)
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(300)
        self._dock("Hierarchy", self.hierarchy, Qt.DockWidgetArea.LeftDockWidgetArea)
        self._dock("Inspector", self.inspector, Qt.DockWidgetArea.RightDockWidgetArea)
        console_dock = self._dock("Console", self.console, Qt.DockWidgetArea.BottomDockWidgetArea)
        self.resizeDocks([console_dock], [105], Qt.Orientation.Vertical)
        self.clock = QElapsedTimer()
        self._closing = False
        self.timer = QTimer(self, interval=FRAME_INTERVAL_MS)
        self.timer.timeout.connect(self.tick)
        self._build_actions()
        self.projects = ProjectControls(self, settings)
        self.scripts = ScriptControls(self)
        self.assistant = Assistant(self, assistant_provider)
        self.room_process = QProcess(self)
        self.room_process.readyReadStandardError.connect(self._room_output)
        self.room_process.readyReadStandardOutput.connect(self._story_output)
        self.room_process.errorOccurred.connect(lambda _: self.projects.warn(self.room_process.errorString()))
        self.room_process.finished.connect(lambda *_: self.sync_controls())
        self.room_action = self._action("Play First-person Room", self.play_room)
        self.story_action = self._action("Play Story", lambda: self.play_room(story=True))
        play_menu = self.menuBar().addMenu("Play")
        play_menu.addActions([self.play_action, self.pause_action, self.stop_action])
        play_menu.addSeparator()
        play_menu.addActions([self.room_action, self.story_action])
        self.story = StoryTools(self)
        self.scene_tools = SceneTools(self)
        self.exporter = ExportControls(self)
        self.story_output = b""
        for name, widget in (("Story Tools", self.story), ("Scene Tools", self.scene_tools)):
            dock = self._dock(name, widget, Qt.DockWidgetArea.BottomDockWidgetArea)
            self.view_menu.addAction(dock.toggleViewAction())
            dock.hide()
        help_menu = self.menuBar().addMenu("&Help")
        help_menu.addAction(self._action("About LoreEngine", lambda: show_about(self)))
        help_menu.addAction(self._action("Licenses…", lambda: show_licenses(self)))
        self.document.structure_changed.connect(self.structure_changed)
        self.document.selection_changed.connect(self.sync_hierarchy)
        self.hierarchy.currentItemChanged.connect(self.select_tree_item)
        self.populate_hierarchy()
        self.sync_controls()
        self.console.appendPlainText("Opened authoring scene.")
        self.statusBar().showMessage("Right drag: orbit   Middle drag: pan   Wheel: zoom")

    def _dock(self, name, widget, area):
        dock = QDockWidget(name, self)
        dock.setObjectName(name)
        dock.setWidget(widget)
        self.addDockWidget(area, dock)
        return dock

    def _action(self, text, callback, shortcut=None):
        action = QAction(text, self)
        if shortcut is not None:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        self.addAction(action)
        return action

    def _build_actions(self):
        toolbar = self.addToolBar("Editor tools")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        toolbar.setIconSize(QSize(20, 20))
        edit = self.menuBar().addMenu("Edit")
        history = self.document.history
        self.undo = history.createUndoAction(self, "Undo")
        self.redo = history.createRedoAction(self, "Redo")
        self.undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.redo.setShortcuts([QKeySequence.StandardKey.Redo, QKeySequence("Ctrl+Shift+Z")])
        self.create = self._action("Create Cube", self.document.create_cube)
        self.duplicate = self._action("Duplicate", self.document.duplicate_selection, QKeySequence("Ctrl+D"))
        self.delete = self._action("Delete", self.document.delete_selection, QKeySequence(Qt.Key.Key_Delete))
        self.edit_actions = [self.create, self.duplicate, self.delete, self.undo, self.redo]
        edit.addActions(self.edit_actions)
        self.group_action = self._action("Create Group…", self.create_group)
        self.unparent_action = self._action("Move Selection to Root", self.move_selection_to_root)
        edit.addActions([self.group_action, self.unparent_action])
        self.toolbar_glyphs = dict(zip(self.edit_actions, ("Create Cube", "Duplicate", "Delete", "Undo", "Redo")))
        toolbar.addActions(self.edit_actions)
        edit.addSeparator()
        edit.addAction(self._action("Preferences…", self.edit_preferences))
        toolbar.addSeparator()
        tools = QActionGroup(self)
        for mode in ("Move", "Rotate", "Scale"):
            action = self._action(mode, lambda checked, mode=mode: self.set_mode(mode))
            action.setCheckable(True)
            action.setChecked(mode == self.viewport.mode)
            tools.addAction(action)
            toolbar.addAction(action)
            self.toolbar_glyphs[action] = mode
        self.tools = tools
        toolbar.addSeparator()
        self.play_action = self._action("Play", self.play)
        self.pause_action = self._action("Pause", self.pause)
        self.stop_action = self._action("Stop", self.stop)
        toolbar.addActions([self.play_action, self.pause_action, self.stop_action])
        self.toolbar_glyphs.update({self.play_action: "Play", self.pause_action: "Pause", self.stop_action: "Stop"})
        for action, glyph in self.toolbar_glyphs.items():
            toolbar.widgetForAction(action).setAccessibleName(glyph)
        self.play_button = toolbar.widgetForAction(self.play_action)
        self.refresh_toolbar_icons()
        view = self.menuBar().addMenu("View")
        self.view_menu = view
        for dock in self.findChildren(QDockWidget):
            view.addAction(dock.toggleViewAction())
        history.canUndoChanged.connect(self.sync_controls)
        history.canRedoChanged.connect(self.sync_controls)

    def refresh_toolbar_icons(self):
        palette = QApplication.palette()
        for action, glyph in self.toolbar_glyphs.items():
            action.setIcon(toolbar_icon(glyph, palette))

    def edit_preferences(self):
        dialog = PreferencesDialog(self, self.preferences)
        if dialog.exec():
            self.preferences = dialog.preferences()
            self.preferences.apply()
            self.refresh_toolbar_icons()
            self.preferences.save(self.settings)

    def set_mode(self, mode):
        self.viewport.mode = mode
        self.viewport.update()

    def create_group(self):
        name, accepted = QInputDialog.getText(self, "Create Group", "Group name", text="Group")
        if accepted:
            try:
                self.document.create_group(name)
            except ValueError as exc:
                self.projects.warn(exc)

    def move_selection_to_root(self):
        try:
            self.document.reparent(self.document.selection, None)
        except (KeyError, ValueError) as exc:
            self.projects.warn(exc)

    def populate_hierarchy(self):
        with QSignalBlocker(self.hierarchy):
            expanded = {key for key, item in self.items.items() if item.isExpanded()}
            previous = self.items.keys() - expanded
            self.hierarchy.clear()
            self.items.clear()
            for entity in self.document.scene.entities():
                parent = self.items.get(entity.parent, self.hierarchy)
                item = QTreeWidgetItem(parent, [entity.name])
                item.setData(0, Qt.ItemDataRole.UserRole, str(entity.id))
                self.items[entity.id] = item
                item.setExpanded(entity.id not in previous)

    def select_tree_item(self, current, previous):
        self.document.select(UUID(current.data(0, Qt.ItemDataRole.UserRole)) if current else None)

    def sync_hierarchy(self, entity_id):
        with QSignalBlocker(self.hierarchy):
            item = self.items.get(entity_id)
            self.hierarchy.setCurrentItem(item)
            while item is not None and item.parent() is not None:
                item = item.parent()
                item.setExpanded(True)
        self.sync_controls()

    def structure_changed(self):
        self.populate_hierarchy()
        self.story.sequencer.stop()
        self.viewport.reload()
        self.console.appendPlainText(f"Scene contains {len(self.items)} entities.")

    def sync_controls(self):
        if self._closing:
            return
        playing = self.viewport.playing
        active = self.timer.isActive()
        self.hierarchy.setEnabled(not playing)
        self.inspector.setEnabled(not playing)
        self.tools.setEnabled(not playing)
        self.create.setEnabled(not playing)
        self.group_action.setEnabled(not playing)
        selected = self.document.selection
        self.unparent_action.setEnabled(not playing and selected is not None
                                       and self.document.scene.get(selected).parent is not None)
        self.duplicate.setEnabled(not playing and self.document.selection is not None)
        self.delete.setEnabled(self.duplicate.isEnabled())
        self.undo.setEnabled(not playing and self.document.history.canUndo())
        self.redo.setEnabled(not playing and self.document.history.canRedo())
        self.play_action.setText("Resume" if playing else "Play")
        self.play_action.setToolTip("Resume simulation" if playing else "Play simulation")
        self.play_button.setAccessibleName(self.play_action.text())
        self.play_action.setEnabled(not active)
        self.pause_action.setEnabled(active)
        self.stop_action.setEnabled(playing)
        self.projects.sync_controls()
        self.assistant.sync()
        room_running = self.room_process.state() != QProcess.ProcessState.NotRunning
        if room_running:
            self.projects.new_action.setEnabled(False)
            self.projects.open_action.setEnabled(False)
            self.projects.scenes_menu.setEnabled(False)
        project = self.document.project
        self.room_action.setEnabled(not playing and project is not None and
                                    is_room_scene(project.scene) and not room_running)
        self.story_action.setEnabled(not playing and not room_running and self.story.graph is not None)
        for index in (0, 1, 2, 5):
            self.story.setTabEnabled(index, not playing and not room_running)
        self.scene_tools.setEnabled(not playing)
        self.exporter.sync()

    def _room_output(self):
        text = bytes(self.room_process.readAllStandardError()).decode("utf-8", errors="replace").strip()
        if text:
            self.projects.log(text)

    def _story_output(self):
        data = self.story_output + bytes(self.room_process.readAllStandardOutput())
        lines = data.split(b"\n")
        self.story_output = lines.pop()[-16384:]
        for line in lines:
            if len(line) <= 16384 and line.startswith(b"LORE_STORY "):
                try:
                    state = json.loads(line[11:])
                except (UnicodeError, ValueError):
                    continue
                if isinstance(state, dict):
                    self.story.show_state(state)

    def play_room(self, *, story=False):
        if not (self.story_action if story else self.room_action).isEnabled():
            return
        if self.projects.dirty():
            self.projects.warn("Save Project before starting first-person room play.")
            return
        project = self.document.project
        scenes = playback_scenes(project, "story" if story else "room", self.story.graph)
        sources = self.scripts.prepare(scenes=scenes)
        if sources is None:
            return
        self.projects.stop_audio()
        self.story.sequencer.stop()
        metadata = [project.name, *project.settings.resolution, project.settings.fullscreen,
                    str(project.scene_id), str(project.project_id)]
        args = ["-m", "loreengine.gameplay", "--room-project", str(project.root / "project.json"),
                "--launch-metadata=" + json.dumps(metadata)]
        self.story_output = b""
        if story:
            self.story.debug.clear()
            self.story.setCurrentWidget(self.story.debug)
            self.story.parentWidget().show()
            args.extend(["--story", str(self.story.path), "--debug-story",
                         "--save-dir", str(self.document.project.root / ".loreengine" / "story-play")])
        for path, source in sources.items():
            args.extend(["--approved-source", f"{path}={source.digest}"])
        self.room_process.start(sys.executable, args)
        self.sync_controls()

    def play(self):
        self.story.sequencer.stop()
        if self.timer.isActive():
            return
        if not self.viewport.playing:
            sources = self.scripts.prepare()
            if sources is None:
                return
            try:
                self.projects.stop_audio()
                self.viewport.reload(playing=True)
                if sources:
                    self.viewport.preview.runtime.enable_scripts(self.document.scene, sources)
            except (ValueError, RuntimeError) as exc:
                self.console.appendPlainText(f"Could not start play: {exc}")
                self.viewport.reload()
                self.sync_controls()
                return
            self.console.appendPlainText("Started isolated play.")
        else:
            try:
                self.viewport.preview.runtime.set_audio_paused(False)
            except RuntimeError as exc:
                self.projects.warn(exc)
                return
            self.console.appendPlainText("Resumed play.")
        self.clock.start()
        self.timer.start()
        self.sync_controls()

    def tick(self):
        self.viewport.preview.runtime.advance(self.clock.restart() / 1000)
        self.viewport.request_frame()

    def pause(self):
        if self.timer.isActive():
            try:
                self.viewport.preview.runtime.set_audio_paused(True)
            except RuntimeError as exc:
                self.projects.warn(exc)
                return
            self.timer.stop()
            self.console.appendPlainText("Paused play.")
            self.sync_controls()

    def stop(self):
        if self.viewport.playing:
            self.timer.stop()
            self.viewport.reload()
            self.console.appendPlainText("Stopped play. Restored authoring view.")
            self.sync_controls()

    def closeEvent(self, event):
        if self.projects.package_operation is not None:
            self.statusBar().showMessage("Wait for the asset operation to finish before closing the editor.")
            event.ignore()
            return
        if self.exporter.active():
            self.statusBar().showMessage("Wait for the standalone build to finish before closing the editor.")
            event.ignore()
            return
        if self.room_process.state() != QProcess.ProcessState.NotRunning:
            self.statusBar().showMessage("Close the first-person room before closing the editor.")
            event.ignore()
            return
        if not self._closing and not self.projects.confirm_leave():
            event.ignore()
            return
        if not self._closing:
            self._closing = True
            self.document.history.canUndoChanged.disconnect(self.sync_controls)
            self.document.history.canRedoChanged.disconnect(self.sync_controls)
        self.timer.stop()
        self.assistant.close()
        self.projects.autosave_timer.stop()
        self.story.sequencer.stop()
        self.projects.stop_audio()
        self.viewport.close_preview()
        super().closeEvent(event)
