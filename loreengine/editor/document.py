"""Authoring selection and transform history shared by editor views."""

from uuid import UUID
from weakref import proxy

from PySide6.QtCore import QObject, QSaveFile, Signal
from PySide6.QtGui import QUndoCommand, QUndoStack

from loreengine.assets.codec import decode_scene
from loreengine.assets.project import Provenance, read_json
from loreengine.intelligence.proposal import file_bytes
from loreengine.runtime.scene import Scene, Transform
from loreengine.runtime.components import BoxBody, BoxMesh, MaterialOverride, ModelAsset, ScriptBinding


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


class _AssistantCommand(_SceneCommand):
    def __init__(self, document, proposal, after, report):
        super().__init__(document, "Apply local assistant proposal", after, proposal.request.entity_id)
        self.request = proposal.request
        self.source = proposal.script.encode("utf-8")
        self.report = report
        self.applied = False

    @staticmethod
    def _write(path, data):
        if data is None:
            path.unlink()
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        output = QSaveFile(str(path))
        if not output.open(QSaveFile.OpenModeFlag.WriteOnly) or output.write(data) != len(data) or not output.commit():
            raise OSError(output.errorString())

    def _apply(self, expected, replacement, scene):
        try:
            if self.document.project is not self.request.project:
                raise ValueError("assistant transaction is for another project")
            path = self.request.project.resolve(self.request.path)
            if file_bytes(path) != expected:
                raise ValueError("the script was changed outside this transaction")
            self._write(path, replacement)
            try:
                self.document._apply_scene(*scene)
            except Exception:
                self._write(path, expected)
                raise
            return True
        except (OSError, ValueError, RuntimeError) as exc:
            self.report(f"Assistant transaction failed: {exc}")
            self.setObsolete(True)
            return False

    def redo(self):
        self.applied = self._apply(self.request.before, self.source, self.after)

    def undo(self):
        self._apply(self.source, self.request.before, self.before)


class EditorDocument(QObject):
    selection_changed = Signal(object)
    transform_changed = Signal(object)
    structure_changed = Signal()

    def __init__(self, scene: Scene):
        super().__init__()
        self.scene = scene
        self.project = None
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

    def open_project(self, project):
        self.project = project
        self.history.clear()
        self._apply_scene(project.scene, None)

    def edit_material(self, entity_id, material):
        after = copy_scene(self.scene)
        if material not in after.components(entity_id):
            after.set_component(entity_id, material)
            self.history.push(_SceneCommand(self, "Edit material", after, entity_id))

    def edit_script(self, entity_id, binding: ScriptBinding):
        after = copy_scene(self.scene)
        if binding not in after.components(entity_id):
            after.set_component(entity_id, binding)
            self.history.push(_SceneCommand(self, "Edit script attachment", after, entity_id))

    def apply_assistant(self, proposal, report):
        proposal.verify_current(self)
        after = copy_scene(self.scene)
        entity_id = proposal.request.entity_id
        old = next((item for item in after.components(entity_id) if isinstance(item, ScriptBinding)), None)
        overrides = tuple((name, value) for name, value in old.overrides if name in proposal.properties) if old else ()
        after.set_component(entity_id, ScriptBinding(proposal.request.path, overrides))
        command = _AssistantCommand(self, proposal, after, report)
        self.history.push(command)
        return command.applied

    def place_asset(self, asset_id, position=None):
        if self.project is None:
            raise ValueError("open a project before placing assets")
        record = self.project.assets.get(asset_id)
        if record is None or record.kind not in {"model", "prefab"}:
            raise ValueError("choose a model or prefab to place")
        path = self.project.path(asset_id, record.kind)
        after = copy_scene(self.scene)
        if position is None:
            count = sum(
                isinstance(item, ModelAsset)
                for entity in after.entities() for item in after.components(entity.id)
            )
            position = (-2.5 + (count % 3) * 2.5, (count // 3) * 2.5, 0.02)
        if record.kind == "model":
            entity_id = after.create(record.name).id
            after.set_transform(entity_id, Transform(position=position))
            after.add_component(entity_id, ModelAsset(asset_id))
        else:
            _, prefab = decode_scene(read_json(path))
            roots = [entity for entity in prefab.entities() if entity.parent is None]
            if len(roots) != 1:
                raise ValueError("a prefab must have exactly one root")
            copies = {}
            for entity in prefab.entities():
                copies[entity.id] = _copy_entity(
                    prefab, after, entity, entity_id=None, parent=copies.get(entity.parent), name=entity.name,
                )
            entity_id = copies[roots[0].id]
            pose = after.component(entity_id, Transform)
            after.set_transform(entity_id, Transform(position, pose.rotation, pose.scale))
        self.history.push(_SceneCommand(self, f"Place {record.kind}", after, entity_id))

    def save_selection_as_prefab(self):
        if self.selection is None or self.project is None:
            raise ValueError("select an entity and open a project first")
        prefab = Scene()
        for entity in _subtree(self.scene, self.selection):
            _copy_entity(self.scene, prefab, entity, entity_id=entity.id,
                         parent=None if entity.id == self.selection else entity.parent, name=entity.name)
        name = self.scene.get(self.selection).name
        return self.project.add_prefab(name, prefab, Provenance(
            "Project author", "Scene entity and descendants", "Project terms",
            "Referenced assets retain the rights recorded in the asset browser.",
        ))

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
