"""Authoring selection and transform history shared by editor views."""

from uuid import UUID
from weakref import proxy

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QUndoCommand, QUndoStack

from loreengine.runtime.scene import Scene, Transform
from loreengine.runtime.components import BoxBody, BoxMesh


def _copy_entity(source, target, entity, *, entity_id, parent, name):
    copy = target.create(name, entity_id=entity_id, parent=parent)
    for component in source.components(entity.id):
        if isinstance(component, Transform):
            target.set_transform(copy.id, component)
        else:
            target.add_component(copy.id, component)
    return copy.id


def copy_scene(scene):
    copy = Scene()
    for entity in scene.entities():
        _copy_entity(scene, copy, entity, entity_id=entity.id, parent=entity.parent, name=entity.name)
    return copy


def _subtree(scene, entity_id):
    scene.get(entity_id)
    descendants = {entity_id}
    for entity in scene.entities():
        if entity.parent in descendants:
            descendants.add(entity.id)
    return [entity for entity in scene.entities() if entity.id in descendants]


class _TransformCommand(QUndoCommand):
    def __init__(self, document, entity_id, before, after):
        super().__init__("Transform entity")
        self.document = proxy(document)
        self.entity_id = entity_id
        self.before = before
        self.after = after

    def redo(self):
        self.document._apply_transform(self.entity_id, self.after)

    def undo(self):
        self.document._apply_transform(self.entity_id, self.before)


class _SceneCommand(QUndoCommand):
    def __init__(self, document, label, after, selection):
        super().__init__(label)
        self.document = proxy(document)
        self.before = (copy_scene(document.scene), document.selection)
        self.after = (after, selection)

    def redo(self):
        self.document._apply_scene(*self.after)

    def undo(self):
        self.document._apply_scene(*self.before)


class EditorDocument(QObject):
    selection_changed = Signal(object)
    transform_changed = Signal(object)
    structure_changed = Signal()

    def __init__(self, scene: Scene):
        super().__init__()
        self.scene = scene
        self.history = QUndoStack(self)
        self._selection: UUID | None = None

    @property
    def selection(self) -> UUID | None:
        return self._selection

    def select(self, entity_id: UUID | None) -> None:
        if entity_id is not None:
            self.scene.get(entity_id)
        if entity_id != self._selection:
            self._selection = entity_id
            self.selection_changed.emit(entity_id)

    def edit_transform(self, entity_id: UUID, transform: Transform) -> None:
        if not isinstance(transform, Transform):
            raise TypeError("transform must be a Transform")
        before = self.scene.component(entity_id, Transform)
        if before != transform:
            self.history.push(_TransformCommand(self, entity_id, before, transform))

    def _apply_transform(self, entity_id: UUID, transform: Transform) -> None:
        self.scene.set_transform(entity_id, transform)
        self.transform_changed.emit(entity_id)

    def _apply_scene(self, scene, selection):
        self.scene = copy_scene(scene)
        self._selection = selection
        self.structure_changed.emit()
        self.selection_changed.emit(selection)

    def create_cube(self) -> None:
        after = copy_scene(self.scene)
        entity = after.create("Cube")
        after.set_transform(entity.id, Transform(position=(2, 0, 3)))
        after.add_component(entity.id, BoxMesh((1, 1, 1), (0.95, 0.57, 0.24, 1)))
        after.add_component(entity.id, BoxBody((1, 1, 1), mass=1))
        self.history.push(_SceneCommand(self, "Create cube", after, entity.id))

    def duplicate_selection(self) -> None:
        if self.selection is None:
            return
        after = copy_scene(self.scene)
        copies = {}
        for entity in _subtree(self.scene, self.selection):
            name = entity.name + " Copy" if entity.id == self.selection else entity.name
            copies[entity.id] = _copy_entity(
                self.scene, after, entity, entity_id=None,
                parent=copies.get(entity.parent, entity.parent), name=name,
            )
        new_id = copies[self.selection]
        pose = after.component(new_id, Transform)
        x, y, z = pose.position
        after.set_transform(new_id, Transform((x + 2, y, z), pose.rotation, pose.scale))
        self.history.push(_SceneCommand(self, "Duplicate entity", after, new_id))

    def delete_selection(self) -> None:
        if self.selection is None:
            return
        after = copy_scene(self.scene)
        for entity in reversed(_subtree(self.scene, self.selection)):
            after.remove(entity.id)
        self.history.push(_SceneCommand(self, "Delete entity", after, None))
