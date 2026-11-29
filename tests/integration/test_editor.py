from time import monotonic

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from loreengine.editor.window import EditorWindow
from loreengine.runtime.demo import CUBE_ID, GROUND_ID
from loreengine.runtime.scene import Transform


@pytest.fixture
def editor():
    app = QApplication.instance() or QApplication([])
    window = EditorWindow()
    window.show()
    window.activateWindow()
    app.processEvents()
    try:
        yield window
    finally:
        window.close()
        app.processEvents()
        assert window.viewport.preview is None


def test_viewport_picking_hierarchy_inspector_resize_and_focus(editor):
    view = editor.viewport
    node = view.preview.runtime.entity_node(CUBE_ID)
    point = view._project(node, (0, 0, 0)).toPoint()
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=point)
    assert view.hasFocus()
    assert editor.document.selection == CUBE_ID
    assert editor.hierarchy.currentItem() is editor.items[CUBE_ID]
    assert editor.inspector.name.text() == "Falling cube"
    editor.hierarchy.setCurrentItem(editor.items[GROUND_ID])
    assert editor.document.selection == GROUND_ID
    assert view.gizmo()[0] is not None

    field = editor.inspector.fields[0]
    field.setFocus()
    assert field.hasFocus()
    field.setValue(1.5)
    QTest.keyClick(field, Qt.Key.Key_Return)
    assert editor.document.scene.component(GROUND_ID, Transform).position[0] == 1.5
    assert editor.document.selection == GROUND_ID

    for width, height in ((1450, 900), (1000, 720), (1240, 800)):
        editor.resize(width, height)
        QApplication.processEvents()
        painted = view.grab().toImage()
        assert painted.width() >= view.width()
        assert painted.height() >= view.height()
        center = painted.pixelColor(painted.rect().center())
        assert center != Qt.GlobalColor.black
        cube = view._project(view.preview.runtime.entity_node(CUBE_ID), (0, 0, 0))
        scale = painted.devicePixelRatio()
        pixel = painted.pixelColor(round(cube.x() * scale), round(cube.y() * scale))
        assert pixel.green() > pixel.red() + 50
        assert pixel.green() > pixel.blue() + 20


@pytest.mark.parametrize("mode, attribute", [("Move", "position"), ("Rotate", "rotation"), ("Scale", "scale")])
def test_gizmo_drag_is_one_undoable_edit(editor, mode, attribute):
    editor.document.select(CUBE_ID)
    editor.set_mode(mode)
    view = editor.viewport
    before = editor.document.scene.component(CUBE_ID, Transform)
    start, handles = view.gizmo()
    assert len(handles) >= 2
    nearest = max(handles, key=lambda handle: (handle[1] - start).manhattanLength())
    point = nearest[1].toPoint()
    delta = nearest[1] - start
    destination = point + QPoint(round(delta.x() * 0.55), round(delta.y() * 0.55))
    QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=point)
    QTest.mouseMove(view, destination)
    assert editor.document.scene.component(CUBE_ID, Transform) == before
    QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=destination)
    after = editor.document.scene.component(CUBE_ID, Transform)
    assert getattr(after, attribute) != getattr(before, attribute)
    assert editor.document.history.count() == 1
    editor.undo.trigger()
    assert editor.document.scene.component(CUBE_ID, Transform) == before
    editor.redo.trigger()
    assert editor.document.scene.component(CUBE_ID, Transform) == after


def test_orbit_pan_and_zoom_use_viewport_input(editor):
    viewport = editor.viewport
    initial = viewport.preview.camera.getPos()
    QTest.mousePress(viewport, Qt.MouseButton.RightButton, pos=QPoint(100, 100))
    QTest.mouseMove(viewport, QPoint(135, 125))
    QTest.mouseRelease(viewport, Qt.MouseButton.RightButton, pos=QPoint(135, 125))
    assert viewport.preview.camera.getPos() != initial
    initial_target = tuple(viewport.target)
    QTest.mousePress(viewport, Qt.MouseButton.MiddleButton, pos=QPoint(100, 100))
    QTest.mouseMove(viewport, QPoint(130, 105))
    QTest.mouseRelease(viewport, Qt.MouseButton.MiddleButton, pos=QPoint(130, 105))
    assert tuple(viewport.target) != initial_target
    distance = viewport.distance
    local = QPoint(100, 100)
    event = QWheelEvent(
        QPointF(local), QPointF(viewport.mapToGlobal(local)), QPoint(), QPoint(0, 120),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
    )
    QApplication.sendEvent(viewport, event)
    assert viewport.distance < distance


def test_sustained_fast_pan_coalesces_frames_and_reuses_readback(editor, monkeypatch):
    view = editor.viewport
    runtime = view.preview.runtime
    original_render = runtime.render_texture
    frames = []

    def render():
        texture = original_render()
        frames.append(texture)
        return texture

    monkeypatch.setattr(runtime, "render_texture", render)
    start = QPoint(100, 100)
    finish = QPoint(290, 230)
    before = tuple(view.target)
    QTest.mousePress(view, Qt.MouseButton.MiddleButton, pos=start)
    started = monotonic()
    moves = 0
    while monotonic() - started < 3:
        for point in (finish, start, finish, start, finish):
            QTest.mouseMove(view, point, delay=0)
            moves += 1
        QTest.qWait(1)
    QTest.mouseRelease(view, Qt.MouseButton.MiddleButton, pos=finish)
    QTest.qWait(70)
    elapsed = monotonic() - started
    assert moves > 100
    assert 2 < len(frames) <= elapsed / 0.03 + 2
    assert all(frame is frames[0] for frame in frames)
    assert tuple(view.target) != before
    assert editor.isVisible()
    assert not view.frame.isNull()


def test_isolated_play_pause_resume_stop_and_restart(editor):
    document = editor.document
    authored = Transform((0, 0, 6), scale=(1, 1, 1.5))
    document.edit_transform(CUBE_ID, authored)
    editor.play_action.trigger()
    sim = editor.viewport.preview.runtime
    assert not editor.inspector.isEnabled()
    assert not editor.undo.isEnabled()
    assert sim.position(CUBE_ID)[2] == pytest.approx(6)
    QTest.qWait(300)
    editor.pause_action.trigger()
    paused = sim.position(CUBE_ID)
    assert paused[2] < 6
    QTest.qWait(100)
    assert sim.position(CUBE_ID) == paused
    editor.play_action.trigger()
    QTest.qWait(180)
    assert sim.position(CUBE_ID)[2] < paused[2]
    for _ in range(30):
        sim.advance(0.1)
    assert sim.position(CUBE_ID)[2] == pytest.approx(1.2, abs=0.04)
    editor.stop_action.trigger()
    assert sim.window is None
    assert document.scene.component(CUBE_ID, Transform) == authored
    assert editor.viewport.preview.runtime.position(CUBE_ID)[2] == pytest.approx(6)
    assert document.history.count() == 1
    editor.play_action.trigger()
    assert editor.viewport.preview.runtime.position(CUBE_ID)[2] == pytest.approx(6)
    editor.stop_action.trigger()
