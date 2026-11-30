from time import monotonic
from pathlib import Path
from shutil import copytree
from uuid import UUID

import pytest
from PySide6.QtCore import QEventLoop, QMimeData, QPoint, QPointF, QSettings, QThreadPool, QTimer, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QDialogButtonBox, QFileDialog, QLineEdit, QMessageBox, QPlainTextEdit

from loreengine.editor.window import EditorWindow
from loreengine.editor.projects import LAST_PROJECT_KEY
from loreengine.assets.project import Project, Provenance
from loreengine.runtime.components import MaterialOverride, ModelAsset, ScriptBinding
from loreengine.runtime.demo import CUBE_ID, GROUND_ID, make_demo_scene
from loreengine.runtime.scene import Transform
from tools.stage03_fixture import generate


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


def test_project_asset_browser_drop_material_prefab_reopen_and_missing(editor, tmp_path):
    controls = editor.projects
    document = editor.document
    try:
        root = tmp_path / "project"
        controls.set_project(Project.create(root, document.scene))
        fixtures = tmp_path / "fixtures"
        generate(fixtures)
        origin = Provenance("LoreEngine", "tools/stage03_fixture.py", "Fixture license", "Redistribution allowed")
        model = controls.import_path(fixtures / "pyramid.glb", origin)
        assert model.provenance.license in controls.details.text()
        texture = controls.import_path(fixtures / "checker.png", origin)
        audio = controls.import_path(fixtures / "tone.wav", origin)
        assert controls.place_button.text() == "Preview WAV"
        assert controls.project.path(audio.id, "audio").is_file()
        controls.update_browser(model.id)
        controls.place_button.click()
        first_id = document.selection
        assert document.scene.component(first_id, ModelAsset).asset_id == model.id
        assert not editor.viewport.preview.runtime.entity_node(first_id).find("**/+GeomNode").isEmpty()

        view = editor.viewport
        pos = view.image_rect().center().toPoint() + QPoint(60, 45)
        mime = controls.list.mimeData([controls.list.currentItem()])
        enter = QDragEnterEvent(pos, Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton,
                                Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(view, enter)
        assert enter.isAccepted()
        drop = QDropEvent(QPointF(pos), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton,
                          Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(view, drop)
        assert drop.isAccepted()
        second_id = document.selection
        assert second_id != first_id
        assert document.scene.component(second_id, ModelAsset).asset_id == model.id

        previous_frame = view.frame
        material = MaterialOverride((0.25, 0.5, 1, 1), texture.id)
        document.edit_material(first_id, material)
        first_node = editor.viewport.preview.runtime.entity_node(first_id)
        assert first_node.getColorScale().x == pytest.approx(0.25)
        assert first_node.findTexture("*").getXSize() == 64
        assert view.frame != previous_frame
        controls.prefab_button.click()
        prefab = controls.selected_asset()
        assert prefab.kind == "prefab"
        controls.place_button.click()
        prefab_instance = document.selection
        assert document.scene.component(prefab_instance, MaterialOverride) == material
        document.history.undo()
        with pytest.raises(KeyError):
            document.scene.get(prefab_instance)
        controls.autosave()
        assert controls.project.recovery_available()
        assert controls.save_current()
        assert not controls.project.recovery_available()

        controls.set_project(Project.open(root))
        assert document.scene.component(first_id, MaterialOverride) == material
        assert document.scene.component(second_id, ModelAsset).asset_id == model.id
        copied_model = controls.project.path(model.id, "model")
        copied_model.rename(copied_model.with_suffix(".missing"))
        controls.set_project(Project.open(root))
        assert "missing model asset: pyramid" in editor.console.toPlainText()
        assert document.scene.get(first_id).name == "pyramid"
    finally:
        # Failure diagnostics should not be replaced by a modal unsaved prompt
        # when the shared editor fixture closes.
        controls.asset_dirty = False
        document.history.setClean()


def test_project_catalog_checks_name_and_identity_across_editor_sessions(tmp_path):
    app = QApplication.instance() or QApplication([])
    settings_path = str(tmp_path / "catalog.ini")
    first_window = EditorWindow(settings=QSettings(settings_path, QSettings.Format.IniFormat))
    try:
        first = first_window.projects.create_named(tmp_path / "source", "Untitled")
        first_window.projects.set_project(first)
        assert first_window.windowTitle() == "Untitled — LoreEngine Editor"
        first_window.projects.rename_project(first, "Atrium Trial")
        assert first_window.windowTitle() == "Atrium Trial — LoreEngine Editor"
        reserved = first_window.projects.create_named(tmp_path / "reserved", "Untitled")
    finally:
        first_window.close()
        app.processEvents()

    second_window = EditorWindow(settings=QSettings(settings_path, QSettings.Format.IniFormat))
    try:
        with second_window.projects.catalog.edit():
            assert second_window.projects.catalog.untitled() == "Untitled 2"
        with pytest.raises(ValueError, match="already exists"):
            second_window.projects.create_named(tmp_path / "duplicate", "untitled")
        assert not (tmp_path / "duplicate").exists()
        second = second_window.projects.create_named(tmp_path / "second", "Untitled 2")
        with pytest.raises(ValueError, match="already exists"):
            second_window.projects.rename_project(second, "untitled")
        assert Project.open(second.root).name == "Untitled 2"
        original_root = first.root
        moved = original_root.rename(tmp_path / "relocated source")
        second_window.projects._open_path(moved)
        assert second_window.windowTitle() == "Atrium Trial — LoreEngine Editor"
        assert second_window.projects.project.project_id == first.project_id
        assert not original_root.exists()
        with pytest.raises(ValueError, match="already exists"):
            second_window.projects.create_named(tmp_path / "another", "atrium trial")
        external = Project.create(tmp_path / "external", second_window.document.scene, name="ATRIUM TRIAL")
        with pytest.raises(ValueError, match="already exists"):
            second_window.projects._open_path(external.root)
        copied = tmp_path / "duplicate identity"
        copytree(moved, copied)
        with pytest.raises(ValueError, match="another location"):
            second_window.projects._open_path(copied)
        assert second_window.projects.project.root == moved
        assert Project.open(reserved.root).name == "Untitled"
    finally:
        second_window.close()
        app.processEvents()


def test_hierarchy_drop_preserves_world_pose_and_history(editor, tmp_path):
    document = editor.document
    controls = editor.projects
    controls.set_project(Project.create(tmp_path / "source", document.scene))
    document.create_group("Building")
    building = document.selection
    document.edit_transform(building, Transform(position=(4, 2, 1), rotation=(0, 0, .6, .8)))
    document.create_group("Room")
    room = document.selection
    document.edit_transform(room, Transform(position=(1, 2, 0)))
    tree = editor.hierarchy

    class TreeDrop(QDropEvent):
        def source(self):
            return tree

    def drop(entity_id, parent):
        mime = QMimeData()
        mime.setData(tree.mime_type, str(entity_id).encode("ascii"))
        row = tree.visualItemRect(editor.items[parent]).center()
        event = TreeDrop(QPointF(row), Qt.DropAction.MoveAction, mime,
                         Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        tree.dropEvent(event)
        return event.isAccepted()

    def world(entity_id):
        return editor.viewport.preview.runtime.position(entity_id)

    try:
        before = world(CUBE_ID)
        assert drop(CUBE_ID, room)
        assert drop(room, building)
        assert world(CUBE_ID) == pytest.approx(before, abs=1e-5)
        assert editor.items[CUBE_ID].parent() is editor.items[room]
        assert editor.items[room].parent() is editor.items[building]
        assert document.selection == room
        assert not drop(building, CUBE_ID)
        assert "descendants" in editor.console.toPlainText()
        document.history.undo()
        assert document.scene.get(room).parent is None
        document.history.redo()
        assert document.scene.get(room).parent == building
        editor.play()
        assert editor.viewport.playing
        assert world(CUBE_ID) == pytest.approx(before, abs=1e-5)
        editor.stop()
        assert controls.save_current()
        controls.set_project(Project.open(controls.project.root))
        assert editor.items[room].parent() is editor.items[building]
    finally:
        if editor.viewport.playing:
            editor.stop()
        controls.asset_dirty = False
        document.history.setClean()


def test_asset_picker_imports_glb_and_prefab_package(editor, tmp_path, monkeypatch):
    document = editor.document
    controls = editor.projects
    controls.set_project(Project.create(tmp_path / "source", document.scene))
    fixtures = tmp_path / "fixtures"
    package = tmp_path / "package"
    selections = iter((fixtures / "pyramid.glb", package / "prefab-package.json"))
    filters = []

    def select_file(_parent, _title, _folder, file_filter):
        filters.append(file_filter)
        return str(next(selections)), file_filter

    monkeypatch.setattr(QFileDialog, "getOpenFileName", select_file)

    def enter_provenance():
        dialog = QApplication.activeModalWidget()
        if dialog is None:
            return
        fields = dialog.findChildren(QLineEdit)
        for field, text in zip(fields, ("LoreEngine", "Stage 03 fixtures", "Fixture license", "Reuse allowed")):
            field.setText(text)
        dialog.findChild(QCheckBox).setChecked(True)
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()

    def wait_for_package():
        loop = QEventLoop()
        timeout = QTimer(loop, singleShot=True, interval=60_000)
        timeout.timeout.connect(loop.quit)
        controls.package_finished.connect(loop.quit)
        timeout.start()
        try:
            loop.exec()
        finally:
            controls.package_finished.disconnect(loop.quit)
        assert controls.package_operation is None, editor.console.toPlainText()

    try:
        generate(fixtures)
        QTimer.singleShot(0, enter_provenance)
        controls.import_button.click()
        model = controls.selected_asset()
        assert (model.name, model.kind, model.provenance.reusable) == ("pyramid", "model", True)
        origin = Provenance("LoreEngine", "Stage 03 fixtures", "Fixture license", "Reuse allowed", reusable=True)
        texture = controls.import_path(fixtures / "checker.png", origin)
        document.create_group("Building")
        root = document.selection
        document.create_group("Room", parent=root)
        room = document.selection
        document.place_asset(model.id, (1, 2, 0))
        placed = document.selection
        document.reparent(placed, room)
        document.edit_material(placed, MaterialOverride(texture_id=texture.id))
        document.select(root)
        controls.save_prefab()
        prefab_id = controls.selected_asset().id
        controls.start_package("export", package, prefab_id)
        assert not controls.open_action.isEnabled()
        wait_for_package()
        assert controls.save_current()
        controls.set_project(Project.create(tmp_path / "target", make_demo_scene()))
        controls.import_button.click()
        assert controls.package_operation == "import"
        assert not controls.import_button.isEnabled()
        wait_for_package()
        assert len(filters) == 2 and filters[0] == filters[1]
        assert "*.glb" in filters[0] and "prefab-package.json" in filters[0]
        assert controls.selected_asset().kind == "prefab"
        controls.activate_selected()
        placed = document.selection
        assert editor.items[placed].child(0).text(0) == "Room"
        model_row = editor.items[placed].child(0).child(0)
        assert model_row.text(0) == "pyramid"
        model_id = UUID(model_row.data(0, Qt.ItemDataRole.UserRole))
        assert editor.viewport.preview.runtime.entity_node(model_id).getTexture() is not None
        assert controls.save_current()
    finally:
        if controls.package_operation is not None:
            QThreadPool.globalInstance().waitForDone(60_000)
            QApplication.processEvents()
        controls.asset_dirty = False
        document.history.setClean()


def test_last_project_reopens_and_moved_path_falls_back(tmp_path):
    app = QApplication.instance() or QApplication([])
    preferences = str(tmp_path / "editor.ini")

    def launch():
        window = EditorWindow(settings=QSettings(preferences, QSettings.Format.IniFormat))
        window.show()
        window.projects.reopen_last_project()
        app.processEvents()
        return window

    root = tmp_path / "project"
    window = launch()
    try:
        assert window.document.project is None
        project = Project.create(root, window.document.scene)
        window.projects.set_project(project)
        pose = Transform((0, 0, 7))
        window.document.edit_transform(CUBE_ID, pose)
        assert window.projects.save_current()
    finally:
        window.close()

    window = launch()
    try:
        assert window.document.project.root == root
        assert window.document.scene.component(CUBE_ID, Transform) == pose
    finally:
        window.close()

    moved = root.rename(tmp_path / "moved")
    window = launch()
    try:
        assert window.document.project is None
        assert "Could not reopen last project" in window.console.toPlainText()
        assert not window.projects.settings.contains(LAST_PROJECT_KEY)
        window.projects._open_path(moved)
        assert window.document.scene.component(CUBE_ID, Transform) == pose
        assert window.projects.settings.value(LAST_PROJECT_KEY) == str(moved)
    finally:
        window.close()


def test_script_attachment_review_property_approval_and_replay(editor, tmp_path):
    controls = editor.projects
    document = editor.document
    scripts = editor.scripts
    project = Project.create(tmp_path / "project", document.scene)
    controls.set_project(project)
    script = project.resolve("scripts/rotate.py")
    script.parent.mkdir()
    example = (Path(__file__).resolve().parents[2] / "examples/rotate.py").read_text(encoding="utf-8")
    marker = tmp_path / "trusted-execution.txt"
    # In this test the marker is the only extra top-level effect.
    source = example + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n"
    script.write_text(source, encoding="utf-8")
    document.select(CUBE_ID)
    scripts.attach_path("scripts/rotate.py")
    field = scripts.panel.findChild(QLineEdit, "scriptProperty_speed")
    assert field.text() == "45.0"
    field.setText("90")
    QTest.keyClick(field, Qt.Key.Key_Return)
    assert dict(document.scene.component(CUBE_ID, ScriptBinding).overrides) == {"speed": 90.0}
    assert not marker.exists()
    assert controls.save_current()
    controls.set_project(Project.open(project.root))
    assert not marker.exists()
    document.select(CUBE_ID)

    def answer_review(button):
        modal = QApplication.activeModalWidget()
        assert isinstance(modal, QMessageBox)
        assert "scripts/rotate.py" in modal.detailedText()
        modal.button(button).click()

    QTimer.singleShot(0, lambda: answer_review(QMessageBox.StandardButton.Cancel))
    editor.play_action.trigger()
    assert not editor.viewport.playing
    assert not marker.exists()
    QTimer.singleShot(0, lambda: answer_review(QMessageBox.StandardButton.Ok))
    authored = document.scene.component(CUBE_ID, Transform)
    editor.play_action.trigger()
    assert marker.read_text() == "ran"
    QTest.qWait(200)
    assert editor.viewport.preview.runtime.entity_node(CUBE_ID).getH() > 2
    editor.stop_action.trigger()
    assert document.scene.component(CUBE_ID, Transform) == authored

    bad = source.replace("def on_update(self, seconds):", "def on_update(self, seconds)")

    def save_invalid_source():
        modal = QApplication.activeModalWidget()
        text = modal.findChild(QPlainTextEdit)
        assert text.toPlainText() == source
        text.setPlainText(bad)
        modal.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).click()

    QTimer.singleShot(0, save_invalid_source)
    scripts.edit.click()
    assert script.read_text(encoding="utf-8") == bad
    editor.play_action.trigger()
    assert not editor.viewport.playing
    assert "scripts/rotate.py:" in editor.console.toPlainText()
    assert "expected ':'" in editor.console.toPlainText()
    scripts.save_source("scripts/rotate.py", source + "\n# corrected\n")
    QTimer.singleShot(0, lambda: answer_review(QMessageBox.StandardButton.Ok))
    editor.play_action.trigger()
    QTest.qWait(180)
    assert editor.viewport.preview.runtime.entity_node(CUBE_ID).getH() > 2
    editor.stop_action.trigger()
