import json
from uuid import uuid4

import pytest

from loreengine.assets.codec import decode_scene, encode_scene
from loreengine.assets.project import MANIFEST, RECOVERY, Project, Provenance, validate_project_name
from loreengine.assets.settings import ProjectSettings
from loreengine.runtime.components import MaterialOverride, ModelAsset
from loreengine.runtime.demo import make_demo_scene
from loreengine.runtime.scene import Transform
from tools.stage03_fixture import generate, pyramid_data


ORIGIN = Provenance("LoreEngine", "tools/stage03_fixture.py", "LoreEngine fixture license", "Redistribution allowed")


def test_settings_recovery_validation_and_stale_scene_save(tmp_path):
    project = Project.create(tmp_path / "music", make_demo_scene())
    manifest = project.root / MANIFEST
    original = json.loads(manifest.read_text(encoding="utf-8"))
    del original["settings"]
    manifest.write_text(json.dumps(original), encoding="utf-8")
    stale = Project.open(project.root)
    assert stale.settings == ProjectSettings()
    project.settings = ProjectSettings("2.4.0-beta+local", "Author", "Publisher", "Line one\nLine two", 800, 600, True)
    project.save(project.scene, recovery=True)
    assert Project.open(project.root).settings == ProjectSettings()
    project = Project.open(project.root, recover=True)
    assert project.settings.fullscreen
    assert project.settings.description == "Line one\nLine two"
    project.save(project.scene)
    stale.save(stale.scene)
    assert Project.open(project.root).settings == project.settings == stale.settings
    for settings in (None, {"version": "invalid"}, {"width": True}, {"height": 239}, {"fullscreen": 1}):
        manifest.write_text(json.dumps(original | {"settings": settings}), encoding="utf-8")
        with pytest.raises(ValueError):
            Project.open(project.root)


def test_project_roundtrip_assets_materials_relocation_and_missing_file(tmp_path):
    fixtures = tmp_path / "fixtures"
    generate(fixtures)
    scene = make_demo_scene()
    project = Project.create(tmp_path / "project", scene)
    model = project.import_asset(fixtures / "pyramid.glb", ORIGIN)
    texture = project.import_asset(fixtures / "checker.png", ORIGIN)
    audio = project.import_asset(fixtures / "tone.wav", ORIGIN)
    parent = scene.create("First model")
    child = scene.create("Second model", parent=parent.id)
    for entity in (parent, child):
        scene.add_component(entity.id, ModelAsset(model.id))
    scene.add_component(child.id, MaterialOverride((0.2, 0.5, 1, 1), texture.id))
    project.save(scene)
    root = project.root.rename(tmp_path / "moved")
    restored = Project.open(root)
    assert restored.scene_id == project.scene_id
    assert restored.assets == {item.id: item for item in (model, texture, audio)}
    assert encode_scene(restored.scene, restored.scene_id) == encode_scene(scene, project.scene_id)
    assert restored.diagnostics(restored.scene) == []
    path = restored.path(model.id, "model")
    path.rename(path.with_suffix(".missing"))
    assert "missing model asset: pyramid" in restored.diagnostics(restored.scene)[0]
    assert restored.scene.get(child.id).parent == parent.id


