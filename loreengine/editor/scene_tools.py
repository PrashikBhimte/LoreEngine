"""Scene-wide authoring controls and measured viewport statistics."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QComboBox, QLabel, QLineEdit, QListWidget, QVBoxLayout, QWidget

from loreengine.runtime.components import Atmosphere

from .document import _SceneCommand, copy_scene
from .story_tools import button


PRESETS = {
    "Clear": Atmosphere((0.10, 0.13, 0.17), 0, 1),
    "Cool mist": Atmosphere((0.29, 0.40, 0.55), 0.09, 0.83),
    "Warm haze": Atmosphere((0.52, 0.35, 0.23), 0.055, 1.18),
}


class SceneTools(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.query = QLineEdit(placeholderText="Entity name or component type")
        self.matches = QListWidget()
        self.preset = QComboBox()
        self.preset.addItems(PRESETS)
        self.active = QLabel()
        self.metrics = QLabel()
        layout = QVBoxLayout(self)
        for widget in (self.query, self.matches, self.preset,
                       button("Apply atmosphere", self.apply), self.active, self.metrics):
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
        for entity in scene.entities():
            components = scene.components(entity.id)
            active = active or next((part for part in components if isinstance(part, Atmosphere)), None)
            names = ", ".join(type(part).__name__ for part in components)
            if query in entity.name.casefold() or query in names.casefold():
                self.matches.addItem(f"{entity.name} — {names}")
                self.matches.item(self.matches.count() - 1).setData(Qt.ItemDataRole.UserRole, entity.id)
        self.active.setText(f"Fog {active.density:g} · Light ×{active.light_scale:g}" if active else "Default atmosphere")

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

    def show_metrics(self):
        count, span, mean_ms = self.window.viewport.render_stats()
        cadence = f"{(count - 1) / span:.1f} FPS" if count > 1 and span > 0 else "idle"
        timing = f"{mean_ms:.1f} ms/frame" if count else "no recent frames"
        self.metrics.setText(f"Editor viewport · {cadence} · {timing}")
