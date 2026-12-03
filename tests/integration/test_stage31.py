from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialogButtonBox

from loreengine.editor.window import EditorWindow
from loreengine.runtime.components import Camera, TriggerBox
from loreengine.runtime.scene import Transform


def test_collision_overlay_can_be_toggled_and_clears_on_stop():
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    try:
        toggle = window.scene_tools.collision_debug
        toggle.setChecked(True)
        assert not window.viewport.preview.runtime.world.hasDebugNode()
        window.play()
        runtime = window.viewport.preview.runtime
        assert runtime.world.hasDebugNode()
        window.viewport.render()
        toggle.setChecked(False)
        assert not runtime.world.hasDebugNode()
        toggle.setChecked(True)
        window.stop()
        assert not runtime.world.hasDebugNode()
        assert not window.viewport.preview.runtime.world.hasDebugNode()
    finally:
        window.close()
        app.processEvents()


def test_trigger_and_camera_authoring_are_undoable():
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    document = window.document
    try:
        def accept():
            dialog = app.activeModalWidget()
            if dialog is not None:
                dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()

        QTimer.singleShot(0, accept)
        window.scene_tools.edit_trigger()
        trigger = document.selection
        assert document.scene.component(trigger, TriggerBox).size == (1, 1, 2)
        document.history.undo()
        assert trigger not in {entity.id for entity in document.scene.entities()}
        camera = next(entity.id for entity in document.scene.entities()
                      if any(isinstance(item, Camera) for item in document.scene.components(entity.id)))
        original = document.scene.component(camera, Transform)
        window.scene_tools.align_camera()
        assert document.scene.component(camera, Transform) != original
        document.history.undo()
        assert document.scene.component(camera, Transform) == original
    finally:
        document.history.setClean()
        window.close()
        app.processEvents()