def test_external_gltf_buffers_are_copied_and_traversal_rejected(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    document, data = pyramid_data()
    document["buffers"][0]["uri"] = "pyramid.bin"
    source = fixtures / "pyramid.gltf"
    source.write_text(json.dumps(document), encoding="utf-8")
    (fixtures / "pyramid.bin").write_bytes(data)
    project = Project.create(tmp_path / "project", make_demo_scene())
    asset = project.import_asset(source, ORIGIN)
    assert project.path(asset.id, "model").with_suffix(".bin").read_bytes() == data
    for uri in ("../pyramid.bin", "https://example.invalid/pyramid.bin", "%2e%2e/pyramid.bin"):
        document["buffers"][0]["uri"] = uri
        source.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(ValueError):
            project.import_asset(source, ORIGIN)
    assert list(project.assets) == [asset.id]


def test_invalid_versions_duplicate_ids_and_parent_cycle(tmp_path):
    scene = make_demo_scene()
    payload = encode_scene(scene, uuid4())
    with pytest.raises(ValueError, match="version"):
        decode_scene(payload | {"schema_version": 2})
    duplicate = payload | {"entities": payload["entities"] + payload["entities"][:1]}
    with pytest.raises(ValueError, match="duplicate entity ID"):
        decode_scene(duplicate)
    payload["entities"][0]["parent"] = payload["entities"][0]["id"]
    with pytest.raises(ValueError, match="cycle"):
        decode_scene(payload)

    fixtures = tmp_path / "fixtures"
    generate(fixtures)
    project = Project.create(tmp_path / "project", scene)
    project.import_asset(fixtures / "pyramid.glb", ORIGIN)
    project.save(scene)
    manifest = project.root / MANIFEST
    data = json.loads(manifest.read_text())
    data["assets"].append(data["assets"][0])
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="duplicate asset"):
        Project.open(project.root)


def test_recovery_and_interrupted_save_preserve_last_saved_file(tmp_path, monkeypatch):
    scene = make_demo_scene()
    project = Project.create(tmp_path / "sample", scene)
    saved = project.root / MANIFEST
    old = saved.read_bytes()
    entity = scene.create("Unsaved")
    scene.set_transform(entity.id, Transform(position=(1, 2, 3)))
    project.save(scene, recovery=True)
    assert project.recovery_available()
    with pytest.raises(KeyError):
        Project.open(project.root).scene.get(entity.id)
    assert Project.open(project.root, recover=True).scene.get(entity.id).name == "Unsaved"

    def interrupted(*_):
        raise OSError("interrupted replacement")

    with monkeypatch.context() as scoped:
        scoped.setattr("loreengine.assets.project.os.replace", interrupted)
        with pytest.raises(OSError, match="interrupted"):
            project.save(scene)
    assert saved.read_bytes() == old
    assert not list(project.root.glob(".save-*"))
    project.save(scene)
    assert not project.recovery_available()
    assert Project.open(project.root).scene.get(entity.id).name == "Unsaved"


@pytest.mark.parametrize("name", ["", " CON", "NUL.txt", "com¹", "game.", "game ", "a:b", "a\\b", "🎮" * 41])
def test_project_names_reject_unusable_windows_paths(name):
    with pytest.raises(ValueError):
        validate_project_name(name)


def test_v1_identity_migration_and_rename_preserve_pending_recovery(tmp_path):
    scene = make_demo_scene()
    project = Project.create(tmp_path / "legacy room", scene)
    v1 = {"schema_version": 1, "scene": encode_scene(scene, project.scene_id), "assets": []}
    manifest = project.root / MANIFEST
    manifest.write_text(json.dumps(v1), encoding="utf-8")
    legacy = Project.open(project.root)
    assert (legacy.name, legacy.project_id, legacy.legacy) == ("legacy room", project.scene_id, True)
    edit = scene.create("Pending edit")
    (project.root / RECOVERY).write_text(
        json.dumps(v1 | {"scene": encode_scene(scene, project.scene_id)}), encoding="utf-8",
    )
    legacy.rename("Atrium Trial")
    saved = Project.open(project.root)
    assert (saved.name, saved.project_id, saved.legacy) == ("Atrium Trial", project.scene_id, False)
    assert saved.recovery_available()
    with pytest.raises(KeyError):
        saved.scene.get(edit.id)
    recovered = Project.open(project.root, recover=True)
    assert recovered.name == saved.name
    assert recovered.scene.get(edit.id).name == "Pending edit"
    legacy.rename("Café Atrium")
    recovered.save(recovered.scene)
    assert Project.open(project.root).name == "Café Atrium"
