"""Production asset reports are derived without changing imported assets."""

import os
import subprocess
import sys
from time import monotonic, sleep

import pytest
from panda3d.bullet import BulletRigidBodyNode
from panda3d.core import Filename, LODNode, PNMImage
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QDialogButtonBox

from loreengine.assets.analysis import analyze_model, analyze_project
from loreengine.assets.project import Project, Provenance
from loreengine.assets.prefab_package import MANIFEST as PREFAB_MANIFEST, export_prefab, import_prefab
from loreengine.editor.window import EditorWindow
from loreengine.exporter.build import build
from loreengine.gameplay.room import make_room
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import BoxBody, LodModels, ModelAsset, StaticCollision
from loreengine.runtime.scene import Transform
from loreengine.runtime.scene import Scene
from tools.stage03_fixture import generate
from tools.stage28_fixture import create, create_project
from tools.stage26_fixture import material_model


ORIGIN = Provenance("LoreEngine", "tools/stage28_fixture.py", "Original generated fixture",
                    "Commercial reuse allowed")


def test_complex_glb_profile_and_project_budget(tmp_path):
    path = create(tmp_path / "source")
    source = analyze_model(path)
    assert source.triangles == 1536
    assert source.materials == 2
    assert source.texture_count == 3
    assert source.texture_pixels == 3 * 512 * 512
    assert source.dependency_bytes == 0
    assert source.dimensions_m == (18.5, 18.6, 0.5)
    assert {profile.roles[0] for profile in source.textures} == {"base color", "metal/rough", "normal"}
    assert not source.warnings

    project = Project.create(tmp_path / "project", make_room())
    record = project.import_asset(path, ORIGIN)
    assert project.model_report(record.id) == source
    budget = analyze_project(project)
    assert budget.asset_bytes == path.stat().st_size
    assert budget.model_triangles == 1536
    assert budget.decoded_texture_bytes >= 3 * 512 * 512 * 4
    assert not budget.warnings


def test_texture_profile_and_triangle_budget_warnings(tmp_path):
    source = material_model(tmp_path / "textured")
    large = PNMImage(2050, 4)
    large.fill(0.5, 0.5, 0.5)
    assert large.write(Filename.fromOsSpecific(str(source.parent / "metal-base.png")))
    report = analyze_model(source)
    assert any("2048 px" in warning for warning in report.warnings)
    assert any(profile.width == 2050 and profile.roles == ("base color",) for profile in report.textures)

    crowded = analyze_model(create(tmp_path / "crowded", instances=17000))
    assert crowded.triangles == 102000
    assert any("lower-detail LOD" in warning for warning in crowded.warnings)


def test_editor_inspection_keeps_provenance_visible(tmp_path):
    app = QApplication.instance() or QApplication([])
    path = create(tmp_path / "source")
    project = Project.create(tmp_path / "project", make_room())
    record = project.import_asset(path, ORIGIN)
    window = EditorWindow()
    try:
        window.projects.set_project(project)
        window.projects.update_browser(record.id)
        window.projects.inspect_model()
        deadline = monotonic() + 5
        while "1,536 triangles" not in window.projects.details.text() and monotonic() < deadline:
            app.processEvents()
            sleep(0.01)
        assert "1,536 triangles" in window.projects.details.text()
        assert "Commercial reuse allowed" in window.projects.details.text()
        window.projects.inspect_budget()
        deadline = monotonic() + 5
        while window.projects.budget_button.isEnabled() is False and monotonic() < deadline:
            app.processEvents()
            sleep(0.01)
        assert window.projects.budget_button.isEnabled()
    finally:
        window.document.history.setClean()
        window.close()
        app.processEvents()


def test_lod_and_static_collision_roundtrip_runtime_and_editor(tmp_path):
    app = QApplication.instance() or QApplication([])
    high_path = create(tmp_path / "high", instances=16)
    generate(tmp_path / "low")
    scene = make_room()
    project = Project.create(tmp_path / "project", scene)
    high = project.import_asset(high_path, ORIGIN)
    low = project.import_asset(tmp_path / "low" / "pyramid.glb", ORIGIN)
    entity = scene.create("LOD prop")
    scene.set_transform(entity.id, Transform((0, 1, 1)))
    scene.add_component(entity.id, ModelAsset(high.id))
    scene.add_component(entity.id, LodModels((low.id,), (12,)))
    scene.add_component(entity.id, StaticCollision((2, 2, 2), (0, 1, 0)))
    project.save(scene)
    reopened = Project.open(project.root)
    assert reopened.scene.component(entity.id, LodModels).asset_ids == (low.id,)
    assert not reopened.scene_diagnostics(reopened.scene)
    with Runtime(reopened.scene, window=False, offscreen_size=(320, 240), project=reopened) as runtime:
        path = runtime.entity_node(entity.id)
        assert isinstance(path.node(), BulletRigidBodyNode)
        assert path.node().getNumShapes() == 1
        assert tuple(path.node().getShapePos(0)) == (0, 1, 0)
        lod = path.find("**/+LODNode").node()
        assert isinstance(lod, LODNode)
        assert lod.getNumSwitches() == 2
        assert runtime.render_texture().hasRamImage()

    window = EditorWindow()
    try:
        window.projects.set_project(reopened)
        window.document.select(entity.id)
        window.projects.toggle_collision_proxy()
        assert not any(isinstance(item, StaticCollision)
                       for item in window.document.scene.components(entity.id))
        window.projects.toggle_collision_proxy()
        assert any(isinstance(item, StaticCollision)
                   for item in window.document.scene.components(entity.id))
        window.document.edit_lod(entity.id, None)

        def choose_lod():
            dialog = next(widget for widget in app.topLevelWidgets()
                          if isinstance(widget, QDialog) and widget.windowTitle() == "Model detail levels")
            choices = dialog.findChildren(QComboBox)
            choices[0].setCurrentIndex(choices[0].findData(str(low.id)))
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()

        QTimer.singleShot(0, choose_lod)
        window.projects.lod_dialog()
        assert window.document.scene.component(entity.id, LodModels).asset_ids == (low.id,)
        app.processEvents()
    finally:
        window.document.history.setClean()
        window.close()
        app.processEvents()


