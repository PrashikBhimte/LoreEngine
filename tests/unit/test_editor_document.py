from uuid import UUID

import pytest
from PySide6.QtWidgets import QApplication

from loreengine.editor.document import EditorDocument
from loreengine.runtime.scene import Scene, Transform


@pytest.fixture
def document():
    app = QApplication.instance() or QApplication([])
    scene = Scene()
    entity = scene.create("Cube")
    yield EditorDocument(scene), entity.id


def test_selection_is_validated_and_emitted_once(document):
    editor, entity_id = document
    notified = []
    editor.selection_changed.connect(notified.append)
    editor.select(entity_id)
    editor.select(entity_id)
    with pytest.raises(KeyError):
        editor.select(UUID(int=0))
    assert editor.selection == entity_id
    editor.select(None)
    assert notified == [entity_id, None]


def test_transform_history_and_new_branch(document):
    editor, entity_id = document
    notified = []
    editor.transform_changed.connect(notified.append)
    first = Transform(position=(1, 0, 0))
    second = Transform(scale=(2, 2, 2))
    editor.edit_transform(entity_id, first)
    editor.edit_transform(entity_id, second)
    editor.edit_transform(entity_id, second)
    assert editor.history.count() == 2
    editor.history.undo()
    assert editor.scene.component(entity_id, Transform) == first
    editor.history.redo()
    assert editor.scene.component(entity_id, Transform) == second
    editor.history.undo()
    editor.edit_transform(entity_id, Transform(position=(0, 2, 0)))
    assert not editor.history.canRedo()
    assert notified == [entity_id] * 6


def test_create_duplicate_delete_restore_ids_and_selection(document):
    editor, _ = document
    editor.create_cube()
    original = editor.selection
    editor.duplicate_selection()
    duplicate = editor.selection
    assert original != duplicate
    assert editor.scene.get(duplicate).name == "Cube Copy"
    editor.delete_selection()
    assert editor.selection is None
    with pytest.raises(KeyError):
        editor.scene.get(duplicate)
    editor.history.undo()
    assert editor.selection == duplicate
    editor.history.undo()
    assert editor.selection == original
    editor.history.redo()
    assert editor.selection == duplicate
    assert editor.scene.get(original).name == "Cube"
