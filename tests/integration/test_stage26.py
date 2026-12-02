"""Opt-in PBR rendering remains compatible with V2 projects."""

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep

import pytest
from panda3d.core import MaterialAttrib, PNMImage, Texture, TextureAttrib

from loreengine.assets.project import Project
from loreengine.assets.settings import ProjectSettings
from loreengine.gameplay.room import make_room
from loreengine.exporter.build import build
from loreengine.runtime.backend import Runtime
from loreengine.runtime.components import ModelAsset
from tools.stage26_fixture import ORIGIN, create, material_model


def test_render_settings_are_versioned_project_data(tmp_path):
    project = Project.create(tmp_path / "legacy", make_room())
    assert project.settings.render_pipeline == "legacy"
    project.settings = replace(project.settings, render_pipeline="pbr", exposure=1.5)
    project.save(project.scene)
    reopened = Project.open(project.root)
    assert reopened.settings.render_pipeline == "pbr"
    assert reopened.settings.exposure == 1.5
    with pytest.raises(ValueError, match="Exposure"):
        ProjectSettings(render_pipeline="pbr", exposure=float("nan"))


def test_pbr_scene_renders_with_native_offscreen_pipeline(tmp_path):
    project = Project.create(tmp_path / "pbr", make_room(),
                             settings=ProjectSettings(render_pipeline="pbr"))
    with Runtime(project.scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
        assert runtime._pbr is not None
        texture = runtime.render_texture()
        assert texture.hasRamImage()
        image = PNMImage()
        assert runtime.window.getScreenshot(image)
        assert image.getXSize() == 320


def test_pbr_gltf_maps_survive_import_and_native_render(tmp_path):
    source = material_model(tmp_path / "source")
    scene = make_room()
    project = Project.create(tmp_path / "project", scene,
                             settings=ProjectSettings(render_pipeline="pbr", exposure=0.75))
    model = project.import_asset(source, ORIGIN)
    entity = scene.create("PBR reference")
    scene.add_component(entity.id, ModelAsset(model.id))
    project.save(scene)
    with Runtime(scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
        path = runtime.entity_node(entity.id)
        mesh = path.find("**/+GeomNode")
        assert not mesh.isEmpty()
        material = mesh.node().getGeomState(0).getAttrib(MaterialAttrib).getMaterial()
        assert material.getMetallic() == pytest.approx(0.85)
        assert material.getRoughness() == pytest.approx(0.35)
        textures = mesh.node().getGeomState(0).getAttrib(TextureAttrib)
        stages = {stage.getName(): stage for stage in textures.getOnStages()}
        assert {"Base Color", "Metal Rough", "Normal"} <= set(stages)
        assert textures.getOnTexture(stages["Base Color"]).getFormat() in (Texture.F_srgb, Texture.F_srgb_alpha)
        assert textures.getOnTexture(stages["Metal Rough"]).getFormat() not in (Texture.F_srgb, Texture.F_srgb_alpha)
        assert textures.getOnTexture(stages["Normal"]).getFormat() not in (Texture.F_srgb, Texture.F_srgb_alpha)
        for _ in range(3):
            runtime.render_texture()
        assert runtime.window.getScreenshot(PNMImage())


def test_editor_preview_uses_project_pbr_setting(tmp_path):
    from PySide6.QtWidgets import QApplication
    from loreengine.editor.document import EditorDocument
    from loreengine.editor.viewport import Viewport

    app = QApplication.instance() or QApplication([])
    project = create(tmp_path / "reference")
    project.settings = replace(project.settings, exposure=-1)
    document = EditorDocument(project.scene)
    document.project = project
    viewport = Viewport(document)
    try:
        assert viewport.preview.runtime._pbr is not None
        assert viewport.preview.runtime._pbr.exposure == -1
        assert not viewport.frame.isNull()
        assert len(project.assets) == 2
        app.processEvents()
    finally:
        viewport.close_preview()
        viewport.close()


def test_pbr_exposure_changes_native_pixels(tmp_path):
    scene = make_room()
    project = Project.create(tmp_path / "project", scene,
                             settings=ProjectSettings(render_pipeline="pbr", exposure=-2))

    def brightness(exposure):
        project.settings = replace(project.settings, exposure=exposure)
        with Runtime(scene, window=False, offscreen_size=(320, 240), project=project) as runtime:
            for _ in range(3):
                runtime.render_texture()
            image = PNMImage()
            assert runtime.window.getScreenshot(image)
            return sum(sum(image.getXel(x, y)) for x in range(40, 320, 40)
                       for y in range(30, 240, 30))

    assert brightness(2) > brightness(-2)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows exporter")
def test_pbr_export_includes_pipeline_and_license(tmp_path):
    project = create(tmp_path / "reference")
    output = build(project.root, tmp_path / "game", startup="room")
    names = {item.relative_to(output).as_posix().lower() for item in output.rglob("*") if item.is_file()}
    assert any("simplepbr" in name for name in names)
    assert any(name.endswith("panda3d-simplepbr-license.txt") for name in names)
    assert any(name.endswith("metal-base.png") for name in names)
    assert Project.open(output / "game").settings.render_pipeline == "pbr"

    data = tmp_path / "player-data"
    env = dict(os.environ, LOCALAPPDATA=str(data))
    log = data / "LoreEngine" / str(project.project_id) / "runtime.log"
    process = subprocess.Popen([str(output / f"{project.name}.exe")], cwd=tmp_path, env=env)
    try:
        deadline = monotonic() + 20
        while monotonic() < deadline and process.poll() is None:
            if log.is_file() and "Loaded scene" in log.read_text(encoding="utf-8"):
                break
            sleep(0.1)
        else:
            pytest.fail(f"Frozen PBR game failed to load: {log.read_text(encoding='utf-8') if log.is_file() else 'no log'}")
        assert "Enabled PBR rendering" in log.read_text(encoding="utf-8")
    finally:
        process.terminate()
        process.wait(timeout=10)
