import json
from dataclasses import asdict

import pytest

from loreengine.assets.prefab_package import MANIFEST, export_prefab, import_prefab
from loreengine.assets.project import Project, Provenance
from loreengine.editor.document import EditorDocument
from loreengine.runtime.components import MaterialOverride, ModelAsset, ScriptBinding
from loreengine.runtime.scene import Scene, Transform
from tools.stage03_fixture import generate, pyramid_data


LICENSE = Provenance("LoreEngine", "Stage 03 fixtures", "Fixture license", "Reuse allowed", reusable=True)


def test_package_remaps_assets_and_preserves_script_review_boundary(tmp_path):
    fixtures = tmp_path / "fixtures"
    generate(fixtures)
    scene = Scene()
    group = scene.create("Building")
    room = scene.create("Room", parent=group.id)
    door = scene.create("Door", parent=room.id)
    pose = Transform(position=(2, 3, 4))
    scene.set_transform(door.id, pose)
    source = Project.create(tmp_path / "source", scene)
    gltf, buffer = pyramid_data()
    gltf["buffers"][0]["uri"] = "geometry.bin"
    (fixtures / "geometry.bin").write_bytes(buffer)
    geometry = fixtures / "pyramid.gltf"
    geometry.write_text(json.dumps(gltf), encoding="utf-8")
    model = source.import_asset(geometry, LICENSE)
    texture = source.import_asset(fixtures / "checker.png", LICENSE)
    scene.add_component(door.id, ModelAsset(model.id))
    scene.add_component(door.id, MaterialOverride(texture_id=texture.id))
    path = "scripts/door.py"
    scene.add_component(door.id, ScriptBinding(path))
    script = source.resolve(path)
    script.parent.mkdir()
    script.write_text('raise RuntimeError("This source requires review before execution.")\n', encoding="utf-8")
    document = EditorDocument(scene)
    document.open_project(source)
    document.select(group.id)
    prefab = document.save_selection_as_prefab()
    with pytest.raises(ValueError, match="permission.*attached scripts"):
        export_prefab(source, prefab.id, tmp_path / "package")
    folder = export_prefab(source, prefab.id, tmp_path / "package", script_provenance=LICENSE)
    target = Project.create(tmp_path / "target", Scene())
    imported, scripts = import_prefab(target, folder / MANIFEST)
    assert scripts == [path]
    assert not set(target.assets) & set(source.assets)
    assert {asset.provenance for asset in target.assets.values() if asset.kind != "prefab"} == {LICENSE}
    target_document = EditorDocument(target.scene)
    target_document.open_project(target)
    target_document.place_asset(imported.id, (0, 0, 0))
    target_document.place_asset(imported.id, (10, 0, 0))
    placed = target_document.scene.entities()
    assert len({entity.id for entity in placed}) == 6
    for building, placed_room, placed_door in (placed[:3], placed[3:]):
        assert (placed_room.parent, placed_door.parent) == (building.id, placed_room.id)
        assert target_document.scene.component(placed_door.id, Transform) == pose
        binding = target_document.scene.component(placed_door.id, ScriptBinding)
        installed = target.resolve(binding.path)
        assert installed.read_bytes() == script.read_bytes()
        assert json.loads((installed.parent / "prefab-script-provenance.json").read_text())[path] == asdict(LICENSE)
        asset_id = target_document.scene.component(placed_door.id, ModelAsset).asset_id
        installed_model = target.path(asset_id, "model")
        assert installed_model.read_bytes() == geometry.read_bytes()
        assert installed_model.with_name("geometry.bin").read_bytes() == buffer
    target.save(target_document.scene)
    assert len(Project.open(target.root).scene.entities()) == 6


def test_package_rejects_missing_permissions_and_corrupt_files_atomically(tmp_path):
    fixtures = tmp_path / "fixtures"
    generate(fixtures)
    scene = Scene()
    entity = scene.create("Door")
    source = Project.create(tmp_path / "source", scene)
    restricted = Provenance("Author", "Source", "License", "Game embedding only")
    asset = source.import_asset(fixtures / "pyramid.glb", restricted)
    scene.add_component(entity.id, ModelAsset(asset.id))
    prefab = source.add_prefab("Door", scene, restricted)
    with pytest.raises(ValueError, match="Reusable redistribution"):
        export_prefab(source, prefab.id, tmp_path / "denied")
    assert not (tmp_path / "denied").exists()
    reusable = source.import_asset(fixtures / "pyramid.glb", LICENSE)
    scene.set_component(entity.id, ModelAsset(reusable.id))
    prefab = source.add_prefab("Door", scene, LICENSE)
    folder = export_prefab(source, prefab.id, tmp_path / "package")
    target = Project.create(tmp_path / "target", Scene())
    for asset_file in folder.glob("assets/*/*.glb"):
        asset_file.write_bytes(b"damaged")
    with pytest.raises(ValueError, match="digest mismatch"):
        import_prefab(target, folder / MANIFEST)
    assert target.assets == {}
    assert not target.resolve("assets").exists()
    manifest = folder / MANIFEST
    data = json.loads(manifest.read_text())
    data["files"] = {"../outside.txt": "invalid"}
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="project-relative asset path"):
        import_prefab(target, manifest)
    assert not target.resolve("assets").exists()


def test_prefab_reports_fixed_external_script_reference(tmp_path):
    scene = Scene()
    group = scene.create("Group")
    external = scene.create("External")
    scene.add_component(group.id, ScriptBinding("scripts/group.py"))
    project = Project.create(tmp_path / "project", scene)
    script = project.resolve("scripts/group.py")
    script.parent.mkdir()
    script.write_text(f'TARGET = "{external.id}"\n', encoding="utf-8")
    document = EditorDocument(scene)
    document.open_project(project)
    document.select(group.id)
    with pytest.raises(ValueError, match="scripts/group.py: fixed UUID"):
        document.save_selection_as_prefab()
    assert not project.assets