def test_static_collision_proxy_blocks_dynamic_body():
    scene = make_room()
    proxy = scene.create("Static proxy")
    scene.set_transform(proxy.id, Transform((0, 0, 1)))
    scene.add_component(proxy.id, StaticCollision((2, 2, 2)))
    dynamic = scene.create("Dynamic body")
    scene.set_transform(dynamic.id, Transform((0, 0, 1)))
    scene.add_component(dynamic.id, BoxBody((1, 1, 1), 1))
    with Runtime(scene, window=False) as runtime:
        contacts = runtime.world.contactTestPair(runtime.entity_node(proxy.id).node(),
                                                 runtime.entity_node(dynamic.id).node())
        assert contacts.getNumContacts() > 0


def test_prefab_package_remaps_lod_asset_references(tmp_path):
    reusable = Provenance("LoreEngine", "tools/stage28_fixture.py", "Original generated fixture",
                          "Commercial reuse allowed", reusable=True)
    source = Project.create(tmp_path / "source-project", make_room())
    high = source.import_asset(create(tmp_path / "high", instances=16), reusable)
    generate(tmp_path / "low")
    low = source.import_asset(tmp_path / "low" / "pyramid.glb", reusable)
    prefab_scene = Scene()
    entity = prefab_scene.create("Reusable LOD prop")
    prefab_scene.add_component(entity.id, ModelAsset(high.id))
    prefab_scene.add_component(entity.id, LodModels((low.id,), (12,)))
    prefab_scene.add_component(entity.id, StaticCollision((2, 2, 2)))
    prefab = source.add_prefab("Reusable LOD prop", prefab_scene, reusable)
    package = export_prefab(source, prefab.id, tmp_path / "package")
    target = Project.create(tmp_path / "target-project", make_room())
    imported, scripts = import_prefab(target, package / PREFAB_MANIFEST)
    assert not scripts
    from loreengine.assets.codec import decode_scene
    from loreengine.assets.project import read_json

    _, restored = decode_scene(read_json(target.path(imported.id, "prefab")))
    restored_entity = restored.entities()[0]
    primary = restored.component(restored_entity.id, ModelAsset).asset_id
    lower = restored.component(restored_entity.id, LodModels).asset_ids[0]
    assert primary != high.id and lower != low.id and primary != lower
    assert target.path(primary, "model").is_file()
    assert target.path(lower, "model").is_file()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows exporter")
def test_frozen_game_loads_lod_and_collision_proxy(tmp_path):
    project = create_project(tmp_path / "reference", instances=16)
    generate(tmp_path / "low")
    lower = project.import_asset(tmp_path / "low" / "pyramid.glb", ORIGIN)
    entity = next(item for item in project.scene.entities() if item.name == "Complex GLB reference")
    project.scene.add_component(entity.id, LodModels((lower.id,), (12,)))
    project.scene.add_component(entity.id, StaticCollision((2, 2, 2)))
    project.save(project.scene)
    output = build(project.root, tmp_path / "game", startup="room")
    names = {item.name for item in (output / "game" / "assets").rglob("*.glb")}
    assert {"interior-props.glb", "pyramid.glb"} <= names
    data = tmp_path / "player-data"
    log = data / "LoreEngine" / str(project.project_id) / "runtime.log"
    process = subprocess.Popen([str(output / f"{project.name}.exe")], cwd=tmp_path,
                               env=dict(os.environ, LOCALAPPDATA=str(data)))
    try:
        deadline = monotonic() + 20
        while monotonic() < deadline and process.poll() is None:
            if log.is_file() and "Loaded scene" in log.read_text(encoding="utf-8"):
                break
            sleep(0.1)
        else:
            raise AssertionError(log.read_text(encoding="utf-8") if log.is_file() else "no game log")
    finally:
        process.terminate()
        process.wait(timeout=10)
