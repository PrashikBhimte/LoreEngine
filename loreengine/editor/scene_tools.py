"""Scene-wide authoring controls and measured viewport statistics."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QLabel, QLineEdit, QListWidget, QVBoxLayout, QWidget,
)
from panda3d.core import NodePath

from loreengine.runtime.components import Atmosphere, Camera, DirectionalLight, ReflectionProbe, TriggerBox
from loreengine.runtime.scene import Transform

from .document import _SceneCommand, copy_scene
from .story_tools import button


PRESETS = {
    "Clear": Atmosphere((0.10, 0.13, 0.17), 0, 1),
    "Cool mist": Atmosphere((0.29, 0.40, 0.55), 0.09, 0.83),
    "Warm haze": Atmosphere((0.52, 0.35, 0.23), 0.055, 1.18),
}
REFLECTION_PRESETS = {
    "Neutral room": ReflectionProbe((0.12, 0.13, 0.15), 0.7),
    "Warm room": ReflectionProbe((0.18, 0.13, 0.09), 0.7),
    "Cool room": ReflectionProbe((0.09, 0.13, 0.18), 0.7),
}
KEY_LIGHT_PRESETS = {
    "Soft daylight": (0.35, 0.40, 0.48, 1),
    "Warm interior": (0.48, 0.38, 0.28, 1),
    "Cool moonlight": (0.25, 0.34, 0.50, 1),
}


class SceneTools(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.query = QLineEdit(placeholderText="Entity name or component type")
        self.matches = QListWidget()
        self.preset = QComboBox()
        self.preset.addItems(PRESETS)
        self.reflection_preset = QComboBox()
        self.reflection_preset.addItems(REFLECTION_PRESETS)
        self.key_light_preset = QComboBox()
        self.key_light_preset.addItems(KEY_LIGHT_PRESETS)
        self.active = QLabel()
        self.metrics = QLabel()
        self.collision_debug = QCheckBox("Show colliders and triggers in Play")
        self.collision_debug.toggled.connect(window.viewport.set_collision_debug)
        layout = QVBoxLayout(self)
        for widget in (self.query, self.matches, self.preset,
                       button("Apply atmosphere", self.apply), self.reflection_preset,
                       button("Apply static reflection (PBR)", self.apply_reflection),
                       self.key_light_preset, button("Apply interior key light", self.add_key_light),
                       button("Add or resize trigger…", self.edit_trigger),
                       button("Align scene camera to viewport", self.align_camera),
                       self.collision_debug, self.active, self.metrics):
            layout.addWidget(widget)
        self.query.textChanged.connect(self.refresh)
        self.matches.currentItemChanged.connect(self.select)
        self.window.document.structure_changed.connect(self.refresh)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.show_metrics)
        self.timer.start()
        self.refresh()

    def refresh(self):
        scene = self.window.document.scene
        query = self.query.text().strip().casefold()
        self.matches.clear()
        active = None
        reflection = None
        for entity in scene.entities():
            components = scene.components(entity.id)
            active = active or next((part for part in components if isinstance(part, Atmosphere)), None)
            reflection = reflection or next((part for part in components if isinstance(part, ReflectionProbe)), None)
            names = ", ".join(type(part).__name__ for part in components)
            if query in entity.name.casefold() or query in names.casefold():
                self.matches.addItem(f"{entity.name} — {names}")
                self.matches.item(self.matches.count() - 1).setData(Qt.ItemDataRole.UserRole, entity.id)
        atmosphere_label = f"Fog {active.density:g} · Light ×{active.light_scale:g}" if active else "Default atmosphere"
        self.active.setText(atmosphere_label + (" · Static reflection" if reflection else ""))

    def select(self, item, previous):
        if item:
            self.window.document.select(item.data(Qt.ItemDataRole.UserRole))
            tree_item = self.window.hierarchy.currentItem()
            if tree_item:
                self.window.hierarchy.scrollToItem(tree_item)

    def apply(self):
        document = self.window.document
        scene = copy_scene(document.scene)
        entity = next((entity for entity in scene.entities()
                       if any(isinstance(item, Atmosphere) for item in scene.components(entity.id))), None)
        if entity is None:
            entity = scene.create("Atmosphere")
        scene.set_component(entity.id, PRESETS[self.preset.currentText()])
        document.history.push(_SceneCommand(document, "Apply atmosphere", scene, document.selection))

    def apply_reflection(self):
        document = self.window.document
        scene = copy_scene(document.scene)
        entity = next((entity for entity in scene.entities()
                       if any(isinstance(item, ReflectionProbe) for item in scene.components(entity.id))), None)
        if entity is None:
            entity = scene.create("Static reflection")
        scene.set_component(entity.id, REFLECTION_PRESETS[self.reflection_preset.currentText()])
        document.history.push(_SceneCommand(document, "Apply static reflection", scene, document.selection))

    def add_key_light(self):
        document = self.window.document
        scene = copy_scene(document.scene)
        entity = next((item for item in scene.entities() if item.name == "Interior key light"
                       and any(isinstance(part, DirectionalLight) for part in scene.components(item.id))), None)
        if entity is None:
            entity = scene.create("Interior key light")
            pose = NodePath("key light pose")
            pose.setPos(-3, -4, 3.0)
            pose.lookAt(0, 1, 1)
            rotation = pose.getQuat()
            scene.set_transform(entity.id, Transform(tuple(pose.getPos()),
                                                     (rotation.getI(), rotation.getJ(), rotation.getK(), rotation.getR())))
        scene.set_component(entity.id, DirectionalLight(KEY_LIGHT_PRESETS[self.key_light_preset.currentText()]))
        document.history.push(_SceneCommand(document, "Apply interior key light", scene, entity.id))

    def show_metrics(self):
        count, span, mean_ms = self.window.viewport.render_stats()
        cadence = f"{(count - 1) / span:.1f} FPS" if count > 1 and span > 0 else "idle"
        timing = f"{mean_ms:.1f} ms/frame" if count else "no recent frames"
        self.metrics.setText(f"Editor viewport · {cadence} · {timing}")

    def edit_trigger(self):
        viewport = self.window.viewport
        if viewport.playing:
            return
        document = self.window.document
        existing = next((part for part in document.scene.components(document.selection)
                         if isinstance(part, TriggerBox)), None) if document.selection is not None else None
        dialog = QDialog(self)
        dialog.setWindowTitle("Trigger volume")
        form = QFormLayout(dialog)
        dimensions = []
        for axis, value in zip("XYZ", existing.size if existing else (1, 1, 2)):
            field = QDoubleSpinBox(minimum=0.01, maximum=max(1000, value), decimals=2, value=value)
            field.setSuffix(" m")
            form.addRow(f"{axis} size", field)
            dimensions.append(field)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if not dialog.exec():
            return
        scene = copy_scene(document.scene)
        entity_id = document.selection if existing else scene.create("Trigger volume").id
        if not existing:
            scene.set_transform(entity_id, Transform(tuple(viewport.target)))
        scene.set_component(entity_id, TriggerBox(tuple(field.value() for field in dimensions)))
        document.history.push(_SceneCommand(document, "Edit trigger volume", scene, entity_id))

    def align_camera(self):
        viewport = self.window.viewport
        if viewport.playing or viewport.preview is None:
            return
        document = self.window.document
        camera = next((entity for entity in document.scene.entities()
                       if any(isinstance(part, Camera) for part in document.scene.components(entity.id))), None)
        if camera is None or camera.parent is not None:
            self.active.setText("Align camera requires a scene camera at the root of the hierarchy.")
            return
        pose = viewport.preview.camera
        root = viewport.preview.runtime.scene_root
        quat = pose.getQuat(root)
        current = document.scene.component(camera.id, Transform)
        document.edit_transform(camera.id, Transform(tuple(pose.getPos(root)),
                                (quat.getI(), quat.getJ(), quat.getK(), quat.getR()), current.scale))
