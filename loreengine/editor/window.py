"""Dockable Stage 02 scene editor."""

from uuid import UUID

from panda3d.core import Quat
from PySide6.QtCore import QElapsedTimer, QSignalBlocker, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QMainWindow,
    QPlainTextEdit, QTreeWidget, QTreeWidgetItem, QWidget,
)

from loreengine.runtime.demo import make_demo_scene
from loreengine.runtime.scene import Transform

from .document import EditorDocument
from .projects import ProjectControls
from .script_panel import ScriptControls
from .viewport import FRAME_INTERVAL_MS, Viewport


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
    def __init__(self, *, settings=None):
        super().__init__()
        self.setWindowTitle("LoreEngine | Stage 04 Python SDK")
        self.resize(1240, 800)
        self.document = EditorDocument(make_demo_scene())
        self.viewport = Viewport(self.document)
        self.setCentralWidget(self.viewport)
        self.hierarchy = QTreeWidget()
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
        toolbar.addActions(self.edit_actions)
        toolbar.addSeparator()
        tools = QActionGroup(self)
        for mode in ("Move", "Rotate", "Scale"):
            action = self._action(mode, lambda checked, mode=mode: self.set_mode(mode))
            action.setCheckable(True)
            action.setChecked(mode == self.viewport.mode)
            tools.addAction(action)
            toolbar.addAction(action)
        self.tools = tools
        toolbar.addSeparator()
        self.play_action = self._action("Play", self.play)
        self.pause_action = self._action("Pause", self.pause)
        self.stop_action = self._action("Stop", self.stop)
        toolbar.addActions([self.play_action, self.pause_action, self.stop_action])
        view = self.menuBar().addMenu("View")
        self.view_menu = view
        for dock in self.findChildren(QDockWidget):
            view.addAction(dock.toggleViewAction())
        history.canUndoChanged.connect(self.sync_controls)
        history.canRedoChanged.connect(self.sync_controls)

    def set_mode(self, mode):
        self.viewport.mode = mode
        self.viewport.update()

    def populate_hierarchy(self):
        with QSignalBlocker(self.hierarchy):
            self.hierarchy.clear()
            self.items.clear()
            for entity in self.document.scene.entities():
                parent = self.items.get(entity.parent, self.hierarchy)
                item = QTreeWidgetItem(parent, [entity.name])
                item.setData(0, Qt.ItemDataRole.UserRole, str(entity.id))
                self.items[entity.id] = item
            self.hierarchy.expandAll()

    def select_tree_item(self, current, previous):
        self.document.select(UUID(current.data(0, Qt.ItemDataRole.UserRole)) if current else None)

    def sync_hierarchy(self, entity_id):
        with QSignalBlocker(self.hierarchy):
            self.hierarchy.setCurrentItem(self.items.get(entity_id))
        self.sync_controls()

    def structure_changed(self):
        self.populate_hierarchy()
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
        self.duplicate.setEnabled(not playing and self.document.selection is not None)
        self.delete.setEnabled(self.duplicate.isEnabled())
        self.undo.setEnabled(not playing and self.document.history.canUndo())
        self.redo.setEnabled(not playing and self.document.history.canRedo())
        self.play_action.setText("Resume" if playing else "Play")
        self.play_action.setEnabled(not active)
        self.pause_action.setEnabled(active)
        self.stop_action.setEnabled(playing)
        self.projects.sync_controls()

    def play(self):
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
            self.console.appendPlainText("Resumed play.")
        self.clock.start()
        self.timer.start()
        self.sync_controls()

    def tick(self):
        self.viewport.preview.runtime.advance(self.clock.restart() / 1000)
        self.viewport.request_frame()

    def pause(self):
        if self.timer.isActive():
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
        if not self._closing and not self.projects.confirm_leave():
            event.ignore()
            return
        if not self._closing:
            self._closing = True
            self.document.history.canUndoChanged.disconnect(self.sync_controls)
            self.document.history.canRedoChanged.disconnect(self.sync_controls)
        self.timer.stop()
        self.projects.autosave_timer.stop()
        self.projects.stop_audio()
        self.viewport.close_preview()
        super().closeEvent(event)
